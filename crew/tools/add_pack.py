"""Adds a model pack you downloaded, so the crew can search it and build with it.

  python tools/add_pack.py ~/Downloads/kitchen-pack.zip
  python tools/add_pack.py ~/Downloads/kitchen-pack.zip --name "Kitchen" --by "Kenney" --license CC0 --tall 5.5
  python tools/add_pack.py --list

Works with a .zip or a folder that has .fbx, .glb, .gltf or .obj files in it. Only models and their pictures get copied, nothing in it runs.
--tall says how many studs the tallest model should be. Without it, the sizes are guessed. Check them in `tools/assets.py find`.
Packs you bought or downloaded stay on this computer in library/packs. Look at the pack's license before you use it in a game.
"""
import argparse
import json
import re
import shutil
import subprocess
import struct
import sys
import zipfile
from pathlib import Path
from urllib.parse import unquote

sys.path.insert(0, str(Path(__file__).resolve().parent))
import glb

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "library" / "packs"
MODELS, EXTRAS = (".glb", ".fbx", ".gltf", ".obj"), (".png", ".jpg", ".jpeg", ".tga", ".mtl", ".bin")
MOST, BIGGEST = 1500, 3_000_000_000


def read(source):
    """Every useful file as (path inside, a way to get its bytes)."""
    if source.is_dir():
        for f in sorted(source.rglob("*")):
            if f.is_file() and not f.is_symlink():
                yield f.relative_to(source).as_posix(), f.stat().st_size, f.read_bytes
    else:
        try:
            box = zipfile.ZipFile(source)
        except (zipfile.BadZipFile, OSError):
            sys.exit("That file can't be opened as a .zip. If it's a .rar or .7z, unpack it first and give me the folder.")
        for one in sorted(box.infolist(), key=lambda i: i.filename):
            if not one.is_dir():
                yield one.filename.replace("\\", "/"), one.file_size, lambda one=one: box.read(one)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("source", nargs="?")
    p.add_argument("--name")
    p.add_argument("--by", default="")
    p.add_argument("--license", default="not checked yet")
    p.add_argument("--tall", type=float)
    p.add_argument("--list", action="store_true")
    args = p.parse_args()
    if args.list or not args.source:
        for f in sorted(OUT.glob("*/pack.json")):
            pack = json.loads(f.read_text(encoding="utf-8"))
            print(f"{f.parent.name}: {pack['name']}, {len(pack['models'])} models, license: {pack['license']}")
        return
    source = Path(args.source).expanduser()
    if not source.exists():
        sys.exit(f"There's nothing at {source}.")
    name = args.name or re.sub(r"[_-]+", " ", source.stem).strip().title()
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "pack"
    files = [(path, size, get) for path, size, get in read(source) if not re.search(r"(^|/)(__MACOSX|\.)", path) and size < 200_000_000]
    # The same pack often comes in a few formats. Take one.
    kinds = {k: [f for f in files if f[0].lower().endswith(k)] for k in MODELS}
    kind = max((k for k in MODELS if kinds[k]), key=lambda k: (len({Path(f[0]).stem for f in kinds[k]}), -MODELS.index(k)), default=None)
    if not kind:
        sys.exit("No .fbx, .glb, .gltf or .obj models in there. A .rbxm or .rbxl file opens in Studio instead.")
    if len(kinds[kind]) > MOST or sum(f[1] for f in files) > BIGGEST:
        sys.exit(f"That's a huge pack. Give me one folder of it, {MOST} models at most.")
    home = OUT / slug
    shutil.rmtree(home, ignore_errors=True)
    home.mkdir(parents=True)
    used, notes = set(), ""
    for path, _, get in files:
        at = Path(path)
        low = at.name.lower()
        if path.lower().endswith(kind):
            stem = re.sub(r"[^\w-]+", "_", at.stem)
            while stem.lower() in used:
                stem = f"{re.sub(r'[^A-Za-z0-9]+', '_', at.parent.name)}_{stem}" if f"{at.parent.name}_{stem}".lower() not in used and not stem.startswith(at.parent.name) else stem + "_2"
            used.add(stem.lower())
            (home / f"{stem}{kind}").write_bytes(get())
        elif low.endswith(EXTRAS):
            # Models look for their picture next to them or in the folder it came in.
            for spot in {home / re.sub(r"[^\w. -]+", "_", at.name), home / re.sub(r"[^\w-]+", "_", at.parent.name or "x") / re.sub(r"[^\w. -]+", "_", at.name)}:
                spot.parent.mkdir(exist_ok=True)
                if not spot.exists():
                    spot.write_bytes(get())
        elif re.search(r"licen[sc]e|read ?me|credits", low) and low.endswith((".txt", ".md")):
            text = get().decode("utf-8", "replace")
            notes += f"--- {path}\n{text[:20000]}\n"
    pictures = {f.name.lower(): f for f in home.rglob("*") if f.suffix.lower() in (".png", ".jpg", ".jpeg")}
    for f in home.glob("*.glb"):
        data = f.read_bytes()
        try:
            full = glb.embed(data, lambda uri: next((pictures[n].read_bytes() for n in [re.sub(r"[^\w. -]+", "_", unquote(uri).rsplit("/", 1)[-1]).lower()] if n in pictures), None))
        except (ValueError, KeyError, struct.error):
            continue  # Blender gets to say what's wrong with it
        if full is not data:
            f.write_bytes(full)
    if notes:
        (home / "LICENSE.txt").write_text(notes, encoding="utf-8")
    done = subprocess.run([sys.executable, str(ROOT / "tools" / "blender.py"), str(ROOT / "blender" / "index_pack.py"), str(home)], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if done.returncode or not (home / "models.json").exists():
        shutil.rmtree(home, ignore_errors=True)
        sys.exit("Blender couldn't read that pack.\n" + (done.stdout + done.stderr)[-600:])
    models = json.loads((home / "models.json").read_text(encoding="utf-8"))
    (home / "models.json").unlink()
    tallest = max(m["s"][2] for m in models) or 1
    widest = sorted(max(m["s"]) for m in models)[len(models) // 2] or 1
    scale = args.tall / tallest if args.tall else 1 if 2 <= widest <= 40 else 6 / widest
    (home / "pack.json").write_text(json.dumps({"id": slug, "name": name, "by": args.by, "license": args.license, "scale": round(scale, 4), "guessed": not args.tall, "models": models}), encoding="utf-8")
    print("\n".join(line for line in done.stdout.splitlines() if line.startswith(("INDEXED", "SKIPPED"))))
    print(f"ADDED {name}: library/packs/{slug}, every model in one picture: library/packs/{slug}/sheet.png")
    print(f"Sizes are {'set' if args.tall else 'a guess'}: the tallest is {tallest * scale:.1f} studs. A player is 5. Wrong? Run it again with --tall.")
    print("License: " + (f"written in library/packs/{slug}/LICENSE.txt. Read it" if notes else "none in the pack. Check the page it came from") + " before it goes in a game that's public.")


if __name__ == "__main__":
    main()
