"""Run a script that came with one of the shelf's skills. Other people wrote these, so on Normal the owner says yes first.

  python tools/skill_run.py blockforge make.py games/x/wolf.py games/x/models/wolf --final
  python tools/skill_run.py roblox-map prove.py minimal --in      from inside the script's own folder

It never sees your keys, so it can't upload or spend anything. Scripts for Blender are opened in Blender by themselves.
"""
import os
import re
import subprocess
import sys
from pathlib import Path

import blender
import skill

ROOT = Path(__file__).resolve().parent.parent
PYLIB = ROOT / "data" / "pylib"
SECRET = re.compile(r"KEY|TOKEN|SECRET|PASSW|COOKIE|CREDENTIAL|ROBLOSECURITY", re.I)


def surroundings():
    env = {k: v for k, v in os.environ.items() if not SECRET.search(k)}
    env.update(PYTHONUTF8="1", PYTHONPATH=os.pathsep.join(filter(None, [str(PYLIB), os.environ.get("PYTHONPATH")])), PYTHONDONTWRITEBYTECODE="1")
    if blender.find():
        env["BLENDER_BIN"] = env["BLENDER_EXE"] = blender.find()
    return env


def main():
    args = sys.argv[1:]
    if len(args) < 2:
        sys.exit(__doc__)
    home, inside = skill.folder(args[0]), "--in" in args
    rest = [a for a in args[2:] if a != "--in"]
    script = next((p.resolve() for p in (home / "scripts" / args[1], home / args[1]) if p.is_file()), None)
    if not script or home.resolve() not in script.parents or script.suffix != ".py":
        sys.exit(f"{args[1]} isn't a Python script in {home.name}. It has: " + ", ".join(str(p.relative_to(home)) for p in sorted(home.rglob("*.py"))[:60]))
    text = script.read_text(encoding="utf-8", errors="replace")
    command = [sys.executable, str(script), *rest]
    if re.search(r"^\s*(import bpy|from bpy)", text, re.M):  # these only run inside Blender
        command = [blender.find() or sys.exit("This one needs Blender. Get it at blender.org."), "-b", "--factory-startup", "--python-exit-code", "1", "-P", str(script), "--", *[a for a in rest if a != "--"]]
    try:
        sys.exit(subprocess.run(command, cwd=script.parent if inside else ROOT, env=surroundings(), timeout=3000).returncode)
    except subprocess.TimeoutExpired:
        sys.exit("Stopped after 50 minutes.")


if __name__ == "__main__":
    main()
