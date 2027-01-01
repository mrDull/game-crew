"""The bot that plays the game by itself and measures it. How to use it is in playbook/playbot.md.

  python tools/play.py ready night-market --minutes 5     makes games/night-market/bot_run.luau
  python tools/play.py last night-market                  what the newest run measured, and what has to be fixed
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))
import plays  # noqa: E402


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    does = p.add_subparsers(dest="do", required=True)
    a = does.add_parser("ready")
    a.add_argument("game")
    a.add_argument("--minutes", type=float, default=5)
    does.add_parser("last").add_argument("game")
    args = p.parse_args()
    if args.do == "ready":
        try:
            file, minutes = plays.ready(args.game, args.minutes)
        except plays.UserError as err:
            sys.exit(str(err))
        print(f"1. Start the playtest.\n2. In Server: execute_luau with the code  --run roblox/PlayBotServer.luau\n3. In Client: execute_luau with the code  --run {file}  and timeout {int(minutes * 60) + 60}\n"
              "4. Stop the playtest, then run: python tools/play.py last " + args.game)
        if not (ROOT / "games" / args.game / "bot.luau").is_file():
            print(f"There's no games/{args.game}/bot.luau yet, so the bot only walks around. Write it first, it's in playbook/playbot.md.")
        return
    r = plays.last(args.game)
    if not r:
        sys.exit("The bot hasn't finished a run on this game yet.")
    gap, at = plays.gaps(r)
    print(f"Played {plays.clock(r['seconds'])}. First number up at {r.get('first')} s. Longest stretch with nothing new: {plays.clock(gap)} from {plays.clock(at)}. {r.get('fps')} frames a second, {r.get('slow')}% slow ones.")
    print(f"Walked {r.get('walked')} studs, used {r.get('prompts')} prompts, did the main move {r.get('acts')} times, died {r.get('died')}, stuck {r.get('stuck')}.")
    for t, what in plays.rows_of(r.get("news"))[:40]:
        print(f"  {plays.clock(t)}  {what}")
    bad = plays.wrong(r)
    print("\nHas to be fixed:\n" + "\n".join(f"- {w}" for w in bad) if bad else "\nNothing to fix. It can't feel fun though, so say what a person should try.")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
