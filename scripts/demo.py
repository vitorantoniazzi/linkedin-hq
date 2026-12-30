"""Fill a demo HQ with fictional people, through the real rules. Usage: demo.py [pt|en]"""
import os
import shutil
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

HOME = Path(tempfile.gettempdir()) / "linkedin-hq" / "demo"
os.environ["HQ_HOME"] = str(HOME)
sys.path.insert(0, str(Path(__file__).resolve().parent))
import core  # noqa: E402
import xray  # noqa: E402
from core import t  # noqa: E402

LANG = sys.argv[1] if len(sys.argv) > 1 else "pt"
U = "https://example.com/demo/"


def day(n):
    return (date.today() - timedelta(days=n)).isoformat()


def person(s, name, headline, role, relevance, why, topics, post=""):
    return core.add_person(s, name, U + name.split()[0].lower(), role, why, U + "proof", headline, topics, relevance, post)["id"]


def post(s, title, body, idea=""):
    job = core.add_job(s, LANG, t("diretores de dados", "data directors"), t("direto", "direct"), t("autoridade", "authority"), title, idea)
    return core.enqueue(s, "post", "ghostwriter", title, body, t("História real, no tema que você quer dominar", "A real story, on the topic you want to own"), job=job["id"])


def build(s):
    core.set_config(s, {"lang": LANG})  # first, so the texts below come in this language
    core.set_config(s, {"content_lang": LANG, "name": "Demo", "profile_url": U + "me",
                        "goal": t("autoridade", "authority"), "topic": t("adoção de IA", "AI adoption")})
    for name, text in {
        "profile": t("- Título: Líder de produtos de dados\n- 4.300 seguidores\n\n## Experiência\n- Dez anos em dados e varejo\n\n## Posts recentes\n| Assunto | Impressões |\n|---|---|\n| O piloto que ninguém usou | 5.200 |\n| Dados com dono | 3.100 |\n| Como priorizo pedidos | 1.400 |",
                     "- Headline: Data product leader\n- 4,300 followers\n\n## Experience\n- Ten years in data and retail\n\n## Recent posts\n| Subject | Impressions |\n|---|---|\n| The pilot nobody used | 5,200 |\n| Data with an owner | 3,100 |\n| How I prioritise requests | 1,400 |"),
        "positioning": t("**Frase:** Ajudo diretores de dados a levar a IA do piloto para a rotina, começando por quem vai usar.", "**Sentence:** I help data directors take AI from pilot to routine, starting with the people who will use it."),
        "audience": t("- Diretores de dados: querem provar valor\n- Líderes de produto: precisam de adoção\n- Analistas seniores: vão liderar a mudança", "- Data directors: want to prove value\n- Product leaders: need adoption\n- Senior analysts: will lead the change"),
        "voice": t("- Ritmo: frases curtas, primeira pessoa\n- Aberturas: uma cena real\n- Nunca usar: promessas e jargão", "- Rhythm: short sentences, first person\n- Openings: a real scene\n- Never use: promises and jargon"),
        "stories": t("## O piloto que ninguém abriu\nTrês meses de trabalho.\n## A reunião que mudou o projeto\nO cliente falou primeiro.", "## The pilot nobody opened\nThree months of work.\n## The meeting that changed the project\nThe client spoke first.")}.items():
        core.save_memory(s, name, text)
    core.mark_setup(s, "linkedin")
    core.mark_setup(s, "automations")

    def graded(shift):
        base = {"headline_keywords": 1, "body_keywords": 2, "skills": 2, "url_location": 4, "topic_focus": 2, "rhythm": 1, "craft": 3,
                "conversation": 2, "clarity": 2, "difference": 3, "consistency": 2, "photo": 3, "banner": 0, "opening": 1, "results": 2, "featured": 0}
        fix = {"headline_keywords": t("Pôr 'adoção de IA' no começo do título", "Put 'AI adoption' at the start of the headline"),
               "banner": t("Trocar a capa padrão por uma frase de posicionamento", "Replace the default banner with one line of positioning"),
               "opening": t("Abrir o Sobre com o problema de quem lê", "Open About with the reader's problem"),
               "rhythm": t("Dois posts por semana, em dias fixos", "Two posts a week, on fixed days"),
               "featured": t("Fixar o post do piloto e um caso", "Pin the pilot post and a case study")}
        return {k: {"score": min(4, v + (shift if k in fix else 0)), "evidence": t("visto no perfil de demonstração", "seen on the demo profile"),
                    "fix": fix.get(k, t("Detalhar com um caso", "Add a concrete case")), "effort": 1 if k in ("headline_keywords", "banner", "opening", "featured") else 2}
                for k, v in base.items()} | {"recommendations": {"score": None}}

    common = {"name": "Demo", "url": U + "me", "self": True, "keywords": [t("adoção de IA", "AI adoption"), t("governança de dados", "data governance"), "analytics"]}
    xray.save(s, {**common, "items": graded(0)})
    s["xrays"][0]["at"] = day(29) + "T09:00:00"
    xray.save(s, {**common, "items": graded(1),
                  "summary": t("O perfil diz o cargo, mas não o problema que você resolve. Comece pelo título.", "The profile states the job, not the problem you solve. Start with the headline."),
                  "pillars": [{"name": t("Depois do piloto", "After the pilot"), "why": t("Você viveu isso e poucos contam", "You lived it and few people tell it"),
                               "ideas": [t("A métrica que parei de mostrar para a diretoria", "The metric I stopped showing the board")]},
                              {"name": t("Dados com dono", "Data with an owner"), "why": t("Pergunta que sempre volta nos seus comentários", "A question that keeps coming back in your comments"),
                               "ideas": [t("Três definições de venda na mesma empresa", "Three definitions of a sale in one company")]}],
                  "rewrites": [{"section": "headline", "title": t("Título do perfil", "Headline"), "before": t("Gerente de Produto", "Product Manager"),
                                "after": t("Gerente de Produto na Acme | Adoção de IA e governança de dados | 12 lojas em produção", "Product Manager at Acme | AI adoption and data governance | 12 stores live"),
                                "options": [t("Gerente de Produto | IA que passa do piloto em bancos e varejo", "Product Manager | AI that survives the pilot in banks and retail"),
                                            t("Gerente de Produto na Acme | Dados e IA para varejo", "Product Manager at Acme | Data and AI for retail")],
                                "why": t("Hoje quem busca o seu tema não encontra você", "People searching for your topic cannot find you today")}],
                  "plan30": [t("Semana 1: título, capa e Sobre", "Week 1: headline, banner and About"), t("Semanas 2 a 4: dois posts por semana nos temas", "Weeks 2 to 4: two posts a week on the themes")]})

    first = post(s, t("O piloto que ninguém usou", "The pilot nobody used"),
                 t("Entregamos o piloto no prazo. Três meses depois, ninguém usava.", "We shipped the pilot on time. Three months later, nobody was using it."))
    core.decide(s, first["id"], "approve")
    core.mark_sent(s, first["id"], U + "post")
    p1 = s["posts"][0]
    p1["date"] = day(5)
    core.update_post(s, p1["id"], True, impressions=4210, reactions=63, comments=18)

    s["network"] = [{"date": day(28), "connections": 812, "followers": 1040}, {"date": day(14), "connections": 826, "followers": 1077},
                    {"date": day(1), "connections": 851, "followers": 1132}]
    ana = person(s, "Ana Demo", t("Pesquisadora de adoção de IA", "AI adoption researcher"), "reference", 5,
                 t("Publicou o estudo que todo mundo cita sobre pilotos parados", "Published the study everyone quotes on stalled pilots"), t("adoção de IA", "AI adoption"))
    bruno = person(s, "Bruno Demo", t("Head de Analytics no Varejo Demo", "Head of Analytics at Demo Retail"), "peer", 4,
                   t("Escreve sobre definição de métricas, com casos próprios", "Writes about metric definitions, with first-hand cases"), t("governança de dados", "data governance"))
    carla = person(s, "Carla Demo", t("Diretora de Dados na Seguros Demo", "Data Director at Demo Insurance"), "peer", 5,
                   t("Fez um contraponto forte no seu post do piloto", "Made a strong counterpoint on your pilot post"), t("adoção de IA", "AI adoption"), p1["id"])
    person(s, "Diego Demo", t("Autor e professor de gestão de dados", "Author and data management professor"), "reference", 4,
           t("Palestrante frequente nos eventos da área", "A regular speaker at the field's events"), t("governança de dados", "data governance"))

    hello = core.enqueue(s, "invite", "network-builder", "Carla", t("Carla, seu contraponto no post do piloto me fez rever um critério. Quero acompanhar o que você escreve sobre adoção.",
                         "Carla, your counterpoint on the pilot post made me rethink a criterion. I want to follow what you write on adoption."), "demo", person=carla)
    core.decide(s, hello["id"], "approve")
    core.mark_sent(s, hello["id"])
    core.set_stage(s, carla, "connected")

    core.enqueue(s, "reply", "concierge", t("Carla perguntou como medir adoção", "Carla asked how to measure adoption"),
                 t("Carla, antes de qualquer painel a gente conta quantas decisões mudaram por causa da ferramenta. Aí vocês medem uso ou decisão?",
                   "Carla, before any dashboard we count how many decisions changed because of the tool. Do you measure usage or decisions over there?"),
                 t("Pergunta direta no seu post, de alguém que você quer por perto", "A direct question on your post, from someone you want close"), person=carla, url=U + "comment", hot=True)
    core.enqueue(s, "comment", "network-builder", t("Comentário no estudo da Ana", "Comment on Ana's study"),
                 t("O dado sobre pilotos parados bate com o que vi em 2024. Acrescento um fator: ninguém tinha definido qual decisão o modelo mudaria. O estudo chegou a separar os casos com e sem dono da decisão?",
                   "The figure on stalled pilots matches what I saw in 2024. One factor to add: nobody had defined which decision the model would change. Did the study split cases with and without a decision owner?"),
                 t("É a referência do seu tema; comentar antes de convidar", "The reference on your topic; comment before inviting"), person=ana, url=U + "study")
    core.enqueue(s, "invite", "network-builder", t("Convite para Bruno", "Invitation to Bruno"),
                 t("Bruno, seu texto sobre as três definições de venda descreve o que vivi num projeto. Também trabalho com isso e gosto de como você explica.",
                   "Bruno, your piece on three definitions of a sale describes a project I lived through. I work on the same problem and like how you explain it."),
                 t("Trabalha nas mesmas questões que você", "Works on the same questions as you"), person=bruno)
    core.add_idea(s, t("Novo estudo: metade dos pilotos de IA para antes do uso", "New study: half of AI pilots stop before anyone uses them"),
                  t("Saiu esta semana e já divide opiniões na área", "Out this week and already dividing the field"), "topic-scout",
                  t("O problema não é o modelo, é a decisão sem dono", "The model is not the problem; the decision has no owner"), t("Depois do piloto", "After the pilot"), U + "study", day(2))
    core.add_idea(s, t("Regra nova de IA: o que muda para quem tem piloto rodando", "New AI rule: what changes if you have a pilot running"),
                  t("Publicada há 4 dias, com pouca explicação prática", "Published 4 days ago, with little practical guidance"), "topic-scout", "", t("Dados com dono", "Data with an owner"), U + "rule", day(4))
    idea = core.add_idea(s, t("Pergunte quem vai parar de fazer o quê", "Ask who will stop doing what"), t("Duas pessoas perguntaram isso nos comentários", "Two people asked this in the comments"), "concierge")
    post(s, idea["title"], t("Todo projeto de IA promete ganhar tempo.\n\nQuase nenhum diz quem vai parar de fazer o quê.\n\nHoje essa é a minha primeira pergunta numa reunião de escopo. Se ninguém sabe responder, o projeto ainda não começou.\n\nQual foi a última tarefa que sumiu de verdade no seu time?",
                             "Every AI project promises to save time.\n\nAlmost none says who will stop doing what.\n\nThat is now my first question in a scoping meeting. If nobody can answer, the project has not started yet.\n\nWhat was the last task that truly disappeared from your team?"), idea["id"])
    core.add_idea(s, t("O contraponto da Carla estava certo", "Carla's counterpoint was right"), t("O post do piloto trouxe 18 comentários, o recorde do mês", "The pilot post brought 18 comments, this month's record"), "growth-analyst")
    import ideas
    ideas.add_site(s, "https://example.com/news", t("Notícias de Exemplo", "Example News"), t("Depois do piloto", "After the pilot"))
    study = next(i["id"] for i in s["ideas"] if i["source"] == "topic-scout")
    ideas.edit(s, study, {"notes": t("Contar a reunião em que ninguém sabia de quem era a decisão", "Tell the meeting where nobody knew whose decision it was")})
    ideas.preview(s, study, {"lang": LANG, "opening": t("Metade dos pilotos de IA para antes de alguém usar. Vi isso acontecer, e o modelo funcionava.", "Half of AI pilots stop before anyone uses them. I watched it happen, and the model worked."),
                             "angle": t("O problema não é o modelo, é a decisão sem dono", "The model is not the problem; the decision has no owner"),
                             "points": [t("O que o estudo encontrou, com o link", "What the study found, with the link"), t("A reunião em que ninguém sabia de quem era a decisão", "The meeting where nobody knew whose decision it was"), t("A pergunta a fazer antes do próximo piloto", "The question to ask before the next pilot")]})
    core.track(s, "concierge", "start", "demo")


if __name__ == "__main__":
    core.check_lang(LANG)
    shutil.rmtree(HOME, ignore_errors=True)
    with core.transaction() as state:
        build(state)
    if "--no-serve" not in sys.argv:
        import panel
        panel.serve(4518)
