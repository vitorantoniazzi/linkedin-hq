"""The idea bank: edit, keep, discard, preview, the sites to watch, and the order that follows the person's taste.

The taste is arithmetic on what the person did, never a guess by a model: the points are in rulebook.json ("taste"),
every idea says why it is where it is, and the person can overrule any theme."""
import re
from urllib.parse import urlsplit

import core
from core import RuleError, days_since, find, rules, stamp, t

FIELDS = ("title", "angle", "pillar", "notes")
REASONS = ("topic", "angle", "covered", "old", "none")
WISHES = ("more", "less", "auto")
key = lambda name: " ".join((name or "").lower().split())


# ---------- one idea ----------

def open_idea(state, id_):
    idea = find(state, "ideas", id_)
    if idea["status"] not in ("new", "saved"):
        raise RuleError(t(f"{id_} já virou post ou foi descartada", f"{id_} already became a post or was discarded"))
    return idea


def edit(state, id_, values):
    idea = open_idea(state, id_)
    new = {k: v.strip() for k, v in values.items() if k in FIELDS and v is not None and v.strip() != idea.get(k, "")}
    if "title" in new and not new["title"]:
        raise RuleError(t("a ideia precisa de título", "the idea needs a title"))
    if any(len(v) > 2000 for v in new.values()):
        raise RuleError(t("texto longo demais", "text too long"))
    if new:
        idea.update(new, edited=True)
        if idea.get("preview") and {"title", "angle", "notes"} & set(new):
            idea["preview"]["stale"] = True
    return idea


def keep(state, id_, on=True):
    """Kept ideas wait outside the list and do not expire. Off brings back a kept or a discarded one."""
    idea = find(state, "ideas", id_)
    if idea["status"] == "used":
        raise RuleError(t(f"{id_} já virou post", f"{id_} already became a post"))
    idea["status"] = "saved" if on else "new"
    idea.pop("drop_reason", None)
    if on:
        idea["kept"] = True
    return idea


def drop(state, id_, reason="none", note=""):
    if reason not in REASONS:
        raise RuleError(t("motivo: ", "reason: ") + ", ".join(REASONS))
    idea = open_idea(state, id_)
    idea.update(status="dropped", drop_reason=reason, drop_note=note.strip())
    return idea


def ask(state, id_, note):
    """What the person wants in the preview, in their words. Their text never travels inside a command."""
    idea = open_idea(state, id_)
    idea["asked"] = note.strip()[:500]
    idea["wanted"] = True
    return idea


def read_preview(text, lang):
    """Plain text: first line the opening, then the angle after "Angle:", then the points, one per line with "- "."""
    data, part = {"opening": "", "angle": "", "points": [], "lang": lang}, "opening"
    for line in (x.strip() for x in text.splitlines()):
        named = re.match(r"(abertura|opening|ângulo|angulo|angle)\s*:\s*(.*)$", line, re.I)
        if named:
            part, line = "opening" if named.group(1).lower() in ("abertura", "opening") else "angle", named.group(2)
        if line.startswith("- "):
            data["points"].append(line[2:])
        elif line:
            data[part] = f"{data[part]}\n{line}".strip()
    return data


def preview(state, id_, data):
    idea = open_idea(state, id_)
    text = {k: str(data.get(k) or "").strip() for k in ("opening", "angle")}
    points = [str(p).strip() for p in data.get("points") or [] if str(p).strip()]
    if not all(text.values()) or not 2 <= len(points) <= 6:
        raise RuleError(t("a prévia precisa de abertura, ângulo e de 2 a 6 pontos", "a preview needs an opening, an angle and 2 to 6 points"))
    if len(" ".join([*text.values(), *points])) > 1500:
        raise RuleError(t("prévia longa demais: ainda não é o post", "preview too long: it is not the post yet"))
    core.check_lang(data.get("lang"))
    known = "\n".join(core.read_memory(m) for m in core.MEMORY) + " ".join(str(idea.get(k, "")) for k in ("title", "why", "angle", "notes", "asked", "date"))
    idea["preview"] = {**text, "points": points, "lang": data["lang"], "at": stamp(), "after": idea.pop("asked", ""),
                       "warnings": core.warnings_for("post", "\n".join([*text.values(), *points]), known)}
    idea["wanted"] = True
    return idea


def same_news(state, title, url):
    """The same story from another site joins the idea already in the bank."""
    clean = lambda u: re.sub(r"^www\.", "", urlsplit(u).netloc.lower()) + urlsplit(u).path.rstrip("/")
    for idea in state["ideas"]:
        if idea["status"] in ("new", "saved") and idea["source"] == "topic-scout":
            links = [idea["url"], *(idea.get("also") or [])]
            if clean(url) in map(clean, links) or core.similar(idea["title"], title) >= 0.8:
                return idea
    return None


def join(idea, url):
    if url not in [idea["url"], *idea.get("also", [])]:
        idea.setdefault("also", []).append(core.check_url(url))
    return {**idea, "joined": True}


# ---------- sites to watch ----------

def add_site(state, url, name="", theme="", suggested=False):
    url = url.strip()
    url = core.check_url(url if re.match(r"https?://", url) else "https://" + url)
    host = re.sub(r"^www\.", "", (urlsplit(url).hostname or ""))
    if "." not in host:
        raise RuleError(t(f"site inválido: {url}", f"invalid site: {url}"))
    if host == "linkedin.com" or host.endswith(".linkedin.com"):
        raise RuleError(t("o LinkedIn não entra aqui: dele só se lê o que aparece na busca pública da web", "LinkedIn does not go here: only what shows in public web search is read from it"))
    where = host + urlsplit(url).path.rstrip("/")
    sites = state.setdefault("sites", [])
    for s in sites:
        if s["where"] == where:
            if not suggested:
                s.update(status="on", theme=theme.strip() or s["theme"])
            return s
    site = {"id": core.next_id(state, "S"), "url": url, "where": where, "name": name.strip() or host, "theme": theme.strip(),
            "status": "suggested" if suggested else "on"}
    sites.append(site)
    return site


def drop_site(state, id_):
    state.setdefault("sites", [])
    site = find(state, "sites", id_)
    state["sites"].remove(site)
    return site


# ---------- taste ----------

def signals(state):
    """(theme, where it came from, points, what happened), from what the person did in the last months."""
    cfg, out = rules()["taste"], []
    jobs = {j["id"]: j for j in state["jobs"]}
    posts = [p for p in state["posts"] if p["comments"] is not None]
    middle = sorted(p["comments"] for p in posts)[len(posts) // 2] if len(posts) >= 3 else None
    fate = {}
    for q in state["queue"]:
        idea = jobs.get(q["job"], {}).get("idea") if q["kind"] == "post" else None
        if idea and q["status"] in ("approved", "scheduled", "sending", "sent", "rejected"):
            fate.setdefault(idea, set()).add("rejected" if q["status"] == "rejected" else "approved")
    loved = {p["idea"] for p in posts if middle is not None and p["comments"] > middle}
    for i in state["ideas"]:
        if days_since(i["created"]) > cfg["days"]:
            continue
        did = [k for k, on in (("edited", i.get("edited")), ("kept", i.get("kept")), ("preview", i.get("wanted")), ("post", i["status"] == "used"),
                               ("approved", "approved" in fate.get(i["id"], ())), ("rejected", "rejected" in fate.get(i["id"], ())), ("talked", i["id"] in loved),
                               ("off_topic", i.get("drop_reason") == "topic")) if on]
        out += [(i["pillar"], i["source"], cfg[d], d) for d in did]
    return out


def taste(state):
    cfg, seen, own = rules()["taste"], signals(state), state.get("taste") or {}
    names = {}
    mine = next((x for x in reversed(state["xrays"]) if x["self"]), None)
    for n in [p["name"] for p in (mine["pillars"] if mine else [])] + own.get("added", []) + [i["pillar"] for i in state["ideas"] if i["status"] != "dropped"] + [s[0] for s in seen]:
        if key(n):
            names.setdefault(key(n), n.strip())
    themes = []
    for k, name in names.items():
        did = {}
        for theme, _, _, what in seen:
            if key(theme) == k:
                did[what] = did.get(what, 0) + 1
        wish = own.get("wish", {}).get(k, "auto")
        points = {"more": cfg["limit"], "less": -cfg["limit"]}.get(wish, max(-cfg["limit"], min(cfg["limit"], sum(cfg[w] * n for w, n in did.items()))))
        themes.append({"name": name, "points": points, "wish": wish, "did": did, "added": k in map(key, own.get("added", []))})
    return {"learning": len(seen) < cfg["enough"], "signals": len(seen), "enough": cfg["enough"],
            "themes": sorted(themes, key=lambda x: -x["points"])}


def tune(state, theme, wish="auto", add=False, remove=False):
    own = state.setdefault("taste", {})
    added, wishes = own.setdefault("added", []), own.setdefault("wish", {})
    if not key(theme) or len(theme) > 80:
        raise RuleError(t("diga o tema em poucas palavras", "name the theme in a few words"))
    if wish not in WISHES:
        raise RuleError(", ".join(WISHES))
    if remove:
        own["added"] = [x for x in added if key(x) != key(theme)]
        wishes.pop(key(theme), None)
        return taste(state)
    if add and key(theme) not in map(key, added):
        added.append(theme.strip())
    if key(theme) not in [key(x["name"]) for x in taste(state)["themes"]]:
        raise RuleError(t("tema desconhecido", "unknown theme"))
    wishes[key(theme)] = wish
    if wish == "auto":
        wishes.pop(key(theme))
    return taste(state)


def reason(did):
    say = {"post": lambda n: t(f"virou post {n}x", f"became a post {n}x"), "talked": lambda n: t("rendeu conversa acima da média", "started more conversation than usual"),
           "approved": lambda n: t(f"você aprovou {n} post" + "s" * (n > 1), f"you approved {n} post" + "s" * (n > 1)), "kept": lambda n: t(f"você guardou {n}", f"you kept {n}"),
           "preview": lambda n: t(f"você pediu {n} prévia" + "s" * (n > 1), f"you asked for {n} preview" + "s" * (n > 1)), "edited": lambda n: t(f"você editou {n}", f"you edited {n}"),
           "off_topic": lambda n: t(f"você descartou {n} por não ser seu assunto", f"you discarded {n} as not your subject"),
           "rejected": lambda n: t(f"você recusou {n} post" + "s" * (n > 1), f"you rejected {n} post" + "s" * (n > 1))}
    return ", ".join(say[k](did[k]) for k in say if k in did)


def ranked(state):
    """Open ideas, best first, each with one line on why. One place in five goes to a theme outside the habit."""
    cfg, know = rules()["taste"], taste(state)
    themes = {key(x["name"]): x for x in know["themes"]}
    origin = {}
    for _, source, points, _ in signals(state):
        origin[source] = origin.get(source, 0) + points
    out = []
    for i in core.new_ideas(state):
        theme, age = themes.get(key(i["pillar"])), days_since(i["date"]) if i["date"] and i["source"] == "topic-scout" else None
        points = (theme["points"] if theme else 0) + max(-2, min(2, origin.get(i["source"], 0) / 5))
        points += cfg["fresh"] if age is not None and age <= 7 else 0
        points += cfg["yours"] if i["source"] == "user" else 0
        name = i["pillar"]
        why = (t(f"Você pediu mais de “{name}”", f"You asked for more on “{name}”") if theme and theme["wish"] == "more"
               else t(f"Você pediu menos de “{name}”", f"You asked for less on “{name}”") if theme and theme["wish"] == "less"
               else f"{name}: {reason(theme['did'])}" if theme and theme["did"] and not know["learning"]
               else t("Ideia sua", "Your own idea") if i["source"] == "user"
               else (t("Notícia de hoje", "News from today") if age == 0 else t(f"Notícia de {age} dia" + "s" * (age > 1), f"News from {age} day" + "s" * (age > 1) + " ago")) if age is not None
               else "" if know["learning"]  # the panel says once that it is still learning
               else t("Tema em que você ainda não mexeu", "A theme you have not touched yet"))
        out.append({**i, "because": why, "points": round(points, 1), "outside": False})
    out.sort(key=lambda i: (-i["points"], [-ord(c) for c in i["created"]]))
    if not know["learning"]:
        step = cfg["outside_every"]
        fresh = [i for i in out if not (themes.get(key(i["pillar"])) or {"did": 0})["did"] and (themes.get(key(i["pillar"])) or {"wish": "auto"})["wish"] == "auto"]
        for spot in range(step - 1, len(out), step):
            pick = next((i for i in fresh if out.index(i) >= spot), None)
            if any(i in out[spot - step + 1:spot + 1] for i in fresh) or not pick:
                continue
            out.remove(pick)
            pick.update(outside=True, because=t("Fora do seu padrão, para variar", "Outside your habit, for a change"))
            out.insert(spot, pick)
    return out


def saved(state):
    return [i for i in state["ideas"] if i["status"] == "saved"]


def discarded(state):
    return [{"title": i["title"], "theme": i["pillar"], "reason": i.get("drop_reason", "none"), "note": i.get("drop_note", "")} for i in state["ideas"] if i["status"] == "dropped"][-20:]
