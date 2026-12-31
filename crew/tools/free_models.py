"""Download free models from the list in app/free.json into library/free. No key needed.

  python tools/free_models.py restaurant-bits              the whole pack
  python tools/free_models.py restaurant-bits/food_burger  just one

They're by Kay Lousberg (KayKit) and Kenney, and in the public domain (CC0), so you can use them in any game.
Each pack is locked to the exact version that was checked.
"""
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import glb

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "library" / "free"


def get(pack, path, target):
    if target.exists():
        return
    url = f"https://raw.githubusercontent.com/{pack['repo']}/{pack['commit']}/{urllib.parse.quote(path)}"
    with urllib.request.urlopen(url, timeout=60) as res:
        data = res.read(30_000_000)
    target.parent.mkdir(parents=True, exist_ok=True)
    part = target.with_name(target.name + ".part")
    part.write_bytes(data)
    part.replace(target)


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    want, _, one = sys.argv[1].partition("/")
    pack = next((p for p in json.loads((ROOT / "app" / "free.json").read_text(encoding="utf-8")) if p["id"] == want), None)
    models = [m for m in pack["models"] if not one or m["n"] == one] if pack else []
    if not models:
        sys.exit("That isn't on the list.")
    folder = OUT / want
    # The models look for their colors in a picture next to them.
    beside = lambda m: Path("Textures") / Path(m["t"]).name if m.get("x") == ".glb" else Path(m["t"]).name
    todo = {(m["t"], folder / beside(m)) for m in models if m["t"]} | {(m["f"], folder / f"{m['n']}{m.get('x', '.fbx')}") for m in models}
    try:
        with ThreadPoolExecutor(8) as pool:
            list(pool.map(lambda job: get(pack, *job), todo))
    except (urllib.error.URLError, TimeoutError) as err:
        sys.exit(f"The download stopped: {err}. Try again and it picks up where it left off.")
    for m in models:  # Kenney's files point at a picture beside them. Put it inside, or it's gray in Roblox
        if m.get("x") == ".glb":
            file, picture = folder / f"{m['n']}.glb", folder / beside(m)
            data = file.read_bytes()
            full = glb.embed(data, lambda uri: picture.read_bytes())
            if full is not data:
                file.write_bytes(full)
    (folder / "LICENSE.txt").write_text(f"{pack['name']} by {pack['by']}. License: CC0 1.0, public domain.\nhttps://github.com/{pack['repo']}\n", encoding="utf-8")
    print(f"Added {len(models)} model{'s' * (len(models) != 1)} to library/free/{want}")


if __name__ == "__main__":
    main()
