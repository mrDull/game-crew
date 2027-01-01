"""Every game idea the owner already saw, a check for repeats, and random cards to start new ideas from.

  python tools/ideas.py past                          what was pitched before and what the owner said
  python tools/ideas.py check                         is anything in reports/pitches.json a repeat?
  python tools/ideas.py check "Name. What you do in it"   the same for one idea
  python tools/ideas.py spark 12                      random cards, never the same hand twice
  python tools/ideas.py scratch "Name" "why"          the owner said in chat that they're done with an idea or a game
"""
import argparse
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))
import desk  # noqa: E402

DEALT = ROOT / "data" / "sparks.json"
HANDS = """throw it to someone who can't see you|hold your breath|pull on a rope with someone else|copy a shape with your body|whistle to call things|dig and hope the roof holds|roll something bigger than you
draw a line that becomes real|swap places with whatever you look at|freeze when it turns around|tie two things together|steer something with no brakes|guess who's lying|balance by leaning with the whole team|shrink and grow
take apart something that's still running|hide in plain sight as an object|herd things that don't listen|aim by sound only|break your own floor|wear someone else's face|bounce off other players|paint over other people's paint
grab a ledge at the last second|tame it by walking slowly|talk a crowd into something|race backwards|patch leaks faster than they open|launch yourself|sort things at a speed you choose|catch what falls from a friend
bet on what happens next|build a path while someone walks on it|plug wires in by color in the dark|slide on anything flat|trade without showing what you have|wake something up on purpose|carry a light others need|stretch your arms too far"""
PLACES = """a lost and found the size of a city|the inside of a claw machine|a moving company on a cliff|a school for villains|a museum after closing|an airport that only loses bags|under a bed|a wedding on a ship|a zoo run by the animals
a mall the day before it's torn down|a hotel elevator|a giant's pocket|a theme park built wrong|a weather station|a storage auction|the last house on a flooding street|a toy factory's reject pile|a wrestling ring in a library
a train that can't stop|an island on a turtle|a prison made of sand|a talent show nobody rehearsed|a space station with one bathroom|a car wash|a haunted thrift store|a stadium during a blackout|a beehive|a snow globe someone shakes
a fake town for testing disasters|a tunnel between two countries|a cloud farm|a carnival at closing time|a dentist for monsters|a skyscraper window crew|an ice rink in spring|a movie set with no script"""
RULES = """everyone shares one life|the map gets smaller when somebody wins|you can only keep what you can hide|the best player becomes the boss|you can't see your own score, only others can|dying makes you useful|every round one rule is a lie
sound is dangerous|you own it until someone laughs|things remember who hurt them|the floor belongs to whoever touched it last|you get stronger by giving things away|one person knows the plan|the building is alive|time only moves when you do
you can sell your mistakes|every door leads somewhere else each day|the loser picks the next map|size is a resource you spend|nothing can be picked up alone|what you build today is tomorrow's enemy|you're late and it gets later
the crowd votes live|it only works while two people stand still|you can undo one thing per round|the weather is made by players|whatever you pay comes back to rob you|your base is on your back"""
CROWDS = """two strangers forced to cooperate|one against seven|two teams that need the same thing|a boss and workers who can quit|friends who each know half|everyone for themselves until a bell rings|a crowd that watches and bets
one big server project that takes a day|a chain where each player's work feeds the next|a player who's secretly helping the other side|old players who train new ones|a family of five with one car"""
FEELS = """laughing because it went wrong|I can't believe I got away with that|one more try|everybody look at mine|I knew it was you|please don't wake up|we barely made it|it's finally mine|that was my fault and it was worth it|what is that
I've got a plan|nobody else has this|don't touch anything|hold on, hold on, NOW|wait, it does that?|I'm telling everyone"""


def deal(n):
    """Cards picked by chance, so ideas don't all start from the same place. Skips what came up lately."""
    decks = {k: [c for line in v.splitlines() for c in line.split("|")] for k, v in
             (("You", HANDS), ("Where", PLACES), ("Rule", RULES), ("Who with", CROWDS), ("Feels like", FEELS))}
    try:
        lately = json.loads(DEALT.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        lately = []
    draw, hands = random.SystemRandom(), []
    for _ in range(n):
        hand = {}
        for kind, deck in decks.items():
            left = [c for c in deck if c not in lately] or deck
            hand[kind] = draw.choice(left)
            lately.append(hand[kind])
        hands.append(hand)
    DEALT.parent.mkdir(exist_ok=True)
    DEALT.write_text(json.dumps(lately[-90:]), encoding="utf-8")
    return hands


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    does = p.add_subparsers(dest="do", required=True)
    does.add_parser("past")
    does.add_parser("check").add_argument("idea", nargs="?")
    does.add_parser("spark").add_argument("many", nargs="?", type=int, default=12)
    s = does.add_parser("scratch")
    s.add_argument("name")
    s.add_argument("why", nargs="?", default="")
    args = p.parse_args()
    if args.do == "past":
        print(desk.past(200) or "Nothing yet. This is the first round.")
    elif args.do == "spark":
        for i, hand in enumerate(deal(max(1, min(args.many, 24))), 1):
            print(f"{i}. " + ". ".join(f"{k}: {v}" for k, v in hand.items()))
        print("\nTake two or three parts of a hand, not all five. Bend them until it's a game. Skip any hand that gives you nothing.")
    elif args.do == "scratch":
        try:
            row = desk.scratch(args.name, args.why)
        except desk.UserError as err:
            sys.exit(str(err))
        print(f"Scratched {row['name']}. It won't be pitched again.")
    else:
        if args.idea:
            name, _, rest = args.idea.partition(".")
            old = desk.seen_before({"name": name, "hook": rest or name, "play": ""})
            found = [({"name": name}, old)] if old else []
        else:
            found = desk.repeats()
        for new, old in found:
            print(f"REPEAT: {new['name']} is too close to {old['name']} ({desk.SAID.get(old['status'], 'already pitched')}): {old['hook']}")
        named = [{"name": args.idea.partition(".")[0]}] if args.idea else desk.pitches()
        same = [(p, desk.taken(p["name"])) for p in named]
        for p, g in same:
            if g:
                print(f"NAME TAKEN: {g['name']} is on the charts with {g['playing']:,} players. Rename {p['name']}, and make sure it isn't the same game.")
        if not args.idea:
            for p in named:
                sure = desk.proof(p)
                print(f"{p['name']}: {sure['level']}. {sure['why']}")
        if found or any(g for _, g in same):
            sys.exit(1)
        print("No repeats.")


if __name__ == "__main__":
    main()
