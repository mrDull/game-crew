"""Looks hard at a finished model, from this kit or anywhere else. Runs inside Blender 5.x.

  python tools/blender.py blender/inspect_model.py library/diner/Oven.fbx --next-to library/diner/Stool.fbx library/diner/Register.fbx

Measures flickering faces, floating pieces, holes, flipped faces, triangles and size. Then it renders
<Model>_judge.png: six sides, one close-up from below, 96 pixels small, and in a row with the models it has to match.
"""
import argparse
import os
import re
import sys

import bpy
import bmesh  # after bpy, or it isn't there yet
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rbx  # noqa: E402


def load(path):
    before = set(bpy.data.objects)
    if path.lower().endswith((".glb", ".gltf")):
        bpy.ops.import_scene.gltf(filepath=path)
    elif path.lower().endswith(".obj"):
        bpy.ops.wm.obj_import(filepath=path)
    else:
        bpy.ops.import_scene.fbx(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new if o.type == "MESH"]
    if not meshes:
        sys.exit(f"There's no mesh in {path}")
    bpy.context.view_layer.update()
    for o in meshes:  # one plain object, standing where it was
        o.data = o.data.copy()
        o.data.transform(o.matrix_world)
        o.parent = None
        o.matrix_world.identity()
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    obj.name = os.path.splitext(os.path.basename(path))[0]
    for o in [o for o in bpy.data.objects if o not in before and o is not obj and o.type != "MESH"]:
        bpy.data.objects.remove(o)
    return obj


def dressed(obj):
    """Does it still have its colors once it's in Roblox? That needs a picture that's really there, and a place on it for every face."""
    out, mesh = [], obj.data
    mats = [s.material for s in obj.material_slots if s.material]
    if not mats:
        return ["it has no material at all, so it comes in plain gray"]
    pictures = [(m, n.image) for m in mats if m.node_tree for n in m.node_tree.nodes if n.type == "TEX_IMAGE"]
    for m, image in pictures:
        if image is None or not (image.packed_file or image.has_data or os.path.exists(bpy.path.abspath(image.filepath))):
            out.append(f"the picture for {m.name} is missing ({image.filepath if image else 'none set'}), so that part comes in gray")
    bare = [m.name for m in mats if not any(m == p[0] for p in pictures)]
    if len(bare) > 1:
        out.append(f"{len(bare)} parts use plain colors with no picture ({', '.join(bare[:4])}). Roblox gives a mesh one color, so put the colors in one small picture")
    if pictures:
        if not mesh.uv_layers:
            out.append("there's no UV map, so the picture can't wrap around it")
        else:
            uv = np.empty(len(mesh.loops) * 2, np.float32)
            mesh.uv_layers.active.data.foreach_get("uv", uv)
            if len(uv) and np.ptp(uv.reshape(-1, 2), axis=0).max() < 1e-5:
                out.append("every face uses the same dot of the picture, so it's one flat color")
    return out


def measure(obj, budget):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    size = max(obj.dimensions) or 1
    out = dressed(obj)
    seen, twice = set(), 0
    for f in bm.faces:
        key = tuple(sorted(v.index for v in f.verts))
        twice += key in seen
        seen.add(key)
    if twice:
        out.append(f"{twice} faces are there twice in the same spot, which flickers")
    holes = sum(1 for e in bm.edges if len(e.link_faces) == 1)
    if holes:
        print(f"  NOTE: {holes} open edges. Fine on a hidden bottom or back, so look for holes in the picture")
    odd = sum(1 for e in bm.edges if len(e.link_faces) == 2 and not e.is_contiguous)
    if odd:
        out.append(f"{odd} edges where a face is flipped, those look like holes in Roblox")
    for _, _, where, _ in (bad := rbx.clashes(bm, gap=0.004))[:5]:
        out.append(f"flickering faces near ({where.x:.2f}, {where.y:.2f}, {where.z:.2f})")
    if len(bad) > 5:
        out.append(f"and {len(bad) - 5} more spots that flicker")
    air = rbx.loose(bm, gap=max(size * 0.006, 0.02))
    for _, where, far in air[:5]:
        out.append(f"a piece hangs in the air near ({where.x:.2f}, {where.y:.2f}, {where.z:.2f}), {far:.2f} from the rest")
    tris = sum(len(f.verts) - 2 for f in bm.faces)
    if tris > rbx.ROBLOX_CAP:
        out.append(f"{tris:,} triangles, Roblox stops at {rbx.ROBLOX_CAP:,}")
    elif tris > budget:
        out.append(f"{tris:,} triangles, over the budget of {budget:,}")
    bm.free()
    return tris, out


def shot(objs, view, res, path, samples=24):
    hidden = [o for o in bpy.context.scene.objects if o not in objs and not o.hide_render]
    for o in hidden:
        o.hide_render = True
    rbx.render(objs, path, view=view, res=res, samples=samples, plain=True, floor="#AFC9DA" if view[2] > 0 else None)
    for o in hidden:
        o.hide_render = False
    px = rbx._pixels(path)
    os.remove(path)
    return px


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("model")
    p.add_argument("--next-to", nargs="*", default=[], help="models it has to look like it belongs with")
    p.add_argument("--budget", type=int, default=5000)
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
    rbx.reset()
    obj = load(args.model)
    tris, bad = measure(obj, args.budget)
    size = tuple(round(d, 2) for d in obj.dimensions)
    print(f"INSPECT {obj.name}: {tris:,} triangles, {size[0]} x {size[1]} x {size[2]} studs")
    if re.search(r"library[\\/](free|packs)[\\/]", args.model):  # a finished model by somebody who does this for a living
        for line in [b for b in bad if "flicker" in b or "hangs in the air" in b]:
            print(f"  NOTE: {line}. Look for it in the picture")
            bad.remove(line)
    for line in bad:
        print(f"  BAD: {line}")
    base, res = os.path.splitext(args.model)[0], 420
    tmp = base + "_tmp.png"
    views = [(0, -1, 0.12), (1, 0, 0.12), (0, 1, 0.12), (-1, 0, 0.12), (-0.7, -1, 0.6), (0.7, 1, 0.6), (0.4, -1, -0.55)]
    tiles = [shot([obj], v, (res, res), tmp) for v in views]
    small = np.repeat(np.repeat(shot([obj], (-0.7, -1, 0.6), (96, 96), tmp), 4, 0), 4, 1)
    last = np.zeros((res, res, 4), np.float32)
    last[..., 3] = 1
    last[18:18 + small.shape[0], 18:18 + small.shape[1]] = small
    tiles.append(last)
    rows = [np.concatenate(tiles[4:], 1), np.concatenate(tiles[:4], 1)]
    friends = [load(f) for f in args.next_to if os.path.exists(f)][:5]
    if friends:
        spot = 0.0
        for o in [obj, *friends]:
            low = min((Vector(c) for c in o.bound_box), key=lambda c: c.x).x
            high = max((Vector(c) for c in o.bound_box), key=lambda c: c.x).x
            o.location = (spot - low, 0, -min(c[2] for c in o.bound_box))
            spot += high - low + size[0] * 0.15 + 0.3
        bpy.context.view_layer.update()
        rows.insert(0, shot([obj, *friends], (-0.35, -1, 0.35), (res * 4, res + 100), tmp))
    rbx._save(np.concatenate(rows, 0), base + "_judge.png")
    print(f"SHEET {base}_judge.png")
    if bad:
        sys.exit(f"FAIL: {len(bad)} things to fix first")
    print("PASS: nothing broken. Now somebody has to judge how it looks.")


if __name__ == "__main__":
    main()
