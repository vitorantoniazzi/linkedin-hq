"""State, rules and shared memory of LinkedIn HQ. Standard library only.

Agents write through hq.py, never to state.json directly: the limits in rulebook.json
are checked here, so they do not depend on a model remembering them.
"""
import contextlib
import difflib
import json
import os
import re
import tempfile
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOME = Path(os.environ.get("HQ_HOME") or Path.home() / "linkedin-hq").expanduser()
AGENTS = ("profile-analyst", "topic-scout", "reference-scout", "ghostwriter",
          "network-builder", "concierge", "growth-analyst")
KINDS = ("post", "comment", "reply", "invite", "profile")
APPLY = ("headline", "about", "experience", "skills")  # profile sections that can be typed in the browser; images are changed by hand
ROLES = ("reference", "peer")
STAGES = ("found", "following", "invited", "connected", "skipped", "do_not_contact")
OPEN = ("pending", "changes", "approved", "scheduled", "sending")
MEMORY = ("profile", "positioning", "audience", "voice", "stories", "learnings")
SETUP = ("lang", "profile", "positioning", "audience", "voice", "stories", "linkedin", "automations")
SKIPPABLE = ("voice", "stories", "linkedin", "automations")
REQUIRED = tuple(s for s in SETUP if s not in SKIPPABLE)  # no agent works before these
CONFIG_KEYS = ("lang", "content_lang", "name", "profile_url", "goal", "topic", "audience", "tone", "skip")
LANGS = ("pt", "en")
STALE_MINUTES = 30
DEFAULT_LANG = "pt"
LANG = DEFAULT_LANG


class RuleError(Exception):
    """A rule stopped the operation."""


def t(pt, en):
    return pt if LANG == "pt" else en


def now():
    return datetime.now().replace(microsecond=0)


def stamp():
    return now().isoformat()


def rules():
    base = json.loads((ROOT / "config" / "rulebook.json").read_text("utf-8"))
    own = HOME / "rulebook.json"
    return {**base, **json.loads(own.read_text("utf-8"))} if own.exists() else base


# ---------- storage ----------

def empty():
    return {"version": 1, "config": {"setup": []}, "ideas": [], "sites": [], "taste": {}, "jobs": [], "people": [], "queue": [],
            "posts": [], "xrays": [], "network": [], "linkedin": {}, "runs": [], "seq": {}}


def load():
    global LANG
    path = HOME / "state.json"
    state = empty()
    if path.exists():
        state.update(json.loads(path.read_text("utf-8")))
    LANG = state["config"].get("lang", DEFAULT_LANG)
    return state


@contextlib.contextmanager
def file_lock(path):
    with open(path, "a+") as f:
        try:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX)
        except ImportError:  # Windows
            import msvcrt
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_LOCK, 1)
        yield


def write_file(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, path)


@contextlib.contextmanager
def transaction():
    """Lock, read, let the caller change, write atomically. An error writes nothing."""
    HOME.mkdir(parents=True, exist_ok=True)
    with file_lock(HOME / ".lock"):
        state = load()
        yield state
        write_file(HOME / "state.json", json.dumps(state, ensure_ascii=False, indent=1))


def next_id(state, prefix):
    state["seq"][prefix] = state["seq"].get(prefix, 0) + 1
    return f"{prefix}{state['seq'][prefix]}"


def find(state, kind, id_):
    for item in state[kind]:
        if item["id"] == id_:
            return item
    raise RuleError(t(f"{id_} não existe", f"{id_} does not exist"))


def check_url(url):
    if not re.match(r"^https?://[^\s]+$", url or ""):
        raise RuleError(t(f"URL inválida: {url!r}", f"invalid URL: {url!r}"))
    return url


def check_day(day):
    try:
        when = date.fromisoformat(day)
    except ValueError:
        raise RuleError(t("data inválida (AAAA-MM-DD)", "invalid date (YYYY-MM-DD)"))
    if when > date.today():
        raise RuleError(t("data no futuro", "date is in the future"))
    return when.isoformat()


def norm_url(url):
    url = re.sub(r"^https?://(www\.|[a-z]{2}\.)?", "", check_url(url).strip().lower())
    return url.split("?")[0].split("#")[0].rstrip("/")


def check_lang(lang):
    if lang not in LANGS:
        raise RuleError(t("idioma deve ser pt ou en", "language must be pt or en"))
    return lang


def days_since(iso):
    return (date.today() - date.fromisoformat(iso[:10])).days


# ---------- setup and memory ----------

def set_config(state, pairs):
    global LANG
    config = state["config"]
    for key, value in pairs.items():
        if key not in CONFIG_KEYS:
            raise RuleError(t(f"opção desconhecida: {key}", f"unknown option: {key}"))
        if key == "lang" or (key == "content_lang" and value != "ask"):  # ask = choose at every post
            check_lang(value)
        if key == "profile_url" and value:
            check_url(value)
        if key == "skip":
            if value not in SKIPPABLE:
                raise RuleError(t(f"não dá para pular {value}", f"{value} cannot be skipped"))
            mark_setup(state, value)
            continue
        config[key] = value
        if key == "lang":
            LANG = value
            mark_setup(state, "lang")
    return config


def mark_setup(state, step):
    if step not in state["config"]["setup"]:
        state["config"]["setup"].append(step)


def memory_path(name):
    if name not in MEMORY:
        raise RuleError(t(f"memória desconhecida: {name}", f"unknown memory: {name}"))
    return HOME / "memory" / f"{name}.md"


def read_memory(name):
    path = memory_path(name)
    return path.read_text("utf-8") if path.exists() else ""


def save_memory(state, name, text, append=False, partial=False):
    """partial: one answer of an unfinished step. It adds to what is there and does not tick the step."""
    append = append or partial
    if not text.strip():
        raise RuleError(t("texto vazio", "empty text"))
    old = read_memory(name)
    if append:
        text = (old.rstrip() + "\n" if old else "") + text.strip()
    elif old:
        write_file(memory_path(name).with_suffix(".previous.md"), old)
    write_file(memory_path(name), text.strip() + "\n")
    if name in SETUP and not partial:
        mark_setup(state, name)
    return {"saved": str(memory_path(name))}


def missing_setup(state):
    return [s for s in SETUP if s not in state["config"]["setup"]]


# ---------- ideas and content jobs ----------

def add_idea(state, title, why, source, angle="", pillar="", url="", day="", secondary=False):
    if source not in AGENTS + ("user",):
        raise RuleError(t("origem desconhecida", "unknown source"))
    if not title.strip() or not why.strip():
        raise RuleError(t("ideia precisa de título e de motivo", "an idea needs a title and a reason"))
    if source == "topic-scout":
        # A radar topic is news: it needs a source and a recent date.
        check_url(url)
        if days_since(check_day(day)) > rules()["radar_fresh_days"]:
            raise RuleError(t("assunto antigo demais para o radar", "too old for the radar"))
        import ideas
        twin = ideas.same_news(state, title, url)
        if twin:
            return ideas.join(twin, url)
    elif url:
        check_url(url)
    for idea in state["ideas"]:
        if similar(idea["title"], title) >= 0.8:
            raise RuleError(t(f"já existe parecida: {idea['id']}", f"similar one exists: {idea['id']}"))
    idea = {"id": next_id(state, "I"), "title": title.strip(), "why": why.strip(), "source": source,
            "angle": angle, "pillar": pillar, "url": url, "date": day, "secondary": bool(secondary), "status": "new", "created": stamp()}
    state["ideas"].append(idea)
    return idea


def new_ideas(state):
    """Open ideas; radar topics leave by themselves once they are old news."""
    fresh = rules()["radar_fresh_days"]
    return [i for i in state["ideas"] if i["status"] == "new" and not (i["source"] == "topic-scout" and days_since(i["date"]) > fresh)]


def add_job(state, lang, audience, tone, goal, topic="", idea="", fmt="text", notes="", when=""):
    """The user's answers before a post is written. No answers, no post."""
    check_lang(lang)
    for label, value in ((t("público", "audience"), audience), (t("tom", "tone"), tone), (t("objetivo", "goal"), goal)):
        if not value.strip():
            raise RuleError(t(f"falta: {label}. Pergunte ao usuário", f"missing: {label}. Ask the user"))
    if idea:
        found = find(state, "ideas", idea)
        found["status"] = "used"
        topic = topic or found["title"]
    if not topic.strip():
        raise RuleError(t("falta o tema", "missing the topic"))
    job = {"id": next_id(state, "J"), "lang": lang, "audience": audience, "tone": tone, "goal": goal,
           "topic": topic, "idea": idea, "format": fmt, "notes": notes, "when": when,
           "status": "open", "created": stamp()}
    state["jobs"].append(job)
    state["config"].update(audience=audience, tone=tone)
    return job


# ---------- people: references and peers ----------

def add_person(state, name, url, role, why, proof, headline="", topics="", relevance=3, source_post=""):
    """Someone worth following or knowing. Public professional facts only, always with a link."""
    if role not in ROLES:
        raise RuleError(t("papel deve ser reference ou peer", "role must be reference or peer"))
    if not 1 <= relevance <= 5:
        raise RuleError(t("relevância vai de 1 a 5", "relevance goes from 1 to 5"))
    if not why.strip():
        raise RuleError(t("diga por que essa pessoa importa para o tema", "say why this person matters to the topic"))
    if source_post:
        find(state, "posts", source_post)
    for person in state["people"]:
        if norm_url(person["url"]) == norm_url(url):
            raise RuleError(t(f"pessoa já existe: {person['id']}", f"person already exists: {person['id']}"))
    person = {"id": next_id(state, "N"), "name": name, "url": check_url(url), "role": role, "headline": headline,
              "topics": topics, "relevance": relevance, "why": why.strip(), "proof": check_url(proof),
              "source_post": source_post, "stage": "found", "history": [], "created": stamp()}
    state["people"].append(person)
    return person


def set_stage(state, id_, stage, note=""):
    if stage not in STAGES:
        raise RuleError(t("etapa inválida", "invalid stage"))
    person = find(state, "people", id_)
    if person["stage"] == "do_not_contact" and stage != "do_not_contact":
        raise RuleError(t("a pessoa pediu para não ser contatada", "this person asked not to be contacted"))
    person["history"].append({"from": person["stage"], "to": stage, "at": stamp(), "note": note})
    person["stage"] = stage
    if stage == "do_not_contact":
        for item in state["queue"]:
            if item["person"] == id_ and item["status"] in OPEN:
                item.update(status="rejected", note=t("pediu para não ser contatado", "asked not to be contacted"))
    return person


def invites_left(state):
    used = sum(q["kind"] == "invite" and q["status"] != "rejected" and days_since(q["created"]) < 7 for q in state["queue"])
    return max(0, rules()["invites_per_week"] - used)


def add_network(state, connections=None, followers=None):
    if connections is None and followers is None:
        raise RuleError(t("informe conexões ou seguidores", "enter connections or followers"))
    if min(x for x in (connections, followers) if x is not None) < 0:
        raise RuleError(t("número negativo", "negative number"))
    today = date.today().isoformat()
    state["network"] = [n for n in state["network"] if n["date"] != today]
    state["network"].append({"date": today, "connections": connections, "followers": followers})
    return state["network"][-1]


# ---------- text checks ----------

STOPWORDS = {"pt": set("de que não uma para com os você é mas por quando isso seu sua ele ela foi são mais já em um do da no na".split()),
             "en": set("the of and to is that you it for with was are this but not have they your when what from in on".split())}
STOCK = {"pt": ["no mundo de hoje", "no cenário atual", "cada vez mais", "divisor de águas", "vale ressaltar", "é importante destacar",
                "mergulhar fundo", "desbloquear", "alavancar", "jornada", "não é apenas", "não é só sobre", "e aqui está o ponto", "deixa isso assentar"],
         "en": ["in today's", "fast-paced", "game-changer", "game changer", "delve", "leverage", "unlock", "seamless", "robust",
                "it's not just", "let that sink in", "here's the thing", "testament to", "elevate"]}


def guess_lang(text):
    words = re.findall(r"[^\W\d_]+", text.lower())
    hits = {lang: sum(w in stop for w in words) for lang, stop in STOPWORDS.items()}
    best, other = sorted(hits, key=hits.get, reverse=True)
    return best if hits[best] >= 4 and hits[best] >= 2 * hits[other] else None


def similar(a, b):
    a, b = (re.sub(r"\W+", " ", x.lower()).split() for x in (a, b))
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()


def warnings_for(kind, body, sources="", section=""):
    """Things worth a look but not worth blocking. Shown to the agent and in the panel."""
    out, low = [], body.lower()
    found = [p for p in STOCK["pt"] + STOCK["en"] if p in low]
    if found:
        out.append(t("clichê: ", "cliché: ") + ", ".join(found[:4]))
    if body.count("—") > 1:
        out.append(t("travessões demais", "too many em dashes"))
    if re.search("[\u200b-\u200f\u2060\ufeff\u00ad]", body):
        out.append(t("caracteres invisíveis no texto", "invisible characters in the text"))
    if kind == "post":
        if len(re.findall(r"(?<!\w)#\w+", body)) > 3:
            out.append(t("mais de 3 hashtags", "more than 3 hashtags"))
        if len(body.split("\n", 1)[0]) > 200:
            out.append(t("a primeira linha passa do 'ver mais'", "the first line runs past 'see more'"))
    if section == "headline":
        cfg = rules()
        if len(body) > cfg["headline_warn"]:
            out.append(t(f"título longo: {len(body)} caracteres; o alvo é cerca de {cfg['headline_target']}",
                         f"long headline: {len(body)} characters; aim for about {cfg['headline_target']}"))
        worn = [m.group(0) for p in cfg["headline_avoid"] if (m := re.search(r"(?<!\w)" + p + r"(?!\w)", low))]
        if worn:
            out.append(t("isto cabe melhor no Sobre: ", "this fits better in About: ") + ", ".join(worn))
    known = set(re.findall(r"\d+(?:[.,]\d+)*", sources))
    loose = [n for n in dict.fromkeys(re.findall(r"\d+(?:[.,]\d+)*", body)) if n not in known and len(n) > 1]
    if loose:
        out.append(t("números que não achei na sua memória: ", "numbers not found in your memory: ") + ", ".join(loose[:5]))
    return out


def all_sources(state, job="", person=""):
    """Everything a number may come from. Ids, links and timestamps are left out: a clock is not a source."""
    noise = ("id", "url", "proof", "created", "history", "measured_at", "answered", "queue", "source_post", "preview")  # a preview is the team's own text, not a source
    facts = lambda x: json.dumps({k: v for k, v in x.items() if k not in noise}, ensure_ascii=False)
    text = "\n".join(read_memory(m) for m in MEMORY)
    if person:
        text += facts(find(state, "people", person))
    if job:
        job = find(state, "jobs", job)
        text += facts(job) + "".join(facts(p) for p in state["posts"])
        if job["idea"]:
            text += facts(find(state, "ideas", job["idea"]))
    return text


def check_body(state, item, body, reviewing=False):
    cfg, kind, low = rules(), item["kind"], body.lower()
    if not body.strip():
        raise RuleError(t("texto vazio", "empty text"))
    for phrase in cfg["banned_phrases"]:
        if phrase.lower() in low:
            raise RuleError(t(f"frase proibida nas suas regras: {phrase!r}", f"phrase banned by the rulebook: {phrase!r}"))
    if re.search(r"\{\{?\w+\}?\}|\[(nome|name|empresa|company|cargo|title|my take|x|n|(?:a |to )?(?:preencher|completar|inserir|fill[ -]?in|insert|add|todo|tbd)\b[^\]]*)\]", body, re.I):
        raise RuleError(t("sobrou um espaço de modelo sem preencher", "an unfilled template placeholder is left"))
    limit = {"post": 3000, "comment": 1250, "invite": cfg["invite_max_chars"], "reply": 1250, "profile": {"headline": 220, "about": 2600}.get(item.get("section"), 2000)}[kind]
    if len(body) > limit:
        raise RuleError(t(f"{len(body)} caracteres; o limite é {limit}", f"{len(body)} characters; the limit is {limit}"))
    if kind == "post":
        # The person may switch language while editing; an agent may not.
        want, got = find(state, "jobs", item["job"])["lang"], guess_lang(body)
        if not reviewing and got and got != want:
            raise RuleError(t(f"o pedido é em {want}, o texto está em {got}", f"the job asks for {want}, the text is in {got}"))
    if kind in ("invite", "comment"):
        check_outreach(state, item, body, cfg)


def check_outreach(state, item, body, cfg):
    """Invitations and comments: one person, one text, no pitch."""
    live = [q for q in state["queue"] if q["id"] != item.get("id") and q["status"] != "rejected" and q["kind"] == item["kind"]]
    if item["person"]:
        person = find(state, "people", item["person"])
        if person["stage"] == "do_not_contact":
            raise RuleError(t(f"{person['name']} pediu para não ser contatado", f"{person['name']} asked not to be contacted"))
    if item["kind"] == "invite":
        if person["stage"] in ("invited", "connected") or any(q["person"] == item["person"] for q in live):
            raise RuleError(t("um convite por pessoa", "one invitation per person"))
        for phrase in cfg["invite_banned"]:
            if re.search(r"(?<!\w)" + re.escape(phrase) + r"(?!\w)", body, re.I):
                raise RuleError(t(f"convite não é venda: {phrase!r}", f"an invitation is not a pitch: {phrase!r}"))
    elif any(q["url"] == item["url"] for q in live):
        raise RuleError(t("já existe comentário para esse post", "there is already a comment for this post"))
    for q in live:
        if similar(q["body"], body) >= cfg["template_similarity"]:
            raise RuleError(t(f"parecido demais com {q['id']}: isso é texto pronto", f"too similar to {q['id']}: that is a template"))


# ---------- decision queue ----------

def other_versions(state, item, options):
    """Up to two alternatives to the recommended text, held to the same rules, for the person to choose from."""
    out, seen = [], {item["body"]}
    for text in (str(o).strip() for o in options or []):
        if text in seen:
            continue
        seen.add(text)
        check_body(state, item, text)
        out.append({"body": text, "warnings": warnings_for(item["kind"], text, all_sources(state, item["job"], item["person"]) + item["before"], item["section"])})
    if len(out) > 2:
        raise RuleError(t("no máximo 3 opções: a recomendada e mais duas", "3 options at most: the recommended one and two more"))
    return out


def enqueue(state, kind, agent, title, body, why, person="", url="", job="", section="", before="", hot=False, options=()):
    if kind not in KINDS or agent not in AGENTS:
        raise RuleError(t("tipo ou agente desconhecido", "unknown kind or agent"))
    if not why.strip():
        raise RuleError(t("diga em --why por que isso merece a decisão do usuário", "use --why to say why this deserves the user's decision"))
    if person:
        find(state, "people", person)
    if kind == "invite" and not person:
        raise RuleError(t("convite precisa de --person", "an invitation needs --person"))
    if kind == "post":
        if not job:
            raise RuleError(t("post precisa de --job: pergunte idioma, público, tom e objetivo ao usuário",
                              "a post needs --job: ask the user for language, audience, tone and goal"))
        if find(state, "jobs", job)["status"] != "open":
            raise RuleError(t(f"{job} já foi atendido", f"{job} is already done"))
    if kind in ("comment", "reply"):
        check_url(url)
    body = body.strip()
    item = {"kind": kind, "agent": agent, "title": title, "body": body, "original": body, "person": person, "url": url,
            "job": job, "section": section, "before": before, "why": why, "hot": bool(hot), "status": "pending",
            "note": "", "created": stamp()}
    check_body(state, item, body)
    if kind == "invite" and not invites_left(state):
        raise RuleError(t("limite semanal de convites atingido", "weekly invitation limit reached"))
    if kind == "comment" and sum(q["kind"] == "comment" and q["status"] != "rejected" and days_since(q["created"]) == 0
                                 for q in state["queue"]) >= rules()["comments_per_day"]:
        raise RuleError(t("limite diário de comentários atingido", "daily comment limit reached"))
    item["warnings"] = warnings_for(kind, body, all_sources(state, job, person) + before, section)
    item["options"] = other_versions(state, item, options)
    item = {"id": next_id(state, "Q"), **item}
    if job:
        find(state, "jobs", job)["status"] = "drafted"
    state["queue"].append(item)
    return item


def explain(state, id_, why):
    """Correct only the reason shown on a card. The text and the decision stay as they are."""
    item = find(state, "queue", id_)
    if item["status"] not in OPEN:
        raise RuleError(t(f"{id_} já foi decidido", f"{id_} is already decided"))
    if not why.strip():
        raise RuleError(t("diga o motivo", "say the reason"))
    item["why"] = why.strip()
    return item


def revise(state, id_, body, options=(), why="", note=""):
    """New text for an item with changes requested. With `note`, what the person asked in the chat, any item not out yet.
    It always comes back pending: a new text needs a new approval."""
    item = find(state, "queue", id_)
    if item["status"] != "changes" and not (note.strip() and item["status"] in ("pending", "approved", "scheduled")):
        raise RuleError(t("só dá para revisar item com ajuste pedido, ou com --note dizendo o que a pessoa pediu no chat",
                          "only an item with changes requested can be revised, or one with --note saying what the person asked in the chat"))
    body = body.strip()
    check_body(state, item, body)
    others = other_versions(state, {**item, "body": body}, options)
    item.pop("scheduled_for", None)
    if not item.pop("translating", False):
        item["versions"] = {}  # the other language no longer matches this text
    item.update(body=body, original=body, status="pending", options=others, why=why.strip() or item["why"], note=note.strip() or item["note"],
                warnings=warnings_for(item["kind"], body, all_sources(state, item["job"], item["person"]) + item["before"], item.get("section", "")))
    return item


def decide(state, id_, action, note="", body=None, option=None, seen=None):
    """`option`: 1 is the recommended text, 2 and 3 the alternatives. `seen`: the text on the screen when they clicked."""
    item = find(state, "queue", id_)
    if seen is not None and seen != item["body"]:
        raise RuleError(t("o chat mudou este texto; confira o novo antes de decidir", "the chat changed this text; check the new one before deciding"))
    if option is not None:
        texts = [item["body"], *(o["body"] for o in item.get("options") or [])]
        if action != "approve" or not 1 <= option <= len(texts):
            raise RuleError(t(f"{id_} tem {len(texts)} opções, para aprovar", f"{id_} has {len(texts)} options, to approve"))
        body = texts[option - 1]
    if item["status"] not in OPEN:
        raise RuleError(t(f"{id_} já foi decidido", f"{id_} is already decided"))
    if action == "approve":
        if body is not None and body.strip() != item["body"]:
            check_body(state, item, body, reviewing=True)
            item["body"], item["versions"] = body.strip(), {}
            chosen = next((o for o in item.get("options") or [] if o["body"] == item["body"]), None)
            item["warnings"] = chosen["warnings"] if chosen else []
            if chosen:
                item["original"] = item["body"]  # picking an option is not an edit to learn from
        item["status"] = "approved"
    elif action == "changes":
        if not note.strip():
            raise RuleError(t("diga o que mudar", "say what to change"))
        item["status"] = "changes"
    elif action == "reject":
        item["status"] = "rejected"
    else:
        raise RuleError(t("ação inválida", "invalid action"))
    item.pop("scheduled_for", None)
    item.update(note=note, decided_at=stamp())
    return item


def translate(state, id_, lang):
    """Switch a post to the other language. A version already written comes back at once; a new one goes to the Ghostwriter."""
    check_lang(lang)
    item = find(state, "queue", id_)
    if item["kind"] != "post" or item["status"] not in ("pending", "approved", "scheduled"):
        raise RuleError(t("só dá para traduzir um post pronto que ainda não saiu", "only a finished post that is not out yet can be translated"))
    job = find(state, "jobs", item["job"])
    if job["lang"] == lang:
        raise RuleError(t("o post já está nesse idioma", "the post is already in that language"))
    versions = item.setdefault("versions", {})
    versions[job["lang"]], job["lang"] = item["body"], lang
    item.pop("scheduled_for", None)
    if versions.get(lang):
        item.update(body=versions[lang], original=versions[lang], status="pending", note="")
    else:
        name = {"pt": t("português", "Portuguese"), "en": t("inglês", "English")}[lang]
        item.update(status="changes", translating=True, note=t(f"Passar para {name}", f"Put it in {name}"))
    return item


def schedule(state, id_, at):
    item = find(state, "queue", id_)
    if item["kind"] != "post" or item["status"] not in ("approved", "scheduled"):
        raise RuleError(t("só dá para agendar post aprovado", "only an approved post can be scheduled"))
    try:
        when = datetime.fromisoformat(at)
    except ValueError:
        raise RuleError(t("horário inválido (AAAA-MM-DDTHH:MM)", "invalid time (YYYY-MM-DDTHH:MM)"))
    if when.tzinfo:
        when = when.astimezone().replace(tzinfo=None)
    if when <= now():
        raise RuleError(t("o horário já passou", "that time has passed"))
    item.update(status="scheduled", scheduled_for=when.isoformat())
    return item


def to_apply(state, ids):
    """Approved rewrites of the user's own profile: the only thing that may be typed on LinkedIn through the browser."""
    items = [find(state, "queue", i) for i in dict.fromkeys(ids)]
    for q in items:
        if q["kind"] != "profile":
            raise RuleError(t(f"{q['id']} não é um texto do seu perfil: só o perfil pode ser editado pelo navegador", f"{q['id']} is not a text of your profile: only the profile can be edited in the browser"))
        if q["section"] not in APPLY:
            raise RuleError(t(f"{q['id']} precisa ser trocado à mão ({q['section'] or 'sem seção'})", f"{q['id']} has to be changed by hand ({q['section'] or 'no section'})"))
        if q["status"] != "approved":
            raise RuleError(t(f"{q['id']} ainda não foi aprovado ou já foi aplicado", f"{q['id']} is not approved yet, or was already applied"))
    return items


def keep_found(state, id_, text):
    """What was on LinkedIn before the change, so it can be put back."""
    item = to_apply(state, [id_])[0]
    item.setdefault("found", text.strip() or "(vazio / empty)")
    return {"id": id_, "kept": True, "type_this": item["body"]}


def applied(state, id_, text=""):
    """text: the names LinkedIn really took, when they differ from the approved ones. Skills only: any other text goes in as approved."""
    item = find(state, "queue", id_)
    if text.strip() and item["section"] != "skills":
        raise RuleError(t("só competências podem entrar com nome diferente do aprovado", "only skills may go in under a name other than the approved one"))
    if item["status"] != "sent":
        to_apply(state, [id_])
        if not item.get("found"):
            raise RuleError(t("guarde antes o texto que estava no LinkedIn: apply --found-file", "first keep the text that was on LinkedIn: apply --found-file"))
        mark_sent(state, id_)
    if text.strip():
        item["applied"] = text.strip()
    return {"id": id_, "status": "sent", "went_in": item.get("applied", item["body"]), "found_before": item.get("found", "")}


def mark_sent(state, id_, url=""):
    item = find(state, "queue", id_)
    if item["status"] not in ("approved", "scheduled", "sending"):
        raise RuleError(t("só dá para marcar como enviado o que foi aprovado", "only approved items can be marked as sent"))
    if url:
        check_url(url)
    item.update(status="sent", sent_at=stamp())
    if item["kind"] == "invite":
        set_stage(state, item["person"], "invited", id_)
    if item["kind"] == "post":
        job = find(state, "jobs", item["job"])
        state["posts"].append({"id": next_id(state, "P"), "queue": id_, "title": item["title"], "url": url,
                               "date": date.today().isoformat(), "job": item["job"], "idea": job["idea"], "audience": job["audience"],
                               "tone": job["tone"], "lang": job["lang"], "format": job["format"],
                               "impressions": None, "reactions": None, "comments": None, "answered": None})
    return item


def update_post(state, id_, answered=False, **values):
    post = find(state, "posts", id_)
    for key, value in values.items():
        if value is None:
            continue
        if key == "url":
            check_url(value)
        elif value < 0:
            raise RuleError(t("métrica negativa", "negative metric"))
        else:
            post["measured_at"] = stamp()
        post[key] = value
    if answered:
        post["answered"] = stamp()
    return post


# ---------- runs and report ----------

def track(state, agent, event, run_id=""):
    if agent not in AGENTS:
        return
    if event == "start":
        state["runs"] = state["runs"][-199:] + [{"agent": agent, "run": run_id, "start": stamp(), "end": None}]
        return
    active = [r for r in state["runs"] if r["agent"] == agent and not r["end"]]
    match = [r for r in active if r["run"] == run_id] or active
    if match:
        match[0]["end"] = stamp()


def running(state):
    limit = now() - timedelta(minutes=STALE_MINUTES)
    return sorted({r["agent"] for r in state["runs"] if not r["end"] and datetime.fromisoformat(r["start"]) > limit})


def last_run(state, agent):
    return max((r["end"] for r in state["runs"] if r["agent"] == agent and r["end"]), default=None)


def reached(person, stage):
    return person["stage"] == stage or any(h["to"] == stage for h in person["history"])


def report(state, days=7):
    since = (date.today() - timedelta(days=days - 1)).isoformat()
    sent = [q for q in state["queue"] if q["status"] == "sent" and q["sent_at"][:10] >= since]
    invited = {q["person"] for q in sent if q["kind"] == "invite"}
    decided = [q for q in state["queue"] if q.get("decided_at", "")[:10] >= since]
    approved = [q for q in decided if q["status"] not in ("rejected", "changes")]
    before = [n for n in state["network"] if n["date"] <= since] or state["network"][:1]
    last = state["network"][-1:]
    change = {k: last[0][k] - before[-1][k] if last and None not in (last[0][k], before[-1][k]) else None
              for k in ("connections", "followers")}
    return {
        "since": since, "sent": {k: sum(q["kind"] == k for q in sent) for k in KINDS},
        "invited": len(invited), "accepted": sum(p["id"] in invited and reached(p, "connected") for p in state["people"]),
        "invites_left_this_week": invites_left(state), "network": last[0] if last else None, "network_change": change,
        "decided": len(decided), "approved": len(approved),
        "edited_by_you": [q["id"] for q in approved if q["body"] != q["original"]],
        "posts": sorted(({**p, "people": sum(x["source_post"] == p["id"] for x in state["people"])} for p in state["posts"]),
                        key=lambda p: ((p["comments"] or 0) + p["people"], p["impressions"] or 0), reverse=True),
        "people": {s: sum(p["stage"] == s for p in state["people"]) for s in STAGES},
    }


def last_report():
    files = sorted((HOME / "reports").glob("20??-??-??.md"))
    return files[-1] if files else None


def save_report(text):
    path = HOME / "reports" / f"{date.today().isoformat()}.md"
    write_file(path, text.strip() + "\n")
    return {"saved": str(path)}
