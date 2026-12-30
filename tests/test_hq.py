import io, json, os, re, shlex, subprocess, sys, tempfile, threading, time, unittest, urllib.error, urllib.request, zipfile
from datetime import date, timedelta
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
import core, flow, hook, ideas, listen, panel, publish, xray

URL = "https://www.linkedin.com/in/"
INV_A = "Ana, your study on model audits changed how I review pilots. I work on the same question."
INV_B = "Bruno, we both fight over what counts as a sale. Your three definitions named the problem."
POST_EN = "The pilot was on time and nobody used it. That is the part we do not put in the case study."
POST_PT = "O piloto saiu no prazo e ninguém usou. Essa é a parte que a gente não conta para os clientes."


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for target in (mock.patch.object(core, "HOME", Path(tmp.name)), mock.patch.object(core, "LANG", "en"), mock.patch.object(core, "DEFAULT_LANG", "en"), mock.patch.dict(os.environ)):
            target.start()
            self.addCleanup(target.stop)
        os.environ.pop("LINKEDIN_ACCESS_TOKEN", None)
        self.s = core.empty()

    def ready(self, s=None):
        s = s or self.s
        core.set_config(s, {"lang": "en"})
        for step in core.SETUP:
            core.mark_setup(s, step)
        return s

    def person(self, name="ana", role="peer", **k):
        return core.add_person(self.s, name, URL + name, role, "why", "https://x.com/p", **k)

    def invite(self, person, body=INV_A):
        return core.enqueue(self.s, "invite", "network-builder", "t", body, "w", person=person["id"])

    def comment(self, body=INV_A, url="https://x.com/post", **k):
        return core.enqueue(self.s, "comment", "network-builder", "t", body, "w", url=url, **k)

    def post(self, body=POST_EN, lang="en", s=None, **k):
        s = s or self.s
        job = core.add_job(s, lang, "a", "t", "g", "topic", **k)
        return core.enqueue(s, "post", "ghostwriter", "t", body, "w", job=job["id"])

    def send(self, item):
        core.decide(self.s, item["id"], "approve")
        return core.mark_sent(self.s, item["id"], "https://example.com/p")

    def blocked(self, text, fn, *a, **k):
        with self.assertRaises(core.RuleError) as e:
            fn(*a, **k)
        self.assertIn(text, str(e.exception))

    def who(self):
        return [(x["who"], x["ids"]) for x in flow.next_steps(self.s)]


class Network(Base):
    def test_template_blocked_original_passes(self):
        self.invite(self.person("ana")); bruno = self.person("bruno")
        self.blocked("template", self.invite, bruno, INV_A.replace("Ana", "Bruno"))
        self.invite(bruno, INV_B)

    def test_no_pitch_placeholder_or_long_invite(self):
        p = self.person()
        self.blocked("not a pitch", self.invite, p, "Ana, shall we Book a Call this week?")
        self.blocked("not a pitch", self.invite, p, "Ana, want a demo?")
        self.blocked("placeholder", self.invite, p, "Hi {{name}}, nice work")
        self.blocked("limit is 200", self.invite, p, "x" * 201)
        self.invite(p, "Ana, this demonstrates why your audit study matters to my work.")

    def test_one_invite_per_person(self):
        p = self.person(); q = self.invite(p)
        self.blocked("one invitation", self.invite, p, INV_B)
        self.send(q); self.assertEqual(p["stage"], "invited")
        self.blocked("one invitation", self.invite, p, INV_B)

    def test_weekly_invites_and_daily_comments(self):
        cfg = core.rules()
        for i in range(cfg["invites_per_week"]):
            self.invite(self.person(f"p{i}"), " ".join(f"w{i}x{j}" for j in range(9)))
        self.blocked("weekly", self.invite, self.person("extra"), INV_B)
        for i in range(cfg["comments_per_day"]):
            self.comment(" ".join(f"c{i}x{j}" for j in range(9)), f"https://x.com/{i}")
        self.blocked("daily", self.comment)

    def test_one_comment_per_post(self):
        self.comment(); self.blocked("already a comment", self.comment, INV_B)

    def test_do_not_contact_is_final(self):
        p = self.person(); q = self.invite(p)
        core.set_stage(self.s, p["id"], "do_not_contact")
        self.assertEqual(q["status"], "rejected")
        self.blocked("asked not", self.comment, person=p["id"])
        self.blocked("asked not", core.set_stage, self.s, p["id"], "found")

    def test_person_needs_proof_and_is_unique(self):
        self.blocked("URL", core.add_person, self.s, "a", URL + "a", "peer", "w", "none")
        self.blocked("why", core.add_person, self.s, "a", URL + "a", "peer", " ", URL)
        self.person("ana")
        self.blocked("already exists", core.add_person, self.s, "Ana", "http://br.linkedin.com/in/ANA/?x=1", "peer", "w", URL)

    def test_growth_is_measured(self):
        old = (date.today() - timedelta(days=8)).isoformat()
        self.s["network"] = [{"date": old, "connections": 100, "followers": 200}]
        core.add_network(self.s, 110, 230)
        self.assertEqual(core.report(self.s)["network_change"], {"connections": 10, "followers": 30})


class Posts(Base):
    def test_no_answers_no_post(self):
        self.blocked("--job", core.enqueue, self.s, "post", "ghostwriter", "t", POST_EN, "w")
        self.blocked("audience", core.add_job, self.s, "en", "", "t", "g", "x")

    def test_language_must_match_the_answer(self):
        self.blocked("asks for pt", self.post, POST_EN, "pt")
        self.post(POST_PT, "pt"); self.post(POST_EN, "en")

    def test_user_edit_may_change_language_and_is_learned(self):
        q = self.post()
        core.decide(self.s, q["id"], "approve", body=POST_PT)
        self.assertEqual(flow.context(self.s, "ghostwriter")["your_edits"], [{"draft": POST_EN, "final": POST_PT}])

    def test_unknown_number_is_flagged_until_in_memory(self):
        text = POST_EN + " We cut 37% of the reports."
        self.assertIn("37", self.post(text)["warnings"][0])
        core.save_memory(self.s, "stories", "We cut 37% of reports in 2024")
        self.assertEqual(self.post(text)["warnings"], [])

    def test_changes_then_revise(self):
        q = self.post()
        self.blocked("what to change", core.decide, self.s, q["id"], "changes")
        core.decide(self.s, q["id"], "changes", "shorter")
        self.assertIn(("ghostwriter", [q["id"]]), [w for w in self.who_ready()])
        self.assertEqual(core.revise(self.s, q["id"], POST_EN[:40])["status"], "pending")

    def who_ready(self):
        self.ready(); return self.who()

    def test_only_approved_can_be_sent_or_scheduled(self):
        q = self.post(); later = (core.now() + timedelta(hours=1)).isoformat()
        self.blocked("approved", core.mark_sent, self.s, q["id"])
        self.blocked("approved", core.schedule, self.s, q["id"], later)
        core.decide(self.s, q["id"], "approve")
        self.blocked("passed", core.schedule, self.s, q["id"], "2020-01-01T09:00")
        self.assertEqual(core.schedule(self.s, q["id"], later)["status"], "scheduled")

    def test_radar_needs_fresh_source(self):
        today = date.today(); radar = lambda title, url, day: core.add_idea(self.s, title, "w", "topic-scout", url=url, day=day)
        self.blocked("URL", radar, "a b c", "", today.isoformat())
        self.blocked("date", radar, "a b c", URL, "")
        self.blocked("too old", radar, "a b c", URL, (today - timedelta(days=60)).isoformat())
        idea = radar("a b c", URL, today.isoformat()); self.assertEqual(core.new_ideas(self.s), [idea])
        idea["date"] = (today - timedelta(days=30)).isoformat(); self.assertEqual(core.new_ideas(self.s), [])

    def test_portuguese_until_someone_chooses(self):
        out = subprocess.run([sys.executable, "-c", "import core; core.load(); print(core.t('oi', 'hi'))"], cwd=REPO / "scripts",
                             env={**os.environ, "HQ_HOME": str(core.HOME)}, capture_output=True, text=True).stdout
        self.assertEqual(out.strip(), "oi")

    def test_post_switches_language_and_back(self):
        self.ready(); q = self.post(); core.decide(self.s, q["id"], "approve")
        core.translate(self.s, q["id"], "pt")
        self.assertEqual((q["status"], self.s["jobs"][0]["lang"]), ("changes", "pt"))
        self.assertIn(("ghostwriter", [q["id"]]), [(x["who"], x["ids"]) for x in flow.next_steps(self.s)])
        self.blocked("text is in en", core.revise, self.s, q["id"], POST_EN)
        core.revise(self.s, q["id"], POST_PT)
        core.translate(self.s, q["id"], "en"); self.assertEqual((q["status"], q["body"]), ("pending", POST_EN))
        self.blocked("already in that language", core.translate, self.s, q["id"], "en")
        core.decide(self.s, q["id"], "approve", body=POST_EN + " Really.")
        core.translate(self.s, q["id"], "pt"); self.assertEqual(q["status"], "changes")  # the old Portuguese is stale

    def test_post_language_preference(self):
        core.set_config(self.s, {"lang": "pt", "content_lang": "en"})
        self.assertEqual(flow.context(self.s, "ghostwriter")["content_lang"], "en")
        core.set_config(self.s, {"content_lang": "ask"})
        self.assertEqual(flow.context(self.s, "ghostwriter")["content_lang"], "pt")
        self.blocked("", core.set_config, self.s, {"content_lang": "fr"})

    def test_clock_is_not_a_source(self):
        with mock.patch.object(core, "stamp", return_value="2026-12-29T16:37:37"):
            job = core.add_job(self.s, "en", "a", "t", "g", "topic")
        self.assertNotIn("37", core.all_sources(self.s, job["id"]))

    def idea(self, title, theme="", source="user", **more):
        return core.add_idea(self.s, title, "w", source, pillar=theme, **more)["id"]

    def test_idea_is_edited_kept_and_discarded(self):
        i = self.idea("Why pilots stop")
        ideas.preview(self.s, i, {"opening": "o", "angle": "a", "points": ["1", "2"], "lang": "en"})
        self.assertEqual(ideas.edit(self.s, i, {"title": "Why good pilots stop", "id": "I9", "status": "used"})["status"], "new")
        self.assertTrue(core.find(self.s, "ideas", i)["preview"]["stale"])
        self.blocked("needs a title", ideas.edit, self.s, i, {"title": " "})
        ideas.keep(self.s, i); self.assertEqual((ideas.ranked(self.s), len(ideas.saved(self.s))), ([], 1))
        ideas.keep(self.s, i, False); self.assertEqual(len(ideas.ranked(self.s)), 1)
        self.blocked("reason", ideas.drop, self.s, i, "because")
        ideas.drop(self.s, i, "angle"); self.blocked("already", ideas.edit, self.s, i, {"title": "x"})
        self.assertEqual(ideas.discarded(self.s)[0]["reason"], "angle")
        ideas.keep(self.s, i, False); self.assertEqual(len(ideas.ranked(self.s)), 1)
        radar = self.idea("Fresh news", source="topic-scout", url=URL + "a", day=date.today().isoformat()); ideas.keep(self.s, radar)
        core.find(self.s, "ideas", radar)["date"] = "2020-01-01"; self.assertEqual(len(ideas.saved(self.s)), 1)

    def test_preview_comes_before_the_post_and_is_no_source(self):
        i = self.idea("Why pilots stop")
        ideas.ask(self.s, i, "shorter"); self.assertEqual([x["id"] for x in flow.context(self.s, "ghostwriter")["previews_wanted"]], [i])
        self.blocked("2 to 6 points", ideas.preview, self.s, i, {"opening": "o", "angle": "a", "points": ["1"], "lang": "en"})
        self.blocked("too long", ideas.preview, self.s, i, {"opening": "o" * 1500, "angle": "a", "points": ["1", "2"], "lang": "en"})
        out = ideas.preview(self.s, i, {"opening": "8734 pilots stopped.", "angle": "a", "points": ["one", "two"], "lang": "en"})
        self.assertEqual((out["preview"]["after"], "asked" in out, self.s["queue"], self.s["jobs"]), ("shorter", False, [], []))
        self.assertIn("8734", " ".join(out["preview"]["warnings"]))
        self.assertEqual(flow.context(self.s, "ghostwriter")["previews_wanted"], [])
        job = core.add_job(self.s, "en", "a", "t", "g", idea=i)["id"]
        self.assertNotIn("8734", core.all_sources(self.s, job))

    def test_preview_is_read_from_plain_text(self):
        out = ideas.read_preview("Abertura: Uma linha.\nOutra linha.\n\nÂngulo: o dono\n- um\n- dois: \"aspas\"\n", "pt")
        self.assertEqual(out, {"opening": "Uma linha.\nOutra linha.", "angle": "o dono", "points": ["um", 'dois: "aspas"'], "lang": "pt"})

    def test_taste_follows_what_the_person_did_and_can_be_overruled(self):
        first = [self.idea(f"{w} one", th) for w, th in (("Bakery", "Bread"), ("Ocean", "Water"))]
        self.assertTrue(ideas.taste(self.s)["learning"]); self.assertIn("Your own", ideas.ranked(self.s)[0]["because"])
        for w in ("Oven", "Flour", "Crust"):
            i = self.idea(f"{w} two", "Bread"); ideas.keep(self.s, i); ideas.edit(self.s, i, {"notes": "n"})
        for w in ("Tide", "Wave"):
            ideas.drop(self.s, self.idea(f"{w} three", "water "), "topic")
        know = ideas.taste(self.s); points = {x["name"]: x["points"] for x in know["themes"]}
        self.assertFalse(know["learning"]); self.assertEqual(points, {"Bread": 8, "Water": -6})
        order = ideas.ranked(self.s); self.assertEqual([i["id"] for i in order], first)
        self.assertIn("you kept 3", order[0]["because"]); self.assertIn("discarded 2", order[1]["because"])
        ideas.tune(self.s, "Water", "more"); ideas.tune(self.s, "bread", "less")
        self.assertEqual([i["id"] for i in ideas.ranked(self.s)], first[::-1]); self.assertIn("asked for more", ideas.ranked(self.s)[0]["because"])
        self.blocked("unknown theme", ideas.tune, self.s, "Fire", "more")
        ideas.tune(self.s, "Fire", add=True); self.assertIn("Fire", [x["name"] for x in ideas.taste(self.s)["themes"]])
        ideas.tune(self.s, "Fire", remove=True); self.assertNotIn("Fire", [x["name"] for x in ideas.taste(self.s)["themes"]])

    def test_one_idea_in_five_is_outside_the_habit(self):
        for w in ("alpha", "bravo", "charlie", "delta", "echo", "golf", "hotel"):
            i = self.idea(f"{w} bread", "Bread"); ideas.edit(self.s, i, {"notes": "n"})
        new = self.idea("violin strings", "Music", source="ghostwriter")
        order = ideas.ranked(self.s)
        self.assertEqual((order[4]["id"], order[4]["outside"]), (new, True)); self.assertEqual(sum(i["outside"] for i in order), 1)
        ideas.tune(self.s, "Music", "less"); self.assertFalse(any(i["outside"] for i in ideas.ranked(self.s)))

    def test_same_news_from_another_site_joins_the_idea(self):
        today = date.today().isoformat(); news = lambda title, url, **k: core.add_idea(self.s, title, "w", "topic-scout", url=url, day=today, **k)
        a = news("Half of pilots stop before use", "https://a.example/x", secondary=True); self.assertTrue(a["secondary"])
        self.assertTrue(news("Half of pilots stop before their use", "https://b.example/y")["joined"])
        self.assertTrue(news("Another headline", "https://www.a.example/x/")["joined"])
        self.assertEqual((len(self.s["ideas"]), self.s["ideas"][0]["also"][0]), (1, "https://b.example/y"))

    def test_sites_to_watch(self):
        s = ideas.add_site(self.s, "example.org/news", theme="Bread", suggested=True); self.assertEqual((s["name"], s["status"]), ("example.org", "suggested"))
        self.assertEqual(ideas.add_site(self.s, "https://www.example.org/news/")["status"], "on"); self.assertEqual(len(self.s["sites"]), 1)
        for bad in ("https://www.linkedin.com/feed", "br.linkedin.com"):
            self.blocked("LinkedIn does not go here", ideas.add_site, self.s, bad)
        self.blocked("invalid", ideas.add_site, self.s, "nothing"); self.blocked("invalid", ideas.add_site, self.s, "javascript:alert(1)")
        self.assertEqual(flow.context(self.s, "topic-scout")["sites"], self.s["sites"])
        ideas.drop_site(self.s, "S1"); self.assertEqual(self.s["sites"], [])

    def test_similar_idea_refused(self):
        core.add_idea(self.s, "Why I stopped showing accuracy", "w", "user")
        self.blocked("similar", core.add_idea, self.s, "Why I stopped showing accuracy!", "w", "user")


class Flow(Base):
    def test_setup_comes_first(self):
        self.assertEqual([x["skill"] for x in flow.next_steps(self.s)], ["setup"])

    def test_each_agent_unlocks_the_next(self):
        self.ready()
        agents = [w for w, _ in self.who()]
        for agent in ("profile-analyst", "topic-scout", "reference-scout"):
            self.assertIn(agent, agents)
        idea = core.add_idea(self.s, "New study on pilots", "w", "topic-scout", url=URL, day=date.today().isoformat())
        self.assertIn(idea["id"], [i["id"] for i in flow.context(self.s, "ghostwriter")["ideas"]])
        job = core.add_job(self.s, "en", "a", "t", "g", idea=idea["id"]); self.assertIn(("ghostwriter", ["J1"]), self.who())
        self.send(core.enqueue(self.s, "post", "ghostwriter", "t", POST_EN, "w", job=job["id"]))
        self.s["posts"][0]["date"] = (date.today() - timedelta(days=1)).isoformat()
        self.assertIn(("you", ["P1"]), self.who())
        self.assertEqual(flow.context(self.s, "concierge")["posts"][0]["text"], POST_EN)
        p = self.person(source_post="P1"); core.update_post(self.s, "P1", answered=True)
        self.assertIn(("network-builder", ["N1"]), self.who())
        self.send(self.invite(p)); self.assertNotIn(("network-builder", ["N1"]), self.who())
        core.set_stage(self.s, "N1", "connected")
        self.assertEqual(flow.context(self.s, "network-builder")["accepted_invites"], [INV_A])
        week = flow.context(self.s, "growth-analyst")["week"]
        self.assertEqual((week["posts"][0]["people"], week["accepted"]), (1, 1))
        self.assertIn(("growth-analyst", []), self.who())

    def test_declined_invite_is_not_insisted(self):
        self.ready(); q = self.invite(self.person())
        core.decide(self.s, q["id"], "reject")
        self.assertNotIn("network-builder", [w for w, _ in self.who()])

    def test_xray_feeds_everyone(self):
        self.ready()
        out = xray.save(self.s, sample())
        self.assertEqual((len(out["queue"]), len(out["ideas"])), (1, 1))
        for agent in core.AGENTS:
            self.assertEqual(flow.context(self.s, agent)["keywords"], ["ai adoption"])

    def test_every_context_works_when_empty(self):
        for agent in core.AGENTS:
            json.dumps(flow.context(self.s, agent))


def sample(self_=True, **scores):
    items = {"photo": {"score": 4, "evidence": "e"}, "banner": {"score": 0, "evidence": "e", "fix": "f", "effort": 1}, "rhythm": {"score": None}}
    for k, v in scores.items():
        items[k] = {"score": v, "evidence": "e", "fix": "f"}
    return {"name": "n", "url": URL + "me", "self": self_, "items": items, "keywords": ["ai adoption"],
            "pillars": [{"name": "p", "why": "w", "ideas": ["After the pilot"]}],
            "rewrites": [{"section": "headline", "title": "Headline", "before": "PM", "after": "AI adoption", "why": "w"}]}


class Xray(Base):
    def test_rubric_adds_to_100(self):
        self.assertEqual(sum(i["points"] for i in xray.rubric()["items"].values()), 100)

    def test_unseen_is_not_a_zero(self):
        out = xray.save(self.s, sample())
        self.assertEqual((out["score"], out["coverage"], out["areas"]["content"]), (50, 10, None))
        self.assertEqual([f["item"] for f in out["top_fixes"]], ["banner"])

    def test_delta_compares_only_items_seen_twice(self):
        xray.save(self.s, sample())
        self.assertEqual(xray.save(self.s, {**sample(banner=4, results=0), "rewrites": [], "pillars": []})["delta"], 50)

    def test_other_people_leave_queue_alone(self):
        out = xray.save(self.s, sample(self_=False))
        self.assertEqual((out["queue"], self.s["queue"], self.s["ideas"]), ([], [], []))
        self.assertEqual(flow.context(self.s, "ghostwriter")["themes"], [])

    def test_needs_evidence_and_limits(self):
        bad = sample(); bad["items"]["photo"].pop("evidence")
        self.blocked("without evidence", xray.save, self.s, bad)
        long = sample(); long["rewrites"][0]["after"] = "x" * 221
        self.blocked("limit is 220", xray.save, self.s, long)

    def test_import_ignores_private_files(self):
        path = core.HOME / "export.zip"
        with zipfile.ZipFile(path, "w") as z:
            z.writestr("Profile.csv", "First Name,Address,Birth Date,Headline\nVi,Secret Street,Jan 1,PM\n")
            z.writestr("messages.csv", "CONTENT\nprivate talk\n")
            z.writestr("Shares.csv", f"Date,ShareLink,ShareCommentary\n{date.today()} 10:00:00,http://x,hello\n")
        out = xray.import_export(path)
        saved = (core.HOME / "profile-export.json").read_text()
        self.assertEqual((out["profile"], out["posts"], out["post_stats"]["days_posted_last_90"]), (1, 1, 1))
        for secret in ("Secret Street", "Jan 1", "private talk"):
            self.assertNotIn(secret, saved)


class Storage(Base):
    def test_failed_transaction_writes_nothing(self):
        with self.assertRaises(core.RuleError), core.transaction() as s:
            core.add_idea(s, "a", "b", "user"); raise core.RuleError("x")
        self.assertEqual(core.load()["ideas"], [])


class Connection(Base):
    KEY = "AQ" + "x" * 340

    def link(self, key=KEY, answer=None, **k):
        effect = k or {"return_value": ({}, answer or {"sub": "1", "name": "Test Person"})}
        with mock.patch.object(publish, "call", **effect):
            return publish.connect(key)

    def test_buttons_open_only_our_commands(self):
        with mock.patch.object(panel.subprocess, "run") as run, mock.patch.object(panel.os, "startfile", create=True):
            for bad in ("rm -rf /", "/other:setup", "/linkedin-hq:setup profile\nmore", "/linkedin-hq:post I1; ls"):
                self.blocked("unknown command", panel.open_claude, bad)
            run.assert_not_called()
            panel.open_claude("/linkedin-hq:setup profile"); panel.open_claude("/linkedin-hq:xray apply Q1 Q2"); panel.open_claude("/linkedin-hq:xray https://www.linkedin.com/in/a-b")
            if os.name != "nt":
                self.assertEqual(run.call_args_list[0][0][0][1], "claude://code/new?q=%2Flinkedin-hq%3Asetup%20profile")

    def test_click_wakes_the_chat_that_listens(self):
        got = []
        chat = threading.Thread(target=lambda: got.append(listen.wait(0.02))); chat.start()
        self.assertTrue(panel.wait_for(lambda: listen.status()["listening"]))
        self.assertTrue(panel.to_chat("/linkedin-hq:startwork")["sent"]); chat.join(5)
        self.assertEqual(got[0]["clicked"], ["/linkedin-hq:startwork"]); self.assertIn("listen again", got[0]["do_now"])
        (core.HOME / "panel.root").write_text("/gone"); self.assertIn(str(core.ROOT), listen.instructions())
        # Busy chat: clicks wait in order, the same one only once, and all arrive when it listens again.
        self.assertTrue(listen.status()["listening"])
        for c in ("/linkedin-hq:startwork", "/linkedin-hq:post I1", "/linkedin-hq:post I1", "/linkedin-hq:radar"):
            self.assertTrue(panel.to_chat(c)["sent"])
        self.assertEqual(listen.wait(0.02)["clicked"], ["/linkedin-hq:post I1", "/linkedin-hq:radar"])
        self.assertEqual(listen.status()["waiting"], [])

    def test_click_with_nobody_listening_opens_nothing(self):
        with mock.patch.object(panel.subprocess, "run") as run:
            self.assertFalse(panel.to_chat("/linkedin-hq:startwork")["sent"]); run.assert_not_called()
        self.assertEqual(listen.status(), {"listening": False, "waiting": []})
        self.blocked("unknown command", panel.to_chat, "/linkedin-hq:post I1; ls")

    def test_the_last_chat_listens_and_a_dead_one_is_noticed(self):
        got = []
        old = threading.Thread(target=lambda: got.append(listen.wait(0.02))); old.start()
        self.assertTrue(panel.wait_for(lambda: listen.status()["listening"]))
        new = threading.Thread(target=lambda: got.append(listen.wait(0.02))); new.start(); old.join(5)
        self.assertIn("Do not listen again", got[0]["do_now"])
        panel.to_chat("/linkedin-hq:radar"); new.join(5); self.assertEqual(got[1]["clicked"], ["/linkedin-hq:radar"])
        panel.to_chat("/linkedin-hq:post I2")  # taken while busy, and the chat never comes back
        with mock.patch.object(listen.time, "time", return_value=time.time() + listen.HANDOVER + 1):
            self.assertEqual(listen.status(), {"listening": False, "waiting": ["/linkedin-hq:post I2"]})
            self.assertFalse(panel.to_chat("/linkedin-hq:radar")["sent"])
        with mock.patch.object(listen.time, "time", return_value=time.time() + listen.EXPIRES + 1):
            self.assertEqual(listen.status()["waiting"], [])

    @unittest.skipIf(os.name == "nt", "process tree")
    def test_listening_ends_with_its_chat(self):
        chat = subprocess.Popen(["sh", "-c", f"{shlex.quote(sys.executable)} '{core.ROOT / 'scripts' / 'hq.py'}' listen; true"], env={**os.environ, "HQ_HOME": str(core.HOME)}, stdout=subprocess.DEVNULL)
        self.assertTrue(panel.wait_for(lambda: listen.status()["listening"]))
        chat.kill(); chat.wait()
        self.assertTrue(panel.wait_for(lambda: not listen.status()["listening"], 5))

    def test_panel_stays_open_and_is_reused(self):
        with panel.Server(("127.0.0.1", 0), panel.Handler) as probe:
            port = probe.server_address[1]
        with mock.patch.dict(os.environ, {"HQ_HOME": str(core.HOME)}):
            self.addCleanup(panel.stop_panel, port)
            self.assertEqual(panel.open_panel(port)["status"], "opened")
            self.assertEqual(panel.open_panel(port)["status"], "already open")
            with mock.patch.object(panel, "version", return_value="9.9.9"), mock.patch.object(panel, "wait_for", side_effect=[True, True]) as waited:
                with mock.patch.object(panel.subprocess, "Popen") as again:
                    self.assertEqual(panel.open_panel(port)["status"], "opened"); again.assert_called_once()
                self.assertEqual(waited.call_count, 2)
        self.assertEqual(panel.stop_panel(port), {"status": "off"})

    def test_shortcut_follows_the_plugin_and_panel_returns(self):
        app = core.HOME / "Apps" / "LinkedIn HQ.app"
        with mock.patch.object(panel, "SHORTCUT", app), mock.patch.object(panel.sys, "platform", "darwin"):
            panel.make_shortcut()
            self.assertEqual(panel.snapshot(core.load())["shortcut"], "on")
        run = app / "Contents" / "MacOS" / "open"
        self.assertIn("panel.root", run.read_text()); self.assertNotIn(str(core.ROOT), run.read_text())
        with mock.patch.object(panel.sys, "platform", "linux"):
            self.blocked("only exists on macOS", panel.make_shortcut)
        with mock.patch.object(hook.subprocess, "Popen") as start:
            hook.session_start({"source": "startup"}); start.assert_called_once()
            with mock.patch.object(panel, "running_panel", return_value=None):
                panel.stop_panel(panel.PORT)
            hook.session_start({"source": "startup"}); start.assert_called_once()

    def test_only_approved_profile_texts_reach_the_browser(self):
        put = lambda section, title: core.enqueue(self.s, "profile", "profile-analyst", title, f"Text about {title}", "why", section=section)["id"]
        about, banner = put("about", "bakeries"), put("banner", "oceans")
        self.blocked("not approved", core.to_apply, self.s, [about])
        for id_ in (about, banner):
            core.decide(self.s, id_, "approve")
        self.blocked("by hand", core.to_apply, self.s, [about, banner])
        id_ = self.post(s=self.ready())["id"]; core.decide(self.s, id_, "approve")
        self.blocked("only the profile", core.to_apply, self.s, [id_])
        self.blocked("first keep the text", core.applied, self.s, about)
        core.keep_found(self.s, about, "Old text"); core.keep_found(self.s, about, "Text about bakeries")
        self.assertEqual(core.applied(self.s, about)["found_before"], "Old text")
        self.assertEqual(core.find(self.s, "queue", about)["status"], "sent"); self.assertEqual(core.applied(self.s, about)["found_before"], "Old text")
        self.blocked("already applied", core.to_apply, self.s, [about])

    def test_apply_keeps_the_old_text_before_clearing(self):
        text = (core.ROOT / "skills" / "xray" / "SKILL.md").read_text("utf-8")
        at = [text.index(x) for x in ("**(a) keep**", "**(b) clear**", "**(c) check**", "**(d) put**", "**(e) compare**", "**(f) save**")]
        self.assertEqual(at, sorted(at)); self.assertIn("--found-file", text[at[0]:at[1]]); self.assertIn("HQ applied", text[at[5]:])
        self.assertIn("character by character", text[at[4]:at[5]]); self.assertIn("never click it", text[at[5]:])

    def test_skills_may_go_in_under_the_name_linkedin_uses(self):
        ids = [core.enqueue(self.s, "profile", "profile-analyst", x, f"Names for {x}", "why", section=x)["id"] for x in ("skills", "about")]
        for id_ in ids:
            core.decide(self.s, id_, "approve"); core.keep_found(self.s, id_, "Old")
        self.blocked("only skills", core.applied, self.s, ids[1], "Other text")
        self.assertEqual(core.find(self.s, "queue", ids[1])["status"], "approved")
        self.assertEqual(core.applied(self.s, ids[0], "Nome")["went_in"], "Nome")
        self.assertEqual(core.find(self.s, "queue", ids[0])["body"], "Names for skills")
        self.assertEqual(core.applied(self.s, ids[1])["went_in"], "Names for about")

    def test_redone_text_comes_back_to_the_person(self):
        s = self.ready(); q = core.enqueue(s, "profile", "profile-analyst", "About", "First text about bakeries", "why", section="about")["id"]
        mine = lambda: [x["ids"] for x in flow.next_steps(s) if x["do"] == "Check what was redone"]
        self.assertEqual(mine(), []); core.decide(s, q, "changes", "shorter"); self.assertEqual(mine(), [])
        core.revise(s, q, "Bakeries"); self.assertEqual(mine(), [[q]])
        core.decide(s, q, "approve"); self.assertEqual(mine(), [])

    def test_headline_is_short_and_comes_with_options(self):
        put = lambda text, options=(): core.enqueue(self.s, "profile", "profile-analyst", "Headline", text, "w", section="headline", options=options)
        good = "Head of Logistics at Acme | Cold chain and route planning"
        q = put(good, ["Head of Logistics | Route planning", good, "Logistics | I help stores | starting from data | " + "x" * 110])
        self.assertEqual((q["warnings"], len(q["options"])), ([], 2))
        self.assertEqual(len(q["options"][1]["warnings"]), 2)  # long, worn phrases
        self.assertEqual([len(put("A | B | C | D | " + "x" * n)["warnings"]) for n in (124, 125)], [0, 1])  # 140 is fine, 141 is not
        self.blocked("limit is 220", put, "Head", ["x" * 221])
        self.blocked("3 options at most", put, "Head", ["a", "b", "c"])
        self.blocked("has 3 options", core.decide, self.s, q["id"], "approve", option=4)
        self.blocked("has 3 options", core.decide, self.s, q["id"], "reject", option=2)
        done = core.decide(self.s, q["id"], "approve", option=2)
        self.assertEqual((done["body"], done["original"], done["status"]), ("Head of Logistics | Route planning",) * 2 + ("approved",))
        about = core.enqueue(self.s, "profile", "profile-analyst", "About", "I help stores. " * 20, "w", section="about")
        self.assertEqual(about["warnings"], [])
        core.decide(self.s, about["id"], "changes", "shorter")
        self.assertEqual(core.revise(self.s, about["id"], "Stores", ["Shops"])["options"][0]["body"], "Shops")

    def test_gaps_to_fill_in_never_reach_the_queue(self):
        for gap in ("[PREENCHER: um resultado com número]", "[FILL IN: who you want to hear from]", "[a completar]", "[TODO]"):
            self.blocked("placeholder", core.enqueue, self.s, "profile", "profile-analyst", "About", "I run stores. " + gap, "w", section="about")
        core.enqueue(self.s, "profile", "profile-analyst", "About", "I run stores [and address supply] well", "w", section="about")

    def test_the_reason_follows_the_text(self):
        q = core.enqueue(self.s, "profile", "profile-analyst", "About", "I run stores", "Says who you help", section="about")
        core.explain(self.s, q["id"], "Says what you run")
        self.assertEqual((q["why"], q["body"], q["status"]), ("Says what you run", "I run stores", "pending"))
        self.blocked("say the reason", core.explain, self.s, q["id"], " ")
        core.decide(self.s, q["id"], "changes", "shorter"); core.revise(self.s, q["id"], "Stores")
        self.assertEqual(q["why"], "Says what you run")
        core.decide(self.s, q["id"], "changes", "again"); core.revise(self.s, q["id"], "Shops", why="Shorter")
        self.assertEqual((q["why"], q["status"]), ("Shorter", "pending"))
        core.decide(self.s, q["id"], "reject")
        self.blocked("already decided", core.explain, self.s, q["id"], "late")

    def test_a_change_asked_in_the_chat_needs_a_new_approval(self):
        q = core.enqueue(self.s, "profile", "profile-analyst", "About", "I run stores", "w", section="about")
        self.blocked("--note", core.revise, self.s, q["id"], "Stores")
        core.decide(self.s, q["id"], "approve")
        core.revise(self.s, q["id"], "Stores", note="shorter")
        self.assertEqual((q["body"], q["status"], q["note"]), ("Stores", "pending", "shorter"))
        self.blocked("the chat changed this text", core.decide, self.s, q["id"], "approve", body="I run stores", seen="I run stores")
        self.assertEqual((q["body"], q["status"]), ("Stores", "pending"))
        core.decide(self.s, q["id"], "approve", body="Shops", seen="Stores"); self.assertEqual(q["body"], "Shops")
        core.mark_sent(self.s, q["id"], ""); self.blocked("--note", core.revise, self.s, q["id"], "x", note="n")

    def test_token_without_a_scope_names_all_three(self):
        self.blocked("openid, profile and w_member_social", self.link, side_effect=urllib.error.HTTPError("u", 403, "no", {}, None))

    def test_profile_card_folds_and_remembers(self):
        page = (core.ROOT / "dashboard" / "index.html").read_text("utf-8")
        for part in ('folded=false', 'localStorage.getItem("profile")==="folded"', '"aria-expanded":String(!folded)', "Expandir ▾", "Show all ▾", "Recolher ▴", "Hide ▴"):
            self.assertIn(part, page)

    def test_token_steps_match_everywhere(self):
        for f in (core.ROOT / "dashboard" / "index.html", core.ROOT / "skills" / "automations" / "SKILL.md"):
            for word in ("openid", "profile", "w_member_social", "Permissions", "Sign In with LinkedIn using OpenID Connect"):
                self.assertIn(word, f.read_text("utf-8"), f)

    def test_panel_starts_without_network_lookups(self):
        with mock.patch("socket.getfqdn", side_effect=AssertionError("network lookup")):
            panel.Server(("127.0.0.1", 0), panel.Handler).server_close()

    def test_connect_saves_only_accepted_token(self):
        refused = urllib.error.HTTPError("u", 401, "no", {}, None)
        self.blocked("revoked or expired", self.link, side_effect=refused)
        self.blocked("could not reach", self.link, side_effect=OSError())
        self.blocked("does not look", self.link, "ç" * 80)
        self.blocked("Client Secret", self.link, "WPL_AP1." + "x" * 60)
        self.blocked("Client ID", self.link, "78abc12345")
        off = publish.connection(core.load())
        self.assertEqual(off["status"], "off"); self.assertIn("Client ID", off["error"]["text"])
        self.assertNotIn("78abc12345", (core.HOME / "state.json").read_text())
        self.assertFalse((core.HOME / ".env").exists())
        (core.HOME / ".env").write_text("OTHER=1\n")
        messy = ' "Bearer ' + self.KEY[:100] + "\n" + self.KEY[100:] + '\u200b" '
        self.assertEqual(self.link(messy)["name"], "Test Person"); self.assertNotIn("error", publish.connection(core.load()))
        env = core.HOME / ".env"
        self.assertEqual(env.read_text(), f"OTHER=1\nLINKEDIN_ACCESS_TOKEN={self.KEY}\n")
        if os.name == "posix":
            self.assertEqual(env.stat().st_mode & 0o777, 0o600)
        self.assertNotIn(self.KEY, (core.HOME / "state.json").read_text())
        self.assertNotIn("linkedin", core.missing_setup(core.load()))
        self.assertEqual(publish.disconnect(), {"status": "off"}); self.assertEqual(env.read_text(), "OTHER=1\n")

    def test_panel_shows_what_the_team_knows(self):
        with core.transaction() as st:
            core.save_memory(st, "profile", "# Profile\n- data products")
        self.assertIn("data products", panel.snapshot(core.load())["about"]["profile"])

    def test_partial_answer_shows_but_keeps_step_open(self):
        with core.transaction() as st:
            core.save_memory(st, "audience", "first answer", partial=True); core.save_memory(st, "audience", "second answer", partial=True)
        now = panel.snapshot(core.load())
        self.assertEqual(now["about"]["audience"], "first answer\nsecond answer\n"); self.assertIn("audience", now["missing"])
        with core.transaction() as st:
            core.save_memory(st, "audience", "final text")
        now = panel.snapshot(core.load())
        self.assertEqual(now["about"]["audience"], "final text\n"); self.assertNotIn("audience", now["missing"])

    def test_old_or_swapped_token_asks_to_renew(self):
        self.link()
        with core.transaction() as s:
            self.ready(s); s["linkedin"]["since"] = (date.today() - timedelta(days=55)).isoformat()
        renew = lambda: "Renew the LinkedIn connection" in [x["do"] for x in flow.next_steps(core.load())]
        self.assertEqual(publish.connection(core.load())["status"], "on"); self.assertTrue(renew())
        publish.save_token("AQ" + "y" * 40)
        self.assertEqual(publish.connection(core.load())["status"], "unchecked"); self.assertTrue(renew())

    def test_expired_on_publish_is_remembered(self):
        self.link()
        with core.transaction() as s:
            id_ = self.post(s=s)["id"]; core.decide(s, id_, "approve")
        with mock.patch.object(publish, "send", side_effect=urllib.error.HTTPError("u", 401, "no", {}, None)):
            self.blocked("token expired", publish.publish, id_)
        self.assertEqual(publish.connection(core.load())["status"], "expired")


class Publishing(Base):
    def approved(self, when=None):
        with core.transaction() as s:
            q = self.post(s=s); core.decide(s, q["id"], "approve")
            if when:
                q.update(status="scheduled", scheduled_for=when.isoformat())
        return q["id"]

    def item(self):
        return core.load()["queue"][0]

    def test_off_without_token(self):
        self.blocked("LINKEDIN_ACCESS_TOKEN", publish.publish, self.approved())

    def test_due_posts_go_once(self):
        os.environ["LINKEDIN_ACCESS_TOKEN"] = "k"
        self.approved(core.now() - timedelta(minutes=1))
        with mock.patch.object(publish, "send", return_value="https://l.co/1") as send:
            publish.publish_due(); publish.publish_due()
        self.assertEqual((send.call_count, self.item()["status"], core.load()["posts"][0]["url"]), (1, "sent", "https://l.co/1"))

    def test_future_or_unapproved_never_go(self):
        os.environ["LINKEDIN_ACCESS_TOKEN"] = "k"
        self.approved(core.now() + timedelta(hours=1))
        with core.transaction() as s:
            pending = self.post(s=s)["id"]
        with mock.patch.object(publish, "send") as send:
            publish.publish_due(); self.blocked("approved", publish.publish, pending)
        send.assert_not_called()

    def test_failure_returns_to_the_user(self):
        os.environ["LINKEDIN_ACCESS_TOKEN"] = "k"
        id_ = self.approved(core.now() - timedelta(minutes=1))
        with mock.patch.object(publish, "send", side_effect=TimeoutError):
            publish.publish_due(); publish.publish_due()
        self.assertEqual(self.item()["status"], "approved"); self.assertIn("Check your profile", self.item()["note"])
        refused = urllib.error.HTTPError("u", 401, "no", {}, None)
        with mock.patch.object(publish, "send", side_effect=refused):
            self.blocked("Nothing was published", publish.publish, id_)

    def test_request_format(self):
        calls = []
        def fake(request, timeout):
            calls.append(request); r = mock.MagicMock(); r.__enter__.return_value = r
            r.read.return_value = b'{"sub":"abc"}'; r.headers = {"X-RestLi-Id": "urn:li:share:9"}; return r
        with mock.patch.object(urllib.request, "urlopen", fake):
            self.assertEqual(publish.send("hi", "k"), "https://www.linkedin.com/feed/update/urn:li:share:9/")
        self.assertEqual(json.loads(calls[1].data)["author"], "urn:li:person:abc")


class Hooks(Base):
    def hook(self, **event):
        env = {**os.environ, "HQ_HOME": str(core.HOME), "CLAUDE_PLUGIN_DATA": str(core.HOME / "data")}
        r = subprocess.run([sys.executable, str(REPO / "scripts" / "hook.py")], input=json.dumps(event), capture_output=True, text=True, env=env)
        self.assertEqual(r.returncode, 0); self.assertEqual(r.stderr, "")
        return json.loads(r.stdout)["hookSpecificOutput"] if r.stdout else None

    def bash(self, command):
        out = self.hook(hook_event_name="PreToolUse", tool_name="Bash", tool_input={"command": command})
        return out and out["permissionDecision"]

    def test_greets_until_configured_three_times_at_most(self):
        start = dict(hook_event_name="SessionStart", source="startup")
        self.assertIn("linkedin-hq:setup", self.hook(**start)["additionalContext"])
        self.assertFalse((core.HOME / "state.json").exists())
        self.hook(**start); self.hook(**start); self.assertIsNone(self.hook(**start))

    def test_quiet_once_configured(self):
        with core.transaction() as s:
            core.set_config(s, {"lang": "pt"})
        self.assertIsNone(self.hook(hook_event_name="SessionStart", source="startup"))

    def test_decisions_ask(self):
        for c in ("decide Q1 approve", "sent Q1", "publish Q1", "schedule Q1 --at x"):
            self.assertEqual(self.bash(f'python3 "/a b/scripts/hq.py" {c}'), "ask", c)
        for c in ("status", "publish --due", "queue post --why 'decide now'"):
            self.assertIsNone(self.bash(f'python3 "/a b/scripts/hq.py" {c}'), c)

    def test_no_sending_and_no_direct_edit(self):
        out = self.hook(hook_event_name="PreToolUse", tool_name="mcp__linkedin__send_message", tool_input={})
        self.assertEqual(out["permissionDecision"], "deny")
        out = self.hook(hook_event_name="PreToolUse", tool_name="Write", tool_input={"file_path": str(core.HOME / "state.json")})
        self.assertEqual(out["permissionDecision"], "deny")

    def test_tracks_agents(self):
        with core.transaction() as s:
            core.set_config(s, {"lang": "pt"})
        e = dict(agent_type="linkedin-hq:concierge", agent_id="1")
        self.hook(hook_event_name="SubagentStart", **e); self.assertEqual(core.running(core.load()), ["concierge"])
        self.hook(hook_event_name="SubagentStop", **e); self.assertEqual(core.running(core.load()), [])


class Server(Base):
    def setUp(self):
        super().setUp()
        with core.transaction() as s:
            self.q = self.post(s=s)["id"]
        self.srv = panel.Server(("127.0.0.1", 0), panel.Handler)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close); self.addCleanup(self.srv.shutdown)
        self.base = f"http://127.0.0.1:{self.srv.server_address[1]}"

    def call(self, path, data=None, **headers):
        raw = None if data is None else json.dumps(data).encode()
        req = urllib.request.Request(self.base + path, raw, {"Content-Type": "application/json", **headers})
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()

    def test_flow(self):
        self.assertEqual(self.call("/")[0], 200)
        self.assertEqual(self.call("/api/sent", {"id": self.q})[0], 400)
        self.assertEqual(self.call("/api/decide", {"id": self.q, "action": "approve"})[0], 200)
        self.assertEqual(self.call("/api/sent", {"id": self.q, "url": URL})[0], 200)
        self.assertEqual(self.call("/api/lang", {"lang": "pt"})[0], 200)
        self.assertEqual(json.loads(self.call("/api/state")[1])["config"]["lang"], "pt")

    def test_other_sites_are_refused(self):
        body = {"id": self.q, "action": "approve"}
        self.assertEqual(self.call("/api/decide", body, Origin="https://evil.example")[0], 403)
        self.assertEqual(self.call("/api/state", Host="evil.example")[0], 403)
        self.assertEqual(self.call("/api/decide", body, **{"Content-Type": "text/plain"})[0], 403)
        self.assertEqual(core.load()["queue"][0]["status"], "pending")

    def test_bad_input(self):
        self.assertEqual(self.call("/api/decide", ["x"])[0], 400)
        self.assertEqual(self.call("/api/brief/../../README.md")[0], 404)


class Package(Base):
    def test_commands_lead_the_first_interview(self):
        import hq
        def say(*words, text=""):
            with mock.patch.object(sys, "argv", ["hq.py", *words]), mock.patch.object(sys, "stdin", io.StringIO(text)), mock.patch.object(sys, "stdout", io.StringIO()) as out:
                hq.main()
                return json.loads(out.getvalue())
        with mock.patch.object(panel, "open_panel", return_value={"url": "http://x"}) as opened:
            self.assertIn("Em que idioma", say("start")["do_now"])
            self.assertIn("http://x", say("config", "lang=pt")["do_now"]); opened.assert_called_once()
            self.assertIn("'positioning'", say("memory", "profile", "--body-file", "-", text="a")["do_now"])
            say("config", "lang=en"); opened.assert_called_once()
        self.assertNotIn("do_now", core.load()["config"])
        with core.transaction() as st:
            self.ready(st)
        self.assertNotIn("do_now", say("config", "topic=x")); self.assertIn("complete", say("start")["do_now"])

    def test_nobodys_data_ships(self):
        """Only the structure is published. Each person's data stays in their own HQ."""
        listed = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=str(core.ROOT), capture_output=True, text=True)
        if listed.returncode:
            self.skipTest("not a git checkout")
        files = [core.ROOT / x for x in listed.stdout.splitlines() if (core.ROOT / x).is_file()]
        self.assertFalse([f for f in files if f.name in (".env", "state.json", "panel.root") or f.parent.name == "memory" or f.suffix in (".zip", ".csv")])
        mine, real, words = [], Path.home() / "linkedin-hq" / "state.json", lambda x: re.findall(r"\w+", x.lower())
        phrases = lambda x: {tuple(w[i:i + 6]) for w in [words(x)] for i in range(len(w) - 5)}
        said = numbers = set()
        if real.exists():  # on the computer of who uses the plugin, also look for that person
            state = json.loads(real.read_text("utf-8")); config = state["config"]
            saved = [p.read_text("utf-8") for p in (real.parent / "memory").glob("*.md")]
            saved += [q.get(k) or "" for q in state["queue"] for k in ("title", "body", "original", "before", "found")] + [i.get(k) or "" for i in state["ideas"] for k in ("title", "why", "angle", "notes")]
            said, numbers = set().union(*map(phrases, saved)), set(re.findall(r"(?<![\d.,])\d{1,3}(?:[.,]\d{3})+(?![\d])", " ".join(saved)))
            slug = config.get("profile_url", "").rstrip("/").split("/in/")[-1]
            mine = [x for x in (config.get("name", ""), "linkedin.com/in/" + slug if slug else "") if len(x) > 4]
        for f in files:
            if f.suffix == ".png":
                continue
            text = f.read_text("utf-8")
            self.assertIsNone(re.search(r"/(Users|home)/[a-z]|\bAQ[\w-]{100,}|WPL_AP1\.\w{8,}={0,2}\b", text), f)
            self.assertFalse([m for m in re.findall(r"[\w.+-]+@[\w-]+\.[a-z]{2,}", text, re.I) if not m.endswith(("@example.com", "@users.noreply.github.com"))], f)
            self.assertFalse([1 for x in mine if x.lower() in text.lower()], f"{f} has the data of whoever runs this test")
            self.assertFalse([1 for n in numbers if re.search(rf"(?<![\d.,]){re.escape(n)}(?!\d)", text)], f"{f} has a number from the profile of whoever runs this test")
            self.assertFalse(len(said & phrases(text)), f"{f} repeats a sentence saved by whoever runs this test")

    def test_every_reference_exists(self):
        agents = {p.stem for p in (REPO / "agents").glob("*.md")}
        skills = {p.parent.name for p in (REPO / "skills").glob("*/SKILL.md")}
        self.assertEqual(agents, set(core.AGENTS))
        for f in [*REPO.glob("agents/*.md"), *REPO.glob("skills/*/SKILL.md")]:
            text = f.read_text("utf-8")
            for name in re.findall(r"linkedin-hq:([a-z-]+)", text):
                self.assertIn(name, agents | skills, f)
            for path in re.findall(r"\$\{CLAUDE_PLUGIN_ROOT\}/([\w./-]+)", text):
                self.assertTrue((REPO / path).exists(), f"{f}: {path}")

    def test_fresh_panel_is_empty_and_honest(self):
        snap = panel.snapshot(core.empty())
        self.assertEqual((snap["blocked"], snap["demo"], snap["linkedin"]), (True, False, {"status": "off"}))
        self.assertEqual(snap["missing"], list(core.SETUP))
        self.assertFalse(snap["people"] or snap["queue"] or snap["ideas"] or snap["xrays"] or snap["network"])

    def test_portuguese_text_has_no_english_names(self):
        import re
        bad = re.compile(r"\b(analyst|scout|ghostwriter|builder|concierge|head of|headline|banner|template|rulebook|you|the)\b", re.I)
        texts = re.findall(r'\bT\(["`](.*?)["`],', (REPO / "dashboard/index.html").read_text("utf-8"))
        for f in REPO.glob("scripts/*.py"):
            texts += re.findall(r'(?<![\w.])t\(f?"(.*?)"', f.read_text("utf-8"))
        spec = xray.rubric()
        texts += [x["pt"] for x in [*spec["items"].values(), *spec["areas"].values()]]
        self.assertGreater(len(texts), 200)
        self.assertEqual([x for x in texts if bad.search(x)], [])

    def test_nothing_about_prospecting(self):
        import re
        for f in [*REPO.glob("agents/*.md"), *REPO.glob("skills/*/SKILL.md"), *REPO.glob("scripts/*.py"), REPO / "dashboard/index.html"]:
            self.assertIsNone(re.search(r"\b(leads|icp|prospect\w*|buying signals?|sinal de compra|pipeline)\b", f.read_text("utf-8"), re.I), f)

    def test_demo_builds_in_both_languages(self):
        for lang in core.LANGS:
            r = subprocess.run([sys.executable, str(REPO / "scripts" / "demo.py"), lang, "--no-serve"], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)


if __name__ == "__main__":
    unittest.main()
