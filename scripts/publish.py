"""Optional: publish the person's own approved posts through LinkedIn's official API.

Off until LINKEDIN_ACCESS_TOKEN exists (environment or ~/linkedin-hq/.env). Posts only:
there is no code here for messages, invitations, comments or reactions.
"""
import hashlib
import json
import os
import re
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta

import core
from core import RuleError, t

API = "https://api.linkedin.com/v2"
TOKEN_DAYS = 60  # what LinkedIn documents today; the real end is known only when it refuses
RENEW_BEFORE = 7


def token():
    if os.environ.get("LINKEDIN_ACCESS_TOKEN"):
        return os.environ["LINKEDIN_ACCESS_TOKEN"].strip()
    path = core.HOME / ".env"
    if path.exists():
        for line in path.read_text("utf-8").splitlines():
            key, _, value = line.partition("=")
            if key.strip() == "LINKEDIN_ACCESS_TOKEN":
                return value.strip().strip("\"'")
    return ""


def call(path, key, body=None):
    request = urllib.request.Request(API + path, None if body is None else json.dumps(body).encode(), {
        "Authorization": "Bearer " + key, "Content-Type": "application/json", "X-Restli-Protocol-Version": "2.0.0"})
    with urllib.request.urlopen(request, timeout=30) as r:
        return r.headers, json.loads(r.read() or b"{}")


def send(text, key):
    author = "urn:li:person:" + call("/userinfo", key)[1]["sub"]
    headers, _ = call("/ugcPosts", key, {
        "author": author, "lifecycleState": "PUBLISHED",
        "specificContent": {"com.linkedin.ugc.ShareContent": {
            "shareCommentary": {"text": text}, "shareMediaCategory": "NONE"}},
        "visibility": {"com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"}})
    urn = headers.get("X-RestLi-Id")
    return f"https://www.linkedin.com/feed/update/{urn}/" if urn else ""


def mark(key):
    """Recognise a token without storing it in the state."""
    return hashlib.sha256(key.encode()).hexdigest()[:12]


def save_token(key):
    path = core.HOME / ".env"
    lines = path.read_text("utf-8").splitlines() if path.exists() else []
    lines = [x for x in lines if x.partition("=")[0].strip() != "LINKEDIN_ACCESS_TOKEN"]
    if key:
        lines.append("LINKEDIN_ACCESS_TOKEN=" + key)
    core.write_file(path, "".join(x + "\n" for x in lines))
    os.chmod(path, 0o600)


def clean(text):
    """What people really paste: line breaks, quotes, the word Bearer, invisible characters."""
    text = re.sub(r"[\s\u200b-\u200d\u2060\ufeff\"'“”]+", " ", text).strip()
    return re.sub(r"^bearer ", "", text, flags=re.I).replace(" ", "")


def connect(new=""):
    """Test a token and remember why it was refused, so the panel can keep showing the reason."""
    try:
        return check(clean(new))
    except RuleError as e:
        with core.transaction() as state:
            state["linkedin"] = {**state["linkedin"], "error": {"at": core.now().isoformat(timespec="minutes"), "text": str(e)}}
        raise


def check(new):
    """Ask LinkedIn whose token this is. Keep it only if LinkedIn accepts it."""
    key = new or token()
    if not key:
        raise RuleError(t("falta o token do LinkedIn", "the LinkedIn token is missing"))
    if key.startswith("WPL_") or len(key) < 60:
        raise RuleError(t(f"isso tem {len(key)} caracteres e parece o Client ID ou o Client Secret do app. O token é bem maior: use o botão Copy token, no gerador de token",
                          f"this has {len(key)} characters and looks like the app's Client ID or Client Secret. The token is much longer: use the Copy token button in the token generator"))
    if not re.fullmatch(r"[\w.~+/=-]{60,4000}", key, re.A):
        raise RuleError(t("isso não parece um token do LinkedIn. Copie de novo com o botão Copy token", "that does not look like a LinkedIn token. Copy it again with the Copy token button"))
    try:
        who = call("/userinfo", key)[1]
    except urllib.error.HTTPError as e:
        if e.code == 401:
            raise RuleError(t("o LinkedIn não aceitou o token: ele veio incompleto, foi revogado ou venceu. Gere outro e copie com o botão Copy token", "LinkedIn refused the token: it is incomplete, revoked or expired. Generate another and use the Copy token button"))
        if e.code == 403:
            raise RuleError(t("o token não tem todos os escopos necessários. Em Permissions, precisam aparecer openid, profile e w_member_social; o que mais costuma faltar é openid. Gere outro com os três marcados",
                              "the token does not have every scope it needs. Under Permissions, openid, profile and w_member_social must all appear; openid is the one most often missing. Generate another with the three ticked"))
        raise RuleError(t(f"o LinkedIn respondeu com erro {e.code}; tente mais tarde", f"LinkedIn answered with error {e.code}; try later"))
    except (OSError, ValueError):
        raise RuleError(t("não consegui falar com o LinkedIn; confira a internet", "could not reach LinkedIn; check your connection"))
    if new:
        save_token(key)
    with core.transaction() as state:
        old = state["linkedin"]
        since = old["since"] if old.get("mark") == mark(key) else date.today().isoformat()
        state["linkedin"] = {"mark": mark(key), "name": who.get("name", ""), "since": since, "posted": old.get("posted", "")}
        core.mark_setup(state, "linkedin")
        return connection(state)


def disconnect():
    save_token("")
    with core.transaction() as state:
        state["linkedin"] = {}
        return connection(state)


def connection(state):
    out, error = status(state), state["linkedin"].get("error")
    return {**out, "error": error} if error else out


def status(state):
    """off: no token. unchecked: a token nobody tested. on. expired: refused or too old."""
    key, info = token(), state["linkedin"]
    if not key:
        return {"status": "off"}
    if info.get("mark") != mark(key):
        return {"status": "unchecked"}
    ends = date.fromisoformat(info["since"]) + timedelta(days=TOKEN_DAYS)
    left = (ends - date.today()).days
    return {"status": "expired" if info.get("refused") or left <= 0 else "on", "name": info["name"], "since": info["since"],
            "until": ends.isoformat(), "renew": left <= RENEW_BEFORE, "posted": info["posted"]}


def reason(code):
    if code == 401:
        return t("o token venceu; conecte de novo", "the token expired; connect again")
    if code == 403:
        return t("falta a permissão w_member_social (produto Share on LinkedIn)", "the w_member_social permission is missing (Share on LinkedIn product)")
    return t(f"erro {code}", f"error {code}")


def publish(id_, due_only=False):
    """Claim the item before calling LinkedIn, so two processes can never post it twice."""
    key = token()
    if not key:
        raise RuleError(t("publicação automática desligada: falta LINKEDIN_ACCESS_TOKEN", "automatic publishing is off: LINKEDIN_ACCESS_TOKEN is missing"))
    with core.transaction() as state:
        item = core.find(state, "queue", id_)
        if item["kind"] != "post" or item["status"] not in (("scheduled",) if due_only else ("approved", "scheduled")):
            raise RuleError(t("só post aprovado pode ser publicado", "only an approved post can be published"))
        if due_only and datetime.fromisoformat(item["scheduled_for"]) > core.now():
            raise RuleError(t("ainda não é a hora", "it is not time yet"))
        item["status"], text = "sending", item["body"]
    try:
        url = send(text, key)
    except Exception as e:  # any failure must release the claim and tell the person
        refused = isinstance(e, urllib.error.HTTPError) and e.code < 500
        with core.transaction() as state:
            item = core.find(state, "queue", id_)
            item["status"] = "approved"
            item.pop("scheduled_for", None)
            if refused and e.code == 401 and state["linkedin"].get("mark") == mark(key):
                state["linkedin"]["refused"] = True
            item["note"] = (t(f"O LinkedIn recusou: {reason(e.code)}. Nada foi publicado.", f"LinkedIn refused it: {reason(e.code)}. Nothing was published.")
                            if refused else t("Sem confirmação do LinkedIn. Confira no seu perfil antes de tentar de novo.",
                                              "LinkedIn did not confirm. Check your profile before trying again."))
        raise RuleError(item["note"])
    with core.transaction() as state:
        if state["linkedin"].get("mark") == mark(key):
            state["linkedin"]["posted"] = core.stamp()
        return core.mark_sent(state, id_, url)


def publish_due():
    out = {"published": [], "failed": []}
    if not token():
        return out
    for q in core.load()["queue"]:
        if q["status"] == "scheduled" and datetime.fromisoformat(q["scheduled_for"]) <= core.now():
            try:
                out["published"].append(publish(q["id"], due_only=True)["id"])
            except RuleError as e:
                out["failed"].append({"id": q["id"], "why": str(e)})
    return out
