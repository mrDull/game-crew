"""Example: a small set at the bar we want, with every trick in rbx.py. Copy the ideas, not the props.

  python tools/blender.py blender/example_props.py library/camp
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import rbx

OUT = os.path.abspath(sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "out")
os.makedirs(OUT, exist_ok=True)
rbx.reset()

pal = rbx.Palette("camp", {
    "wood": "#A9642F", "wood_dark": "#6B3F24", "iron": "#4E5670", "gold": "#F2B233", "stone": "#8C90A8", "stone_dark": "#666A85",
    "roof": "#D9483B", "cream": "#F0DDB8", "leaf": "#58B04A", "leaf_dark": "#2F8454", "gem": "#4FD6E8", "gem_pink": "#E867B4", "dark": "#2A2438", "warm": "#FFC65C",
})


def chest():
    m = rbx.Model("Chest", pal, seed=4)
    for y, face in ((-1.18, 0), (1.18, 180)):
        m.planks(3.3, 1.45, (0, y, 0.95), "wood", count=3, thick=0.24, rot=(0, 0, face), upright=False)
    for x, face in ((-1.72, -90), (1.72, 90)):
        m.planks(2.2, 1.45, (x, 0, 0.95), "wood", count=3, thick=0.24, rot=(0, 0, face), upright=False)
    m.box((3.2, 2.1, 0.3), (0, 0, 0.32), "wood_dark", bevel=0.05)
    m.box((3.1, 2.0, 0.2), (0, 0, 1.45), "dark", bevel=0.02)
    for x in (-1.72, 1.72):
        for y in (-1.2, 1.2):
            m.box((0.42, 0.42, 1.75), (x, y, 0.9), "iron", bevel=0.08, taper=1.04)
            m.box((0.56, 0.56, 0.26), (x, y, 0.14), "iron", bevel=0.07, tone=-0.1)
    m.rivets([(x, -1.44, z) for x in (-1.72, 1.72) for z in (0.55, 1.35)], 0.09, "gold")
    m.box((3.75, 0.3, 0.22), (0, -1.2, 1.72), "gold", bevel=0.06)
    m.box((3.75, 0.3, 0.22), (0, 1.2, 1.72), "gold", bevel=0.06)
    for a in (12, 51, 90, 129, 168):  # the lid: boards laid around a half circle
        t = math.radians(a)
        m.box((3.4, 0.84, 0.24), (0, -math.cos(t) * 1.12, 1.78 + math.sin(t) * 0.98), "wood", rot=(90 - a, 0, 0), bevel=0.07, tone=m._off(0.14))
    for x in (-1.55, 1.55):
        for a in range(5, 180, 21):
            t = math.radians(a)
            m.box((0.44, 0.52, 0.2), (x, -math.cos(t) * 1.27, 1.78 + math.sin(t) * 1.13), "iron", rot=(90 - a, 0, 0), bevel=0.05)
        m.lathe([(0, 0), (1.02, 0), (1.02, 0.12), (0, 0.12)], (x, 0, 1.8), "wood_dark", rot=(0, 90 if x > 0 else -90, 0), sides=14)
    m.box((0.9, 0.26, 0.95), (0, -1.42, 1.62), "gold", bevel=0.1, taper=1.12)
    m.cylinder(0.15, 0.12, (0, -1.57, 1.72), "dark", rot=(90, 0, 0), sides=10, bevel=0)
    m.box((0.13, 0.12, 0.34), (0, -1.57, 1.52), "dark", bevel=0, taper=0.7)
    return m.finish(budget=5000)


def lantern_post():
    m = rbx.Model("LanternPost", pal, seed=7)
    m.stones(4.2, 0.55, (0, 0, 0.3), "stone", rows=1, thick=0.4, curve=0.67)
    m.cylinder(0.62, 0.5, (0, 0, 0.28), "stone_dark", sides=10)
    m.box((0.46, 0.46, 4.4), (0, 0, 2.6), "wood", bevel=0.09, taper=0.86, rot=(0, 1.5, 0))
    m.box((0.62, 0.62, 0.24), (0.02, 0, 1.0), "iron", bevel=0.05)
    m.box((1.75, 0.34, 0.34), (0.62, 0, 4.55), "wood", bevel=0.08, rot=(0, -4, 0), tone=0.08)
    m.box((0.24, 0.24, 1.15), (0.5, 0, 4.05), "wood_dark", bevel=0.05, rot=(0, 45, 0))
    m.tube([(1.3, 0, 4.5), (1.3, 0, 4.12)], 0.05, "iron")
    m.lathe([(0.1, 0.2), (0.5, -0.12), (0.5, -0.24), (0.36, -0.24)], (1.3, 0, 4.0), "iron", sides=6)
    m.box((0.78, 0.78, 0.16), (1.3, 0, 2.86), "iron", bevel=0.05)
    for x in (-0.3, 0.3):
        for y in (-0.3, 0.3):
            m.box((0.1, 0.1, 0.94), (1.3 + x, y, 3.34), "iron", bevel=0.02)
    m.pebbles(6, 0.95, (0, 0, 0), "leaf", 0.3)
    return m.finish(budget=4000, keep_origin=True)


def lantern_light():
    m = rbx.Model("LanternPost_Glow", pal)
    m.box((0.5, 0.5, 0.82), (1.3, 0, 3.34), "warm", bevel=0.1, tone=0.2)
    return rbx.glow(m.finish(keep_origin=True, contact=0), "#FFB13B", 5)


def hut():
    m = rbx.Model("Hut", pal, seed=11)
    for y, face in ((-2.0, 0), (2.0, 180)):
        m.stones(4.9, 0.95, (0, y, 0.5), "stone", rows=2, thick=0.5, rot=(0, 0, face))
        m.box((4.5, 0.3, 2.0), (0, y * 0.96, 1.85), "cream", bevel=0.06)
    for x, face in ((-2.3, -90), (2.3, 90)):
        m.stones(4.2, 0.95, (x, 0, 0.5), "stone", rows=2, thick=0.5, rot=(0, 0, face))
        m.box((0.3, 3.8, 2.0), (x * 0.96, 0, 1.85), "cream", bevel=0.06)
        m.prism([(-1.95, 0), (1.95, 0), (1.95, 0.42), (0, 2.24), (-1.95, 0.42)], 0.3, (x * 0.96, 0, 2.8), "cream", rot=(0, 0, 90), bevel=0.04)
        m.box((0.42, 0.34, 1.9), (x * 1.0, 0, 3.6), "wood_dark", bevel=0.06)
    for x in (-2.3, 2.3):
        for y in (-1.95, 1.95):
            m.box((0.46, 0.46, 2.4), (x, y, 1.9), "wood_dark", bevel=0.08, rot=(m._off(1), m._off(1), 0))
    for y in (-2.05, 2.05):
        m.box((5.1, 0.42, 0.36), (0, y, 2.92), "wood_dark", bevel=0.08)
    m.shingles(5.9, 3.35, (0, -2.65, 2.62), "roof", rows=5, across=6, slope=43, turn=0, thick=0.24)
    m.shingles(5.9, 3.35, (0, 2.65, 2.62), "roof", rows=5, across=6, slope=43, turn=180, thick=0.24)
    m.box((6.25, 0.62, 0.46), (0, 0, 5.16), "wood_dark", bevel=0.12)
    for x in (-2.98, 2.98):
        for s in (-1, 1):
            m.box((0.24, 3.7, 0.42), (x, s * 1.32, 3.78), "wood", rot=(-s * 43, 0, 0), bevel=0.07)
    m.planks(1.35, 2.2, (0.75, -2.32, 1.25), "wood", count=4, thick=0.24)
    for x in (0.0, 1.5):
        m.box((0.26, 0.4, 2.5), (x, -2.32, 1.3), "wood_dark", bevel=0.06)
    m.box((1.95, 0.46, 0.3), (0.75, -2.34, 2.55), "wood_dark", bevel=0.07)
    for z in (0.7, 1.85):
        m.box((1.2, 0.1, 0.16), (0.75, -2.48, z), "iron", bevel=0.03)
    m.ball(0.11, (1.15, -2.52, 1.25), "gold", detail=1)
    m.box((1.25, 0.2, 1.2), (-1.35, -2.1, 1.95), "wood_dark", bevel=0.06)
    for x, z, w, h in ((-1.35, 1.95, 0.12, 1.1), (-1.35, 1.95, 1.1, 0.12)):
        m.box((w, 0.34, h), (x, -2.14, z), "wood", bevel=0.03)
    m.box((1.5, 0.5, 0.2), (-1.35, -2.25, 1.3), "wood", bevel=0.06)
    m.stones(1.0, 2.6, (1.55, 1.0, 4.9), "stone", rows=5, thick=0.9)
    m.box((1.3, 1.2, 0.3), (1.55, 1.0, 6.25), "stone_dark", bevel=0.09)
    m.box((1.8, 0.9, 0.24), (0.75, -2.9, 0.13), "stone_dark", bevel=0.09, rot=(0, 0, 3))
    m.pebbles(10, 3.05, (0, 0, 0), "leaf", 0.42)
    return m.finish(budget=12000)


def hut_light():
    m = rbx.Model("Hut_Glow", pal)
    for x in (-1.64, -1.06):
        for z in (1.66, 2.24):
            m.box((0.42, 0.1, 0.42), (x, -2.2, z), "warm", bevel=0.02, tone=0.2)
    return rbx.glow(m.finish(keep_origin=True, contact=0), "#FFB13B", 4)


def crystals():
    m = rbx.Model("CrystalRock", pal, seed=5, wonk=1.4)
    for x, y, r in ((0, 0.2, 1.05), (-0.95, -0.2, 0.72), (0.95, -0.1, 0.62), (0.2, -0.8, 0.55)):
        m.ball(r, (x, y, r * 0.42), "stone_dark" if r < 0.7 else "stone", (1.1, 1, 0.75), (m._off(20), m._off(20), m._off(60)), detail=1, tone=m._off(0.08))
    for x, y, h, r, lx, ly, c in ((0, 0.2, 2.9, 0.46, 4, 3, "gem"), (-0.72, 0, 2.0, 0.36, 5, -20, "gem"), (0.68, 0.1, 1.8, 0.34, 2, 22, "gem_pink"), (0.22, -0.55, 1.35, 0.28, 24, 6, "gem"), (-0.4, -0.55, 1.0, 0.22, 26, -14, "gem_pink")):
        m.crystal(h, r, (x, y, 0.45), c, (lx, ly))
    m.pebbles(7, 1.5, (0, 0, 0), "stone_dark", 0.26)
    return m.finish(budget=1500)


def tree():
    m = rbx.Model("PuffTree", pal, seed=9)
    m.lathe([(0.95, 0), (0.55, 0.35), (0.42, 1.2), (0.36, 2.4), (0.44, 3.0)], (0, 0, 0), "wood", sides=9)
    for a in (20, 140, 255):
        t = math.radians(a)
        m.ball(0.5, (math.cos(t) * 0.72, math.sin(t) * 0.72, 0.12), "wood", (1.3, 0.62, 0.55), (0, 0, a), detail=1, tone=-0.06)
    m.tube([(0.2, 0, 1.7), (0.85, -0.1, 2.2), (1.15, -0.1, 2.8)], 0.15, "wood", sides=6)
    for x, y, z, r, c, t in ((0, 0, 4.1, 1.75, "leaf", 0), (-1.25, -0.25, 3.4, 1.12, "leaf_dark", 0.1), (1.35, -0.2, 3.35, 1.05, "leaf_dark", 0.14), (0.15, -1.15, 3.35, 1.0, "leaf", -0.04), (0.35, 0.95, 3.6, 1.2, "leaf_dark", 0), (-0.35, 0.05, 5.3, 1.12, "leaf", 0.12)):
        m.ball(r, (x, y, z), c, (1.08, 1.05, 0.84), (m._off(12), m._off(12), m._off(90)), detail=2, tone=t)
    m.pebbles(6, 1.05, (0, 0, 0), "leaf", 0.34)
    return m.finish(budget=2500)


hut_, tree_, chest_, post, rock = hut(), tree(), chest(), lantern_post(), crystals()
glows = [(hut_light(), hut_), (lantern_light(), post)]
models = [hut_, tree_, chest_, post, rock]
rbx.export(models + [g for g, _ in glows], OUT)
for obj, at in ((hut_, (0, 0, 0)), (tree_, (-5.2, 0.8, 0)), (chest_, (-3.6, -4.0, 0)), (post, (4.3, -1.6, 0)), (rock, (3.1, -4.4, 0))):
    obj.location = at
for obj, home in glows:
    obj.location = home.location
rbx.studio(models + [g for g, _ in glows], os.path.join(OUT, "camp_showcase.png"))
for model in models:
    rbx.check_sheet(model, os.path.join(OUT, f"{model.name}_check.png"))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "camp.blend"))
