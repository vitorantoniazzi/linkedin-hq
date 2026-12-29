"""Clicks from the panel, handed to the chat beside it.

The chat leaves `hq.py listen` running in the background. A click ends it, which wakes the chat, and the chat starts it again.
Everything is in files, so nothing is lost when the panel restarts or changes version."""
import contextlib
import json
import os
import subprocess
import time
import uuid

import core
from core import t

ALIVE = 10     # seconds without a sign of life before a listening chat counts as gone
HANDOVER = 90  # after a delivery, the chat needs a moment to listen again
REPEAT = 20    # the same button again within this time is one click
EXPIRES = 1800 # an old click must not surprise anyone


@contextlib.contextmanager
def desk():
    core.HOME.mkdir(parents=True, exist_ok=True)
    with core.file_lock(core.HOME / ".listen.lock"):
        data = read()
        before = json.dumps(data)
        yield data
        if json.dumps(data) != before:
            core.write_file(core.HOME / "listen.json", json.dumps(data, ensure_ascii=False))


def read():
    data = {"chat": "", "seen": 0, "state": "off", "clicks": [], "last": {}}
    with contextlib.suppress(OSError, ValueError):
        data.update(json.loads((core.HOME / "listen.json").read_text("utf-8")))
    data["clicks"] = [c for c in data["clicks"] if time.time() - c["at"] < EXPIRES]
    return data


def heard(data):
    limit = {"on": ALIVE, "handover": HANDOVER}.get(data["state"], 0)
    return time.time() - data["seen"] < limit


def status():
    data = read()
    return {"listening": heard(data), "waiting": [c["command"] for c in data["clicks"]]}


def click(command):
    """True: the chat has it, or gets it as soon as it listens again. False: nobody is there."""
    with desk() as data:
        if not heard(data):
            return False
        now, last = time.time(), data["last"]
        if any(c["command"] == command for c in data["clicks"]) or (last.get("command") == command and now - last["at"] < REPEAT):
            return True
        data["clicks"].append({"command": command, "at": now})
        data["last"] = {"command": command, "at": now}
        return True


def forget(command):
    with desk() as data:
        data["clicks"] = [c for c in data["clicks"] if c["command"] != command]


def hang_up():
    with desk() as data:
        data.update(chat="", state="off")


def owners():
    """The programs above this one. When the chat ends, one of them goes, and so must this."""
    out, pid = [], os.getppid()
    while os.name != "nt" and pid > 1 and len(out) < 3:
        out.append(pid)
        found = subprocess.run(["ps", "-o", "ppid=", "-p", str(pid)], capture_output=True, text=True).stdout.strip()
        pid = int(found) if found.isdigit() else 0
    return out


def alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        pass
    return True


def wait(pause=0.5):
    me, above, beat = uuid.uuid4().hex, owners(), 0
    with desk() as data:
        data.update(chat=me, seen=time.time(), state="on")
    while True:
        with desk() as data:
            if data["chat"] != me:
                return {"stopped": "Another chat listens to the panel now, or the panel was turned off.",
                        "do_now": "Nothing. Do not listen again and do not mention it, unless the person asks."}
            if not all(map(alive, above)):
                data.update(state="off")
                return None
            if data["clicks"]:
                commands = [c["command"] for c in data["clicks"]]
                data.update(clicks=[], state="handover", seen=time.time())
                return {"clicked": commands, "do_now": instructions()}
            if time.time() - beat > 2:
                beat = data["seen"] = time.time()
        time.sleep(pause)


def newest():
    """The plugin's folder changes with every update; the panel notes the current one."""
    with contextlib.suppress(OSError):
        root = (core.HOME / "panel.root").read_text("utf-8").strip()
        if root and os.path.exists(os.path.join(root, "scripts", "listen.py")):
            return root
    return core.ROOT


def instructions():
    return (f"The person clicked this in the LinkedIn HQ panel. FIRST listen again, so the next click is not lost: python3 \"{newest()}/scripts/hq.py\" listen "
            "(Bash, run_in_background true, nothing else in the call). THEN do each command, in order, in this conversation: use the skill it names with the words after it. "
            "A click is not a typed message: anything that changes LinkedIn (`xray apply`) or records a decision needs a clear yes, asked here first, naming the items.")
