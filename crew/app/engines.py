"""The AIs that can run the crew: Claude Code, ChatGPT through Codex, and Gemini through Google's Antigravity CLI.

Each one is the company's own program, signed in to the owner's own plan. This file never sees a password or a key.
"""
import base64
import json
import mimetypes
import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import time

import desk
import studio
from store import APP, DATA, ROOT, UserError, load, save

WINDOWS = os.name == "nt"
MAC = sys.platform == "darwin"
NAMES = {"claude": "Claude", "chatgpt": "ChatGPT", "gemini": "Gemini"}
PROGRAMS = {"claude": "Claude Code", "chatgpt": "Codex", "gemini": "Antigravity CLI"}
# Each company's own installer.
INSTALL = {"claude": ("curl -fsSL https://claude.ai/install.sh | bash", "irm https://claude.ai/install.ps1 | iex"),
           "chatgpt": ("curl -fsSL https://chatgpt.com/codex/install.sh | sh", "irm https://chatgpt.com/codex/install.ps1 | iex"),
           "gemini": ("curl -fsSL https://antigravity.google/cli/install.sh | bash", "irm https://antigravity.google/cli/install.ps1 | iex")}
LOGIN = {"claude": ["claude", "auth", "login"], "chatgpt": ["codex", "login"], "gemini": ["agy"]}


def find(engine):
    """The command that starts it, or None."""
    if engine == "gemini":
        exe = shutil.which("agy")
        if exe:
            return [exe, "acp"]
        # Google's older program still works with an API key.
        exe = shutil.which("gemini")
        return [exe, "--skip-trust", "--acp"] if exe and os.environ.get("GEMINI_API_KEY") else None
    exe = shutil.which({"claude": "claude", "chatgpt": "codex"}[engine])
    return [exe] if exe else None


KNOWN = {}


def extras(exe):
    """Flags for a fuller look at Claude's work. Older versions don't have them, so check first."""
    if exe not in KNOWN:
        try:
            said = subprocess.run([exe, "--help"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20, stdin=subprocess.DEVNULL, **studio.HIDDEN).stdout
        except (OSError, subprocess.TimeoutExpired):
            said = ""
        KNOWN[exe] = ["--forward-subagent-text"] if "--forward-subagent-text" in said else []
    return KNOWN[exe]


def look(engine):
    """Is it here, and is someone signed in? `ok` is None when there's no way to tell without using it."""
    how = find(engine)
    if not how:
        return {"here": False, "ok": False, "text": f"Needs {PROGRAMS[engine]}"}
    if engine == "gemini":
        ok = True if how[-1] == "--acp" else load(DATA / "gemini.json", {}).get("ok")
        return {"here": True, "ok": ok, "text": "Signed in" if ok else "Not signed in" if ok is False else "Installed. Sign in once, then try it."}
    args = ["auth", "status"] if engine == "claude" else ["login", "status"]
    try:
        done = subprocess.run([*how, *args], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30, stdin=subprocess.DEVNULL, **studio.HIDDEN)
        ok = json.loads(done.stdout).get("loggedIn") is True if engine == "claude" else done.returncode == 0
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return {"here": True, "ok": None, "text": "Installed. Couldn't check if you're signed in."}
    return {"here": True, "ok": ok, "text": "Signed in" if ok else "Not signed in"}


SEEN = {}


def signed_in(engine):
    """Like look(), but remembers for ten minutes, because asking takes a second or two."""
    if not find(engine):
        return False
    when, ok = SEEN.get(engine, (0, False))
    if time.time() - when > 600:
        SEEN[engine] = (time.time(), look(engine)["ok"] is True)
    return SEEN[engine][1]


def models():
    """The models your ChatGPT plan offers, as Codex lists them."""
    how = find("chatgpt")
    if not how or not look("chatgpt")["ok"]:
        return []

    class Nobody:
        stopping, proc = False, None
    talk = Talk(Nobody(), [*how, "app-server"], {**os.environ}, {})
    try:
        talk.ask("initialize", {"clientInfo": {"name": "game_crew", "title": "Afterdark", "version": "1"}}, lambda m: None, 20)
        talk.say({"method": "initialized"})
        found = talk.ask("model/list", {}, lambda m: None, 20).get("data") or []
        return [{"id": m["id"], "name": m.get("displayName") or m["id"], "about": m.get("description") or ""} for m in found if m.get("id") and not m.get("hidden")]
    except (UserError, KeyError, TypeError):
        return []
    finally:
        studio.kill(talk.proc)


def terminal(engine, what, again=False):
    """Opens a window that installs it or signs in, so the owner sees and does it themselves."""
    if engine not in NAMES or what not in ("install", "login"):
        raise UserError("Unknown.")
    name, sign_in = PROGRAMS[engine], " ".join(LOGIN[engine])
    if again and engine != "gemini":  # a broken sign-in has to go before a new one sticks
        sign_in = " ".join([*LOGIN[engine][:-1], "logout"]) + "; " + sign_in
    if what == "login" and not find(engine):
        raise UserError(f"Install {name} first.")
    if WINDOWS:
        done = "Write-Host ''; Read-Host 'Done. Press Enter to close this window'"
        line = f"{INSTALL[engine][1]}; {done}" if what == "install" else f"{sign_in}; {done}"
        subprocess.Popen(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", line], creationflags=0x10)
    else:
        line = INSTALL[engine][0] if what == "install" else sign_in
        if not MAC:
            return f"Open a terminal and run: {line}"
        script = DATA / "setup.command"
        script.write_text(f'#!/bin/bash\nexport PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"\nclear\n{line}\necho\nread -p "Done. Press Return, then close this window. "\n', encoding="utf-8")
        script.chmod(0o700)
        subprocess.Popen(["open", str(script)])
    if engine == "gemini" and what == "login":
        (DATA / "gemini.json").unlink(missing_ok=True)
        return "Sign in to Google in the window that just opened, then type /quit in it."
    return "Finish in the window that just opened, then press Check now."


def spell_out(text):
    """Only Claude Code knows our slash commands, so the others get the whole recipe."""
    found = re.match(r"/([a-z]+)\s*(.*)", text, re.S)
    path = ROOT / ".claude" / "commands" / f"{found[1]}.md" if found else None
    if not path or not path.is_file():
        return text
    recipe = re.sub(r"\A---.*?\n---\n", "", path.read_text(encoding="utf-8"), flags=re.S)
    return recipe.replace("$ARGUMENTS", found[2]) if "$ARGUMENTS" in recipe else f"{recipe}\n\n{found[2]}"


GATE = "game_crew"  # its own name, so it can't be mixed up with a Studio connection the owner already has
ALONE = """
You're working in the owner's Afterdark app, in the folder {root}. Some of these notes were written for Claude Code. This is what's different for you:
- Where a note says to use the Agent or Task tool, use `hand_off`. It starts that crew member as a real separate worker who reads their own guide, and gives you their report.
- Skills are files. `playbook/skills.md` says which one fits a job and where it is. `python tools/skill.py find "words"` finds the rest, and `python tools/skill.py ask "question"` searches every note at once.
- Reach Roblox Studio only through the `game_crew` tools, if you see them. Any other Studio connection skips the owner's rules.
- To ask the owner something, use the `ask_owner` tool. Don't just write the question.
- Run scripts as one plain command each, like `python tools/blender.py ...`, with no pipes or `&&`. Those run without waiting for the owner.
- Only write inside `reports`, `games`, `library` and `playbook/lessons.md`, and in the brain through `python tools/brain.py add`. Never touch `app`, `tools` or `.claude`.
"""


class Talk:
    """A program that speaks JSON messages over its input and output, one per line."""
    def __init__(self, run, args, env, tag):
        extra = {"creationflags": subprocess.CREATE_NO_WINDOW} if WINDOWS else {"start_new_session": True}
        self.run, self.tag, self.number, self.waiting = run, tag, 0, {}
        self.lock, self.errors = threading.Lock(), []
        self.inbox = queue.Queue()
        run.proc = self.proc = subprocess.Popen(args, cwd=ROOT, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                                text=True, encoding="utf-8", errors="replace", **extra)
        if run.stopping:
            raise UserError("Stopped.")
        threading.Thread(target=self.listen, daemon=True).start()
        threading.Thread(target=lambda: self.errors.extend(self.proc.stderr), daemon=True).start()

    def listen(self):
        for line in self.proc.stdout:
            try:
                message = json.loads(line)
            except ValueError:
                continue
            if isinstance(message, dict):
                self.inbox.put(message)
        self.inbox.put(None)

    def say(self, message):
        with self.lock:
            try:
                self.proc.stdin.write(json.dumps({**self.tag, **message}) + "\n")
                self.proc.stdin.flush()
            except (OSError, ValueError):
                pass

    def post(self, method, params):
        self.number += 1
        self.say({"id": self.number, "method": method, "params": params})
        return self.number

    def ask(self, method, params, handle, limit=90):
        """Sends a request and deals with everything else that arrives until its answer does."""
        number, end = self.post(method, params), time.time() + limit if limit else None
        while True:
            try:
                message = self.inbox.get(timeout=max(end - time.time(), .1) if end else None)
            except queue.Empty:
                raise UserError(f"{method} took too long.")
            if message is None:
                raise UserError("".join(self.errors).strip()[-500:] or "It quit early.")
            if message.get("id") == number and "method" not in message:
                if message.get("error"):
                    raise UserError(str(message["error"].get("message") or "It said no.")[:600])
                return message.get("result") or {}
            handle(message)

    def on_the_side(self, message, work):
        """Answers a request without holding up the rest, since the owner may take a while."""
        def go():
            try:
                self.say({"id": message["id"], "result": work(message.get("params") or {})})
            except Exception as err:
                self.say({"id": message["id"], "error": {"code": -32000, "message": str(err)}})
        threading.Thread(target=go, daemon=True).start()


class Other:
    """What ChatGPT and Gemini have in common."""
    def __init__(self, crew, run, text, brief):
        self.crew, self.run = crew, run
        self.brief = brief + ALONE.format(root=ROOT)
        self.text = spell_out(text)
        self.shots = [ROOT / p for p in re.findall(r"data/shots/[0-9a-f]{16}\.(?:png|jpg|webp|gif)", text) if (ROOT / p).is_file()]
        self.role = "lead"

    def gate(self):
        env = {"STUDIO_ASK_URL": self.crew.ask_url, "STUDIO_ASK_KEY": self.crew.ask_key, "STUDIO_RUN": self.run.key,
               "GATE_NAME": studio.NAME, "GATE_SERVER": json.dumps(studio.server()),
               "GATE_CREW": "" if self.run.parent else ",".join(self.crew.elsewhere(self.run.engine))}
        return sys.executable, [str(APP / "gate.py")], env

    def started(self, session):
        self.run.session = session
        if not self.run.job and not self.run.parent:
            self.crew.session = {"engine": self.run.engine, "id": session}
        self.crew.emit("session", self.run.key, keep=True, session=session, engine=self.run.engine, studio=self.crew.connected)

    def be(self, role):
        if role == self.role:
            return
        if self.role != "lead":
            self.crew.done(self.run, self.role)
        self.role = role
        if role != "lead":
            self.run.working[role] = role
            self.crew.emit("start", self.run.key, keep=True, agent=role, job="", id=role)

    def lead(self, text):
        """Something it said. Role changes light up that crew member instead of being shown."""
        known = {f.stem for f in (ROOT / ".claude" / "agents").glob("*.md")} | {"lead"}
        kept = []
        for line in text.splitlines():
            role = re.match(r"\W*Now working as:\W*([a-z-]+)\W*$", line, re.I)
            if role:
                self.be(role[1].lower() if role[1].lower() in known else "lead")
            else:
                kept.append(line)
        text = "\n".join(kept).strip()
        if text:
            self.run.peek.note("say", self.role, text)
            self.run.last = text
            self.crew.emit("lead", self.run.key, keep=True, text=text)

    def step(self, tool, args):
        from crew import describe
        self.crew.emit("step", self.run.key, agent=self.role, text=describe(tool, args))

    def may(self, tool, args):
        return self.crew.judge(self.run.key, tool, args)["behavior"] == "allow"


class Painter:
    """One picture from ChatGPT, on its own, so any crew member on any AI can ask for it."""
    def __init__(self, run):
        self.run, self.data, self.why, self.over, self.clear = run, None, "", False, False

    def paint(self, prompt, pictures=()):
        self.talk = talk = Talk(self.run, [*find("chatgpt"), "app-server"], {**os.environ}, {})
        try:
            talk.ask("initialize", {"clientInfo": {"name": "game_crew", "title": "Afterdark", "version": "1"}}, self.hear)
            talk.say({"method": "initialized"})
            thread = talk.ask("thread/start", {"cwd": str(ROOT), "approvalPolicy": "untrusted", "sandbox": "read-only", "ephemeral": True,
                                               "developerInstructions": "Make exactly one picture with your image generation tool, right away. Don't run commands, read files, ask questions or write anything else."}, self.hear)
            talk.ask("turn/start", {"threadId": thread["thread"]["id"], "input": [{"type": "text", "text": prompt}, *({"type": "localImage", "path": str(p)} for p in pictures)]}, self.hear)
            end = time.time() + 600
            while not self.over:
                try:
                    message = talk.inbox.get(timeout=max(end - time.time(), .1))
                except queue.Empty:
                    raise UserError("The picture took too long.")
                if message is None:
                    raise UserError("".join(talk.errors).strip()[-400:] or "ChatGPT quit early.")
                self.hear(message)
        finally:
            studio.kill(talk.proc)
        if not self.data:
            raise UserError(f"ChatGPT said: {self.why}" if self.why and not self.why.startswith("ChatGPT") else self.why or "ChatGPT didn't make a picture.")
        return self.data

    def hear(self, m):
        method, params = m.get("method", ""), m.get("params") or {}
        if "id" in m and method:  # it wants to run or change something, and it's only here to paint
            return self.talk.say({"id": m["id"], "error": {"code": -32000, "message": "Only the picture, please."}})
        item = params.get("item") or {}
        if method == "item/completed" and item.get("type") == "imageGeneration":
            self.data = drawn(item) or self.data
            self.clear = item.get("transparentBackground") is True
            if item.get("failure"):
                self.why = "ChatGPT's picture limit is used up for now (usage limit)." if "imit" in json.dumps(item["failure"]) else "ChatGPT turned that picture down. Change the words."
        elif method == "item/completed" and item.get("type") == "agentMessage":
            self.why = self.why or str(item.get("text") or "")[:300]
        elif method == "turn/completed":
            self.over, turn = True, params.get("turn") or {}
            if turn.get("status") == "failed" and not self.data:
                self.why = str((turn.get("error") or {}).get("message") or "The picture failed.")[:300]


def drawn(item):
    """The picture in one of ChatGPT's results, as bytes. It comes inside the message or as a file Codex saved."""
    try:
        data = base64.b64decode(item.get("result") or "", validate=True)
        if not data and item.get("savedPath"):
            with open(str(item["savedPath"]), "rb") as f:
                data = f.read(40_000_000)
    except (ValueError, TypeError, OSError):
        return None
    return data if data[:8] == b"\x89PNG\r\n\x1a\n" or data[:3] == b"\xff\xd8\xff" or data[8:12] == b"WEBP" else None


class ChatGPT(Other):
    def go(self):
        run, wants = self.run, desk.settings()
        command, args, env = self.gate()
        self.talk = talk = Talk(run, [*find("chatgpt"), "app-server"], {**os.environ}, {})
        self.items, self.result = {}, None
        talk.ask("initialize", {"clientInfo": {"name": "game_crew", "title": "Afterdark", "version": "1"}}, self.hear)
        talk.say({"method": "initialized"})
        account = talk.ask("account/read", {}, self.hear)
        if account.get("requiresOpenaiAuth") and not account.get("account"):
            raise UserError("ChatGPT isn't signed in. Open Settings and press Sign in next to it.")
        common = {"cwd": str(ROOT), "approvalPolicy": "untrusted", "sandbox": "read-only", "developerInstructions": self.brief,
                  "config": {"web_search": "live", "mcp_servers": {studio.NAME: {
                      "command": command, "args": args, "env": env, "tool_timeout_sec": 12 * 3600, "startup_timeout_sec": 60, "default_tools_approval_mode": "approve", "enabled": True}}}}
        if run.session:
            thread = talk.ask("thread/resume", {"threadId": run.session, "excludeTurns": True, **common}, self.hear)
        else:
            thread = talk.ask("thread/start", common, self.hear)
        self.started(thread["thread"]["id"])
        turn = {"threadId": run.session, "summary": "detailed", "input": [{"type": "text", "text": self.text}, *({"type": "localImage", "path": str(p)} for p in self.shots)]}
        if run.model or wants["gpt"]:
            turn["model"] = run.model or wants["gpt"]
        if wants["effort"]:
            turn["effort"] = {"max": "xhigh"}.get(wants["effort"], wants["effort"])
        talk.ask("turn/start", turn, self.hear)
        while self.result is None:
            message = talk.inbox.get()
            if message is None:
                raise UserError("".join(talk.errors).strip()[-500:] or "Codex quit early.")
            self.hear(message)
        if self.result.get("status") == "failed":
            error = self.result.get("error") or {}
            limit = "usage limit" if "usageLimit" in json.dumps(error.get("codexErrorInfo")) else ""
            raise UserError(f"{error.get('message') or 'The run failed.'}{' (usage limit)' if limit else ''}"[:600])

    def hear(self, m):
        method, params = m.get("method", ""), m.get("params") or {}
        if "id" in m and method:
            return self.talk.on_the_side(m, lambda p: self.answer(method, p))
        item = params.get("item") or {}
        self.peek(method, item)
        if method == "item/started":
            self.items[item.get("id")] = item
            kind = item.get("type")
            if kind == "commandExecution":
                self.step("Bash", {"command": item.get("command")})
            elif kind == "fileChange":
                for change in item.get("changes") or []:
                    self.step("Edit", {"file_path": change.get("path")})
            elif kind == "mcpToolCall" and item.get("tool") not in ("ask_owner", "hand_off", "draw"):
                self.step(f"mcp__{item.get('server')}__{item.get('tool')}", item.get("arguments") or {})
            elif kind == "webSearch":
                self.step("WebSearch", {"query": item.get("query")})
            elif kind == "imageView":
                self.step("Read", {"file_path": item.get("path")})
        elif method == "item/completed":
            if item.get("type") == "agentMessage" and str(item.get("text") or "").strip():
                self.lead(item["text"])
            if item.get("type") == "imageGeneration" and drawn(item):  # one it painted by itself
                keep = ROOT / "reports" / "drawn" / f"{time.strftime('%Y%m%d_%H%M%S')}.png"
                keep.parent.mkdir(parents=True, exist_ok=True)
                keep.write_bytes(drawn(item))
            self.crew.look(self.run)
        elif method == "turn/completed":
            self.result = params.get("turn") or {}
        elif method == "account/rateLimits/updated":
            window = (params.get("rateLimits") or {}).get("primary") or {}
            full = (params.get("rateLimits") or {}).get("rateLimitReachedType")
            if window:
                self.crew.usage({"utilization": (window.get("usedPercent") or 0) / 100, "resetsAt": window.get("resetsAt"),
                                 "status": "rejected" if full else "allowed"}, "chatgpt")

    def peek(self, method, item):
        kind, book = item.get("type"), self.run.peek
        from crew import describe
        if kind == "reasoning" and method == "item/completed":
            book.note("think", self.role, "\n\n".join(item.get("summary") or item.get("content") or []))
        elif kind in ("commandExecution", "fileChange", "mcpToolCall", "webSearch"):
            what = {"commandExecution": lambda: describe("Bash", {"command": item.get("command")}), "fileChange": lambda: "Change files",
                    "mcpToolCall": lambda: describe(str(item.get("tool")), {}), "webSearch": lambda: describe("WebSearch", {"query": item.get("query")})}[kind]()
            if method == "item/started":
                book.did(item.get("id"), self.role, what, item.get("command") or item.get("arguments") or item.get("changes") or item.get("query") or "")
            elif method == "item/completed":
                book.got(item.get("id"), item.get("aggregatedOutput") or item.get("result") or item.get("error") or item.get("status"), item.get("status") in ("failed", "declined"))

    def answer(self, method, p):
        if method == "item/commandExecution/requestApproval":
            command = p.get("command") or (self.items.get(p.get("itemId")) or {}).get("command")
            return {"decision": "accept" if self.may("Bash", {"command": command or ""}) else "decline"}
        if method == "item/fileChange/requestApproval":
            changes = (self.items.get(p.get("itemId")) or {}).get("changes") or []
            paths = [c.get("path") for c in changes] + [(c.get("kind") or {}).get("move_path") for c in changes if isinstance(c.get("kind"), dict)]
            return {"decision": "accept" if self.may("Edit", {"paths": [x for x in paths if x]}) else "decline"}
        if method == "item/tool/requestUserInput":
            questions = p.get("questions") or []
            reply = self.crew.ask(self.run.key, "AskUserQuestion", {"questions": [{"question": q["question"], "header": q.get("header", ""), "options": q.get("options") or []} for q in questions]})
            said = (reply.get("updatedInput") or {}).get("answers") or {}
            return {"answers": {q["id"]: {"answers": [str(said.get(q["question"], reply.get("message") or "You pick"))]} for q in questions}}
        if method == "mcpServer/elicitation/request":
            if p.get("mode", "form") != "form" or (p.get("requestedSchema") or {}).get("properties"):
                return {"action": "decline"}  # it wants something typed or a link opened, and that's not for us to fill in
            return {"action": "accept" if self.may(f"mcp__{p.get('serverName')}__use", {"message": p.get("message")}) else "decline", "content": {}}
        if method == "item/permissions/requestApproval":
            return {"permissions": {}}
        raise UserError("Afterdark doesn't do that.")


class Gemini(Other):
    """Speaks the Agent Client Protocol, which is Google's supported way to put Antigravity in another app."""
    def go(self):
        run = self.run
        command, args, env = self.gate()
        self.talk = talk = Talk(run, find("gemini"), {**os.environ}, {"jsonrpc": "2.0"})
        self.said, self.thought, self.quiet, self.tools = "", "", True, {}
        hello = talk.ask("initialize", {"protocolVersion": 1, "clientInfo": {"name": "game-crew", "title": "Afterdark", "version": "1"},
                                        "clientCapabilities": {"fs": {"readTextFile": False, "writeTextFile": False}, "terminal": False}}, self.hear)
        can = hello.get("agentCapabilities") or {}
        servers = [{"name": GATE, "command": command, "args": args, "env": [{"name": k, "value": v} for k, v in env.items()]}]
        first = True
        try:
            if run.session and can.get("loadSession"):
                made = talk.ask("session/load", {"sessionId": run.session, "cwd": str(ROOT), "mcpServers": servers}, self.hear)
                made, first = {"sessionId": run.session, **(made or {})}, False
            else:
                made = talk.ask("session/new", {"cwd": str(ROOT), "mcpServers": servers}, self.hear)
        except UserError as err:
            if re.search(r"auth|sign|log ?in|credential", str(err), re.I):
                save(DATA / "gemini.json", {"ok": False})
                raise UserError("Gemini isn't signed in. Open Settings and press Sign in next to it.")
            raise
        self.started(made["sessionId"])
        modes = made.get("modes") or {}
        ask_first = next((m["id"] for m in modes.get("availableModes") or [] if m.get("id") in ("default", "ask", "review")), None)
        if ask_first and modes.get("currentModeId") != ask_first:
            talk.ask("session/set_mode", {"sessionId": run.session, "modeId": ask_first}, self.hear)
        self.quiet = False
        prompt = [{"type": "text", "text": (self.brief + "\n\nThe owner says:\n\n" if first else "") + self.text}]
        if (can.get("promptCapabilities") or {}).get("image"):
            prompt += [{"type": "image", "mimeType": mimetypes.guess_type(p.name)[0] or "image/png", "data": base64.b64encode(p.read_bytes()).decode()} for p in self.shots]
        result = talk.ask("session/prompt", {"sessionId": run.session, "prompt": prompt}, self.hear, None)
        self.flush()
        save(DATA / "gemini.json", {"ok": True})
        if result.get("stopReason") not in ("end_turn", None):
            raise UserError({"max_tokens": "It ran out of room to answer.", "refusal": "Gemini wouldn't do that one."}.get(result["stopReason"], f"It stopped early: {result['stopReason']}."))

    def flush(self):
        thought, self.thought = self.thought, ""
        self.run.peek.note("think", self.role, thought)
        said, self.said = self.said, ""
        if said.strip():
            self.lead(said)

    def tool(self, call):
        """Their tool call in our words."""
        kind, title, raw = call.get("kind") or "other", str(call.get("title") or ""), call.get("rawInput") or {}
        raw = raw if isinstance(raw, dict) else {}
        paths = [x.get("path") for x in call.get("locations") or [] if x.get("path")]
        paths += [c["path"] for c in call.get("content") or [] if isinstance(c, dict) and c.get("type") == "diff" and c.get("path")]
        name = (re.match(r"(?:mcp_+\w+?_+)?([a-z_]+)", title) or [""])[0].split("game_crew_")[-1]
        if GATE in title or name in ("ask_owner", "hand_off"):
            return "gate", raw  # the gate asks about each Studio call itself
        if kind not in ("execute", "edit", "delete", "move") and name in self.crew.studio_tools():
            return f"mcp__{studio.NAME}__{name}", raw
        if kind == "execute":
            return "Bash", {"command": raw.get("command") or raw.get("CommandLine") or title.split(" [current")[0]}
        if kind in ("edit", "delete", "move"):
            return "Edit", {"paths": sorted(set(paths)), "file_path": paths[0] if paths else ""}
        if kind in ("read", "search", "fetch", "think"):
            return {"read": "Read", "search": "Grep", "fetch": "WebFetch", "think": "Read"}[kind], {"path": paths[0] if paths else title}
        return title or "Something", raw

    def hear(self, m):
        method, params = m.get("method", ""), m.get("params") or {}
        if method == "session/request_permission":
            return self.talk.on_the_side(m, self.permit)
        if "id" in m and method:
            return self.talk.say({"id": m["id"], "error": {"code": -32601, "message": "Not supported"}})
        if method != "session/update" or self.quiet:  # loading a session plays it all back
            return
        update = params.get("update") or {}
        kind = update.get("sessionUpdate")
        if kind == "agent_thought_chunk":
            self.thought += (update.get("content") or {}).get("text") or ""
            return
        if kind == "agent_message_chunk":
            if self.thought:
                self.flush()
            self.said += (update.get("content") or {}).get("text") or ""
            return
        if kind in ("tool_call", "tool_call_update"):
            self.flush()
            call = self.tools.setdefault(update.get("toolCallId"), {})
            call.update({k: v for k, v in update.items() if v})
            if kind == "tool_call":
                tool, args = self.tool(call)
                self.step(str(call.get("title") or "Working") if tool == "gate" else tool, args)
                self.run.peek.did(update.get("toolCallId"), self.role, str(call.get("title") or tool), call.get("rawInput") or args)
            elif update.get("status") in ("completed", "failed"):
                self.crew.look(self.run)
                self.run.peek.got(update.get("toolCallId"), call.get("rawOutput") or [c.get("content") or c for c in call.get("content") or []], update["status"] == "failed")

    def permit(self, p):
        call = {**self.tools.get((p.get("toolCall") or {}).get("toolCallId"), {}), **{k: v for k, v in (p.get("toolCall") or {}).items() if v}}
        tool, args = self.tool(call)
        yes = tool == "gate" or self.may(tool, args)
        if yes and tool.startswith("mcp__"):
            self.crew.grants.append((self.run.key, tool, args))  # so the gate doesn't ask the same thing again
        want = "allow_once" if yes else "reject_once"
        option = next((o for o in p.get("options") or [] if o.get("kind") == want), None)
        return {"outcome": {"outcome": "selected", "optionId": option["optionId"]} if option else {"outcome": "cancelled"}}


OTHERS = {"chatgpt": ChatGPT, "gemini": Gemini}
