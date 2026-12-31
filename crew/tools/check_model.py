"""Check a .glb before it goes into Roblox.

  python tools/check_model.py models/chest.glb --budget 5000

Fails if any mesh is over Roblox's 20,000 triangle cap or the model is over budget.
"""
import argparse
import json
import struct
import sys

ROBLOX_CAP = 20000


def read_glb(path):
    with open(path, "rb") as f:
        header = f.read(12)
        if len(header) < 12 or header[:4] != b"glTF":
            sys.exit("Not a .glb file.")
        size, kind = struct.unpack("<II", f.read(8))
        if kind != 0x4E4F534A:
            sys.exit("Damaged .glb file.")
        return json.loads(f.read(size))


def triangles(doc, mesh):
    total = 0
    for prim in mesh["primitives"]:
        accessor = prim.get("indices", prim["attributes"]["POSITION"])
        count = doc["accessors"][accessor]["count"]
        mode = prim.get("mode", 4)
        total += count // 3 if mode == 4 else max(count - 2, 0) if mode in (5, 6) else 0
    return total


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--budget", type=int, default=5000)
    args = ap.parse_args()
    doc = read_glb(args.file)
    meshes = doc.get("meshes", [])
    counts = [triangles(doc, m) for m in meshes]
    for mesh, count in zip(meshes, counts):
        print(f"{mesh.get('name', 'mesh')}: {count:,} triangles")
    print(f"Total {sum(counts):,} of {args.budget:,}. "
          f"{len(doc.get('materials', []))} material(s), {len(doc.get('images', []))} texture(s).")
    problems = []
    if not counts:
        problems.append("no meshes in the file")
    if any(c > ROBLOX_CAP for c in counts):
        problems.append(f"a mesh is over Roblox's {ROBLOX_CAP:,} cap")
    if sum(counts) > args.budget:
        problems.append("over budget")
    if problems:
        sys.exit("FAIL: " + ", ".join(problems))
    print("PASS")


if __name__ == "__main__":
    main()
