"""How the agents feed each other: next_steps() decides who works now, context() hands over the inputs."""
from datetime import datetime

import core
import ideas as bank
import publish
import xray
from core import OPEN, days_since, t


def to_approach(state):
    """People found and not yet approached, best first, within this week's invitations."""
    busy = {q["person"] for q in state["queue"] if q["status"] in OPEN and q["person"]}
    people = [p for p in state["people"] if p["stage"] in ("found", "following") and p["id"] not in busy
              and not any(q["person"] == p["id"] and q["status"] in ("sent", "rejected") for q in state["queue"])]
    return sorted(people, key=lambda p: p["relevance"], reverse=True)[:min(5, core.invites_left(state))]


def next_steps(state):
    """Ordered work. who = an agent the orchestrator can launch, or 'you' for the person."""
    cfg, steps = core.rules(), []

    def add(who, do, why, ids=(), skill=""):
        steps.append({"who": who, "do": do, "why": why, "ids": list(ids), "skill": skill})

    def idle(agent, days):
        last = core.last_run(state, agent)
        return not last or days_since(last) >= days

    missing = core.missing_setup(state)
    if missing:
        add("you", t("Terminar a configuração", "Finish the setup"), t("Falta: ", "Missing: ") + ", ".join(missing), missing, "setup")
        if set(missing) & set(core.REQUIRED):
            return steps  # nothing downstream works without these

    link = publish.connection(state)
    if link["status"] in ("unchecked", "expired") or link.get("renew"):
        add("you", t("Renovar a conexão com o LinkedIn", "Renew the LinkedIn connection"), t("O token venceu, vai vencer ou não foi testado", "The token expired, is about to, or was never tested"), skill="automations")

    queue = state["queue"]
    pending = [q for q in queue if q["status"] == "pending"]
    hot = [q["id"] for q in pending if q["hot"]]
    if hot:
        add("you", t("Responder quem está esperando", "Answer the people waiting"), t("Conversa importante parada", "An important conversation is on hold"), hot)
    back = [q["id"] for q in pending if q["note"]]
    if back:
        add("you", t("Conferir o que foi refeito", "Check what was redone"), t("Você pediu ajuste, e o texto voltou para a sua decisão", "You asked for changes, and the text is back for your decision"), back)
    due = [q["id"] for q in queue if q["status"] == "scheduled" and datetime.fromisoformat(q["scheduled_for"]) <= core.now()]
    if due:
        add("you", t("Publicar o post agendado", "Publish the scheduled post"), t("Chegou o horário", "Its time has come"), due)
    stuck = [q["id"] for q in queue if q["status"] == "sending"]
    if stuck:
        add("you", t("Conferir no LinkedIn se o post saiu", "Check on LinkedIn whether the post went out"), t("A publicação foi interrompida", "Publishing was interrupted"), stuck)

    for agent in core.AGENTS:
        redo = [q["id"] for q in queue if q["status"] == "changes" and q["agent"] == agent]
        if redo:
            add(agent, t("Refazer com o seu ajuste", "Redo with your changes"), t("Você pediu ajuste", "You asked for changes"), redo)

    mine = [x for x in state["xrays"] if x["self"]]
    if not mine:
        add("profile-analyst", t("Fazer o primeiro raio-x do perfil", "Run the first profile x-ray"),
            t("Dele saem os temas e as palavras-chave que os outros usam", "It yields the themes and keywords everyone else uses"), skill="xray")
    elif days_since(mine[-1]["at"]) >= cfg["xray_every_days"]:
        add("profile-analyst", t("Repetir o raio-x", "Repeat the x-ray"), t("Já faz um mês; hora de medir o avanço", "A month has passed; time to measure progress"), skill="xray")

    jobs = [j["id"] for j in state["jobs"] if j["status"] == "open"]
    if jobs:
        add("ghostwriter", t("Escrever os posts pedidos", "Write the requested posts"), t("Você já respondeu as perguntas", "You already answered the questions"), jobs)
    if idle("topic-scout", cfg["radar_every_days"]):
        add("topic-scout", t("Atualizar o radar de assuntos", "Refresh the topic radar"), t("O que está em pauta no seu tema", "What your field is talking about"))
    refs = [p for p in state["people"] if p["role"] == "reference" and p["stage"] not in ("skipped", "do_not_contact")]
    if idle("reference-scout", cfg["people_every_days"] if len(refs) >= cfg["min_references"] else 1):
        add("reference-scout", t("Buscar referências da área", "Find references in your field"), t("Quem vale seguir e conhecer", "Who is worth following and knowing"))
    people = to_approach(state)
    if people:
        add("network-builder", t("Preparar convites e comentários", "Prepare invitations and comments"),
            t("Pessoas certas, ainda fora da sua rede", "The right people, not in your network yet"), [p["id"] for p in people])

    talk = [p["id"] for p in state["posts"] if not p["answered"] and days_since(p["date"]) >= 1]
    if talk:
        add("you", t("Trazer os comentários do seu post", "Bring in the comments on your post"),
            t("As respostas saem daqui, e quem comenta bem vira contato", "The Concierge drafts replies and finds new people for your network"), talk, "handoff")
    rest = [q["id"] for q in pending if not q["hot"]]
    if rest:
        add("you", t(f"Decidir a fila ({len(rest)})", f"Decide the queue ({len(rest)})"), t("O time está esperando", "The team is waiting"), rest)
    ready = [q["id"] for q in queue if q["status"] == "approved"]
    if ready:
        add("you", t("Publicar ou enviar o que você aprovou", "Post or send what you approved"), t("Depois marque como feito", "Then mark it as done"), ready)
    unmeasured = [p["id"] for p in state["posts"] if p["impressions"] is None and days_since(p["date"]) >= 3]
    if unmeasured:
        add("you", t("Informar os números dos posts", "Enter the post numbers"), t("Sem eles o time não aprende o que funciona", "Without them the Growth Analyst cannot learn"), unmeasured, "handoff")
    if not state["network"] or days_since(state["network"][-1]["date"]) >= 7:
        add("you", t("Anotar o tamanho da sua rede", "Note the size of your network"), t("Uma vez por semana, para ver o crescimento", "Once a week, to see it grow"), skill="handoff")

    if len(core.new_ideas(state)) < cfg["min_ideas"]:
        add("ghostwriter", t("Repor o banco de ideias", "Refill the idea bank"), t("Poucas ideias novas", "Few new ideas left"), skill="ideas")
    if not jobs and not any(q["kind"] == "post" and q["status"] in OPEN for q in queue):
        add("you", t("Escolher o próximo post", "Pick the next post"), t("Nenhum post em andamento", "No post in progress"), skill="post")
    path = core.last_report()
    if any(q["status"] == "sent" for q in queue) and (not path or days_since(path.stem) >= 7):
        add("growth-analyst", t("Escrever a página da semana", "Write the weekly page"), t("Mais de 7 dias sem relatório", "Over 7 days without a report"))
    return steps


def context(state, agent):
    """Everything one agent needs from the others, in a single read."""
    if agent not in core.AGENTS:
        raise core.RuleError(t("agente desconhecido", "unknown agent"))
    cfg, conf = core.rules(), state["config"]
    mem = {m: core.read_memory(m) for m in core.MEMORY}
    mine = next((x for x in reversed(state["xrays"]) if x["self"]), None)
    pick = lambda *names: {n: mem[n] for n in names if mem[n]}
    known = [{k: p[k] for k in ("id", "name", "url", "role", "topics", "stage")} for p in state["people"]]
    finished = [q for q in state["queue"] if q["status"] in ("approved", "scheduled", "sent")]
    edits = lambda *kinds: [{"draft": q["original"], "final": q["body"]} for q in finished if q["kind"] in kinds and q["body"] != q["original"]][-5:]
    out = {"answer_in": conf.get("lang", core.DEFAULT_LANG),
           "content_lang": conf["content_lang"] if conf.get("content_lang") in core.LANGS else conf.get("lang", core.DEFAULT_LANG),
           "goal": conf.get("goal", ""), "topic": conf.get("topic", ""),
           "changes_requested": [{k: q[k] for k in ("id", "kind", "title", "body", "note", "person", "job", "section")}
                                 for q in state["queue"] if q["agent"] == agent and q["status"] == "changes"],
           "taste": bank.taste(state)["themes"] if agent in ("topic-scout", "ghostwriter", "profile-analyst") else [],
           "themes": mine["pillars"] if mine else [], "keywords": mine["keywords"] if mine else []}
    if agent == "profile-analyst":
        out.update(memory=pick("positioning", "profile", "audience", "stories", "learnings"), profile_url=conf.get("profile_url", ""),
                   imported=xray.read_import(), previous=mine, rubric=xray.rubric()["items"], posts=state["posts"][-20:],
                   references=[p for p in known if p["role"] == "reference"])
    elif agent == "topic-scout":
        out.update(memory=pick("positioning", "audience", "learnings", "profile"), fresh_days=cfg["radar_fresh_days"],
                   references=[p for p in known if p["role"] == "reference"],
                   already_there=[i["title"] for i in state["ideas"]][-40:], sites=state["sites"], discarded=bank.discarded(state), best_posts=core.report(state, 60)["posts"][:5])
    elif agent == "reference-scout":
        out.update(memory=pick("positioning", "audience", "profile", "learnings"), known=known,
                   declined=[p["headline"] or p["name"] for p in state["people"] if p["stage"] == "skipped"][-20:])
    elif agent == "ghostwriter":
        ideas = {i["id"]: i for i in state["ideas"]}
        out.update(memory=pick("positioning", "voice", "stories", "audience", "learnings", "profile"),
                   jobs=[{**j, "idea": ideas.get(j["idea"])} for j in state["jobs"] if j["status"] == "open"],
                   approved_posts=[q["body"] for q in finished if q["kind"] == "post"][-5:], your_edits=edits("post"),
                   already_covered=[j["topic"] for j in state["jobs"]][-30:],
                   rejected_ideas=bank.discarded(state),
                   ideas=bank.ranked(state), previews_wanted=[i for i in state["ideas"] if i["status"] in ("new", "saved") and i.get("wanted") and (i.get("asked") or not i.get("preview"))], results=core.report(state, 28)["posts"][:10])
    elif agent == "network-builder":
        out.update(memory=pick("positioning", "voice", "profile", "stories", "learnings"), people=to_approach(state),
                   invites_left=core.invites_left(state), invite_max_chars=cfg["invite_max_chars"],
                   banned=cfg["banned_phrases"] + cfg["invite_banned"], your_edits=edits("invite", "comment"),
                   accepted_invites=[q["body"] for q in state["queue"] if q["kind"] == "invite" and q["status"] == "sent"
                                     and core.reached(core.find(state, "people", q["person"]), "connected")][-5:])
    elif agent == "concierge":
        out.update(memory=pick("positioning", "voice", "stories", "audience", "learnings"), people=known, your_edits=edits("reply"),
                   posts=[{**p, "text": next(q["body"] for q in state["queue"] if q["id"] == p["queue"])} for p in state["posts"][-10:]])
    else:
        path = core.last_report()
        out.update(memory=pick("positioning", "learnings", "audience"), week=core.report(state, 7), month=core.report(state, 28),
                   network=state["network"][-12:], last_report=path.read_text("utf-8") if path else "",
                   xrays=[{k: x[k] for k in ("at", "score", "areas", "coverage")} for x in mine_only(state)][-4:])
    return out


def mine_only(state):
    return [x for x in state["xrays"] if x["self"]]
