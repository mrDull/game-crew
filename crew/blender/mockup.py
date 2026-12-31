"""Shows a room or a place made from finished models, before anybody builds it. Runs inside Blender 5.x.

  python tools/blender.py blender/mockup.py games/diner/board/room.json

The file says what goes where, in studs. x goes right, y goes away from the camera, turn is in degrees:

  {"room": [48, 36, 12], "floor": "#8a5a3c", "floor2": "#7a4d33", "wall": "#e8d5b0", "trim": "#5b3a29", "light": "warm",
   "items": [{"m": "restaurant-bits/stove_multi", "at": [4, 32], "turn": 0, "row": 3, "step": [6, 0]},
             {"m": "library/diner/Jukebox.fbx", "at": [44, 30], "turn": -90, "z": 0, "size": 1}]}

room can be left out for outside. light: warm, day, dusk, night. floor and wall can also be the start of a surface's
file names, like library/surfaces/diner/Tile. It writes room.png from the front, room_top.png from above and
room_player.png from a player's eyes, and tells you what overlaps, what sticks out and how much floor is empty.
--export folder  also saves every model used at the right size for Roblox, ready to import.
"""
import argparse
import json
import math
import os
import sys

import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rbx  # noqa: E402

LIGHT = {"warm": ((1.0, 0.78, 0.55), 2.6, (0.55, 0.5, 0.62), 0.5, 48), "day": ((1.0, 0.95, 0.86), 4.0, (0.55, 0.7, 1.0), 0.7, 42),
         "dusk": ((1.0, 0.58, 0.32), 3.4, (0.42, 0.36, 0.62), 0.55, 68), "night": ((0.5, 0.62, 1.0), 0.8, (0.1, 0.13, 0.28), 0.5, 40)}
PACKS = {p["id"]: p for p in json.load(open(os.path.join(ROOT, "app", "free.json"), encoding="utf-8"))}


def model(name, cache):
    """One joined object at stud size, standing on the floor with its middle at 0."""
    if name in cache:
        return cache[name]
    pack = name.split("/")[0]
    path, scale = (os.path.join(ROOT, "library", "free", name + ".fbx"), PACKS[pack]["scale"]) if pack in PACKS else (os.path.join(ROOT, name), 1)
    if not os.path.exists(path):
        sys.exit(f"{name} isn't here. Get it first: python tools/assets.py get {name}" if pack in PACKS else f"There's no file {name}")
    had = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path)
    bpy.context.view_layer.update()
    new = [o for o in bpy.data.objects if o not in had]
    meshes = [o for o in new if o.type == "MESH"]
    for o in meshes:
        o.data = o.data.copy()
        o.data.transform(o.matrix_world)
        o.parent = None
        o.matrix_world.identity()
        for mod in list(o.modifiers):
            o.modifiers.remove(mod)
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    for o in list(bpy.data.objects):
        if o not in had and o is not obj:
            bpy.data.objects.remove(o)
    low = [min(v.co[k] for v in obj.data.vertices) for k in range(3)]
    high = [max(v.co[k] for v in obj.data.vertices) for k in range(3)]
    for v in obj.data.vertices:
        v.co = Vector(((v.co.x - (low[0] + high[0]) / 2) * scale, (v.co.y - (low[1] + high[1]) / 2) * scale, (v.co.z - low[2]) * scale))
    obj.name = name.split("/")[-1].replace(".fbx", "")
    obj.hide_render = True
    cache[name] = obj
    return obj


def paint(name, look, studs):
    mat = bpy.data.materials.new(name)
    tree = mat.node_tree
    shader = tree.nodes["Principled BSDF"]
    shader.inputs["Roughness"].default_value = 0.8
    if str(look).startswith("#"):
        c = rbx._rgb(look) ** 2.2
        shader.inputs["Base Color"].default_value = (*c, 1)
        return mat
    for part, slot in (("color", "Base Color"), ("rough", "Roughness"), ("normal", "Normal")):
        path = os.path.join(ROOT, f"{look}_{part}.png")
        if not os.path.exists(path):
            continue
        spot = tree.nodes.new("ShaderNodeTexCoord")
        size = tree.nodes.new("ShaderNodeMapping")
        size.inputs["Scale"].default_value = (1 / studs,) * 3
        pic = tree.nodes.new("ShaderNodeTexImage")
        pic.image = bpy.data.images.load(path)
        pic.projection, pic.projection_blend = "BOX", 0.1
        tree.links.new(spot.outputs["Object"], size.inputs[0])
        tree.links.new(size.outputs[0], pic.inputs[0])
        if part != "color":
            pic.image.colorspace_settings.name = "Non-Color"
        if part == "normal":
            bump = tree.nodes.new("ShaderNodeNormalMap")
            tree.links.new(pic.outputs[0], bump.inputs["Color"])
            tree.links.new(bump.outputs[0], shader.inputs[slot])
        else:
            tree.links.new(pic.outputs[0], shader.inputs[slot])
    return mat


def block(size, at, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=at)
    obj = bpy.context.object
    for v in obj.data.vertices:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    obj.data.materials.append(mat)
    return obj


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("plan")
    p.add_argument("--export")
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
    plan = json.load(open(args.plan, encoding="utf-8"))
    rbx.reset()
    scene, cache, placed, notes = bpy.context.scene, {}, [], []
    for item in plan.get("items", []):
        base = model(item["m"], cache)
        for i in range(max(int(item.get("row", 1)), 1)):
            step = item.get("step", [0, 0])
            obj = bpy.data.objects.new(base.name, base.data)
            scene.collection.objects.link(obj)
            size = item.get("size", 1)
            obj.location = (item["at"][0] + step[0] * i, item["at"][1] + step[1] * i, item.get("z", 0))
            obj.rotation_euler, obj.scale = (0, 0, math.radians(item.get("turn", 0))), (size,) * 3
            placed.append((obj, item))
    bpy.context.view_layer.update()
    boxes = []
    for obj, item in placed:
        points = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
        boxes.append((obj.name, [min(v[k] for v in points) for k in range(3)], [max(v[k] for v in points) for k in range(3)]))
    room = plan.get("room")
    wide, deep, tall = room or [max(b[2][0] for b in boxes) + 6, max(b[2][1] for b in boxes) + 6, max(b[2][2] for b in boxes)]
    for i, (name, lo, hi) in enumerate(boxes):
        if room and (lo[0] < -1.2 or lo[1] < -1.2 or hi[0] > wide + 1.2 or hi[1] > deep + 1.2):
            notes.append(f"{name} sticks out of the room at {placed[i][0].location.x:.0f}, {placed[i][0].location.y:.0f}")
        for other, lo2, hi2 in boxes[i + 1:]:
            over = [min(hi[k], hi2[k]) - max(lo[k], lo2[k]) for k in range(3)]
            if min(over) > 0.35:
                notes.append(f"{name} and {other} overlap by {min(over):.1f} studs near {max(lo[0], lo2[0]):.0f}, {max(lo[1], lo2[1]):.0f}")
    far, spot = 0, (0, 0)
    for x in range(1, int(wide)):
        for y in range(1, int(deep)):
            near = min([math.hypot(max(lo[0] - x, 0, x - hi[0]), max(lo[1] - y, 0, y - hi[1])) for _, lo, hi in boxes if lo[2] < 6] + ([x, y, wide - x, deep - y] if room else []), default=99)
            if near > far:
                far, spot = near, (x, y)
    full = sum(1 for x in range(int(wide)) for y in range(int(deep)) if any(lo[0] <= x + .5 <= hi[0] and lo[1] <= y + .5 <= hi[1] for _, lo, hi in boxes)) / max(int(wide) * int(deep), 1)
    print(f"MOCKUP {len(placed)} things in {wide:.0f} by {deep:.0f} studs. {full:.0%} of the floor has something on it. The emptiest spot is at {spot[0]}, {spot[1]} with {far:.0f} studs around it")
    if far > 9:
        notes.append(f"a hole {far * 2:.0f} studs across around {spot[0]}, {spot[1]}. Make the room smaller or put something there")
    if room and full < 0.22:
        notes.append(f"only {full:.0%} of the floor is used. 25 to 45% feels full and still walks well")
    for line in notes[:20]:
        print(f"  LOOK AT: {line}")

    # the room itself, open at the front
    floor, wall, trim = plan.get("floor", "#8a6f55"), plan.get("wall", "#d9c7a8"), plan.get("trim", "#5b4030")
    studs = plan.get("studs", 8)
    if str(floor).startswith("#") and plan.get("floor2"):
        a, b, n = paint("Floor", floor, 1), paint("Floor2", plan["floor2"], 1), 4
        for x in range(int(math.ceil(wide / n))):
            for y in range(int(math.ceil(deep / n))):
                block((min(n, wide - x * n), min(n, deep - y * n), 1), (x * n + min(n, wide - x * n) / 2, y * n + min(n, deep - y * n) / 2, -0.5), a if (x + y) % 2 else b)
    else:
        block((wide + (0 if room else 80), deep + (0 if room else 80), 1), (wide / 2, deep / 2, -0.5), paint("Floor", floor, studs))
    behind = []
    if room and plan.get("walls", True):
        w, t = paint("Wall", wall, studs), paint("Trim", trim, studs)
        for size, at in (((wide + 2, 1, tall), (wide / 2, deep + 0.5, tall / 2)), ((1, deep, tall), (-0.5, deep / 2, tall / 2)), ((1, deep, tall), (wide + 0.5, deep / 2, tall / 2))):
            behind.append(block(size, at, w))
            for z, h in ((0.6, 1.2), (tall - 0.4, 0.8)):
                behind.append(block((size[0] + (0 if size[0] > 1 else 0.6), size[1] + (0.6 if size[1] == 1 else 0), h), (at[0], at[1], z), t))
    color, power, sky, fill, high = LIGHT.get(plan.get("light", "warm"), LIGHT["warm"])
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.color, sun.data.energy, sun.data.angle = color, power, 0.06
    sun.rotation_euler = (math.radians(high), 0, math.radians(-32))
    scene.collection.objects.link(sun)
    if room:
        for x in range(1, max(int(wide // 16), 1) + 1):
            lamp = bpy.data.objects.new("Lamp", bpy.data.lights.new("Lamp", "AREA"))
            lamp.data.color, lamp.data.energy, lamp.data.size = (1, 0.82, 0.6), 1400, 6
            lamp.location = (wide * x / (max(int(wide // 16), 1) + 1), deep * 0.6, tall - 0.6)
            scene.collection.objects.link(lamp)
    world = bpy.data.worlds.new("Sky")
    world.node_tree.nodes["Background"].inputs[0].default_value = (*sky, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = fill
    scene.world = world
    # a player, for size
    skin = paint("Player", "#e8e8e8", 1)
    px, py = plan.get("player", [wide / 2, deep * 0.3])
    for size, at in (((2, 1, 2), (0, 0, 3)), ((0.95, 1, 2), (-0.5, 0, 1)), ((0.95, 1, 2), (0.5, 0, 1)), ((1.2, 1.2, 1.2), (0, 0, 4.6)), ((0.95, 1, 2), (-1.5, 0, 3)), ((0.95, 1, 2), (1.5, 0, 3))):
        block(size, (px + at[0], py + at[1], at[2]), skin)
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    cam.data.clip_end = 2000
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.engine, scene.cycles.samples, scene.cycles.use_denoising = "CYCLES", 24, False
    scene.view_settings.view_transform = "Standard"
    start = os.path.splitext(args.plan)[0]
    reach = max(wide, deep * 1.3)
    views = [("", (wide * 0.5, -reach * 0.62, tall + reach * 0.42), (wide * 0.5, deep * 0.5, 0), 32, (1400, 900)),
             ("_player", (px - 5, py - 13, 9.5), (wide * 0.5, deep * 0.8, 4), 24, (1400, 800)),
             ("_top", (wide / 2, deep / 2 - 0.01, reach * 1.7), (wide / 2, deep / 2, 0), 40, (1000, int(1000 * max(min(deep / wide, 1.4), 0.6))))]
    for tail, at, look, lens, res in views:
        cam.location, cam.data.lens = at, lens
        rbx._aim(cam, look)
        scene.render.resolution_x, scene.render.resolution_y = res
        scene.render.filepath = start + tail + ".png"
        bpy.ops.render.render(write_still=True)
        print(f"SHEET {start}{tail}.png")
    if args.export:
        bpy.context.view_layer.update()
        rbx.export(list(cache.values()), args.export)


if __name__ == "__main__":
    main()
