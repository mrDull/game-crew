"""Download free models from the list in app/free.json into library/free. No key needed.

  python tools/free_models.py restaurant-bits              the whole pack
  python tools/free_models.py restaurant-bits/food_burger  just one

They're by Kay Lousberg (KayKit), Kenney and Quaternius, and in the public domain (CC0), so you can use them in any game.
Each pack is locked to the exact version that was checked.
"""
import json
import posixpath
import sys
import threading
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


def clean_ones(pack, models, folder):
    """These come in different formats, often with pictures or colors in other files. They all end up as one finished .glb each."""
    base = f"https://raw.githubusercontent.com/{pack['repo']}/{pack['commit']}/"
    shared, lock = {}, threading.Lock()

    def read(path):
        path = posixpath.normpath(path)
        if path.startswith(".."):
            return None
        with lock:
            gate = shared.setdefault(path, [threading.Lock(), None])
        with gate[0]:  # many models share a picture, so it's only downloaded once
            if gate[1] is None:
                with urllib.request.urlopen(base + urllib.parse.quote(path), timeout=60) as res:
                    gate[1] = res.read(60_000_000)
            return gate[1]

    def one(m):
        target = folder / f"{m['n']}.glb"
        if target.exists():
            return None
        try:
            data = glb.clean(m["f"], read(m["f"]), lambda uri: read(posixpath.join(posixpath.dirname(m["f"]), uri)), bool(pack.get("as_is")))
            data = glb.slim(data) if len(data) > 600_000 else data
        except (urllib.error.URLError, TimeoutError) as err:
            return f"{m['n']}: {err}"
        except (ValueError, KeyError, IndexError, TypeError) as err:
            return f"{m['n']} couldn't be read: {err}"
        target.parent.mkdir(parents=True, exist_ok=True)
        part = target.with_name(target.name + ".part")
        part.write_bytes(data)
        part.replace(target)
        shared.pop(posixpath.normpath(m["f"]), None)
    with ThreadPoolExecutor(8) as pool:
        bad = [b for b in pool.map(one, models) if b]
    if bad:
        sys.exit(f"{len(bad)} didn't work: {'; '.join(bad[:3])}. Try again and it picks up where it left off.")
    (folder / "LICENSE.txt").write_text(f"{pack['name']} by {pack['by']}. License: CC0 1.0, public domain.\nhttps://github.com/{pack['repo']}\n", encoding="utf-8")
    print(f"Added {len(models)} model{'s' * (len(models) != 1)} to library/free/{pack['id']}")


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    want, _, one = sys.argv[1].partition("/")
    pack = next((p for p in json.loads((ROOT / "app" / "free.json").read_text(encoding="utf-8")) if p["id"] == want), None)
    models = [m for m in pack["models"] if not one or m["n"] == one] if pack else []
    if not models:
        sys.exit("That isn't on the list.")
    folder = OUT / want
    if models[0].get("x") == ".glb":
        return clean_ones(pack, models, folder)
    # The models look for their colors in a picture next to them.
    todo = {(m["t"], folder / Path(m["t"]).name) for m in models if m["t"]} | {(m["f"], folder / f"{m['n']}{m.get('x', '.fbx')}") for m in models}
    try:
        with ThreadPoolExecutor(8) as pool:
            list(pool.map(lambda job: get(pack, *job), todo))
    except (urllib.error.URLError, TimeoutError) as err:
        sys.exit(f"The download stopped: {err}. Try again and it picks up where it left off.")
    (folder / "LICENSE.txt").write_text(f"{pack['name']} by {pack['by']}. License: CC0 1.0, public domain.\nhttps://github.com/{pack['repo']}\n", encoding="utf-8")
    print(f"Added {len(models)} model{'s' * (len(models) != 1)} to library/free/{want}")


if __name__ == "__main__":
    main()
