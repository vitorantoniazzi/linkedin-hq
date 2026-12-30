"""Local panel. Listens on 127.0.0.1 only and refuses requests coming from other sites."""
import contextlib
import json
import os
import re
import shlex
import shutil
import socketserver
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import core
import flow
import ideas
import listen
import publish
import xray
from core import RuleError, t


PORT = int(os.environ.get("HQ_PORT") or 4517)
SHORTCUT = Path.home() / "Applications" / "LinkedIn HQ.app"  # macOS only


def version():
    return json.loads((core.ROOT / ".claude-plugin" / "plugin.json").read_text("utf-8"))["version"]


def snapshot(state):
    people = sorted((p for p in state["people"] if p["stage"] not in ("skipped", "do_not_contact")),
                    key=lambda p: p["relevance"], reverse=True)
    spec = xray.rubric()
    return {"config": state["config"], "missing": core.missing_setup(state), "next": flow.next_steps(state),
            "people": people, "queue": state["queue"], "ideas": ideas.ranked(state), "kept": ideas.saved(state), "taste": ideas.taste(state), "sites": state["sites"], "jobs": state["jobs"],
            "xrays": state["xrays"][-6:], "rubric": spec, "report": core.report(state), "running": core.running(state),
            "last_run": {a: core.last_run(state, a) for a in core.AGENTS}, "network": state["network"][-12:],
            "linkedin": publish.connection(state), "can_publish": publish.connection(state)["status"] == "on",
            "setup": core.SETUP, "optional": core.SKIPPABLE, "apply": core.APPLY, "blocked": bool(set(core.missing_setup(state)) & set(core.REQUIRED)), "about": {m: core.read_memory(m) for m in core.MEMORY}, "demo": core.HOME.name == "demo", "home": str(core.HOME), "version": version(),
            "chat": listen.status(),
            "shortcut": "on" if SHORTCUT.exists() else "off" if sys.platform == "darwin" else ""}


def check_command(command):
    if not re.fullmatch(r"/linkedin-hq:[a-z]+( [\w./:%?=&-]{1,300}){0,20}", command, re.A):
        raise RuleError(t("comando desconhecido", "unknown command"))
    return command


def to_chat(command):
    """A button: the chat beside the panel gets it. Nobody there: say so and open nothing."""
    return {"sent": listen.click(check_command(command)), "command": command}


def open_claude(command):
    """Open a new Claude conversation with one of this plugin's commands typed in. It is not sent: the person presses Enter."""
    url = "claude://code/new?q=" + urllib.parse.quote(check_command(command), safe="")
    try:
        if os.name == "nt":
            os.startfile(url)
        else:
            subprocess.run(["open" if sys.platform == "darwin" else "xdg-open", url], check=True, capture_output=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        raise RuleError(t(f"não consegui abrir o Claude. Escreva lá: {command}", f"could not open Claude. Type there: {command}"))
    listen.forget(command)
    return {"opened": command}


class Handler(BaseHTTPRequestHandler):
    def reply(self, code, body, ctype="application/json"):
        raw = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        for k, v in (("Content-Type", ctype + "; charset=utf-8"), ("Content-Length", str(len(raw))),
                     ("Cache-Control", "no-store"), ("X-Frame-Options", "DENY"), ("X-Content-Type-Options", "nosniff")):
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(raw)

    def local(self):
        port = self.server.server_address[1]
        hosts = {f"localhost:{port}", f"127.0.0.1:{port}"}
        origin = self.headers.get("Origin")
        return self.headers.get("Host") in hosts and (origin is None or origin in {f"http://{h}" for h in hosts})

    def do_GET(self):
        if not self.local():
            return self.reply(403, {"error": "local only"})
        path = self.path.split("?")[0]
        if path == "/":
            return self.reply(200, (core.ROOT / "dashboard" / "index.html").read_bytes(), "text/html")
        if path == "/api/state":
            return self.reply(200, snapshot(core.load()))
        self.reply(404, {"error": "not found"})

    def do_POST(self):
        if not self.local() or self.headers.get("Content-Type") != "application/json":
            return self.reply(403, {"error": "local only"})
        try:
            size = int(self.headers.get("Content-Length") or 0)
            if size > 100_000:
                raise RuleError("too large")
            data = json.loads(self.rfile.read(size))
            if self.path == "/api/publish":
                return self.reply(200, publish.publish(data["id"]))
            if self.path == "/api/stop":
                self.reply(200, {"stopped": True})
                return threading.Thread(target=self.server.shutdown).start()
            if self.path == "/api/shortcut":
                return self.reply(200, make_shortcut())
            if self.path == "/api/claude":
                return self.reply(200, to_chat(data["command"]))
            if self.path == "/api/new-chat":
                return self.reply(200, open_claude(data["command"]))
            if self.path == "/api/forget":
                return self.reply(200, {"forgotten": listen.forget(data["command"]) is None})
            if self.path == "/api/connect":
                return self.reply(200, publish.connect(data.get("token", "")))
            if self.path == "/api/disconnect":
                return self.reply(200, publish.disconnect())
            with core.transaction() as state:
                if self.path == "/api/decide":
                    out = core.decide(state, data["id"], data["action"], data.get("note", ""), data.get("body"), seen=data.get("seen"))
                elif self.path == "/api/sent":
                    out = core.mark_sent(state, data["id"], data.get("url", ""))
                elif self.path == "/api/schedule":
                    out = core.schedule(state, data["id"], data["at"])
                elif self.path == "/api/drop-idea":
                    out = ideas.drop(state, data["id"], data.get("reason", "none"))
                elif self.path == "/api/edit-idea":
                    out = ideas.edit(state, data["id"], {f: str(data[f]) for f in ideas.FIELDS if f in data})
                elif self.path == "/api/keep-idea":
                    out = ideas.keep(state, data["id"], bool(data["on"]))
                elif self.path == "/api/ask-preview":
                    out = ideas.ask(state, data["id"], str(data.get("note", "")))
                elif self.path == "/api/taste":
                    out = ideas.tune(state, data["theme"], data.get("wish", "auto"), bool(data.get("add")), bool(data.get("remove")))
                elif self.path == "/api/site":
                    out = ideas.add_site(state, data["url"], theme=data.get("theme", ""))
                elif self.path == "/api/drop-site":
                    out = ideas.drop_site(state, data["id"])
                elif self.path == "/api/idea":
                    out = core.add_idea(state, data["title"], t("Ideia sua", "Your idea"), "user")
                elif self.path == "/api/stage":
                    out = core.set_stage(state, data["id"], data["stage"])
                elif self.path == "/api/skip":
                    out = core.set_config(state, {"skip": data["step"]})
                elif self.path == "/api/translate":
                    out = core.translate(state, data["id"], data["lang"])
                elif self.path == "/api/post-lang":
                    out = core.set_config(state, {"content_lang": data["lang"]})
                elif self.path == "/api/lang":
                    out = core.set_config(state, {"lang": data["lang"]})
                else:
                    raise RuleError("unknown route")
            self.reply(200, out)
        except RuleError as e:
            self.reply(400, {"error": str(e)})
        except (ValueError, KeyError, TypeError, AttributeError):
            self.reply(400, {"error": t("pedido inválido", "invalid request")})

    def log_message(self, *args):
        pass


class Server(ThreadingHTTPServer):
    def server_bind(self):
        """The standard one looks up this computer's name on the network, which can take many seconds."""
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]


def publisher():
    while True:
        with contextlib.suppress(Exception):
            publish.publish_due()
        time.sleep(30)


def serve(port):
    core.load()
    server = Server(("127.0.0.1", port), Handler)
    threading.Thread(target=publisher, daemon=True).start()
    print(f"LinkedIn HQ: http://localhost:{server.server_address[1]}  ({core.HOME})", flush=True)
    with contextlib.suppress(KeyboardInterrupt):
        server.serve_forever()


def ask(port, path, data=None):
    request = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data, {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=3) as r:
        return json.loads(r.read())


def wait_for(check, seconds=8):
    end = time.time() + seconds
    while time.time() < end:
        if check():
            return True
        time.sleep(0.1)
    return False


def running_panel(port):
    """The panel answering on this port, None if the port is free."""
    try:
        found = ask(port, "/api/state")
        if "home" in found:
            return found
    except ConnectionError:
        return None
    except (OSError, ValueError) as e:
        if isinstance(getattr(e, "reason", None), ConnectionError):
            return None
    raise RuleError(t(f"a porta {port} está ocupada por outro programa; use --port", f"port {port} is used by another program; use --port"))


def marker():
    """Says that this person uses the panel, and where the plugin lives now (the folder changes with every update)."""
    return core.HOME / "panel.root"


def make_shortcut():
    """A small app that opens the panel, even after a restart and without Claude. Can be kept in the Dock."""
    if sys.platform != "darwin":
        raise RuleError(t("o atalho só existe no macOS; guarde http://localhost:4517 nos favoritos", "the shortcut only exists on macOS; bookmark http://localhost:4517"))
    core.write_file(marker(), str(core.ROOT))
    shutil.rmtree(SHORTCUT, ignore_errors=True)
    run = SHORTCUT / "Contents" / "MacOS" / "open"
    core.write_file(run, f"""#!/bin/sh
export HQ_HOME={shlex.quote(str(core.HOME))}
exec {shlex.quote(sys.executable)} "$(cat "$HQ_HOME/panel.root")/scripts/hq.py" panel --browser
""")
    run.chmod(0o755)
    core.write_file(SHORTCUT / "Contents" / "Info.plist", """<?xml version="1.0" encoding="UTF-8"?>
<plist version="1.0"><dict><key>CFBundleName</key><string>LinkedIn HQ</string><key>CFBundleIdentifier</key><string>local.linkedin-hq.panel</string>
<key>CFBundleExecutable</key><string>open</string><key>CFBundlePackageType</key><string>APPL</string><key>LSUIElement</key><true/></dict></plist>
""")
    return {"shortcut": str(SHORTCUT)}


def stop_panel(port):
    if port == PORT:
        marker().unlink(missing_ok=True)
        listen.hang_up()
    if not running_panel(port):
        return {"status": "off"}
    ask(port, "/api/stop", b"{}")
    wait_for(lambda: running_panel(port) is None)
    return {"status": "off"}


def open_panel(port, browser=False):
    """Leave the panel running on its own, so it outlives the conversation that opened it."""
    out = start_panel(port)
    if port == PORT:
        core.write_file(marker(), str(core.ROOT))
    if browser:
        webbrowser.open(out["url"])
    return out


def start_panel(port):
    url, found = f"http://localhost:{port}", running_panel(port)
    if found and found["home"] == str(core.HOME) and found["version"] == version():
        return {"url": url, "status": "already open"}
    if found and found["home"] != str(core.HOME):
        raise RuleError(t(f"já há outro painel na porta {port}; use --port", f"another panel is on port {port}; use --port"))
    if found:  # another version of the plugin
        ask(port, "/api/stop", b"{}")
        wait_for(lambda: running_panel(port) is None)
    detached = {"creationflags": 0x00000208} if os.name == "nt" else {"start_new_session": True}
    child = subprocess.Popen([sys.executable, str(core.ROOT / "scripts" / "hq.py"), "serve", "--port", str(port)], stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=str(core.ROOT.anchor), **detached)
    child.returncode = 0  # it is meant to outlive us; do not warn about it

    def ready():
        with contextlib.suppress(RuleError):  # still starting
            return running_panel(port)

    if not wait_for(ready):
        raise RuleError(t("o painel não abriu", "the panel did not open"))
    return {"url": url, "status": "opened"}
