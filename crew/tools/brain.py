"""The crew's shared memory: short linked notes in data/brain, which also opens as an Obsidian vault.

  python tools/brain.py add lesson "Short title" "What to do next time, because of what happened" --who ui-artist --game "Night Diner" --about "ui, shop"
  python tools/brain.py recall "shop buttons"        what the crew already learned about this
  python tools/brain.py recent                       the newest notes

Kinds: lesson (what to do next time), decision (what was picked and what wasn't), bug (the real cause and the fix),
research (a number or fact with its source and date), recipe (exact settings that worked and scored well).
It only writes inside data/brain.
"""
import argparse
import datetime
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BRAIN = ROOT / "data" / "brain"
KINDS = {"lesson": "Lessons", "decision": "Decisions", "bug": "Bugs", "research": "Research", "recipe": "Recipes"}
CREW = sorted(p.stem for p in (ROOT / ".claude" / "agents").glob("*.md")) + ["lead", "owner"]
COLORS = {"Lessons": 0x7C9BFF, "Decisions": 0xF5B84B, "Bugs": 0xFF6B6B, "Research": 0x4FD1C5, "Recipes": 0x8BE36B, "Crew": 0xC792EA, "Games": 0xFFFFFF}


def clean(text, room):
    return " ".join(str(text).split())[:room].strip()


def filename(title):
    name = re.sub(r"[^\w\- ]+", "", title, flags=re.A).strip(" .-_")[:70].strip()
    return name if name and not re.fullmatch(r"(con|prn|aux|nul|com\d|lpt\d)", name, re.I) else f"Note {datetime.date.today():%m%d}"


def parse(file):
    text = file.read_text(encoding="utf-8", errors="replace")
    head = dict(re.findall(r"^(\w+): (.*)$", text.split("\n---", 1)[0], re.M)) if text.startswith("---") else {}
    body = re.sub(r"\A---.*?\n---\n", "", text, flags=re.S)
    title = re.search(r"^# (.+)$", body, re.M)
    words = re.sub(r"^# .+$|^(Related|From|Game): .*$", "", body, flags=re.M).strip()
    return {"file": file.relative_to(ROOT).as_posix(), "title": title[1] if title else file.stem, "kind": head.get("kind", "note"), "who": head.get("who", ""),
            "game": head.get("game", ""), "date": head.get("date", ""), "about": head.get("about", ""), "text": words,
            "links": re.findall(r"\[\[([^\]|#]+)", body), "at": file.stat().st_mtime}


def notes():
    """Everything the crew wrote, newest first. Not the hub pages."""
    found = [parse(f) for kind in KINDS.values() for f in (BRAIN / kind).glob("*.md")]
    return sorted(found, key=lambda n: (n["date"], n["at"]), reverse=True)


def set_up():
    """Colors and starting page, so the folder looks right the moment Obsidian opens it."""
    BRAIN.mkdir(parents=True, exist_ok=True)
    look = BRAIN / ".obsidian"
    if not look.exists():
        look.mkdir()
        (look / "graph.json").write_text(json.dumps({"colorGroups": [{"query": f"path:{k}", "color": {"a": 1, "rgb": v}} for k, v in COLORS.items()],
                                                     "showArrow": False, "nodeSizeMultiplier": 1.4, "lineSizeMultiplier": 0.8, "repelStrength": 12}, indent=1), encoding="utf-8")
        (look / "app.json").write_text('{"defaultViewMode": "preview"}', encoding="utf-8")


def hubs():
    """The pages that tie notes together: one per crew member, one per game, and Home."""
    every = notes()
    groups = {}
    for n in every:
        if n["who"]:
            groups.setdefault(("Crew", n["who"]), []).append(n)
        if n["game"]:
            groups.setdefault(("Games", n["game"]), []).append(n)
    for (home, name), rows in groups.items():
        lines = [f"# {name}", ""]
        for kind, plural in KINDS.items():
            mine = [n for n in rows if n["kind"] == kind]
            if mine:
                lines += [f"## {plural}", *(f"- [[{Path(n['file']).stem}]] {n['date']}" for n in mine), ""]
        (BRAIN / home).mkdir(exist_ok=True)
        (BRAIN / home / f"{filename(name)}.md").write_text("\n".join(lines), encoding="utf-8")
    lines = ["# Home", "", f"{len(every)} notes from the crew. They write here after every job and read it before the next one.", "", "## Newest", *(f"- [[{Path(n['file']).stem}]]" for n in every[:15])]
    for home in ("Games", "Crew"):
        names = sorted(name for h, name in groups if h == home)
        if names:
            lines += ["", f"## {home}", *(f"- [[{filename(n)}]]" for n in names)]
    (BRAIN / "Home.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def add(kind, title, text, who="", game="", about=""):
    title, text, game = clean(title, 90), str(text).strip()[:2500], clean(game, 60)
    about = ", ".join(w for w in (clean(a, 24).lower() for a in str(about).split(",")) if w)
    if len(title) < 6 or len(text) < 20:
        sys.exit("Give it a title and at least a sentence. A note nobody understands later isn't worth keeping.")
    set_up()
    import skill
    near = [h for h in skill.ask(f"{title} {about}", 12) if h["source"] == "brain" and Path(h["path"]).parent.name in KINDS.values()][:3]
    home = BRAIN / KINDS[kind]
    home.mkdir(exist_ok=True)
    file = home / f"{filename(title)}.md"
    again = file.exists()
    links = [f"Related: {' '.join('[[' + Path(h['path']).stem + ']]' for h in near if h['path'] != file.relative_to(ROOT).as_posix())}"] if any(h["path"] != file.relative_to(ROOT).as_posix() for h in near) else []
    if game:
        links.append(f"Game: [[{filename(game)}]]")
    if who:
        links.append(f"From: [[{filename(who)}]]")
    head = {"kind": kind, "who": who, "game": game, "about": about, "date": f"{datetime.date.today():%Y-%m-%d}"}
    file.write_text("---\n" + "\n".join(f"{k}: {v}" for k, v in head.items() if v) + f"\n---\n# {title}\n\n{text}\n" + ("\n" + "\n".join(links) + "\n" if links else ""), encoding="utf-8")
    hubs()
    return file, again, near


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    does = p.add_subparsers(dest="do", required=True)
    a = does.add_parser("add")
    a.add_argument("kind", choices=KINDS)
    a.add_argument("title")
    a.add_argument("text")
    a.add_argument("--who", choices=CREW, default="")
    a.add_argument("--game", default="")
    a.add_argument("--about", default="", help="a few topics with commas between them")
    does.add_parser("recall").add_argument("words", nargs="+")
    does.add_parser("recent")
    args = p.parse_args()
    if args.do == "add":
        file, again, near = add(args.kind, args.title, args.text, args.who, args.game, args.about)
        print(f"{'Updated' if again else 'Saved'} {file.relative_to(ROOT).as_posix()}")
        if near:
            print("Close to: " + "; ".join(h["title"] for h in near) + ". If one of them says the same thing, fix that one and delete neither without a reason.")
        return
    every = notes()
    if args.do == "recall":
        import skill
        want = {h["path"]: i for i, h in enumerate(skill.ask(" ".join(args.words), 12, ("brain",)))}
        every = sorted((n for n in every if n["file"] in want), key=lambda n: want[n["file"]])
    if not every:
        return print("Nothing in the brain about that yet.")
    for n in every[:12]:
        print(f"{n['kind']}: {n['title']} ({n['date']}{', ' + n['game'] if n['game'] else ''})\n  {clean(n['text'], 400)}\n  {n['file']}")


if __name__ == "__main__":
    main()
