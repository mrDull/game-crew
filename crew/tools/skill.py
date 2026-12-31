"""Use the crew's shelf of expert skills.

  python tools/skill.py find "steal game shop ui"        which skills fit, with the file to read
  python tools/skill.py ask "pets lag on phones"         answers from 1,300 Roblox notes
  python tools/skill.py note "DataStore Fundamentals" "UpdateAsync"    one part of one note

This only reads. To run a script that came with a skill, use tools/skill_run.py.
"""
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHELF = ROOT / "data" / "shelf"
VAULT = SHELF / "lihfolk" / "LihFolk Vault V2" / "_tools" / "vault.py"
DULL = set("a an and the for to of in on my is it with how make making fix when use game roblox".split())


def skills():
    for file in sorted(SHELF.glob("*/skills/*/SKILL.md")):
        head = file.read_text(encoding="utf-8", errors="replace")[:4000]
        about = re.search(r"^description:\s*(.*(?:\n[ \t]+.*)*)", head, re.M)
        yield file.parent, " ".join(about[1].strip(" >|\"'\n").split()) if about else ""


def folder(name):
    pack, _, short = name.rpartition("/")
    found = [d for d, _ in skills() if d.name == short and (not pack or d.parent.parent.name == pack)]
    if not found:
        sys.exit(f"No skill called {name} on the shelf. Try: python tools/skill.py find \"{name.replace('-', ' ')}\"")
    if len(found) > 1:
        sys.exit("More than one has that name. Pick one: " + ", ".join(f"{d.parent.parent.name}/{d.name}" for d in found))
    return found[0]


def find(words):
    want = {w.rstrip("s") for w in re.findall(r"[a-z0-9]+", words.lower())} - DULL
    ranked = []
    for home, about in skills():
        name, text = home.name.replace("-", " "), about.lower()
        score = sum(3 * (w in name) + (w in text) for w in want)
        if score:
            ranked.append((-score, home, about))
    if not ranked:
        return print("Nothing on the shelf fits. Try other words, or `ask` the notes.")
    for _, home, about in sorted(ranked, key=lambda r: (r[0], r[1].name))[:6]:
        print(f"{home.parent.parent.name}/{home.name}\n  read {(home / 'SKILL.md').relative_to(ROOT).as_posix()}\n  {about[:260]}")


def main():
    what, args = (sys.argv[1] if len(sys.argv) > 1 else ""), sys.argv[2:]
    if what not in ("find", "ask", "note") or not args:
        sys.exit(__doc__)
    if not (SHELF / "have.json").exists():
        sys.exit("The shelf is empty. The owner can fill it on Home, or run: python tools/install_skills.py --yes")
    if what == "find":
        return find(" ".join(args))
    sys.exit(subprocess.run([sys.executable, str(VAULT), *(["--read"] if what == "note" else []), *args], env={**os.environ, "PYTHONUTF8": "1"}).returncode)


if __name__ == "__main__":
    main()
