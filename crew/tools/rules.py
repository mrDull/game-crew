"""What the owner wants every time. Everyone gets these before they make something, and the critic checks them one by one.

  python tools/rules.py list
  python tools/rules.py add "Shop buttons show the price in Robux on the button itself" --about menus

Add one when the owner asks for a change that would count for the next game or the next thing too. Write what to do, not what went wrong,
so it makes sense without the chat. A change that's only about this one thing isn't a rule.
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))
import desk  # noqa: E402


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    does = p.add_subparsers(dest="do", required=True)
    does.add_parser("list")
    a = does.add_parser("add")
    a.add_argument("text")
    a.add_argument("--about", choices=list(desk.ABOUT), default="everything")
    args = p.parse_args()
    if args.do == "add":
        try:
            desk.rule({"text": args.text, "about": args.about, "by": "crew"})
        except desk.UserError as err:
            sys.exit(str(err))
    print(desk.rules_text() or "No rules yet.")


if __name__ == "__main__":
    main()
