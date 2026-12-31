"""Example: three matching pizza shop props, a thumbnail-style render and a smoke flipbook.

  blender -b --factory-startup -P blender/example_pizza.py -- out_folder
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import rbx

OUT = os.path.abspath(sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "out")
os.makedirs(OUT, exist_ok=True)
rbx.reset()

pal = rbx.Palette("pizzeria", {
    "brick": "#C8553D", "brick_dark": "#9E3D2E", "cream": "#F4E3C1", "wood": "#A8683A",
    "steel": "#8FA3AD", "dark": "#2F3640", "tomato": "#E03E2D", "cheese": "#FFC845",
    "crust": "#D9914A", "basil": "#4FA34B", "teal": "#2FA39A", "ember": "#FF8A1F",
})


def oven():
    m = rbx.Model("BrickOven", pal)
    m.box((6.4, 5.4, 0.5), (0, 0, 0.25), "dark", bevel=0.12)
    m.box((6, 5, 2.3), (0, 0, 1.6), "cream", bevel=0.14, taper=0.97)
    m.box((3.2, 0.3, 1.5), (0, -2.4, 1.45), "dark", bevel=0.1)
    for x, z, r in ((-0.9, 1.1, .3), (-0.3, 1.1, .3), (0.3, 1.1, .3), (0.9, 1.1, .3), (-0.6, 1.6, .28), (0, 1.6, .28), (0.6, 1.6, .28)):
        m.cylinder(r, 0.7, (x, -2.45, z), "wood", rot=(90, 0, 0), sides=9, bevel=0.05)
    m.box((7, 6.2, 0.45), (0, -0.2, 2.95), "wood", bevel=0.12)
    dome = [(2.75, 0), (2.8, 0.5), (2.65, 1.2), (2.25, 1.9), (1.6, 2.45), (0.8, 2.75), (0, 2.82)]
    m.lathe(dome, (0, 0.3, 3.1), "brick", sides=20)
    m.box((3.5, 1.5, 2.1), (0, -2.0, 4.1), "brick", bevel=0.12)
    m.prism([(-1.05, 0), (1.05, 0), (1.05, 0.75), (0.75, 1.25), (0.3, 1.5), (-0.3, 1.5), (-0.75, 1.25), (-1.05, 0.75)],
            0.3, (0, -2.66, 3.2), "dark", bevel=0)
    m.prism([(-0.8, 0), (0.8, 0), (0.62, 0.35), (0.42, 0.18), (0.18, 0.75), (-0.05, 0.3), (-0.3, 0.62), (-0.55, 0.22)],
            0.14, (0, -2.8, 3.2), "ember", bevel=0)
    for i in range(9):
        a = math.radians(180 - i * 22.5)
        m.box((0.42, 0.42, 0.62), (math.cos(a) * 1.36, -2.8, 3.95 + math.sin(a) * 1.0),
              "brick_dark" if i % 2 else "cream", rot=(0, 90 - math.degrees(a), 0), bevel=0.06)
    m.cylinder(0.62, 2.2, (0, 1.1, 6.6), "brick", sides=12, top=0.52)
    m.cylinder(0.78, 0.35, (0, 1.1, 7.75), "dark", sides=12, bevel=0.08)
    # Loose bricks: sit each one on the dome and lean it to match the slope there.
    for degrees, lift in ((-38, .75), (-30, 1.2), (8, 1.45), (22, 1.0), (62, .7), (74, 1.15), (118, 1.4),
                          (150, .8), (162, 1.25), (205, 1.1), (214, .65)):
        for (r0, z0), (r1, z1) in zip(dome, dome[1:]):
            if z0 <= lift <= z1:
                k = (lift - z0) / (z1 - z0)
                r, lean = r0 + (r1 - r0) * k, math.degrees(math.atan2(r0 - r1, z1 - z0))
        a = math.radians(degrees)
        m.box((0.85, 0.3, 0.42), (math.cos(a) * r, 0.3 + math.sin(a) * r, 3.1 + lift), "brick_dark",
              rot=(lean, 0, degrees + 90), bevel=0.07)
    return m.finish(budget=8000)


def pizza():
    m = rbx.Model("Pizza", pal)
    m.cylinder(1.5, 0.12, (0, 0, 0.06), "wood", sides=24, bevel=0.03)
    m.lathe([(1.2, 0), (1.34, 0.07), (1.36, 0.18), (1.26, 0.27), (1.12, 0.24), (1.08, 0.16)], (0, 0, 0.12), "crust", sides=24)
    m.cylinder(1.12, 0.1, (0, 0, 0.29), "tomato", sides=24, bevel=0.02)
    m.cylinder(1.02, 0.08, (0, 0, 0.35), "cheese", sides=18, bevel=0.03)
    for x, y in ((0.55, 0.25), (-0.1, 0.68), (-0.62, 0.15), (-0.35, -0.55), (0.35, -0.55), (0.02, 0.02)):
        m.cylinder(0.2, 0.07, (x, y, 0.42), "tomato", sides=12, bevel=0.025)
    for x, y, turn in ((0.3, 0.6, 20), (-0.6, -0.2, 80), (0.62, -0.2, 140), (-0.02, -0.38, 200)):
        m.ball(0.15, (x, y, 0.42), "basil", scale=(1.2, 0.6, 0.3), rot=(0, 0, turn), detail=1)
    return m.finish(budget=1500)


def register():
    m = rbx.Model("CashRegister", pal)
    m.box((2.4, 2, 0.55), (0, 0, 0.28), "dark", bevel=0.09)
    m.box((2.0, 0.12, 0.3), (0, -1.0, 0.28), "steel", bevel=0.04)
    m.box((0.5, 0.14, 0.1), (0, -1.08, 0.3), "dark", bevel=0.03)
    m.prism([(-0.95, 0), (0.95, 0), (0.95, 1.25), (0.55, 1.25), (-0.95, 0.35)], 2.2, (0, 0, 0.5), "teal",
            rot=(0, 0, 90), bevel=0.08)
    slope = math.degrees(math.atan2(0.9, 1.5))
    for row in range(3):
        for col in range(4):
            t = 0.2 + row * 0.27
            color = "tomato" if (row, col) == (0, 3) else "basil" if (row, col) == (1, 3) else "cream"
            m.box((0.3, 0.3, 0.14), (-0.66 + col * 0.44, -0.95 + 1.5 * t, 0.86 + 0.9 * t), color,
                  rot=(slope, 0, 0), bevel=0.05)
    m.cylinder(0.14, 0.4, (0, 0.72, 1.9), "steel", sides=10)
    m.box((1.7, 0.4, 0.75), (0, 0.7, 2.35), "teal", bevel=0.1)
    m.box((1.4, 0.1, 0.48), (0, 0.5, 2.35), "dark", bevel=0.04)
    for i, w in enumerate((0.16, 0.16, 0.16)):
        m.box((w, 0.06, 0.28), (-0.05 + i * 0.26, 0.45, 2.35), "cheese", bevel=0.02)
    m.box((0.55, 0.1, 0.5), (-0.55, 0.3, 1.86), "cream", rot=(-15, 0, 0), bevel=0.02)
    return m.finish(budget=3000)


a, b, c = oven(), pizza(), register()
rbx.export([a, b, c], OUT)
b.location, c.location = (5.2, -2.6, 0), (6.4, 0.6, 0)
rbx.render([a, b, c], os.path.join(OUT, "lineup.png"), view=(0.35, -1, 0.42), zoom=1.05)
# The app shows <Model>_check.png as the preview for <Model>.fbx.
for model in (a, b, c):
    rbx.check_sheet(model, os.path.join(OUT, f"{model.name}_check.png"))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "pizza_props.blend"))

# Smoke puff: soft blobs that grow, drift apart and shrink away.
white = bpy.data.materials.new("smoke")
if not white.node_tree:
    white.use_nodes = True
next(n for n in white.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (.85, .85, .88, 1)
for obj in (a, b, c):
    obj.hide_render = True
rnd = random.Random(7)
blobs = [(rnd.uniform(0, 6.28), rnd.uniform(0.2, 1), rnd.uniform(0.6, 1.1)) for _ in range(11)]


def puff(t):
    made = []
    size = math.sin(min(t * 1.6 + 0.25, math.pi / 2)) * (1 - max(t - 0.45, 0) / 0.55) ** 0.8
    for angle, far, big in blobs:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=max(0.3 * big * size, 0.001))
        obj = bpy.context.object
        reach = far * (0.18 + 0.42 * t ** 0.6)
        obj.location = (math.cos(angle) * reach, 0, math.sin(angle) * reach + 0.15 * t)
        obj.data.materials.append(white)
        obj.data.shade_smooth()
        made.append(obj)
    return made


rbx.flipbook(puff, os.path.join(OUT, "smoke_4x4.png"), size=512)
