"""Claude Code hooks: greet after install, show who is running, and keep the user's hand on the button."""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import core  # noqa: E402

GREETING = """The LinkedIn HQ plugin was just installed and is not set up yet.
If the user is only greeting you, asks what to do, or mentions LinkedIn, start its setup now: invoke the skill `linkedin-hq:setup`, whose first question, asked in Portuguese, is the language.
If the user came for something else, do that first and end your answer with one short line: "LinkedIn HQ: /linkedin-hq:setup para configurar / to set up." Never interrupt their work for it."""


def keep_panel():
    """Bring the panel back after a restart, for who already uses it. Never waits, never opens a window."""
    if (core.HOME / "panel.root").exists():
        subprocess.Popen([sys.executable, str(core.ROOT / "scripts" / "hq.py"), "panel"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, **({"creationflags": 0x00000208} if os.name == "nt" else {"start_new_session": True}))


def session_start(event):
    if event.get("source") in (None, "startup"):
        keep_panel()
    if event.get("source") not in (None, "startup") or core.load()["config"].get("lang"):
        return None
    # Offer three times at most, then stay quiet.
    box = Path(os.environ.get("CLAUDE_PLUGIN_DATA") or core.HOME)
    counter = box / "greetings"
    shown = int(counter.read_text()) if counter.exists() else 0
    if shown >= 3:
        return None
    core.write_file(counter, str(shown + 1))
    return {"additionalContext": GREETING}


def guard(event):
    tool, data = event.get("tool_name", ""), event.get("tool_input", {})
    if tool.startswith("mcp__"):
        return {"permissionDecision": "deny",
                "permissionDecisionReason": "LinkedIn HQ never sends messages or invitations. Queue the draft and let the user send it."}
    if (tool == "Read" and Path(data.get("file_path", "")).expanduser() == core.HOME / ".env") or re.search(r"linkedin-hq/\.env", data.get("command", "")):
        return {"permissionDecision": "deny", "permissionDecisionReason": "That file holds the user's LinkedIn token. Use `hq.py connect` to test it."}
    if tool in ("Edit", "Write"):
        if Path(data.get("file_path", "")).expanduser() == core.HOME / "state.json":
            return {"permissionDecision": "deny", "permissionDecisionReason": "Change state.json only through hq.py."}
        return None
    found = re.search(r"hq\.py[\"']?\s+(decide|sent|schedule|publish)\b(?!\s+--due)", data.get("command", ""))
    if found:
        return {"permissionDecision": "ask", "permissionDecisionReason": f"LinkedIn HQ: '{found.group(1)}' records a decision that is yours."}
    return None


def main():
    event = json.load(sys.stdin)
    name = event.get("hook_event_name", "")
    if name in ("SubagentStart", "SubagentStop"):
        agent = str(event.get("agent_type", "")).split(":")[-1]
        if agent in core.AGENTS and (core.HOME / "state.json").exists():
            with core.transaction() as state:
                core.track(state, agent, "start" if name == "SubagentStart" else "end", event.get("agent_id", ""))
        return
    out = {"SessionStart": session_start, "PreToolUse": guard}.get(name, lambda e: None)(event)
    if out:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": name, **out}}))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # a hook must never break the session
        print(f"linkedin-hq hook: {e}", file=sys.stderr)
