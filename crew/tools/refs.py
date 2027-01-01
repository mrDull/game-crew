"""Real Roblox games to look at before you make anything. Look at these instead of guessing what good is.

  python tools/refs.py game "cooking tycoon"       257 real games: genre, visits, players, and what their art does well
  python tools/refs.py game --genre simulation     the most played ones in a genre
  python tools/refs.py menu "pet shop"             400 screenshots of real shops, bags, rewards, boards and screens while playing
  python tools/refs.py icon "coin"                 icons and logos.  Also: thumbnail, map
  python tools/refs.py post "sword slash"          328 posts by Roblox creators: effects, animation, maps, menus, sound
  python tools/refs.py get game-steal-a-brainrot menu-stud-shop        downloads the pictures into data/refs so you can open them

From github.com/isaiahagi/roblox-ai. The pictures belong to the games and people who made them: learn sizes, layout, colors and light from them.
Never copy their art, logo, characters or name, and never put these files in a game.
"""
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "refs"
KINDS = ("game", "menu", "icon", "thumbnail", "map", "post")
SAME = {"shop": "store buy gamepass", "inventory": "bag backpack", "reward": "daily login", "hud": "interface screen", "tycoon": "simulator factory", "cooking": "food restaurant pizza kitchen cook bake diner burger", "restaurant": "food cook pizza diner", "scary": "horror", "horror": "scary doors",
        "pet": "egg hatch adopt", "fight": "battlegrounds combat", "obby": "platformer escape", "slash": "sword cut", "gun": "shooter fps", "car": "racing drive vehicle", "map": "environment city terrain"}


@lru_cache(None)
def shelf():
    return json.loads((ROOT / "app" / "refs.json").read_text(encoding="utf-8"))


def split(text):
    return re.findall(r"[a-z]+|\d+", str(text or "").lower())


def find(kind, text="", genre="", most=12):
    want, out = [w for w in split(text) if len(w) > 2], []
    fits = lambda w, words: any(x == w or x.rstrip("s") == w.rstrip("s") or len(w) > 3 and x.startswith(w) for x in words)
    for a in shelf()["items"]:
        if a["kind"] != kind or genre and genre.lower() not in (str(a.get("genre")) + " " + str(a.get("sub"))).lower():
            continue
        name, rest = split(a["name"]), split(" ".join(str(a.get(k) or "") for k in ("about", "genre", "sub", "note", "by")))
        score = sum(max(4 * fits(w, name), 2 * fits(w, rest), *(1.5 * (fits(s, name) or fits(s, rest)) for s in SAME.get(w, "-").split())) for w in want)
        if want and not score:
            continue
        out.append((-score, -(a.get("playing") or 0), a["id"], a))
    return [r[-1] for r in sorted(out, key=lambda r: r[:3])[:most]]


def pictures(a):
    """Downloads one reference's pictures and says where they are."""
    made, data = [], shelf()
    for path in a.get("pics") or ([a["path"]] if a.get("path") else []):
        target = OUT / f"{a['id']}{'_' + Path(path).stem if a.get('pics') else ''}{Path(path).suffix.lower()}"
        if not target.exists():
            url = f"https://raw.githubusercontent.com/{data['repo']}/{data['commit']}/{urllib.parse.quote(path)}"
            with urllib.request.urlopen(url, timeout=60) as res:
                got = res.read(30_000_000)
            OUT.mkdir(parents=True, exist_ok=True)
            target.write_bytes(got)
        made.append(target)
    return made


def short(n):
    for size, letter in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if (n or 0) >= size:
            return f"{n / size:.1f}{letter}"
    return str(n or 0)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    args = sys.argv[1:]
    if args[:1] == ["get"] and len(args) > 1:
        every = {a["id"]: a for a in shelf()["items"]}
        for one in args[1:13]:
            if one not in every:
                sys.exit(f"There's nothing called {one}.")
            if every[one]["kind"] == "post":
                print(f"{one} is a post, open it in a browser: {every[one]['url']}")
                continue
            try:
                for f in pictures(every[one]):
                    print(f"GOT {f.relative_to(ROOT).as_posix()}")
            except (urllib.error.URLError, OSError) as err:
                sys.exit(f"Couldn't download {one}: {err}")
        return print("Open each one. Write down what you measured, not what you liked. Never copy the art itself.")
    if not args or args[0] not in KINDS:
        sys.exit(__doc__)
    kind, words, genre = args[0], args[1:], ""
    if "--genre" in words:
        at = words.index("--genre")
        genre, words = (words[at + 1:at + 2] or [""])[0], words[:at] + words[at + 2:]
    found = find(kind, " ".join(words), genre)
    if not found:
        sys.exit("Nothing like that. Try one plain word." + (" Genres: " + ", ".join(sorted({a["genre"] for a in shelf()["items"] if a["kind"] == "game"})) if kind == "game" else ""))
    for a in found:
        if kind == "game":
            print(f"{a['id']}\n  {a['name']} by {a['by']}. {a['genre']}, {a['sub']}. {short(a['visits'])} visits, {short(a['playing'])} playing on Dec 5, 2026. {a['note']}")
        elif kind == "post":
            print(f"{a['name']} by @{a['by']}, {a['date']}, {a['about']}\n  {a['url']}")
        else:
            print(f"{a['id']}\n  {a['name']}, {a['about']}")
    if kind != "post":
        print("\nNext: python tools/refs.py get <ids>, then open the pictures.")


if __name__ == "__main__":
    main()
