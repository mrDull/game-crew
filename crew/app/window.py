"""Starts the app if it isn't running and prints its private link. The Afterdark window runs this and shows the page."""
import http.client
import json
import os
import subprocess
import sys
import time
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LINK = ROOT / "data" / "link.txt"
LOG = ROOT / "data" / "app.log"
WINDOWS = os.name == "nt"


class App:
    """The running app, reached the same way the page reaches it."""
    def __init__(self, link):
        self.link, url = link, urllib.parse.urlparse(link)
        self.port = url.port
        res = self.call("GET", "/?" + url.query)
        self.cookie = (res.getheader("Set-Cookie") or "").split(";")[0]
        if res.status != 303 or not self.cookie:
            raise OSError("not ours")

    def call(self, method, path, body=None):
        con = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        con.request(method, path, body, {"Cookie": getattr(self, "cookie", ""), "X-Studio": "1"})
        res = con.getresponse()
        res.text = res.read()
        return res


def running():
    try:
        return App(LINK.read_text(encoding="utf-8").strip())
    except (OSError, ValueError, http.client.HTTPException):
        return None


def start():
    LINK.unlink(missing_ok=True)
    LOG.parent.mkdir(exist_ok=True)
    with open(LOG, "w", encoding="utf-8") as log:
        proc = subprocess.Popen([sys.executable, str(ROOT / "app" / "server.py"), "--no-browser"], cwd=ROOT, stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                                env={**os.environ, "PYTHONUTF8": "1"}, **({"creationflags": 0x08000000} if WINDOWS else {"start_new_session": True}))
    for _ in range(300):
        if LINK.exists():
            app = running()
            if app:
                return app
        if proc.poll() is not None:
            break
        time.sleep(.1)
    return None


def installed():
    try:
        return json.loads((ROOT / "data" / "installed.json").read_text(encoding="utf-8"))["version"]
    except (OSError, ValueError, KeyError):
        return ""


def main():
    app = running()
    if app and json.loads(app.call("GET", "/api/state").text).get("version") != installed():
        # Still the one from before an update. The pages are new but it isn't, so it has to go. Quitting pauses jobs, and they carry on after.
        app.call("POST", "/api/pause", "{}")
        app.call("POST", "/api/quit", "{}")
        for _ in range(100):
            if not LINK.exists():
                break
            time.sleep(.1)
        app = None
    app = app or start()
    if not app:
        last = LOG.read_text(encoding="utf-8", errors="replace").strip().splitlines()[-1:] if LOG.exists() else []
        sys.exit(last[0] if last else "The app didn't answer.")
    print("LINK " + app.link, flush=True)


if __name__ == "__main__":
    main()
