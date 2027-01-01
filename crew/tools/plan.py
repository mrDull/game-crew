"""The plan for a game that's being built in steps. The app reads what you save here.

  python tools/plan.py show <game>                                  the facts, and how every step is going
  python tools/plan.py set <game>                                   saves games/<game>/steps.json as the plan, after checking it
  python tools/plan.py report <game> <step> --text "..." --made a b   what's there now, for whoever comes next
  python tools/plan.py keep <game> "..."                            something nobody may forget
  python tools/plan.py fact <game> f3 ok|broken --note "..."        you looked, and it's right or it isn't
  python tools/plan.py add <game> --id fix-gate --title "..." --stage polish --mode build --who scripter --job "..." --done "..." [--after id ...]
"""
import argparse
import json
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))
import builds  # noqa: E402


def drop(slug, wish):
    box = builds.folder(slug) / "inbox"
    box.mkdir(parents=True, exist_ok=True)
    name = f"{__import__('time').time_ns()}-{uuid.uuid4().hex[:6]}"
    (box / f"{name}.part").write_text(json.dumps(wish), encoding="utf-8")
    (box / f"{name}.part").rename(box / f"{name}.json")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    does = p.add_subparsers(dest="do", required=True)
    a = {name: does.add_parser(name) for name in ("show", "set", "report", "keep", "fact", "add")}
    for one in a.values():
        one.add_argument("game")
    a["report"].add_argument("step")
    a["report"].add_argument("--text", required=True)
    a["report"].add_argument("--made", nargs="*", default=[])
    a["keep"].add_argument("text")
    a["fact"].add_argument("id")
    a["fact"].add_argument("state", choices=["ok", "broken"])
    a["fact"].add_argument("--note", required=True)
    for name in ("id", "title", "stage", "mode", "who", "job"):
        a["add"].add_argument(f"--{name}", required=True)
    a["add"].add_argument("--done", nargs="+", required=True)
    a["add"].add_argument("--files", nargs="*", default=[])
    a["add"].add_argument("--after", nargs="*", default=[])
    args = p.parse_args()
    try:
        b = builds.get(args.game)
    except builds.UserError as err:
        sys.exit(str(err))
    if not b:
        sys.exit(f"{args.game} isn't being built in steps. The owner starts that from Games.")
    ids = [s["id"] for s in b["steps"]]
    if args.do == "show":
        print(builds.remember(args.game))
        for s in b["steps"]:
            print(f"{s['status']:8} {s['stage']:8} {s['id']}: {s['title']}" + (f" (try {s['tries'] + 1})" if s["tries"] else ""))
        return
    if args.do == "set":
        file = ROOT / "games" / args.game / "steps.json"
        try:
            rows = json.loads(file.read_text(encoding="utf-8"))
        except (OSError, ValueError) as err:
            sys.exit(f"Can't read games/{args.game}/steps.json: {err}")
        rows = rows.get("steps") if isinstance(rows, dict) else rows
        steps, wrong = builds.read_steps(args.game, rows, [s["id"] for s in b["steps"] if s["stage"] in ("plan", "look")])
        wrong += builds.whole(steps)
        if wrong:
            sys.exit("Not saved. Fix these:\n" + "\n".join(f"- {w}" for w in wrong[:40]))
        drop(args.game, {"do": "set", "steps": rows})
        print(f"Saved. {len(steps)} steps.")
    elif args.do == "report":
        if args.step not in ids:
            sys.exit("There's no step called " + args.step)
        gone = [m for m in args.made if not (ROOT / "games" / args.game / m.replace("\\", "/").removeprefix(f"games/{args.game}/")).exists()]
        if gone:
            sys.exit("These files aren't there: " + ", ".join(gone))
        drop(args.game, {"do": "report", "id": args.step, "text": args.text, "made": args.made})
        print("Saved.")
    elif args.do == "keep":
        if len(args.text.strip()) < 8:
            sys.exit("Write it as a whole sentence.")
        if len(b["facts"]) >= builds.KEEP:
            sys.exit(f"There are already {builds.KEEP}. Put it in the spec instead.")
        drop(args.game, {"do": "keep", "text": args.text})
        print("Saved. Everyone who works on this game gets it from now on.")
    elif args.do == "fact":
        if args.id not in [f["id"] for f in b["facts"]]:
            sys.exit("There's no fact " + args.id)
        drop(args.game, {"do": "fact", "id": args.id, "state": args.state, "note": args.note})
        print("Saved.")
    else:
        row = {k: getattr(args, k) for k in ("id", "title", "stage", "mode", "who", "job", "done", "files", "after")}
        _, wrong = builds.read_steps(args.game, [row], ids)
        if wrong:
            sys.exit("Not added. " + "; ".join(wrong))
        drop(args.game, {"do": "add", "step": row})
        print("Added.")


if __name__ == "__main__":
    main()
