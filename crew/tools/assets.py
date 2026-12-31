"""The librarian: finds finished models before anybody makes new ones.

  python tools/assets.py find "oven counter kitchen"          what we have, with size in studs, triangles and where its picture is
  python tools/assets.py kits                                 the packs, and what each is good for
  python tools/assets.py sets                                 finished groups for blender/mockup.py, like a whole cooking wall
  python tools/assets.py get restaurant-bits/stove_multi restaurant-bits/wall_doorway      puts them in library/free

Free packs are by Kay Lousberg (KayKit) and Kenney, public domain. Also looks through what the crew made and packs the owner added with tools/add_pack.py.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ABOUT = {"restaurant-bits": "Walls with order windows and doors, counters, stoves, sinks, fridges, tables, chairs, crates and food. Pieces snap at 6 studs, walls are 12 by 12",
         "furniture-bits": "Beds, sofas, shelves, lamps, rugs, plants, tables. For homes, lobbies and cozy games",
         "dungeon-remastered": "Stone walls, floors, stairs, pillars, barrels, chests, banners, torches. Pieces snap at 12 studs",
         "halloween-bits": "Graves, fences, trees, pumpkins, candles, coffins, a crypt",
         "city-builder-bits": "Small city buildings, roads and cars. Good behind a map, too simple to stand next to",
         "medieval-hexagon-pack": "Small villages, castles, hills and trees. Good for boards, maps and backgrounds",
         "space-base-bits": "Space base domes, landers, solar panels, cargo",
         "city-blocks": "Houses, roads, parks and a fountain on 16 stud tiles that snap together. Bright and rounded", "mini-arena": "Sandy arena: walls, gate, stairs, columns, statue, banner, trophy. Pieces snap at 6 studs",
         "racing": "Cars, a motorbike, 30 stud track pieces, tents and trees", "platformer": "Obby platforms, coins, blocks, flag, clouds", "shooter": "Blasters, low walls, platforms, a flying enemy",
         "prototype-bits": "Plain test shapes, doors, boxes and targets for gray boxes",
         "character-pack-adventures": "Knight, mage, rogue, barbarian and their weapons", "character-pack-skeletons": "Skeleton enemies and their weapons"}
SAME = {"oven": "stove", "cooker": "stove", "grill": "stove", "couch": "armchair couch", "sofa": "couch", "seat": "chair", "booth": "couch table", "desk": "table", "cupboard": "cabinet", "refrigerator": "fridge", "freezer": "fridge",
        "stool": "chair stool", "register": "kitchencounter", "counter": "kitchencounter counter", "burger": "burger", "tomb": "grave", "light": "lamp lantern candle torch", "bookshelf": "shelf book", "vehicle": "car", "house": "building house", "window": "window orderwindow", "crate": "crate box", "tree": "tree"}


def own_packs():
    """Packs the owner added with tools/add_pack.py."""
    return [(json.loads(f.read_text(encoding="utf-8")), f.parent) for f in sorted((ROOT / "library" / "packs").glob("*/pack.json"))]


def catalog():
    out = []
    for pack in json.loads((ROOT / "app" / "free.json").read_text(encoding="utf-8")):
        for i, m in enumerate(pack["models"]):
            file = ROOT / "library" / "free" / pack["id"] / f"{m['n']}{m.get('x', '.fbx')}"
            out.append({"id": f"{pack['id']}/{m['n']}", "name": m["n"], "pack": pack["name"], "size": [round(v * pack["scale"], 1) for v in m["s"]], "tris": m["k"], "scale": pack["scale"],
                        "sheet": f"app/free/{pack['id']}.webp", "row": i // 10 + 1, "col": i % 10 + 1, "file": file if file.exists() else None, "free": True})
    for pack, home in own_packs():
        for i, m in enumerate(pack["models"]):
            out.append({"id": (home / m["f"]).relative_to(ROOT).as_posix(), "name": m["n"], "pack": pack["name"], "size": [round(v * pack["scale"], 1) for v in m["s"]], "tris": m["k"], "scale": pack["scale"],
                        "sheet": (home / "sheet.png").relative_to(ROOT).as_posix(), "row": i // 10 + 1, "col": i % 10 + 1, "file": home / m["f"], "free": False})
    for file in (ROOT / "library").rglob("*.fbx"):
        name = file.relative_to(ROOT).as_posix()
        if not name.startswith(("library/free/", "library/packs/")):
            picture = next((p for p in (file.with_name(f"{file.stem}_check.png"), file.with_suffix(".png")) if p.exists()), None)
            out.append({"id": name, "name": file.stem, "pack": "made by the crew", "size": None, "tris": None, "scale": 1, "sheet": picture and picture.relative_to(ROOT).as_posix(), "row": 0, "col": 0, "file": file, "free": False})
    return out


def split(text):
    return re.findall(r"[a-z]+|\d+", re.sub(r"([a-z])([A-Z])", r"\1 \2", text).lower())


def find(words, most=16):
    want = [w.rstrip("s") for w in split(words) if len(w) > 2]
    groups = [{w, *SAME.get(w, "").split()} for w in want]
    ranked = []
    for a in catalog():
        name, pack = "".join(split(a["name"])), a["pack"].lower() + " " + a["id"].lower()
        hits = sum(3 if any(t in name for t in g) else 1 if any(t in pack for t in g) else 0 for g in groups)
        if hits and any(t in name for g in groups for t in g):
            ranked.append((-hits, len(a["name"]), a["id"], a))
    return [r[-1] for r in sorted(ranked, key=lambda r: r[:3])[:most]]


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    what, args = (sys.argv[1] if len(sys.argv) > 1 else ""), sys.argv[2:]
    if what == "kits":
        packs = json.loads((ROOT / "app" / "free.json").read_text(encoding="utf-8"))
        for p in packs:
            print(f"{p['id']}: {len(p['models'])} models. {ABOUT.get(p['id'], '')}.\n  every piece in one picture: app/free/{p['id']}.webp")
            print("  " + ", ".join(m["n"] for m in p["models"]))
        for p, home in own_packs():
            print(f"{p['name']} (the owner added this one): {len(p['models'])} models, license: {p['license']}\n  every piece in one picture: {home.relative_to(ROOT).as_posix()}/sheet.png")
            print("  " + ", ".join(m["n"] for m in p["models"]))
    elif what == "sets":
        for name, one in json.loads((ROOT / "app" / "sets.json").read_text(encoding="utf-8")).items():
            print(f"{name}: {one['about']}\n  needs " + " ".join(sorted({i['m'] for i in one['items']})))
    elif what == "find" and args:
        found = find(" ".join(args))
        if not found:
            sys.exit("Nothing like that in the library. Try a plainer word, then look in the Creator Store with Studio's search_asset, then make it.")
        for a in found:
            size = f"{a['size'][0]} x {a['size'][1]} wide, {a['size'][2]} tall in studs, {a['tris']:,} triangles" if a["size"] else "our own"
            where = f"{a['sheet']}, row {a['row']}, number {a['col']} from the left" if a["row"] else a["sheet"] or "no picture"
            print(f"{a['id']}\n  {size}. {'Already here' if a['file'] else 'Free, not downloaded yet'}. Picture: {where}")
        print("\nOpen the picture before you pick. A picture has 10 models in each row.")
    elif what == "get" and args:
        import free_models
        for one in args:
            sys.argv = ["free_models.py", one]
            free_models.main()
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
