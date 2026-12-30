#!/usr/bin/env python3
"""LinkedIn HQ command line. Every agent reads with `context` and writes with the other commands."""
import argparse
import contextlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import core  # noqa: E402
import flow  # noqa: E402
import ideas  # noqa: E402
import publish  # noqa: E402
import xray  # noqa: E402
from core import RuleError, t  # noqa: E402


def read_body(path):
    return sys.stdin.read() if path == "-" else Path(path).expanduser().read_text("utf-8")


def parser():
    p = argparse.ArgumentParser(prog="hq.py", description="LinkedIn HQ")
    sub = p.add_subparsers(dest="cmd", required=True)

    def cmd(name, help_, *args):
        c = sub.add_parser(name, help=help_)
        for a in args:
            names, opts = (a, {}) if isinstance(a, str) else a
            c.add_argument(names, **opts)
        return c

    req, opt, flag = {"required": True}, {"default": ""}, {"action": "store_true"}
    body = ("--body-file", {"required": True, "help": "file, or - for stdin"})
    alt = ("--option", {"action": "append", "default": [], "help": "an alternative to the recommended text; up to 2"})
    cmd("status", "setup, open items and next steps")
    cmd("next", "ordered list of who should work now")
    cmd("context", "everything one agent needs from the others", ("agent", {"choices": core.AGENTS}))
    cmd("config", "save options: lang=pt content_lang=en name=... goal=... topic=... skip=voice", ("pairs", {"nargs": "+"}))
    cmd("memory", "save profile, audience, voice, stories or learnings", ("name", {"choices": core.MEMORY}), body, ("--append", flag), ("--partial", flag))
    cmd("setup-done", "mark an optional setup step as done", ("step", {"choices": core.SKIPPABLE}))
    cmd("idea", "add to the idea bank", ("--title", req), ("--why", req), ("--source", req), ("--angle", opt), ("--pillar", opt),
        ("--url", opt), ("--date", opt), ("--secondary", {"action": "store_true", "help": "only a report about the source was read, not the source"}))
    cmd("edit-idea", "change an idea as the person asked", "id", *((f"--{f}", {}) for f in ideas.FIELDS))
    cmd("keep-idea", "keep for later, outside the list; --off brings it back", "id", ("--off", flag))
    cmd("drop-idea", "discard an idea", "id", ("--reason", {"choices": ideas.REASONS, "default": "none"}), ("--note", opt))
    cmd("preview", "save the preview of an idea, as text: Opening: ..., Angle: ..., and points starting with - ", "id", ("--lang", {"required": True, "choices": core.LANGS}), body)
    cmd("taste", "what the person's choices say; --theme with --wish overrules it", ("--theme", opt), ("--wish", {"choices": ideas.WISHES, "default": "auto"}), ("--add", flag), ("--remove", flag))
    cmd("site", "a site the radar should watch", ("--url", req), ("--name", opt), ("--theme", opt), ("--suggested", flag))
    cmd("drop-site", "stop watching a site", "id")
    cmd("job", "record the user's answers before a post", ("--lang", req), ("--audience", req), ("--tone", req), ("--goal", req),
        ("--topic", opt), ("--idea", opt), ("--format", {"default": "text"}), ("--notes", opt), ("--when", opt))
    cmd("person", "add a reference or a peer", ("--name", req), ("--url", req), ("--role", {"required": True, "choices": core.ROLES}),
        ("--why", req), ("--proof", {"required": True, "help": "link that shows it"}), ("--headline", opt), ("--topics", opt),
        ("--relevance", {"type": int, "default": 3}), ("--source-post", opt))
    cmd("stage", "move a person", "person", ("stage", {"choices": core.STAGES}), ("--note", opt))
    cmd("network", "record the size of the network", ("--connections", {"type": int}), ("--followers", {"type": int}))
    cmd("queue", "send a draft to the decision queue", ("kind", {"choices": core.KINDS}), ("--agent", {"required": True, "choices": core.AGENTS}),
        ("--title", req), ("--why", req), body, ("--person", opt), ("--url", opt), ("--job", opt), ("--section", opt), ("--before", opt), ("--hot", flag), alt)
    cmd("revise", "resend an item after changes were requested", "id", body, alt, ("--why", {"default": "", "help": "the reason shown on the card, when the new text changes it"}),
        ("--note", {"default": "", "help": "what the user asked in the chat; needed when no change was requested in the panel"}))
    cmd("explain", "correct only the reason shown on a card, not its text", "id", ("--why", req))
    cmd("decide", "record a decision the user gave in chat", "id", ("action", {"choices": ("approve", "changes", "reject")}), ("--note", opt),
        ("--option", {"type": int, "help": "which text they chose: 1 is the recommended one"}))
    cmd("schedule", "schedule an approved post", "id", ("--at", req))
    cmd("sent", "record that the user published or sent it", "id", ("--url", opt))
    cmd("apply", "approved profile rewrites, checked, ready to type in the browser", ("ids", {"nargs": "+"}), ("--found-file", {"help": "keep the text that is on LinkedIn now (one id); - for stdin"}))
    cmd("applied", "the rewrite was saved and read again on LinkedIn; also shows the text it replaced", "id", ("--body-file", {"help": "skills only: the names as LinkedIn took them; - for stdin"}))
    cmd("publish", "publish approved posts through LinkedIn's official API", ("id", {"nargs": "?"}), ("--due", flag))
    cmd("post", "update a published post", "id", ("--url", {}), ("--impressions", {"type": int}), ("--reactions", {"type": int}),
        ("--comments", {"type": int}), ("--answered", flag))
    cmd("import", "read LinkedIn's data export (.zip or folder)", "source")
    cmd("xray", "save a graded x-ray (JSON)", body)
    cmd("report", "numbers of the period, or save the weekly page", ("--days", {"type": int, "default": 7}), ("--save", {"help": "file, or - for stdin"}))
    cmd("translate", "switch a post to the other language", "id", ("lang", {"choices": core.LANGS}))
    cmd("start", "right after installing: begin the first questions", ("--app", flag))
    cmd("connect", "test the LinkedIn token that is already saved (it is entered in the panel, never here)")
    cmd("panel", "open the panel and leave it running", ("--port", {"type": int, "default": int(os.environ.get("HQ_PORT") or 4517)}), ("--stop", flag),
        ("--browser", flag))
    cmd("listen", "wait for a click in the panel, print it and end; run it in the background")
    cmd("shortcut", "macOS: create the LinkedIn HQ app that opens the panel")
    cmd("serve", "run the panel in this process", ("--port", {"type": int, "default": int(os.environ.get("HQ_PORT") or 4517)}))
    return p


def status(state):
    return {"home": str(core.HOME), "config": state["config"], "missing_setup": core.missing_setup(state),
            "next": flow.next_steps(state), "running": core.running(state),
            "queue": [{k: q[k] for k in ("id", "kind", "agent", "title", "why", "status", "hot", "note", "warnings")}
                      for q in state["queue"] if q["status"] in core.OPEN],
            "ideas": ideas.ranked(state), "kept_ideas": ideas.saved(state), "taste": ideas.taste(state), "sites": state["sites"], "open_jobs": [j for j in state["jobs"] if j["status"] == "open"],
            "posts": state["posts"][-10:], "linkedin": publish.connection(state), "can_publish": publish.connection(state)["status"] == "on"}


def guide(state, new_language=False):
    """While the first interview is open, every command says what comes next, so it never depends on remembering instructions."""
    missing = core.missing_setup(state)
    if not missing:
        return {}
    out = {"setup_missing": missing, "do_now": f"The first interview is running. Read {core.ROOT}/skills/setup/SKILL.md if you have not, taking ${{CLAUDE_PLUGIN_ROOT}} "
           f"as {core.ROOT}. Finish step '{missing[0]}' with the person, in this conversation. Store each answer here, then ask the next question."}
    if new_language:
        import panel
        with contextlib.suppress(RuleError, OSError):
            out["panel"] = panel.open_panel(panel.PORT)["url"]
            out["do_now"] = (f"First show the panel, {out['panel']}: in the app's browser pane beside the chat or, without one, with `hq.py panel --browser`. "
                             "Say it fills in by itself with every answer. ") + out["do_now"]
    return out


def start(app=False):
    """One command for everyone: a person in a terminal gets Claude open at the questions; Claude gets told what to ask."""
    state = core.load()
    if app:
        import panel
        return panel.open_claude("/linkedin-hq:setup")
    if sys.stdin.isatty() and sys.stdout.isatty() and not os.environ.get("CLAUDECODE") and shutil.which("claude"):
        return subprocess.run([shutil.which("claude"), "/linkedin-hq:setup"]) and None
    if not state["config"].get("lang"):
        return {"installed": True, "do_now": f"Installed, and empty until the person answers. Ask the first question now, in this conversation and in Portuguese: "
                f"\"Em que idioma vamos conversar?\" (Português, the default, or English). Then read {core.ROOT}/skills/setup/SKILL.md and follow it, taking "
                f"${{CLAUDE_PLUGIN_ROOT}} as {core.ROOT}. Store the answers with {core.ROOT}/scripts/hq.py, not in your own memory. Use only what the person tells you."}
    return {"installed": True, "config": state["config"], **(guide(state) or {"do_now": "The setup is complete: keep it, and ask what they want to do."})}


def run(a):
    if a.cmd == "start":
        return start(a.app)
    if a.cmd == "panel":
        import panel
        core.load()
        if a.stop:
            return panel.stop_panel(a.port)
        return {**panel.open_panel(a.port, a.browser), "do_now": f"Make its buttons answer in this chat: run python3 \"{core.ROOT}/scripts/hq.py\" listen with Bash, "
                "run_in_background true. When it ends, do what it prints."}
    if a.cmd == "listen":
        import listen
        core.load()
        return listen.wait()
    if a.cmd == "shortcut":
        import panel
        core.load()
        return panel.make_shortcut()
    if a.cmd == "serve":
        import panel
        return panel.serve(a.port)
    if a.cmd == "publish":
        core.load()
        if not a.due and not a.id:
            raise RuleError(t("diga qual item", "say which item"))
        return publish.publish_due() if a.due else publish.publish(a.id)
    if a.cmd == "connect":
        core.load()
        return publish.connect()
    if a.cmd == "import":
        core.load()
        return xray.import_export(a.source)
    if a.cmd in ("status", "next", "context", "report"):
        state = core.load()
        if a.cmd == "report":
            return core.save_report(read_body(a.save)) if a.save else core.report(state, a.days)
        return {"status": status, "next": flow.next_steps}[a.cmd](state) if a.cmd != "context" else flow.context(state, a.agent)
    text = read_body(a.body_file) if getattr(a, "body_file", None) else ""
    with core.transaction() as s:
        if a.cmd == "apply":
            if a.found_file:
                if len(a.ids) != 1:
                    raise RuleError(t("guarde um texto por vez", "keep one text at a time"))
                return core.keep_found(s, a.ids[0], read_body(a.found_file))
            return [{k: q[k] for k in ("id", "title", "section", "before", "body", "url")} for q in core.to_apply(s, a.ids)]
        if a.cmd == "applied":
            return core.applied(s, a.id, text)
        if a.cmd == "config":
            if not all("=" in x for x in a.pairs):
                raise RuleError(t("use chave=valor", "use key=value"))
            first = not s["config"].get("lang")
            out = dict(core.set_config(s, dict(x.split("=", 1) for x in a.pairs)))
            a.first_language = first and "lang" in out
            return out
        if a.cmd == "memory":
            return core.save_memory(s, a.name, text, a.append, a.partial)
        if a.cmd == "setup-done":
            core.mark_setup(s, a.step)
            return {"missing_setup": core.missing_setup(s)}
        if a.cmd == "idea":
            return core.add_idea(s, a.title, a.why, a.source, a.angle, a.pillar, a.url, a.date, a.secondary)
        if a.cmd == "edit-idea":
            return ideas.edit(s, a.id, {f: getattr(a, f) for f in ideas.FIELDS})
        if a.cmd == "keep-idea":
            return ideas.keep(s, a.id, not a.off)
        if a.cmd == "drop-idea":
            return ideas.drop(s, a.id, a.reason, a.note)
        if a.cmd == "taste":
            return ideas.tune(s, a.theme, a.wish, a.add, a.remove) if a.theme else ideas.taste(s)
        if a.cmd == "site":
            return ideas.add_site(s, a.url, a.name, a.theme, a.suggested)
        if a.cmd == "drop-site":
            return ideas.drop_site(s, a.id)
        if a.cmd == "preview":
            return ideas.preview(s, a.id, ideas.read_preview(text, a.lang))
        if a.cmd == "job":
            return core.add_job(s, a.lang, a.audience, a.tone, a.goal, a.topic, a.idea, a.format, a.notes, a.when)
        if a.cmd == "person":
            return core.add_person(s, a.name, a.url, a.role, a.why, a.proof, a.headline, a.topics, a.relevance, a.source_post)
        if a.cmd == "stage":
            return core.set_stage(s, a.person, a.stage, a.note)
        if a.cmd == "network":
            return core.add_network(s, a.connections, a.followers)
        if a.cmd == "queue":
            return core.enqueue(s, a.kind, a.agent, a.title, text, a.why, a.person, a.url, a.job, a.section, a.before, a.hot, a.option)
        if a.cmd == "revise":
            return core.revise(s, a.id, text, a.option, a.why, a.note)
        if a.cmd == "explain":
            return core.explain(s, a.id, a.why)
        if a.cmd == "decide":
            return core.decide(s, a.id, a.action, a.note, option=a.option)
        if a.cmd == "translate":
            return core.translate(s, a.id, a.lang)
        if a.cmd == "schedule":
            return core.schedule(s, a.id, a.at)
        if a.cmd == "sent":
            return core.mark_sent(s, a.id, a.url)
        if a.cmd == "post":
            return core.update_post(s, a.id, a.answered, url=a.url, impressions=a.impressions, reactions=a.reactions, comments=a.comments)
        if a.cmd == "xray":
            try:
                data = json.loads(text)
            except ValueError as e:
                raise RuleError(f"JSON: {e}")
            return xray.save(s, data)


def main():
    # Windows consoles may not default to UTF-8.
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        with contextlib.suppress(AttributeError):
            stream.reconfigure(encoding="utf-8")
    try:
        args = parser().parse_args()
        out = run(args)
        if args.cmd in ("config", "memory", "setup-done"):
            out = {**out, **guide(core.load(), getattr(args, "first_language", False))}
        if out is not None:
            print(json.dumps(out, ensure_ascii=False, indent=1))
    except (RuleError, OSError) as e:
        sys.exit(t("BARRADO: ", "BLOCKED: ") + str(e))


if __name__ == "__main__":
    main()
