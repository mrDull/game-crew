"""Finds and downloads free surfaces, sounds, music and effect pictures. All public domain, no key needed.

  python tools/stock.py find surface "old red brick"         2,900 photo-real materials with bumps and shine, for realistic and painted places
  python tools/stock.py find sound "coin pickup"             8,700 sounds: clicks, hits, footsteps, doors, monsters, weather
  python tools/stock.py find sound "purchase" --family soft  button sounds that belong together. Families are listed below
  python tools/stock.py find music "calm shop loop"          4,900 songs and loops
  python tools/stock.py find effect "smoke"                  sparks, smoke, flares, slashes and glows for particles
  python tools/stock.py get surface-bricks074 sound-3fa9c1d2        puts them in library/surfaces, library/sounds, library/music or library/effects

Families of button sounds, 78 each, all named the same: arcade cinematic dreamy glass mechanical minimal organic rubber scifi soft studio zen.
Pick one family per game. Names: press release hover open close success error purchase reward level-up unlock notification toggle-on toggle-off and more.

Everything is locked to the version that was checked. The people who uploaded it said it's theirs to give away, and nobody can promise that for thousands of files:
listen to a song before you use it, and skip anything that sounds like one you know.
"""
import colorsys
import gzip
import hashlib
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PICTURES = ROOT / "data" / "pictures"
HOME = "https://raw.githubusercontent.com/mrDull/game-crew/main/pictures/"
KINDS = ("surface", "sound", "music", "effect")
FAMILIES = "arcade cinematic dreamy glass mechanical minimal organic rubber scifi soft studio zen".split()
SAME = {"coin": "coins money pickup gem", "buy": "purchase checkout cash register", "sell": "purchase cash coins", "click": "press button select tick", "button": "press click", "win": "success victory achievement fanfare jingle", "lose": "error fail failure lost",
        "fail": "error failure lose", "hit": "impact punch strike", "step": "footstep steps walk", "walk": "footstep steps", "explosion": "explode boom blast", "boom": "explosion blast", "door": "doors gate creak", "chest": "open unlock treasure wood", "sword": "blade slash swish metal",
        "swing": "swish whoosh swoosh", "whoosh": "swoosh swish woosh", "jump": "jumping hop bounce", "monster": "creature beast growl", "zombie": "zomby undead monster groan", "gun": "gunshot shot rifle pistol", "water": "splash river ocean waves", "fire": "flame burning campfire", "rain": "storm weather",
        "scary": "horror creepy dark spooky", "horror": "scary creepy dark spooky ambient", "happy": "cheerful upbeat fun jolly", "calm": "relaxing peaceful chill ambient soft", "shop": "store market town happy", "fight": "battle boss action combat", "boss": "battle epic fight", "sad": "melancholy emotional", "eat": "crunch bite chew food",
        "metal": "steel iron", "wood": "wooden planks plank", "floor": "tiles tile planks paving", "wall": "plaster bricks concrete facade", "brick": "bricks", "roof": "roofing shingle", "dirt": "ground soil mud", "road": "asphalt", "street": "asphalt road paving", "carpet": "fabric textile", "stone": "rock rocks cobblestone", "sidewalk": "paving pavement",
        "smoke": "fog cloud puff", "spark": "sparks star", "magic": "circle symbol light star", "glow": "light flare circle", "slash": "scratch slice trace", "lightning": "trace spark electric", "level": "level-up"}
TONES = {"red": (0, .05), "orange": (.05, .11), "brown": (.04, .12), "yellow": (.11, .19), "green": (.2, .45), "blue": (.5, .7), "purple": (.7, .85), "pink": (.85, .98)}


@lru_cache(None)
def shelf():
    return json.loads(gzip.decompress((ROOT / "app" / "stock.json.gz").read_bytes()).decode("utf-8"))


@lru_cache(None)
def listed(kind):
    data = shelf()
    if kind == "surface":
        seen, out = {}, []
        for i, (repo, name, sort, color, files, _) in enumerate(data["surfaces"]):
            row = seen[sort] = seen.get(sort, -1) + 1
            out.append({"id": f"surface-{name.lower()}", "name": name, "about": sort, "color": color, "repo": repo, "files": files, "by": "Poly Haven" if "polyhaven" in data["repos"][repo][0] else "ambientCG",
                        "sheet": "surfaces-" + sort.replace(" ", "-") + ".webp", "row": row // 10 + 1, "col": row % 10 + 1, "kb": 0})
        return out
    return [{"id": f"{kind}-{check[:8]}", "name": name, "about": about, "by": by, "kb": kb, "repo": repo, "path": path, "check": check}
            for repo, path, check, name, about, by, kb in data[{"sound": "sounds", "music": "music", "effect": "effects"}[kind]]]


def split(text):
    return re.findall(r"[a-z]+|\d+", re.sub(r"([a-z])([A-Z])", r"\1 \2", str(text)).lower())


def same_word(a, b):
    return a == b or a.rstrip("s") == b.rstrip("s") or len(a) > 3 and b.startswith(a)


def tone(words, color):
    """How well a surface's color fits words like dark or red."""
    r, g, b = (int(color[i:i + 2], 16) / 255 for i in (1, 3, 5))
    hue, bright, full = colorsys.rgb_to_hls(r, g, b)
    score = 0
    for w in words:
        if w in ("dark", "black"):
            score += 2 if bright < (.3 if w == "dark" else .17) else -2
        elif w in ("light", "white", "bright"):
            score += 2 if bright > (.55 if w != "white" else .72) else -2
        elif w in ("gray", "grey"):
            score += 2 if full < .12 else -2
        elif w in TONES:
            low, high = TONES[w]
            score += 2 if full > .12 and (low <= hue <= high or w == "red" and hue > .95) else -2
    return score


def find(kind, text, most=12, family=""):
    asked = [w for w in split(text) if len(w) > 1]
    colors = [w for w in asked if kind == "surface" and w in {*TONES, "dark", "black", "light", "white", "bright", "gray", "grey"}]
    want = [w for w in asked if w not in colors]
    out = []
    for a in listed(kind):
        if family and a["about"] != f"UI SFX {family}":
            continue
        name, about, score, missed = split(a["name"]), split(a["about"]), 0, 0
        for w in want:
            best = max([5 if any(same_word(w, x) for x in name) else 0, 3 if any(same_word(w, x) for x in about) else 0,
                        *(2.5 if any(same_word(s, x) for x in name) else 1.5 if any(same_word(s, x) for x in about) else 0 for s in SAME.get(w, SAME.get(w.rstrip("s"), "")).split())])
            score += best
            missed += not best
        if want and (not score or missed > len(want) // 2):
            continue
        score += tone(colors, a["color"]) if colors else 0
        if not want and not colors and not family or colors and score < 1:
            continue
        out.append((-score + missed * 2, len(name), a["id"], a))
    return [r[-1] for r in sorted(out, key=lambda r: r[:3])[:most]]


def fetch(url, most=40_000_000):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "GameCrew"}), timeout=90) as res:
        return res.read(most)


def picture(name):
    """A page of small pictures, kept after the first time. None if there isn't one."""
    here = ROOT / "app" / "free" / name
    if here.exists():
        return here
    check = json.loads((ROOT / "app" / "pictures.json").read_text(encoding="utf-8")).get(name)
    kept = PICTURES / name
    if not check:
        return None
    if kept.exists() and hashlib.sha256(kept.read_bytes()).hexdigest()[:16] == check:
        return kept
    try:
        data = fetch(HOME + name)
    except (urllib.error.URLError, OSError):
        return None
    if hashlib.sha256(data).hexdigest()[:16] != check:
        return None
    PICTURES.mkdir(parents=True, exist_ok=True)
    kept.write_bytes(data)
    return kept


def link(a, path):
    repo, commit = shelf()["repos"][a["repo"]]
    return f"https://raw.githubusercontent.com/{repo}/{commit}/{urllib.parse.quote(path)}"


def grab(a, kind, folder=None):
    """Downloads one and returns the files it made."""
    folder = folder or ROOT / "library" / {"surface": "surfaces", "sound": "sounds", "music": "music", "effect": "effects"}[kind]
    folder.mkdir(parents=True, exist_ok=True)
    made = []
    if kind == "surface":
        for part, path in zip(("color", "normal", "rough", "metal", "opacity"), a["files"]):
            if path:
                target = folder / f"{a['name']}_{part}{Path(path).suffix.lower()}"
                if not target.exists():
                    target.write_bytes(fetch(link(a, path)))
                made.append(target)
    else:
        family = a["about"][7:] + "_" if a["about"].startswith("UI SFX ") else ""
        target = folder / f"{family}{re.sub(r'[^A-Za-z0-9-]+', '_', a['name']).strip('_')[:50] or kind}_{a['check'][:4]}{Path(a['path']).suffix.lower()}"
        if not target.exists():
            data = fetch(link(a, a["path"]))
            if hashlib.sha256(data).hexdigest()[:16] != a["check"]:
                raise ValueError(f"{a['id']} isn't the file that was checked, so it wasn't kept")
            target.write_bytes(data)
        made.append(target)
    note, line = folder / "CREDITS.txt", f"{made[0].name}: {a['name']} from {a['about']} by {a['by'] or 'unknown'}. CC0, public domain. {link(a, a['path'] if kind != 'surface' else a['files'][0])}"
    old = note.read_text(encoding="utf-8") if note.exists() else ""
    if made[0].name + ":" not in old:
        note.write_text(old + line + "\n", encoding="utf-8")
    return made


def by_id(one):
    kind = one.split("-")[0]
    return (next((a for a in listed(kind) if a["id"] == one), None), kind) if kind in KINDS else (None, kind)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    args = sys.argv[1:]
    if len(args) >= 3 and args[0] == "find" and args[1] in KINDS:
        kind, family = args[1], ""
        words = args[2:]
        if "--family" in words:
            at = words.index("--family")
            family = (words[at + 1:at + 2] or [""])[0]
            words = words[:at] + words[at + 2:]
            if family not in FAMILIES:
                sys.exit("The families are " + ", ".join(FAMILIES))
        found = find(kind, " ".join(words), 14, family)
        if not found:
            sys.exit("Nothing like that. Try one plain word.")
        for a in found:
            if kind == "surface":
                sheet = picture(a["sheet"])
                where = f"Picture: {sheet.relative_to(ROOT).as_posix()}, row {a['row']}, number {a['col']} from the left" if sheet else "no picture right now"
                print(f"{a['id']}\n  {a['about']}, mostly {a['color']}, by {a['by']}. {where}")
            else:
                print(f"{a['id']}\n  {a['name']}, from {a['about']}, {a['kb']:,} KB")
        print("\nOpen the picture before you pick. Each row has 10." if kind == "surface" else "\nMeasure it before you use it, and look at it with tools/soundsheet.py." if kind in ("sound", "music") else "")
    elif args[:1] == ["get"] and len(args) > 1:
        jobs = []
        for one in args[1:]:
            a, kind = by_id(one)
            if not a:
                sys.exit(f"There's nothing called {one}. Look with: python tools/stock.py find")
            jobs.append((a, kind))

        def go(job):
            try:
                return [f"GOT {f.relative_to(ROOT).as_posix()}" for f in grab(*job)]
            except (urllib.error.URLError, OSError, ValueError) as err:
                return [f"FAILED {job[0]['id']}: {err}"]
        with ThreadPoolExecutor(6) as pool:
            lines = [line for done in pool.map(go, jobs) for line in done]
        print("\n".join(lines))
        if any(k == "surface" for _, k in jobs):
            print("The name without _color is what blender/mockup.py and blender/surface.py use, like library/surfaces/Bricks074. In Studio they go in a SurfaceAppearance or a MaterialVariant, 8 to 12 studs per tile.")
        if any(line.startswith("FAILED") for line in lines):
            sys.exit(1)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
