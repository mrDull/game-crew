"""Connects to Roblox Studio's own MCP server, for the crew and for the connection check in Settings."""
import json
import os
import queue
import subprocess
import threading
import time
from pathlib import Path

NAME = os.environ.get("STUDIO_MCP_NAME", "Roblox_Studio")
WINDOWS = os.name == "nt"
HIDDEN = {"creationflags": 0x08000000} if WINDOWS else {}


def server():
    """How to start it, or None if Studio isn't installed. This is Roblox's documented command."""
    if WINDOWS:
        bat = Path(os.environ.get("LOCALAPPDATA", "")) / "Roblox" / "mcp.bat"
        return {"type": "stdio", "command": "cmd.exe", "args": ["/c", str(bat)]} if bat.exists() else None
    mac = Path("/Applications/RobloxStudio.app/Contents/MacOS/StudioMCP")
    return {"type": "stdio", "command": str(mac), "args": []} if mac.exists() else None


def kill(proc):
    if WINDOWS:
        subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True, **HIDDEN)
    else:
        proc.kill()


def check(limit=25):
    """Really talks to Studio. Doesn't use Claude."""
    how = server()
    if not how:
        return {"ok": False, "text": "Roblox Studio's MCP server isn't on this computer. Update Studio, open it once, and turn on Assistant Settings, MCP Servers."}
    try:
        proc = subprocess.Popen([how["command"], *how["args"]], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                text=True, encoding="utf-8", errors="replace", **HIDDEN)
    except OSError as err:
        return {"ok": False, "text": f"Studio's MCP server wouldn't start: {err}"}
    lines, end = queue.Queue(), time.time() + limit

    def listen():
        for line in proc.stdout:
            lines.put(line)
        lines.put(None)
    threading.Thread(target=listen, daemon=True).start()

    def say(message):
        proc.stdin.write(json.dumps({"jsonrpc": "2.0", **message}) + "\n")
        proc.stdin.flush()

    def ask(number, method, params):
        say({"id": number, "method": method, "params": params})
        while True:
            line = lines.get(timeout=max(end - time.time(), .1))
            if line is None:
                raise OSError("it closed")
            try:
                reply = json.loads(line)
            except ValueError:
                continue
            if reply.get("id") == number and "method" not in reply:
                if "error" in reply:
                    raise OSError(reply["error"].get("message", "it said no"))
                return reply.get("result") or {}

    try:
        ask(1, "initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "game-crew", "version": "1"}})
        say({"method": "notifications/initialized"})
        tools = [t.get("name") for t in ask(2, "tools/list", {}).get("tools", [])]
        games, running = [], False
        while "list_roblox_studios" in tools and time.time() < end:  # Studio takes a moment to say hello
            text = "".join(c.get("text", "") for c in ask(3, "tools/call", {"name": "list_roblox_studios", "arguments": {}}).get("content", []))
            try:
                found = json.loads(text).get("studios", [])
                running = running or bool(found)
                games = [str(s.get("name") or "a game") for s in found if s.get("mode") != "Unavailable" and "not open" not in str(s.get("state")).lower()]
            except (ValueError, AttributeError):
                games = []
            if games or time.time() > end - limit + 8:
                break
            time.sleep(1)
        if games:
            return {"ok": True, "tools": len(tools), "games": games, "text": "Connected. Open in Studio: " + ", ".join(games)}
        return {"ok": running, "tools": len(tools), "games": [], "text": "Connected to Roblox Studio. Open a game in it and the crew can work on it." if running else
                "The connection works, but Roblox Studio isn't answering. Open it and check that Studio as MCP server is on under Assistant Settings, MCP Servers."}
    except (OSError, queue.Empty, ValueError) as err:
        return {"ok": False, "text": f"Studio's MCP server didn't answer{': ' + str(err) if str(err) else ''}. Restart Roblox Studio and check again."}
    finally:
        kill(proc)
