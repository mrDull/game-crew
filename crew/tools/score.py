"""The critic's scores. The app won't call work finished until the critic has passed it.

  python tools/score.py add library/diner/Oven_judge.png --score 7.5 --fix "Door handle is thinner than a finger, make it 0.3"
  python tools/score.py add games/diner/look/corner.png --score 8.7 --good "The lit order window pulls you in"
  python tools/score.py list

When the owner has rules for this kind of thing, a pass also needs --rules with the id of every one you checked, like --rules r1 r4.

Only the critic adds scores. A score counts for that exact file: change the picture and it needs a new one.
"""
import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))
import desk  # noqa: E402

FILE = ROOT / "data" / "scores.json"
PASS = 8.5


def load():
    try:
        return json.loads(FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    does = p.add_subparsers(dest="do", required=True)
    a = does.add_parser("add")
    a.add_argument("files", nargs="+")
    a.add_argument("--score", type=float, required=True)
    a.add_argument("--fix", default="")
    a.add_argument("--good", default="")
    a.add_argument("--rules", nargs="*", default=[], help="the owner's rules you checked and that it follows")
    does.add_parser("list")
    args = p.parse_args()
    scores = load()
    if args.do == "list":
        for path, rows in sorted(scores.items(), key=lambda r: -r[1][-1]["t"])[:40]:
            print(f"{rows[-1]['score']:.1f}  {path}  (try {len(rows)})  {rows[-1]['fix'] or rows[-1]['good']}")
        return
    if not 0 <= args.score <= 10:
        sys.exit("Scores go from 0 to 10.")
    if args.score < PASS and len(args.fix) < 15:
        sys.exit("Under 8.5 needs --fix with the exact thing to change, or nobody can fix it.")
    if args.score >= PASS and len(args.good) < 15:
        sys.exit("A pass needs --good with the choice that makes it that good. If you can't name one, it isn't a pass.")
    for name in args.files:
        file = (ROOT / name).resolve()
        if ROOT not in file.parents or not file.is_file():
            sys.exit(f"There's no file {name}")
        path = file.relative_to(ROOT).as_posix()
        if args.score >= PASS:
            left = [r for r in desk.rules_for(desk.sort_of(path)[0]) if r["id"] not in args.rules]
            if left:
                sys.exit("The owner has rules for this. Check each one against the picture, then add --rules with their ids. If it breaks one, it scores under 8.5.\n" + "\n".join(f"  {r['id']}: {r['text']}" for r in left))
        rows = scores.setdefault(path, [])
        rows.append({"score": round(args.score, 1), "fix": args.fix[:500], "good": args.good[:300], "at": file.stat().st_mtime, "t": int(time.time())})
        del rows[:-8]
        print(f"{path}: {args.score:.1f}, " + ("passed" if args.score >= PASS else "goes back"))
    FILE.parent.mkdir(exist_ok=True)
    part = FILE.with_suffix(".new")
    part.write_text(json.dumps(scores), encoding="utf-8")
    part.replace(FILE)


if __name__ == "__main__":
    main()
