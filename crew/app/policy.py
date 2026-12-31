"""Decides what the crew may do without asking. Claude Code checks these rules itself. ChatGPT and Gemini go through here."""
import re
import shlex
from pathlib import Path

from store import ROOT

LOOKING = {"ls", "cat", "rg", "grep", "head", "tail", "wc", "pwd", "find", "nl", "file", "stat", "tree", "dir", "type", "get-content", "get-childitem", "select-string"}
RISKY = re.compile(r"^(-exec(dir)?|-ok(dir)?|-delete|-f(print|ls).*|--pre(=.*)?|--hostname-bin(=.*)?|-z|--search-zip|-o|--output(=.*)?)$")


def plain(command):
    """The words of one simple command, or None if it does more than one thing."""
    command = str(command or "").strip()
    try:
        words = shlex.split(command.replace("\\", "/"))
    except ValueError:
        return None
    # Shells get wrapped around what was really asked for.
    if len(words) >= 3 and re.fullmatch(r"(.*/)?(ba|z|da)?sh(\.exe)?", words[0]) and re.fullmatch(r"-l?i?c", words[1]):
        return plain(words[2]) if len(words) == 3 else None
    if len(words) >= 3 and re.fullmatch(r"(.*/)?(powershell|pwsh)(\.exe)?", words[0], re.I) and words[-2].lower() in ("-command", "-c"):
        return plain(words[-1])
    if re.search(r"[;&|`$<>\n\r(){}]", command):
        return None
    return words


def runs(words, rule):
    """Does this command fit a rule like `python tools/clip.py *`?"""
    want = rule.split()
    if len(words) < 2 or want[0] != "python" or not re.fullmatch(r"python3?(\.exe)?", Path(words[0]).name, re.I):
        return False
    script = Path(words[1])
    return (script if script.is_absolute() else ROOT / script).resolve() == (ROOT / want[1]).resolve()


def within(path, rule):
    target = Path(str(path))
    target = (target if target.is_absolute() else ROOT / target).resolve()
    base = (ROOT / rule.replace("/**", "").replace("**", "")).resolve()
    return target == base or (rule.endswith("**") and base in target.parents)


def safe_here(tool, args, mode, studio):
    """What Automatic adds: work inside this folder, store models and credits. Putting things online and unknown commands still ask."""
    def inside(p):
        return p and within(p, "**") and not any(within(p, f"{d}/**") for d in ("app", "data", ".claude", "tools"))
    if tool in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
        paths = args.get("paths") or [args.get("file_path") or args.get("notebook_path")]
        return bool(paths) and all(inside(p) for p in paths)
    if tool in ("Bash", "PowerShell"):
        words = plain(args.get("command"))
        if not words:
            return False
        if runs(words, "python tools/skill_run.py *"):
            return mode != "plan"
        if words[0] in ("mkdir", "cp", "mv", "touch"):
            paths = [w for w in words[1:] if not re.fullmatch(r"-[prnv]+", w)]
            return bool(paths) and all(inside(p) for p in paths)
        return False
    if tool.startswith("mcp__meshy"):
        return mode != "plan"
    return mode == "build" and tool in [f"mcp__{studio}__{t}" for t in ("insert_asset", "open_plugin")]


def fine(tool, args, allow, ask):
    """True if it's allowed right away. Everything else is the owner's call."""
    if tool.startswith("mcp__"):
        return tool in allow and not any(tool == r or tool.startswith(r + "__") for r in ask)
    if tool == "Bash":
        words = plain(args.get("command"))
        if not words or any(runs(words, r[5:-1]) for r in ask if r.startswith("Bash(")):
            return False
        if words[0].lower() in LOOKING:
            return not any(RISKY.match(w) for w in words[1:])
        return any(runs(words, r[5:-1]) for r in allow if r.startswith("Bash("))
    if tool == "Edit":
        paths = args.get("paths") or [args.get("file_path")]
        return bool(paths) and all(p and any(within(p, r[5:-1]) for r in allow if r.startswith("Edit(")) for p in paths)
    return tool in allow
