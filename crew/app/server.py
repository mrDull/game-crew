"""The studio app. Runs on this computer only and drives Claude Code, ChatGPT or Gemini.

  python app/server.py

Uses your own login in each company's own program. No installs needed besides one of those and Python 3.9+.
"""
import json
import mimetypes
import os
import re
import secrets
import shutil
import subprocess
import sys
import threading
import time
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import builds
import desk
import engines
import peek
import studio
from crew import Crew
from store import APP, DATA, PICTURES, ROOT, UserError, load
from window import installed

for kind, end in (("audio/ogg", ".ogg"), ("audio/flac", ".flac"), ("audio/wav", ".wav"), ("image/webp", ".webp")):  # Windows doesn't always know these
    mimetypes.add_type(kind, end)
VERSION = installed()  # what this copy started as, even if the files change under it
PORT = int(os.environ.get("STUDIO_PORT", "4747"))
LINK = DATA / "link.txt"
TOKEN = secrets.token_urlsafe(24)
VIEWABLE = PICTURES | {".mp4", ".mov", ".webm"}
VIDEO = {".mp4", ".mov", ".webm", ".mkv"}
MODELS = {".fbx", ".glb"}
SHOTS = DATA / "shots"
SHOT = re.compile(r"[0-9a-f]{16}\.(png|jpg|webp|gif|mp4|mov|webm)")
FILMS = (".mp4", ".mov", ".webm")
OLD = re.compile(r"[0-9a-f]{16}\.(png|jpg|jpeg|webp)")
STATIC = {**{f"/{f.name}": "text/javascript; charset=utf-8" for f in APP.glob("*.js")}, "/app.css": "text/css; charset=utf-8",
          **{f"/free/{f.name}": "image/webp" for f in (APP / "free").glob("*.webp")},
          **{f"/crew/{f.name}": "image/png" for f in (APP / "crew").glob("*.png")}, 
          **{f"/fonts/{f.name}": "font/woff2" for f in (APP / "fonts").glob("*.woff2")}}

crew = None  # set in main


# what's in the folder ---------------------------------------------------------

def inside(relative):
    path = (ROOT / relative).resolve()
    allowed = [ROOT / d for d in ("reports", "games", "library", "clips", "playbook")]
    if not any(path.is_relative_to(d.resolve()) for d in allowed) or not path.is_file():
        raise UserError("Can't open that file.")
    return path


def rel(path):
    return path.relative_to(ROOT).as_posix()


def people():
    out = []
    for f in sorted((ROOT / ".claude" / "agents").glob("*.md")):
        found = re.search(r"^description: (.+)$", f.read_text(encoding="utf-8"), re.M)
        out.append({"id": f.stem, "about": found.group(1) if found else ""})
    return out


def games():
    out, gone = [], desk.scratched()
    for d in sorted((ROOT / "games").glob("*/")) if (ROOT / "games").exists() else []:
        docs = [rel(f) for f in (d / "progress.md", d / "brief.md", d / "spec.md", d / "style.md") if f.exists()]
        if docs and d.name not in gone:
            out.append({"name": d.name, "docs": docs, "changed": max((ROOT / x).stat().st_mtime for x in docs)})
    return sorted(out, key=lambda g: -g["changed"])


def library():
    out = []
    for base in ("library", "games"):
        for f in (ROOT / base).rglob("*") if (ROOT / base).exists() else []:
            if f.suffix.lower() in MODELS:
                near = [f.with_suffix(".png"), f.with_name(f"{f.stem}_check.png")]
                shot = next((p for p in near if p.exists()), None)
                if "library/free/" in rel(f) or "library/packs/" in rel(f) or re.search(r"games/[^/]+/models/", rel(f)):
                    continue  # those have their own shelf
                out.append({"name": f.stem, "path": rel(f), "image": rel(shot) if shot else None,
                            "size": f.stat().st_size, "changed": f.stat().st_mtime})
    return sorted(out, key=lambda m: -m["changed"])


def clips():
    found = {}
    for kind in ("in", "out"):
        folder = ROOT / "clips" / kind
        folder.mkdir(parents=True, exist_ok=True)
        files = [f for f in folder.iterdir() if f.suffix.lower() in VIDEO]
        found[kind] = [rel(f) for f in sorted(files, key=lambda f: -f.stat().st_mtime)]
    return found


def setup():
    """The things that have to be in place, in the order to fix them."""
    sys.path.insert(0, str(ROOT / "tools"))
    import blender
    exe = blender.find()
    return {"engines": {e: bool(engines.find(e)) for e in engines.NAMES}, "os": "mac" if engines.MAC else "windows" if engines.WINDOWS else "linux", "blender": bool(exe and os.path.exists(exe)),
            "skills": shelf(), "ffmpeg": True}


def state():
    reports = [rel(f) for f in sorted((ROOT / "reports").glob("*.md"))] if (ROOT / "reports").exists() else []
    return {"crew": people(), "games": games(), "builds": [b for b in builds.public() if b["slug"] not in desk.scratched()], "kinds": builds.kinds(), "rules": desk.rules(), "library": library(), "ideas": [{**i, "sure": desk.proof(i)} if i["status"] == "new" and "backed" in i else i for i in desk.ideas()], "review": desk.review(), "settings": desk.settings(), "live": desk.live(),
            "free": desk.free_have(), "plans": crew.plans, "refused": sorted(crew.refused), "version": VERSION, "news": load(APP / "news.json", {}), "active": [k for k, r in list(crew.runs.items()) if not r.parent], "clips": clips(), "reports": reports,
            "playbook": [rel(f) for f in sorted((ROOT / "playbook").glob("*.md"))],
            "running": "chat" in crew.runs, "studio": crew.connected,
            "jobs": crew.jobs, "auto": crew.auto, "ledger": crew.ledger, "setup": setup(),
            "keys": {"live": bool(os.environ.get("ROBLOX_ANALYTICS_KEY")),
                     "upload": bool(os.environ.get("ROBLOX_ASSET_KEY") and os.environ.get("ROBLOX_CREATOR"))},
            }


def keep_shot(data):
    """Saves a picture the owner pasted. The type comes from the file itself, not from its name."""
    kind = ("png" if data.startswith(b"\x89PNG\r\n\x1a\n") else "jpg" if data.startswith(b"\xff\xd8\xff") else
            "webp" if data[:4] == b"RIFF" and data[8:12] == b"WEBP" else "gif" if data[:6] in (b"GIF87a", b"GIF89a") else None)
    if not kind:
        raise UserError("Only pictures work here: PNG, JPG, WebP or GIF.")
    SHOTS.mkdir(parents=True, exist_ok=True)
    for old in sorted(SHOTS.iterdir(), key=lambda f: -f.stat().st_mtime)[199:]:
        old.unlink(missing_ok=True)
    name = f"{secrets.token_hex(8)}.{kind}"
    (SHOTS / name).write_bytes(data)
    return name


def keep_film(read, size):
    """Saves a video the owner attached, without holding it all in memory. Only the newest eight stay."""
    head = read(min(size, 64))
    kind = ("mov" if head[8:12] == b"qt  " else "mp4") if head[4:8] == b"ftyp" else "webm" if head[:4] == b"\x1aE\xdf\xa3" else None
    if not kind:
        raise UserError("That video doesn't open here. Use an MP4, MOV or WebM.")
    SHOTS.mkdir(parents=True, exist_ok=True)
    for old in sorted((f for f in SHOTS.iterdir() if f.suffix in FILMS), key=lambda f: -f.stat().st_mtime)[7:]:
        old.unlink(missing_ok=True)
    name = f"{secrets.token_hex(8)}.{kind}"
    part, left = SHOTS / f"{name}.part", size - len(head)
    try:
        with open(part, "wb") as f:
            f.write(head)
            while left > 0:
                piece = read(min(left, 1 << 20))
                if not piece:
                    raise UserError("The video stopped halfway. Try again.")
                f.write(piece)
                left -= len(piece)
        part.replace(SHOTS / name)
    finally:
        part.unlink(missing_ok=True)
    return name


def attached(body):
    shots = body.get("shots") or []
    if not isinstance(shots, list) or len(shots) > 6 or not all(isinstance(s, str) and SHOT.fullmatch(s) and (SHOTS / s).is_file() for s in shots):
        raise UserError("Attach up to 6 pictures or videos.")
    return shots


def engine_of(body):
    wanted = body.get("engine") or ""
    if wanted and wanted not in engines.NAMES:
        raise UserError("Pick Claude, ChatGPT or Gemini.")
    return wanted


def work(body, text, label, mode="make", who=""):
    """Starts a job right away, next to whatever else is going on."""
    crew.add(text, mode, label=label[:300], shots=attached(body), now=True, who=who, about=str(body.get("path") or "")[:300])


def decide_review(body):
    """Approve, reject or send back finished work. Sending it back starts the fix."""
    paths, status, note = body.get("paths"), body.get("status"), str(body.get("note") or "").strip()[:600]
    if not isinstance(paths, list) or not paths or len(paths) > 300 or not all(isinstance(p, str) for p in paths):
        raise UserError("Pick something first.")
    shots = attached(body)
    if status == "changes" and not (note or shots):
        raise UserError("Say what to change.")
    desk.judge(paths, status, note or ("See the marked picture." if shots else ""))
    if note and status in ("changes", "rejected"):
        for slug in {p.split("/")[1] for p in paths if p.startswith("games/") and p.count("/") > 1}:
            builds.heard(f"About {Path(paths[0]).stem.replace('_', ' ')}: {note}", slug)
    if status != "changes":
        return
    for path in paths:
        kind, who = desk.sort_of(path)
        work({"shots": shots, "path": path}, f"The owner looked at `{path}` and wants changes: {note or 'see the marked picture.'}\n\n"
             f"Have {who} redo it from its own source files. Keep everything they didn't mention the same. Save the new version over the same file, "
             "along with the model or files it goes with, then compare it with what they asked for before you stop. "
             "If this would count for the next one too, save it with `python tools/rules.py add`.",
             f"Change {Path(path).stem.replace('_check', '').replace('_', ' ')}: {note or 'see the marked picture'}", who=who)


def decide_build(body):
    """Everything the owner can do with a game that's being built."""
    slug, do = str(body.get("game") or ""), body.get("do")
    if do == "start":
        builds.start(slug, kind=str(body.get("kind") or ""))
    elif do == "answer":
        yes = body.get("yes")
        builds.answer(slug, yes if yes == "skip" else yes is True, body.get("text"), body.get("answers"))
    elif do == "pause":
        crew.pause_build(slug)
    elif do == "back":
        spot = builds.go_back(slug, str(body.get("save")))
        return {"place": str(spot or "")}
    else:
        builds.change(slug, body)
    return {"ok": True}


def decide_idea(body):
    if body.get("do") == "scratch":
        row = desk.scratch(str(body.get("name") or ""), body.get("note"))
        return crew.forget_game(desk.slug_of(row["name"]))
    row = desk.decide(body)
    if body.get("do") == "approved":
        slug = desk.write_brief(row)
        if body.get("build") is True:
            builds.start(slug, row["name"], row, str(body.get("kind") or "") or builds.guess(row))
            desk.decide({"do": "building", "id": row["id"]})
    elif body.get("do") == "changes":
        note = str(body.get("note") or "").strip()[:600]
        if not note:
            raise UserError("Say what to change.")
        work(body, f"Rework one game idea the owner likes parts of. Have designer do it and critic check it.\n\nThe idea: {json.dumps({k: row[k] for k in desk.PITCH if row.get(k)})}\n\n"
             f"What they want different: {note}\n\nSave the result as the only entry in `reports/pitches.json`, in the format from step 6 of `.claude/commands/ideas.md`. Change the hook too, so it's clear what's new.",
             f"Rework {row['name']}: {note}", who="designer")


def number(value, low, high, what):
    try:
        value = float(value)
    except (TypeError, ValueError):
        raise UserError(f"{what} has to be a number.")
    if not low <= value <= high:
        raise UserError(f"{what} has to be between {low:g} and {high:g}.")
    return value


def shelf():
    """True when the skills on this computer are the ones this version of the app was checked with."""
    want = re.search(r'^VERSION = "(\d+)', (ROOT / "tools" / "install_skills.py").read_text(encoding="utf-8"), re.M)
    return bool(want) and str(load(DATA / "shelf" / "have.json", {}).get("version", "")).startswith(want[1] + " ")


def run_tool(body):
    """The few buttons that run a script directly, with every value checked first."""
    tool = body.get("tool")
    if tool == "trends":
        args = ["trends.py", "run"]
    elif tool == "skills":
        args = ["install_skills.py", "--yes"]
    elif tool == "vault":
        vault = desk.tool("brain")
        vault.set_up()
        vault.hubs()
        if os.name == "nt":
            os.startfile(vault.BRAIN)
        else:
            subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(vault.BRAIN)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return {"output": "Opened the folder. In Obsidian pick Open folder as vault and choose it."}
    elif tool in ("install", "login"):
        name = str(body.get("engine"))
        said = engines.terminal(name, tool, name in crew.refused)
        crew.refused.discard(name)
        return {"output": said}
    elif tool == "free":
        want = str(body.get("want", ""))
        if not any(want in (p["id"], *(f"{p['id']}/{m['n']}" for m in p["models"])) for p in desk.FREE):
            raise UserError("That model isn't on the list.")
        args = ["free_models.py", want]
    elif tool == "pack":
        args = ["add_pack.py", str(DATA / "incoming.zip"), "--name=" + (re.sub(r"[^\w .-]+", " ", str(body.get("name") or "My pack")).strip(" .-")[:50] or "My pack")]
        if body.get("tall"):
            args.append(f"--tall={number(body['tall'], 0.5, 500, 'How tall')}")
    elif tool == "unpack":
        gone = next((p for p in desk.packs() if p["id"] == body.get("id")), None)
        if not gone:
            raise UserError("That pack is gone.")
        shutil.rmtree(ROOT / "library" / "packs" / gone["id"])
        return {"output": f"Removed {gone['name']}."}
    elif tool == "stock":
        if not desk.tool("stock").by_id(str(body.get("want")))[0]:
            raise UserError("That isn't on the list.")
        args = ["stock.py", "get", str(body["want"])]
    elif tool == "live":
        if not re.fullmatch(r"\d{1,20}", str(body.get("universe", ""))):
            raise UserError("Enter the universe ID. It's only numbers.")
        args = ["liveops.py", body["universe"]]
    elif tool == "upload":
        path = inside(body.get("path", ""))
        if path.suffix.lower() not in MODELS:
            raise UserError("Pick a model file.")
        args = ["upload_model.py", str(path), "--name=" + (str(body.get("name") or path.stem)[:50])]
        if body.get("confirmed") is True:
            args.append("--yes")
    elif tool == "clip":
        path = inside(body.get("path", ""))
        try:
            start, length = float(body.get("start") or 0), float(body.get("length") or 15)
        except ValueError:
            raise UserError("Start and length have to be numbers.")
        if body.get("style") not in ("blur", "full", "split", "caption", "count"):
            raise UserError("Pick a style.")
        args = ["clip.py", str(path), "--hook=" + str(body.get("hook", ""))[:120], "--style=" + body["style"],
                f"--start={max(start, 0)}", f"--length={min(max(length, 1), 60)}"]
    else:
        raise UserError("Unknown tool.")
    try:
        done = subprocess.run([sys.executable, str(ROOT / "tools" / args[0]), *args[1:]], cwd=ROOT, capture_output=True,
                              text=True, encoding="utf-8", errors="replace", timeout=1800 if tool == "pack" else 600,
                              env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    except subprocess.TimeoutExpired:
        raise UserError("That took too long, so it was stopped.")
    output = (done.stdout + "\n" + done.stderr).strip()
    if done.returncode:
        raise UserError(output.splitlines()[-1] if output else "That didn't work.")
    return {"output": output[-3000:]}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def reply(self, code, body, kind="application/json", headers=()):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        for name, value in headers:
            self.send_header(name, value)
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass  # the tab was closed

    def local(self):
        # Stops other websites from reaching this server through your browser.
        return self.headers.get("Host") in (f"127.0.0.1:{PORT}", f"localhost:{PORT}")

    def signed_in(self):
        cookie = self.headers.get("Cookie", "")
        return any(secrets.compare_digest(c.strip(), f"studio={TOKEN}") for c in cookie.split(";") if c.isascii())

    def body(self):
        size = int(self.headers.get("Content-Length") or 0)
        if size > 2_000_000:
            raise UserError("That's too long.")
        try:
            data = json.loads(self.rfile.read(size) or b"{}")
        except ValueError:
            raise UserError("Bad request.")
        return data if isinstance(data, dict) else {}

    def do_GET(self):
        url = urllib.parse.urlparse(self.path)
        query = dict(urllib.parse.parse_qsl(url.query))
        if not self.local():
            return self.reply(403, {"error": "Not allowed."})
        if url.path == "/" and secrets.compare_digest(query.get("key", "").encode(), TOKEN.encode()):
            return self.reply(303, b"", headers=[("Location", "/"),
                              ("Set-Cookie", f"studio={TOKEN}; HttpOnly; SameSite=Strict; Path=/")])
        if not self.signed_in():
            return self.reply(403, b"Open the link printed in the app's window.", "text/plain; charset=utf-8")
        try:
            if url.path == "/":
                policy = ("default-src 'none'; script-src 'self'; style-src 'self'; font-src 'self'; img-src 'self'; "
                          "media-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
                return self.reply(200, (APP / "index.html").read_bytes(), "text/html; charset=utf-8",
                                  [("Content-Security-Policy", policy)])
            if url.path in STATIC:
                return self.reply(200, (APP / url.path[1:]).read_bytes(), STATIC[url.path])
            if url.path.startswith("/free/") and re.fullmatch(r"/free/[a-z0-9-]+\.webp", url.path):  # the bigger ones come from GitHub once
                found = desk.tool("stock").picture(url.path[6:])
                return self.send_file(found) if found else self.reply(404, {"error": "No picture."})
            if url.path == "/api/stock":
                return self.reply(200, desk.stock(query.get("kind", ""), query.get("q", "")[:200]))
            if url.path == "/api/listen":
                return self.send_file(desk.listen(query.get("id", "")))
            if url.path == "/api/ref":
                return self.send_file(desk.reference(query.get("id", ""), int(query.get("n", "0"))))
            if url.path == "/api/state":
                return self.reply(200, state())
            if url.path == "/api/seen":
                return self.reply(200, {"seen": crew.watched})
            if url.path == "/api/events":
                crew.watched += 1
                n = int(query.get("after", "0"))
                return self.reply(200, crew.since(n if 0 <= n <= len(crew.events) else 0))
            if url.path == "/api/doc":
                path = inside(query.get("path", ""))
                if path.suffix != ".md":
                    raise UserError("Can't open that file.")
                return self.reply(200, {"text": path.read_text(encoding="utf-8")[:400_000]})
            if url.path == "/api/shot":
                name = query.get("id", "")
                if not SHOT.fullmatch(name) or not (SHOTS / name).is_file():
                    raise UserError("That picture is gone.")
                return self.send_file(SHOTS / name)
            if url.path == "/api/old":
                name = query.get("id", "")
                if not OLD.fullmatch(name) or not (DATA / "old" / name).is_file():
                    raise UserError("That version is gone.")
                return self.send_file(DATA / "old" / name)
            if url.path == "/api/icon":
                name = query.get("id", "")
                if not re.fullmatch(r"\d{1,20}", name) or not (DATA / "icons" / f"{name}.webp").is_file():
                    raise UserError("No icon.")
                return self.send_file(DATA / "icons" / f"{name}.webp")
            if url.path == "/api/models":
                return self.reply(200, engines.models())
            if url.path == "/api/peeks":
                return self.reply(200, peek.runs())
            if url.path == "/api/peek":
                return self.reply(200, peek.read(query.get("id", ""), int(query.get("after", "0"))))
            if url.path == "/api/brain":
                return self.reply(200, desk.brain(query.get("q", "").strip()))
            if url.path == "/api/note":
                path = (ROOT / query.get("path", "")).resolve()
                if not any(path.is_relative_to((ROOT / d).resolve()) for d in ("data/brain", "data/shelf", "playbook", "games", "reports")) or path.suffix != ".md" or not path.is_file():
                    raise UserError("Can't open that note.")
                return self.reply(200, {"text": path.read_text(encoding="utf-8", errors="replace")[:200_000]})
            if url.path == "/api/market":
                return self.reply(200, desk.market())
            if url.path == "/api/free":
                return self.reply(200, [{**p, "models": [m["n"] for m in p["models"]], "ext": [m.get("x", ".fbx") for m in p["models"]], "sizes": [[round(v * p["scale"], 1) for v in m["s"]] for m in p["models"]]} for p in desk.FREE])
            if url.path == "/api/packs":
                return self.reply(200, desk.packs())
            if url.path == "/api/file":
                path = inside(query.get("path", ""))
                if path.suffix.lower() not in VIEWABLE:
                    raise UserError("Can't show that file.")
                return self.send_file(path)
        except UserError as err:
            return self.reply(400, {"error": str(err)})
        except ValueError:
            return self.reply(400, {"error": "Bad request."})
        self.reply(404, {"error": "Not found."})

    def send_file(self, path):
        size = path.stat().st_size
        start, end, code = 0, size - 1, 200
        wanted = re.fullmatch(r"bytes=(\d+)-(\d*)", self.headers.get("Range", ""))
        if wanted and int(wanted[1]) < size:
            start, code = int(wanted[1]), 206
            end = min(int(wanted[2]), size - 1) if wanted[2] else size - 1
        self.send_response(code)
        self.send_header("Content-Type", mimetypes.guess_type(path.name)[0] or "application/octet-stream")
        self.send_header("Content-Length", str(max(end - start + 1, 0)))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("X-Content-Type-Options", "nosniff")
        if code == 206:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.end_headers()
        try:
            with open(path, "rb") as f:
                f.seek(start)
                left = end - start + 1
                while left > 0:
                    chunk = f.read(min(left, 262144))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    left -= len(chunk)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

    def do_POST(self):
        if not self.local():
            return self.reply(403, {"error": "Not allowed."})
        try:
            if self.path in ("/ask", "/ask/crew", "/ask/lead", "/ask/draw"):
                if not secrets.compare_digest(self.headers.get("X-Ask-Key", "").encode(), crew.ask_key.encode()):
                    return self.reply(403, {"error": "Not allowed."})
                body = self.body()
                if self.path == "/ask/lead":  # Claude Code says who's calling. Helpers have an agent_id, the lead doesn't.
                    return self.reply(200, crew.hook(self.headers.get("X-Run", ""), body))
                if self.path == "/ask/draw":
                    return self.reply(200, crew.draw(self.headers.get("X-Run", ""), body))
                if self.path == "/ask/crew":
                    return self.reply(200, crew.hand_off(self.headers.get("X-Run", ""), body.get("jobs")))
                check = crew.judge if body.get("gate") is True else crew.ask
                return self.reply(200, check(self.headers.get("X-Run", ""), str(body.get("tool_name")), body.get("input") or {}))
            if not self.signed_in() or self.headers.get("X-Studio") != "1":
                return self.reply(403, {"error": "Not allowed."})
            if self.path == "/api/shot":
                size = int(self.headers.get("Content-Length") or 0)
                if not 0 < size <= 15_000_000:
                    self.close_connection = True
                    raise UserError("That picture is too big. Keep it under 15 MB.")
                return self.reply(200, {"id": keep_shot(self.rfile.read(size))})
            if self.path == "/api/film":
                size = int(self.headers.get("Content-Length") or 0)
                if not 64 < size <= 800_000_000:
                    self.close_connection = True
                    raise UserError("Keep a video under 800 MB. A short clip of the part you mean works best.")
                try:
                    return self.reply(200, {"id": keep_film(self.rfile.read, size)})
                except UserError:
                    self.close_connection = True
                    raise
            if self.path == "/api/pack":
                size = int(self.headers.get("Content-Length") or 0)
                if not 0 < size <= 1_500_000_000:
                    self.close_connection = True
                    raise UserError("Keep a pack under 1.5 GB. Send one folder of it.")
                with open(DATA / "incoming.zip", "wb") as f:
                    while size > 0:
                        part = self.rfile.read(min(size, 1 << 20))
                        if not part:
                            raise UserError("The file stopped halfway. Try again.")
                        f.write(part)
                        size -= len(part)
                return self.reply(200, {})
            body = self.body()
            if self.path == "/api/send":
                shots = attached(body)
                text = str(body.get("text", "")).strip() or ("Look at this." if shots else "")
                if not text:
                    raise UserError("Type something first.")
                if body.get("mode") not in ("plan", "make", "build"):
                    raise UserError("Pick Plan, Make or Build.")
                crew.send(text, body["mode"], str(body.get("label") or "")[:300], shots, engine_of(body))
            elif self.path == "/api/review":
                decide_review(body)
                crew.changed()
            elif self.path == "/api/brain":
                desk.teach(body)
            elif self.path == "/api/idea":
                decide_idea(body)
                crew.changed()
            elif self.path == "/api/build":
                back = decide_build(body)
                crew.changed()
                return self.reply(200, back)
            elif self.path == "/api/rule":
                desk.rule(body)
                crew.changed()
            elif self.path == "/api/settings":
                desk.change_settings(body)
                crew.changed()
            elif self.path == "/api/check":
                found = {"studio": studio.check(), "engines": {e: engines.look(e) for e in engines.NAMES}}
                crew.connected = found["studio"]["ok"]
                return self.reply(200, found)
            elif self.path == "/api/quit":
                self.reply(200, {"ok": True})
                crew.pause()
                return threading.Thread(target=self.server.shutdown, daemon=True).start()
            elif self.path == "/api/pause":
                crew.pause()
            elif self.path == "/api/stop":
                crew.stop("chat")
            elif self.path == "/api/new":
                crew.reset()
            elif self.path == "/api/answer":
                answers = body.get("answers")
                crew.answer(str(body.get("id")), body.get("allow") is True, str(body.get("message") or "")[:500],
                              answers if isinstance(answers, dict) else None)
            elif self.path == "/api/job":
                if body.get("do") == "add":
                    every = body.get("every") or 0
                    if every not in (0, 24, 168):
                        raise UserError("Repeat daily, weekly or not at all.")
                    crew.add(body.get("text", ""), body.get("mode"), every, label=str(body.get("label") or "")[:300], shots=attached(body),
                             now=body.get("now") is True, who=str(body.get("who") or "")[:40], engine=engine_of(body))
                else:
                    crew.act(str(body.get("id")), str(body.get("do")))
            elif self.path == "/api/auto":
                limits = {k: body[k] for k in ("hours", "budget", "per_job", "lanes", "self_queue", "place") if k in body}
                crew.switch(body.get("on") is True, **limits)
            elif self.path == "/api/money":
                crew.record(body)
            elif self.path == "/api/run":
                return self.reply(200, run_tool(body))
            else:
                return self.reply(404, {"error": "Not found."})
            self.reply(200, {"ok": True})
        except UserError as err:
            self.reply(400, {"error": str(err)})
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass


class Server(ThreadingHTTPServer):
    allow_reuse_address = os.name != "nt"  # on Windows that would let two apps share a port

    def handle_error(self, request, address):
        if not isinstance(sys.exc_info()[1], ConnectionError):  # closed tabs are normal
            super().handle_error(request, address)


def find_programs():
    """Started from an icon, the app doesn't know where a terminal would find things. This tells it."""
    home, first, last = Path.home(), Path(sys.executable).parent, [Path.home() / ".local" / "bin"]
    if engines.WINDOWS:
        last += [Path(os.environ.get("APPDATA", home)) / "npm", Path(os.environ.get("LOCALAPPDATA", home)) / "agy" / "bin",
                 Path(os.environ.get("LOCALAPPDATA", home)) / "Programs" / "OpenAI" / "Codex" / "bin"]
    else:
        # The scripts say `python`, and a Mac only has `python3`.
        first = DATA / "bin"
        first.mkdir(parents=True, exist_ok=True)
        link = first / "python"
        link.unlink(missing_ok=True)
        link.symlink_to(sys.executable)
        last += [Path("/opt/homebrew/bin"), Path("/usr/local/bin")]
        try:
            shell = os.environ.get("SHELL", "/bin/zsh")
            said = subprocess.run([shell, "-lic", 'printf "\n@@%s@@" "$PATH"'], capture_output=True, text=True, timeout=8, stdin=subprocess.DEVNULL, start_new_session=True).stdout
            last += [Path(p) for p in said.rsplit("@@", 2)[1].split(":") if p.startswith("/")]
        except (OSError, IndexError, subprocess.TimeoutExpired):
            pass
    known = os.environ.get("PATH", "").split(os.pathsep)
    os.environ["PATH"] = os.pathsep.join([str(first), *known, *dict.fromkeys(str(p) for p in last if str(p) not in known)])


def main():
    global crew, PORT
    find_programs()
    os.environ.setdefault("PYTHONUTF8", "1")
    for port in range(PORT, PORT + (1 if "STUDIO_PORT" in os.environ else 10)):
        try:
            server = Server(("127.0.0.1", port), Handler)
            PORT = port
            break
        except OSError:
            continue
    else:
        sys.exit(f"Port {PORT} is busy. The app may already be open. To use another port, set STUDIO_PORT.")
    server.daemon_threads = True
    desk.board_book()
    crew = Crew(f"http://127.0.0.1:{PORT}/ask")
    link = f"http://127.0.0.1:{PORT}/?key={TOKEN}"
    print(f"Studio is running. Keep this window open.\n\n  {link}\n\nCtrl+C to quit.", flush=True)
    LINK.write_text(link, encoding="utf-8")
    if "--no-browser" not in sys.argv:
        webbrowser.open(link)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    crew.close()
    end = time.time() + 10
    while crew.runs and time.time() < end:  # let paused jobs save their place
        time.sleep(.1)
    LINK.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
