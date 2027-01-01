"""Shows a room or a place made from finished models, before anybody builds it. Runs inside Blender 5.x.

  python tools/blender.py blender/mockup.py games/diner/board/room.json

The file says what goes where, in studs. x goes right, y goes away from the camera, turn is in degrees:

  {"room": [48, 36, 12], "floor": "#8a5a3c", "floor2": "#7a4d33", "wall": "#e8d5b0", "trim": "#5b3a29", "light": "warm",
   "items": [{"m": "restaurant-bits/stove_multi", "at": [4, 32], "turn": 0, "row": 3, "step": [6, 0]},
             {"m": "library/diner/Jukebox.fbx", "at": [44, 30], "turn": -90, "z": 0, "size": 1}]}

Quicker: whole pieces of a room at once, and walls that build themselves from a kit.
  "kit": "restaurant-bits"   walls and floor from that kit. The room rounds to its grid. Also dungeon-remastered
  "openings": [["left", 1, "door"], ["back", 2, "window"]]    which wall, which piece along it from 0, door, window, order or arch
  {"set": "kitchen_line", "at": [18, 32], "turn": 0}    a finished group. python tools/assets.py sets  lists them

room can be left out for outside. light: warm, day, dusk, night. floor and wall can also be the start of a surface's
file names, like library/surfaces/diner/Tile. It writes room.png from the front, room_top.png from above and
room_player.png from a player's eyes, and tells you what overlaps, what sticks out and how much floor is empty.
--export folder  also saves every model used at the right size for Roblox, and place.luau. Import the models into
a folder called Kit in ServerStorage, run place.luau with execute_luau, and the room stands in Studio exactly like the picture.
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
SETS = json.load(open(os.path.join(ROOT, "app", "sets.json"), encoding="utf-8"))
KITS = {  # piece size in studs, how thick a wall is, and which piece is which
    "restaurant-bits": dict(grid=12, thick=1.5, tall=12, wall="wall", half="wall_half", floor="floor_kitchen", door="wall_doorway", window="wall_window_open", order="wall_orderwindow", arch="wall_doorway", low=1.5, corner="#e3a679", foot="#1f7f5c"),
    "dungeon-remastered": dict(grid=12, thick=3, tall=12, wall="wall", half="wall_half", floor="floor_tile_large", door="wall_doorway", window="wall_archedwindow_gated", order="wall_shelves", arch="wall_arched", low=0, corner="#767a77", foot="#676b68"),
}
PACKS = {p["id"]: p for p in json.load(open(os.path.join(ROOT, "app", "free.json"), encoding="utf-8"))}


def free_file(name):
    pack, _, one = name.partition("/")
    kind = next((m.get("x", ".fbx") for m in PACKS[pack]["models"] if m["n"] == one), ".fbx")
    return os.path.join(ROOT, "library", "free", name + kind)


def spread(items):
    """Turns sets into their pieces."""
    out = []
    for item in items:
        if "set" not in item:
            out.append(item)
            continue
        if item["set"] not in SETS:
            sys.exit(f"No set called {item['set']}. There's " + ", ".join(SETS))
        a = math.radians(item.get("turn", 0))
        for piece in SETS[item["set"]]["items"]:
            x, y = piece["at"]
            out.append({**piece, "at": [item["at"][0] + x * math.cos(a) - y * math.sin(a), item["at"][1] + x * math.sin(a) + y * math.cos(a)],
                        "turn": piece.get("turn", 0) + item.get("turn", 0), "z": piece.get("z", 0) + item.get("z", 0)})
    return out


def shell(plan):
    """Walls and floor out of a kit. Changes the room to fit its grid."""
    name = plan["kit"]
    if name not in KITS:
        sys.exit(f"No walls in {name}. Use " + " or ".join(KITS))
    k, g = KITS[name], KITS[name]["grid"]
    nx, ny = max(round(plan["room"][0] / g), 1), max(round(plan["room"][1] / g), 1)
    plan["room"] = [nx * g, ny * g, k["tall"]]
    holes = {(side, int(i)): kind for side, i, kind in plan.get("openings", [])}
    out = []
    for x in range(nx):
        for y in range(ny):
            out.append({"m": f"{name}/{k['floor']}", "at": [x * g + g / 2, y * g + g / 2], "z": -k["low"] if k["low"] else -0.02, "shell": True})
    t = k["thick"] / 2
    for side, n, spot, turn in (("back", nx, lambda i: (i * g + g / 2, ny * g + t), 0), ("left", ny, lambda i: (-t, i * g + g / 2), 90), ("right", ny, lambda i: (nx * g + t, i * g + g / 2), -90)):
        for i in range(n):
            out.append({"m": f"{name}/{k[holes.get((side, i), 'wall')]}", "at": list(spot(i)), "turn": turn, "shell": True})
    return out


def model(name, cache):
    """One joined object at stud size, standing on the floor with its middle at 0."""
    if name in cache:
        return cache[name]
    pack = name.split("/")[0]
    path, scale = (free_file(name), PACKS[pack]["scale"]) if pack in PACKS else (os.path.join(ROOT, name), 1)
    own = os.path.join(os.path.dirname(path), "pack.json")
    if pack not in PACKS and os.path.exists(own):
        scale = json.load(open(own, encoding="utf-8")).get("scale", 1)
    if not os.path.exists(path):
        sys.exit(f"{name} isn't here. Get it first: python tools/assets.py get {name}" if pack in PACKS else f"There's no file {name}")
    had = set(bpy.data.objects)
    if path.lower().endswith((".glb", ".gltf")):
        bpy.ops.import_scene.gltf(filepath=path)
    elif path.lower().endswith(".obj"):
        bpy.ops.wm.obj_import(filepath=path)
    else:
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
    obj.name = os.path.splitext(name.split("/")[-1])[0] if "." in name.split("/")[-1] else name.split("/")[-1]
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
        path = next((p for p in (os.path.join(ROOT, f"{look}_{part}{x}") for x in (".png", ".jpg")) if os.path.exists(p)), "")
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


def corners(plan):
    """Fills the gap where two kit walls meet. name, size x y z in Blender, then where it goes in Studio, color."""
    k, (wide, deep, tall) = KITS[plan["kit"]], plan["room"]
    t, out = k["thick"], []
    for side, x in (("Left", wide / 2 + t / 2), ("Right", -wide / 2 - t / 2)):
        out.append((side + "Corner", t, t, tall / 2, x, tall * .75, deep / 2 + t / 2, k["corner"]))
        out.append((side + "CornerFoot", t, t, tall / 2, x, tall * .25, deep / 2 + t / 2, k["foot"]))
    return out


def place(plan, placed, folder, wide, deep, tall):
    """The script that puts it all in Studio. Blender's x, y, z are -x, z, y there, the same way the models turn when they come in."""
    rows = [f'\t{{ "{o.name.split(".")[0]}", {-o.location.x + wide / 2:.3f}, {o.location.z:.3f}, {o.location.y - deep / 2:.3f}, {math.degrees(o.rotation_euler.z):.1f}, {o.scale.x:.3f} }},' for o, _ in placed]
    blocks = []
    if not plan.get("kit"):
        c = lambda v, d: v if str(v).startswith("#") else d
        floor, wall, trim = c(plan.get("floor", "#8a6f55"), "#8a6f55"), c(plan.get("wall", "#d9c7a8"), "#d9c7a8"), c(plan.get("trim", "#5b4030"), "#5b4030")
        blocks.append(("Floor", wide, 1, deep, 0, -0.5, 0, floor))
        if plan.get("room") and plan.get("walls", True):
            for name, sx, sz, x, z in (("Back", wide + 2, 1, 0, deep / 2 + 0.5), ("Left", 1, deep, wide / 2 + 0.5, 0), ("Right", 1, deep, -wide / 2 - 0.5, 0)):
                blocks.append((name + "Wall", sx, tall, sz, x, tall / 2, z, wall))
                inward = (0, -0.25) if sz == 1 else (-0.25 if x > 0 else 0.25, 0)
                blocks.append((name + "Base", sx if sz == 1 else 1, 1.2, sz if sz != 1 else 1, x + inward[0], 0.6, z + inward[1], trim))
                blocks.append((name + "Top", sx if sz == 1 else 1, 0.8, sz if sz != 1 else 1, x + inward[0], tall - 0.35, z + inward[1], trim))
    else:
        blocks += [(n, a, c, b, x, y, z, color) for n, a, b, c, x, y, z, color in corners(plan)]
    parts = [f'\t{{ "{n}", {a:.3f}, {b:.3f}, {c_:.3f}, {x:.3f}, {y:.3f}, {z:.3f}, "{color}" }},' for n, a, b, c_, x, y, z, color in blocks]
    name = plan.get("name", "Room")
    text = PLACE.replace("--[[ROWS]]", "\n".join(rows)).replace("--[[PARTS]]", "\n".join(parts)).replace("[[NAME]]", name)
    with open(os.path.join(folder, "place.luau"), "w", encoding="utf-8") as f:
        f.write(text)
    print(f"PLACE {os.path.join(folder, 'place.luau')}: {len(rows)} models and {len(parts)} parts")


PLACE = """-- Puts the room from the mockup into Studio. Run it with execute_luau in edit mode. Undo takes it all back.
-- The models have to be in ServerStorage.Kit first, with the same names as their files.
local AT = CFrame.new(0, 0, 0) -- the middle of the floor. Move the whole room here
local KIT = game:GetService("ServerStorage"):FindFirstChild("Kit")
local History = game:GetService("ChangeHistoryService")
local MODELS = {
--[[ROWS]]
}
local PARTS = {
--[[PARTS]]
}
local missing, seen = {}, {}
for _, row in MODELS do
	if not (KIT and KIT:FindFirstChild(row[1], true)) and not seen[row[1]] then
		seen[row[1]] = true
		table.insert(missing, row[1])
	end
end
if #missing > 0 then
	print("PLACE stopped. Run the preview files first, or import these into ServerStorage.Kit: " .. table.concat(missing, ", "))
	return
end
local recording = History:TryBeginRecording("Place [[NAME]]")
local home = Instance.new("Model")
home.Name = "[[NAME]]"
for _, p in PARTS do
	local part = Instance.new("Part")
	part.Name, part.Size, part.Color = p[1], Vector3.new(p[2], p[3], p[4]), Color3.fromHex(p[8])
	part.Material, part.Anchored = Enum.Material.SmoothPlastic, true
	part.TopSurface, part.BottomSurface = Enum.SurfaceType.Smooth, Enum.SurfaceType.Smooth
	part.CFrame = AT * CFrame.new(p[5], p[6], p[7])
	part.Parent = home
end
for _, row in MODELS do
	local copy = KIT:FindFirstChild(row[1], true):Clone()
	if copy:IsA("BasePart") then
		local wrap = Instance.new("Model")
		wrap.Name = copy.Name
		copy.Parent = wrap
		wrap.PrimaryPart = copy
		copy = wrap
	end
	for _, part in copy:GetDescendants() do
		if part:IsA("BasePart") then
			part.Anchored = true
			pcall(function()
				part.CollisionFidelity = Enum.CollisionFidelity.Hull
			end)
		end
	end
	if row[6] ~= 1 then
		copy:ScaleTo(copy:GetScale() * row[6])
	end
	copy.Parent = home
	-- Stand it on its spot by its box, however it was imported.
	local box, size = copy:GetBoundingBox()
	local pivot = copy:GetPivot()
	local want = AT * CFrame.new(row[2], row[3], row[4]) * CFrame.Angles(0, math.rad(row[5]), 0) * CFrame.new(0, size.Y / 2, 0)
	copy:PivotTo(want * box:Inverse() * pivot)
end
home.Parent = workspace
if recording then
	History:FinishRecording(recording, Enum.FinishRecordingOperation.Commit)
end
print(`PLACE done: {#MODELS} models and {#PARTS} parts in workspace.[[NAME]]`)
"""


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("plan")
    p.add_argument("--export")
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
    plan = json.load(open(args.plan, encoding="utf-8"))
    rbx.reset()
    scene, cache, placed, notes = bpy.context.scene, {}, [], []
    pieces = spread(plan.get("items", []))
    if plan.get("kit"):
        if not plan.get("room"):
            sys.exit("A kit needs a room size.")
        pieces += shell(plan)
    missing = sorted({i["m"] for i in pieces if i["m"].split("/")[0] in PACKS and not os.path.exists(free_file(i["m"]))})
    if missing:
        sys.exit("Get these first: python tools/assets.py get " + " ".join(missing))
    for item in pieces:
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
        if item.get("shell"):
            continue
        points = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
        boxes.append((obj.name, [min(v[k] for v in points) for k in range(3)], [max(v[k] for v in points) for k in range(3)]))
    room = plan.get("room")
    wide, deep, tall = room or [max(b[2][0] for b in boxes) + 6, max(b[2][1] for b in boxes) + 6, max(b[2][2] for b in boxes)]
    for i, (name, lo, hi) in enumerate(boxes):
        if room and (lo[0] < -1.2 or lo[1] < -1.2 or hi[0] > wide + 1.2 or hi[1] > deep + 1.2):
            notes.append(f"{name} sticks out of the room at {(lo[0] + hi[0]) / 2:.0f}, {(lo[1] + hi[1]) / 2:.0f}")
        for other, lo2, hi2 in boxes[i + 1:]:
            over = [min(hi[k], hi2[k]) - max(lo[k], lo2[k]) for k in range(3)]
            if min(over) > 0.6:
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
    if plan.get("kit"):
        for name, *at, color in corners(plan):
            block(at[:3], (wide / 2 - at[3], at[5] + deep / 2, at[4]), paint(name, color, 1))
    elif str(floor).startswith("#") and plan.get("floor2"):
        a, b, n = paint("Floor", floor, 1), paint("Floor2", plan["floor2"], 1), 4
        for x in range(int(math.ceil(wide / n))):
            for y in range(int(math.ceil(deep / n))):
                block((min(n, wide - x * n), min(n, deep - y * n), 1), (x * n + min(n, wide - x * n) / 2, y * n + min(n, deep - y * n) / 2, -0.5), a if (x + y) % 2 else b)
    else:
        block((wide + (0 if room else 80), deep + (0 if room else 80), 1), (wide / 2, deep / 2, -0.5), paint("Floor", floor, studs))
    behind = []
    if room and plan.get("walls", True) and not plan.get("kit"):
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
        rbx.preview(list(cache.values()), args.export)
        place(plan, placed, args.export, wide, deep, tall)


if __name__ == "__main__":
    main()
