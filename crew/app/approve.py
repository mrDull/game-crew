"""Passes Claude Code's permission questions to the app and waits for the owner's answer.

Claude Code starts this by itself. If the app can't be reached, the answer is always no.
"""
import json
import os
import sys
import threading
import urllib.request

TOOL = {
    "name": "approve",
    "description": "Ask the owner to approve an action.",
    "inputSchema": {
        "type": "object",
        "properties": {"tool_name": {"type": "string"}, "input": {"type": "object"},
                       "tool_use_id": {"type": "string"}},
        "required": ["tool_name", "input"],
    },
}


HAND_OFF = {
    "name": "hand_off",
    "description": "Give jobs to crew members who run on a different AI, wait for them and get their reports. They start fresh, so put everything they need in each job: "
                   "what to make, file paths, the look, and how you'll know it's done. Jobs in one call run at the same time, so only put jobs together that don't depend on each other.",
    "inputSchema": {"type": "object", "required": ["jobs"], "properties": {"jobs": {"type": "array", "minItems": 1, "maxItems": 4, "items": {
        "type": "object", "required": ["agent", "job"], "properties": {
            "agent": {"type": "string", "description": "Their name, like modeler"}, "job": {"type": "string"}, "title": {"type": "string", "description": "The job in a few words"}}}}}},
}


DRAW = {
    "name": "draw",
    "description": "Have ChatGPT paint a picture and save it in the project. For concept art: what a room, a character, a prop or a whole screen should feel like before anybody builds it. "
                   "Also for flat menu decoration with clear=true, which cuts out the background. Never for something that has to be exact, like text, numbers or a layout to scale. About a minute each.",
    "inputSchema": {"type": "object", "required": ["prompt", "save"], "properties": {
        "prompt": {"type": "string", "description": "What's in it, the style, camera, light, colors as codes, and what must not be in it"},
        "save": {"type": "string", "description": "Where, like games/diner/board/kitchen_art.png"},
        "pictures": {"type": "array", "maxItems": 4, "items": {"type": "string"}, "description": "Files in the project it should look at first, like the mockup it has to follow"},
        "clear": {"type": "boolean", "description": "True for a single thing with no background, like a banner or an icon"}}},
}


def ask(args, path=""):
    try:
        req = urllib.request.Request(
            os.environ["STUDIO_ASK_URL"] + path, data=json.dumps(args).encode(),
            headers={"Content-Type": "application/json", "X-Ask-Key": os.environ["STUDIO_ASK_KEY"],
                     "X-Run": os.environ.get("STUDIO_RUN", "")})
        # Skip any system proxy, since this never leaves the computer.
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(req, timeout=12 * 3600) as res:
            reply = json.load(res)
        if path or reply.get("behavior") in ("allow", "deny"):
            return reply
    except Exception as err:
        print(err, file=sys.stderr)
    if path == "/draw":
        return {"text": "The picture didn't work. Go on without it.", "bad": True}
    if path:
        return {"text": "Couldn't reach them. Do the job yourself.", "bad": True}
    return {"behavior": "deny", "message": "The owner couldn't be reached. Stop and tell them."}


def handle(method, params):
    if method == "initialize":
        return {"protocolVersion": params.get("protocolVersion", "2024-11-05"),
                "capabilities": {"tools": {}}, "serverInfo": {"name": "owner", "version": "1.0"}}
    if method == "tools/list":
        return {"tools": [TOOL, HAND_OFF, DRAW]}
    if method == "tools/call" and params.get("name") in ("hand_off", "draw"):
        reply = ask(params.get("arguments") or {}, "/crew" if params["name"] == "hand_off" else "/draw")
        return {"content": [{"type": "text", "text": reply["text"]}], "isError": bool(reply.get("bad"))}
    if method == "tools/call":
        return {"content": [{"type": "text", "text": json.dumps(ask(params.get("arguments") or {}))}]}
    if method == "ping":
        return {}
    return None


lock = threading.Lock()


def reply_to(message):
    result = handle(message["method"], message.get("params") or {})
    reply = {"jsonrpc": "2.0", "id": message["id"]}
    if result is None:
        reply["error"] = {"code": -32601, "message": "Not supported"}
    else:
        reply["result"] = result
    with lock:
        print(json.dumps(reply), flush=True)


def main():
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    for line in sys.stdin:
        try:
            message = json.loads(line)
        except ValueError:
            continue
        if "id" not in message or "method" not in message:
            continue
        # Each on its own, because a hand-off can take a while and approvals can't wait for it.
        threading.Thread(target=reply_to, args=(message,)).start()


if __name__ == "__main__":
    main()
