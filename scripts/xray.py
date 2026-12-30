"""Profile x-ray: import LinkedIn's own data export and turn graded evidence into a score."""
import csv
import io
import json
import re
import zipfile
from datetime import date, timedelta
from pathlib import Path

import core
from core import RuleError, t

# Only these files and columns are read. Messages, contacts, address and birth date are never opened or kept.
EXPORT = {
    "profile": ("profile.csv", ("Headline", "Summary", "Industry", "Geo Location", "Websites")),
    "positions": ("positions.csv", ("Company Name", "Title", "Description", "Started On", "Finished On")),
    "skills": ("skills.csv", ("Name",)),
    "recommendations": ("recommendations_received.csv", ("Company", "Job Title", "Text", "Creation Date", "Status")),
    "posts": ("shares.csv", ("Date", "ShareLink", "ShareCommentary", "MediaUrl", "SharedUrl")),
}
MAX_FILE = 30_000_000


def rubric():
    return json.loads((core.ROOT / "config" / "xray-rubric.json").read_text("utf-8"))


def _open_export(source):
    """Yield (lowercase file name, text) for the allowed files of a zip or folder."""
    wanted = {name for name, _ in EXPORT.values()}
    path = Path(source).expanduser()
    if path.is_dir():
        for f in path.rglob("*.csv"):
            if f.name.lower() in wanted and f.stat().st_size <= MAX_FILE:
                yield f.name.lower(), f.read_bytes().decode("utf-8-sig", "replace")
    elif path.is_file() and zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as z:
            for info in z.infolist():
                name = info.filename.rsplit("/", 1)[-1].lower()
                if name in wanted and info.file_size <= MAX_FILE:
                    yield name, z.read(info).decode("utf-8-sig", "replace")
    else:
        raise RuleError(t("aponte para o .zip do LinkedIn ou a pasta extraída", "point to the LinkedIn .zip or its folder"))


def post_stats(posts, today=None):
    today = today or date.today()
    days = sorted({date.fromisoformat(p["Date"][:10]) for p in posts if re.match(r"\d{4}-\d\d-\d\d", p.get("Date", ""))})
    recent = [d for d in days if d >= today - timedelta(days=90)]
    edges = [today - timedelta(days=90)] + recent + [today]
    own = [p for p in posts if p.get("ShareCommentary", "").strip()]
    lengths = sorted(len(p["ShareCommentary"]) for p in own)
    return {"total": len(posts), "with_own_text": len(own), "days_posted_last_90": len(recent),
            "longest_gap_days_last_90": max((b - a).days for a, b in zip(edges, edges[1:])),
            "last_post": days[-1].isoformat() if days else None,
            "median_length": lengths[len(lengths) // 2] if lengths else 0}


def import_export(source):
    raw, out = dict(_open_export(source)), {"imported_at": core.stamp()}
    for key, (name, columns) in EXPORT.items():
        rows = csv.DictReader(io.StringIO(raw.get(name, "")))
        out[key] = [{c: (row.get(c) or "").replace('"\n"', "\n").strip() for c in columns if row.get(c)} for row in rows]
    if not any(out[k] for k in EXPORT):
        raise RuleError(t("não achei os arquivos do LinkedIn aí dentro", "no LinkedIn files found in there"))
    out["post_stats"] = post_stats(out["posts"])
    out["posts"] = sorted(out["posts"], key=lambda p: p.get("Date", ""), reverse=True)[:60]
    core.write_file(core.HOME / "profile-export.json", json.dumps(out, ensure_ascii=False, indent=1))
    return {k: len(out[k]) for k in EXPORT} | {"post_stats": out["post_stats"]}


def read_import():
    path = core.HOME / "profile-export.json"
    return json.loads(path.read_text("utf-8")) if path.exists() else None


def grade(items):
    """Score only what was seen. Unseen items lower coverage, never the score."""
    spec = rubric()
    areas = {a: {"got": 0.0, "of": 0} for a in spec["areas"]}
    fixes = []
    for id_, info in spec["items"].items():
        entry = items.get(id_) or {}
        value = entry.get("score")
        if value is None:
            continue
        area = areas[info["area"]]
        area["of"] += info["points"]
        area["got"] += info["points"] * value / 4
        lost = info["points"] * (1 - value / 4)
        if lost:
            fixes.append({"item": id_, "fix": entry["fix"], "gain": round(lost, 1), "effort": entry.get("effort", 2),
                          "rank": lost / entry.get("effort", 2)})
    seen = sum(a["of"] for a in areas.values())
    if not seen:
        raise RuleError(t("nada foi avaliado", "nothing was graded"))
    fixes.sort(key=lambda f: f["rank"], reverse=True)
    return {"score": round(100 * sum(a["got"] for a in areas.values()) / seen), "coverage": seen,
            "areas": {k: round(100 * a["got"] / a["of"]) if a["of"] else None for k, a in areas.items()},
            "top_fixes": fixes[:5]}


def save(state, data):
    spec = rubric()["items"]
    items = data.get("items")
    if not isinstance(items, dict) or set(items) - set(spec):
        raise RuleError(t("itens fora do critério: ", "items not in the rubric: ") + ", ".join(sorted(set(items or {}) - set(spec))))
    for id_, entry in items.items():
        value = entry.get("score")
        if value is None:
            continue
        if value not in (0, 1, 2, 3, 4) or entry.get("effort", 2) not in (1, 2, 3):
            raise RuleError(t(f"{id_}: nota de 0 a 4 e esforço de 1 a 3", f"{id_}: score 0 to 4 and effort 1 to 3"))
        if not str(entry.get("evidence", "")).strip():
            raise RuleError(t(f"{id_}: nota sem evidência", f"{id_}: score without evidence"))
        if value < 4 and not str(entry.get("fix", "")).strip():
            raise RuleError(t(f"{id_}: diga como melhorar", f"{id_}: say how to improve"))
    url = core.check_url(data.get("url", ""))
    mine = bool(data.get("self"))
    record = {"id": core.next_id(state, "X"), "at": core.stamp(), "name": str(data.get("name", "")), "url": url, "self": mine,
              "summary": str(data.get("summary", "")), "items": items, "keywords": list(data.get("keywords", []))[:12],
              "pillars": list(data.get("pillars", []))[:4], "plan30": list(data.get("plan30", []))[:8],
              "benchmark": str(data.get("benchmark", "")), "rewrites": list(data.get("rewrites", [])), **grade(items)}
    before = next((x for x in reversed(state["xrays"]) if core.norm_url(x["url"]) == core.norm_url(url)), None)
    if before:
        # Compare like with like: only items graded both times.
        both = [i for i in items if items[i].get("score") is not None and (before["items"].get(i) or {}).get("score") is not None]
        if both:
            record["delta"] = grade({i: items[i] for i in both})["score"] - grade({i: before["items"][i] for i in both})["score"]
    state["xrays"].append(record)
    made = {"queue": [], "ideas": [], "skipped": []}
    if mine:
        for r in record["rewrites"]:
            made["queue"].append(core.enqueue(state, "profile", "profile-analyst", r["title"], r["after"], r["why"],
                                              url=url, section=r.get("section", ""), before=r.get("before", ""), options=r.get("options", []))["id"])
        for p in record["pillars"]:
            for idea in p.get("ideas", []):
                try:
                    made["ideas"].append(core.add_idea(state, idea, p.get("why") or p["name"], "profile-analyst", pillar=p["name"])["id"])
                except RuleError as e:
                    made["skipped"].append(str(e))
    return {k: record[k] for k in ("id", "score", "coverage", "areas", "top_fixes")} | {"delta": record.get("delta"), **made}
