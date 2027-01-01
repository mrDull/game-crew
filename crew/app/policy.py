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


# The lead plans and checks. Making things is the crew's job, and each one reads their own guide first.
MAKERS = {"execute_luau": "builder for the map and light, ui-artist for menus, scripter for code, or playtester to check and measure", "multi_edit": "scripter, or ui-artist for menus",
          "insert_asset": "builder", "store_image": "ui-artist"}
# Studio's own AI. The owner doesn't want any of it, in any mode.
STUDIO_AI = ("generate_mesh", "generate_scene", "generate_material", "generate_texture", "generate_procedural_model", "generate_avatar", "generate_animation",
             "generate_animation_from_video", "segment_mesh", "auto_setup_avatar", "subagent")


def studio_ai(tool):
    """Why Studio's built-in AI stays off, or None for every other tool."""
    short = tool.split("__")[-1]
    if not tool.startswith("mcp__") or not (short in STUDIO_AI or short.startswith("generate_")) or tool.startswith("mcp__meshy"):
        return None
    return ("Studio's built-in AI is turned off in this app, because what it makes isn't good enough. Make it properly instead: models with `tools/assets.py find` or Blender, "
            "surfaces with `tools/stock.py find surface`, whole rooms with `blender/mockup.py`, animation with key poses in Blender or Luau.")


AI_TOOLS = "mcp__.*__(generate_.*|" + "|".join(t for t in STUDIO_AI if not t.startswith("generate_")) + ")"
LEAD_TOOLS = "Bash|PowerShell|Edit|Write|MultiEdit|Agent|Task|mcp__.*__(" + "|".join(MAKERS) + ")|" + AI_TOOLS


def from_file(args):
    """`--run games/diner/models/place.luau` as the code means: run that file. Big scripts never have to go through the AI. Gives (new args, what's wrong)."""
    found = re.fullmatch(r"\s*--\s*run[: ]\s*(\S[^\n]*?\.luau)\s*", str(args.get("code") or ""))
    if not found:
        return None, None
    path = (ROOT / found[1].strip("`\"'")).resolve()
    if not any(within(path, f"{d}/**") for d in ("games", "library", "blender", "roblox")):
        return None, "Only .luau files inside games, library, blender or roblox can be run like that."
    if not path.is_file():
        return None, f"There's no file {found[1]}."
    if path.stat().st_size > 400_000:
        return None, f"{found[1]} is too big for one go. Split it up."
    return {**args, "code": path.read_text(encoding="utf-8")}, None


def changes(args):
    """Does this Luau change the place? Measuring and LookCheck don't."""
    return bool(re.search(r"Instance\.new|:Clone\(|:Destroy\(|\.Parent\s*=[^=]|:PivotTo\(|:ClearAllChildren|LoadAsset|CreateMeshPart|\.Source\s*=[^=]|:Fill(Block|Region|Ball)|:ScaleTo\(|\.(Color|Size|CFrame|Position|Material|Transparency|Brightness|Ambient|Technology|ClockTime|Text|Image)\s*=[^=]", str(args.get("code") or args)))


def scoring(args):
    return bool(re.search(r"tools[\\/]score\.py[\"']?\s+add", str(args.get("command"))))


def not_the_leads(tool, args):
    """Why the lead shouldn't do this itself, or None if it's fine."""
    crew = sorted(f.stem for f in (ROOT / ".claude" / "agents").glob("*.md"))
    who = None
    if tool in ("Agent", "Task"):
        kind = args.get("subagent_type") or "general-purpose"
        return None if kind in crew or kind in ("Explore", "Plan") else f"{kind} isn't in the crew and hasn't read any of the guides. Pick from: {', '.join(crew)}."
    if tool.startswith("mcp__"):
        who = MAKERS.get(tool.split("__")[-1])
    elif tool in ("Bash", "PowerShell"):
        if scoring(args):
            return "Only the critic scores work. Send it to critic with the pictures and the style page, and don't say what you think of it."
        who = "modeler, builder for a mockup, or vfx-artist for effects" if re.search(r"tools[\\/]blender\.py", str(args.get("command"))) else None
    elif tool in ("Edit", "Write", "MultiEdit"):
        path = str(args.get("file_path") or "").replace("\\", "/")
        if path.endswith((".luau", ".lua")):
            who = "scripter"
        elif path.endswith(".py"):
            who = "modeler, or vfx-artist for effects"
    return who and f"You're the lead, so you don't make this yourself. Give it to {who} with the Agent tool. Put everything they need in the job: which place, what's there now, sizes, the style page, the picture to match and what done looks like. Then check what they made."
