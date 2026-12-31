"""Measures every model in a folder and puts them all in one picture, so the crew can find and use them.

  python tools/add_pack.py ~/Downloads/some-pack.zip        does all of it, start there
  python tools/blender.py blender/index_pack.py library/packs/some-pack

Writes pack.json (name, size, triangles) and sheet.png, 10 models to a row, in the same order.
"""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import inspect_model
import rbx

SIZE = 150


def lights():
    scene = bpy.context.scene
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 3
    sun.rotation_euler = Vector((.2, -1, 1.4)).to_track_quat("Z", "Y").to_euler()
    scene.collection.objects.link(sun)
    world = bpy.data.worlds.new("w")
    scene.world = world
    back = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    back.inputs[0].default_value, back.inputs[1].default_value = (1, 1, 1, 1), .8
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    scene.collection.objects.link(cam)
    scene.camera, cam.data.angle, cam.data.clip_end = cam, math.radians(28), 1e5
    scene.render.engine, scene.cycles.samples, scene.cycles.max_bounces, scene.cycles.use_denoising = "CYCLES", 10, 2, False
    scene.render.film_transparent, scene.view_settings.view_transform = True, "Standard"
    scene.render.resolution_x = scene.render.resolution_y = SIZE
    scene.render.image_settings.file_format = "PNG"
    return cam


def main():
    folder = (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])[0]
    names = sorted(f for f in os.listdir(folder) if f.lower().endswith((".fbx", ".glb", ".gltf", ".obj")))
    rows, tiles, tmp = [], [], os.path.join(folder, "_tile.png")
    for name in names:
        rbx.reset()
        try:
            obj = inspect_model.load(os.path.join(folder, name))
        except (SystemExit, RuntimeError, TypeError, KeyError) as err:
            print(f"SKIPPED {name}: {err}")
            continue
        lo, hi = rbx.bounds([obj])
        middle, reach = (lo + hi) / 2, max((hi - lo).length / 2, 1e-4)
        cam = lights()
        cam.data.clip_start = reach * .01
        way = Vector((.75, -1.1, .75)).normalized()
        cam.location = middle + way * reach / math.sin(math.radians(14)) * .92
        cam.rotation_euler = (-way).to_track_quat("-Z", "Y").to_euler()
        bpy.context.scene.render.filepath = tmp
        bpy.ops.render.render(write_still=True)
        tiles.append(rbx._pixels(tmp))
        rows.append({"n": os.path.splitext(name)[0], "f": name, "s": [round(v, 3) for v in hi - lo], "k": sum(len(p.vertices) - 2 for p in obj.data.polygons), "bad": inspect_model.dressed(obj)})
    if not rows:
        sys.exit("No models in there that Blender can open.")
    os.path.exists(tmp) and os.remove(tmp)
    deep = math.ceil(len(tiles) / 10)
    sheet = np.zeros((deep * SIZE, 10 * SIZE, 4), np.float32)
    for i, tile in enumerate(tiles):
        top, left = (deep - 1 - i // 10) * SIZE, i % 10 * SIZE
        sheet[top:top + SIZE, left:left + SIZE] = tile
    rbx._save(sheet, os.path.join(folder, "sheet.png"))
    with open(os.path.join(folder, "models.json"), "w", encoding="utf-8") as f:
        json.dump(rows, f)
    gray = sum(1 for r in rows if r["bad"])
    print(f"INDEXED {len(rows)} models" + (f". {gray} have a problem with their colors, like: {next(r['bad'][0] for r in rows if r['bad'])}" if gray else ""))


if __name__ == "__main__":
    main()
