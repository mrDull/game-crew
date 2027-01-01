"""Stands between ChatGPT or Gemini and Roblox Studio, so the same rules hold for all of them.

Passes Studio's tools through, but checks every call with the app first. Also lets them ask the owner a question.
"""
import json
import os
import subprocess
import sys
import threading

from approve import DRAW, HAND_OFF, ask
from policy import studio_ai

NAME = os.environ.get("GATE_NAME", "Roblox_Studio")
QUESTION = {
    "name": "ask_owner", "description": "Ask the owner a question with a few choices and wait for the answer. Use it for decisions that are theirs.",
    "inputSchema": {"type": "object", "required": ["question", "options"], "properties": {
        "question": {"type": "string"}, "header": {"type": "string", "description": "One or two words"},
        "options": {"type": "array", "minItems": 2, "maxItems": 4, "items": {
            "type": "object", "required": ["label"], "properties": {"label": {"type": "string"}, "description": {"type": "string"}}}}}}}
lock = threading.Lock()
OURS = [QUESTION, DRAW, *([HAND_OFF] if os.environ.get("GATE_CREW") else [])]


def out(message):
    with lock:
        print(json.dumps(message), flush=True)


def text(number, words, bad=False):
    out({"jsonrpc": "2.0", "id": number, "result": {"content": [{"type": "text", "text": words}], "isError": bad}})


class Studio:
    def __init__(self):
        how = json.loads(os.environ.get("GATE_SERVER") or "null")
        hidden = {"creationflags": 0x08000000} if os.name == "nt" else {}
        self.lists = set()
        try:
            self.proc = subprocess.Popen([how["command"], *how["args"]], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                         text=True, encoding="utf-8", errors="replace", **hidden) if how else None
        except OSError:
            self.proc = None
        if self.proc:
            threading.Thread(target=self.listen, daemon=True).start()

    def listen(self):
        for line in self.proc.stdout:
            try:
                message = json.loads(line)
            except ValueError:
                continue
            if message.get("id") in self.lists and "result" in message:
                self.lists.discard(message["id"])
                message["result"]["tools"] = [t for t in message["result"].get("tools") or [] if not studio_ai(f"mcp__{NAME}__{t.get('name')}")] + OURS
            out(message)
        self.proc = None

    def say(self, message):
        try:
            self.proc.stdin.write(json.dumps(message) + "\n")
            self.proc.stdin.flush()
            return True
        except (AttributeError, OSError):
            return False


def call(studio, message):
    number, params = message["id"], message.get("params") or {}
    name, args = str(params.get("name")), params.get("arguments") or {}
    if name in ("hand_off", "draw"):
        reply = ask(args, "/crew" if name == "hand_off" else "/draw")
        return text(number, reply["text"], bool(reply.get("bad")))
    if name == "ask_owner":
        question = {"question": str(args.get("question")), "header": str(args.get("header") or "Question")[:20], "options": args.get("options") or []}
        reply = ask({"tool_name": "AskUserQuestion", "input": {"questions": [question]}})
        answers = (reply.get("updatedInput") or {}).get("answers") or {}
        return text(number, "The owner said: " + "; ".join(map(str, answers.values())) if reply["behavior"] == "allow" and answers else reply.get("message") or "The owner said to pick for them.")
    reply = ask({"tool_name": f"mcp__{NAME}__{name}", "input": args, "gate": True})
    if reply["behavior"] != "allow":
        return text(number, reply.get("message") or "The owner said no.", True)
    message["params"] = {**params, "arguments": reply.get("updatedInput", args)}
    if not studio.say(message):
        text(number, "Roblox Studio isn't connected.", True)


def main():
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    studio = Studio()
    for line in sys.stdin:
        try:
            message = json.loads(line)
        except ValueError:
            continue
        method, number = message.get("method"), message.get("id")
        if method == "tools/call" and number is not None:
            threading.Thread(target=call, args=(studio, message), daemon=True).start()
        elif method == "tools/list" and studio.proc:
            studio.lists.add(number)
            studio.say(message)
        elif not studio.say(message) and number is not None and method:
            if method == "initialize":
                out({"jsonrpc": "2.0", "id": number, "result": {"protocolVersion": (message.get("params") or {}).get("protocolVersion", "2025-06-18"),
                                                                 "capabilities": {"tools": {}}, "serverInfo": {"name": "game-crew", "version": "1"}}})
            else:
                out({"jsonrpc": "2.0", "id": number, "result": {"tools": OURS} if method == "tools/list" else {}})
    if studio.proc:
        studio.proc.kill()


if __name__ == "__main__":
    main()
