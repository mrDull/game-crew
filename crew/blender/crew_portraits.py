"""Draws the crew you see in the app. Change a color or prop here, then run:

  python tools/blender.py blender/crew_portraits.py app/crew
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import rbx

OUT = os.path.abspath(sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "crew")
ONLY = sys.argv[sys.argv.index("--") + 2:] if "--" in sys.argv else []
os.makedirs(OUT, exist_ok=True)
rbx.reset()
pal = rbx.Palette("crew", {
    "skin1": "#F2C196", "skin2": "#B9764A", "skin3": "#7A4A30", "skin4": "#FFD9B8", "black": "#23262E", "white": "#F6F3EA",
    "red": "#E8503A", "orange": "#FF8A3C", "yellow": "#FFCB3D", "green": "#4DB35E", "teal": "#23A79B", "blue": "#3C82E0",
    "navy": "#2B4778", "pink": "#F0729A", "brown": "#7B4B2E", "grey": "#9AA7B2", "wood": "#C98B4E", "sky": "#8FD0F2",
}, depth=0.22)


def person(name, shirt, skin, hair=None, legs="navy"):
    m = rbx.Model(name, pal)
    m.box((0.62, 0.62, 0.5), (-0.36, 0, 0.25), legs, bevel=0.14, segments=3)
    m.box((0.62, 0.62, 0.5), (0.36, 0, 0.25), legs, bevel=0.14, segments=3)
    m.box((1.5, 0.95, 1.35), (0, 0, 1.08), shirt, bevel=0.26, segments=4, taper=0.86)
    m.box((1.86, 1.62, 1.6), (0, 0, 2.5), skin, bevel=0.5, segments=5)
    for x in (-0.4, 0.4):
        m.ball(0.145, (x, -0.8, 2.5), "black", scale=(1, .45, 1.35))
        m.ball(0.05, (x - 0.045, -0.875, 2.58), "white", scale=(1, .4, 1), detail=1)
    m.tube([(-0.2, -0.82, 2.16), (-0.1, -0.84, 2.1), (0.1, -0.84, 2.1), (0.2, -0.82, 2.16)], 0.035, "black", sides=6)
    if hair:
        m.box((1.98, 1.74, 0.62), (0, 0.05, 3.13), hair, bevel=0.28, segments=4)
        m.box((1.98, 0.6, 1.2), (0, 0.6, 2.75), hair, bevel=0.26, segments=4)
    return m


def arm(m, side, hand, shirt, skin):
    m.tube([(side * 0.68, -0.02, 1.5), (side * 0.98, -0.2, 1.25), hand], 0.21, shirt, sides=12)
    m.ball(0.25, hand, skin)


def headphones(m, color):
    pts = [(math.cos(a) * 1.08, 0, 2.5 + math.sin(a) * 1.06) for a in (math.radians(d) for d in range(0, 181, 18))]
    m.tube(pts, 0.1, color, sides=10)
    for s in (-1, 1):
        m.cylinder(0.4, 0.26, (s * 1.02, 0, 2.45), color, rot=(0, 90, 0), sides=20, bevel=0.07)


def glasses(m, color="black"):
    for x in (-0.4, 0.4):
        m.tube([(x + math.cos(a) * .29, -0.9, 2.5 + math.sin(a) * .29) for a in (math.radians(d) for d in range(0, 361, 30))], 0.045, color, sides=6)
    m.tube([(-0.12, -0.9, 2.55), (0.12, -0.9, 2.55)], 0.045, color, sides=6)


def cap(m, color, brim):
    m.lathe([(1.0, 0), (1.02, .25), (.85, .6), (.45, .82), (0, .88)], (0, 0.03, 2.95), color, sides=28)
    m.box((1.35, .85, .13), (0, -1.0, 3.03), brim, bevel=0.06, segments=3)


def lead():
    m = person("lead", "blue", "skin2", "black"); headphones(m, "grey")
    m.tube([(-1.02, -.1, 2.3), (-.95, -.8, 1.98), (-.5, -1.0, 2.0)], .05, "black"); m.ball(.1, (-.48, -1, 2), "black", detail=1)
    arm(m, 1, (.62, -.85, 1.25), "blue", "skin2"); arm(m, -1, (-1.15, -.45, 1.0), "blue", "skin2")
    m.box((.95, .12, 1.2), (.5, -1.05, 1.32), "wood", rot=(-12, 0, -8), bevel=.05); m.box((.8, .06, .98), (.5, -1.13, 1.3), "white", rot=(-12, 0, -8), bevel=.02)
    m.box((.36, .12, .14), (.45, -1.0, 1.9), "grey", rot=(-12, 0, -8), bevel=.03)
    for i in range(3): m.box((.5, .04, .07), (.5, -1.19 + i * .045, 1.58 - i * .24), "blue", rot=(-12, 0, -8), bevel=.01)
    return m


def scout():
    m = person("trend-scout", "green", "skin4", "orange")
    arm(m, 1, (.72, -1.0, 2.05), "green", "skin4"); arm(m, -1, (-.3, -1.05, 1.75), "green", "skin4")
    m.cylinder(.24, .8, (.42, -1.15, 2.5), "brown", rot=(82, 0, 12), sides=18); m.cylinder(.32, .8, (.55, -1.8, 2.6), "yellow", rot=(82, 0, 12), sides=18)
    m.cylinder(.37, .14, (.63, -2.2, 2.66), "brown", rot=(82, 0, 12), sides=18)
    return m


def designer():
    m = person("designer", "pink", "skin3", "black")
    m.lathe([(.75, 0), (1.12, .1), (1.18, .3), (.9, .52), (.3, .6), (0, .6)], (.12, 0, 3.32), "red", sides=26); m.cylinder(.06, .25, (.12, 0, 4), "red", sides=8)
    arm(m, 1, (1.0, -.8, 1.55), "pink", "skin3"); arm(m, -1, (-1.1, -.4, .95), "pink", "skin3")
    m.cylinder(.16, 1.5, (1.0, -.95, 1.95), "yellow", rot=(8, 14, 0), sides=6, bevel=.02); m.cylinder(.16, .34, (1.23, -.82, 2.85), "wood", rot=(8, 14, 0), sides=6, top=.03, bevel=0)
    m.cylinder(.17, .2, (.79, -1.07, 1.12), "pink", rot=(8, 14, 0), sides=10)
    return m


def critic():
    m = person("critic", "black", "skin1", "grey", legs="black")
    for x, r in ((-.4, 18), (.4, -18)): m.box((.46, .1, .12), (x, -.88, 2.86), "grey", rot=(0, r, 0), bevel=.03)
    arm(m, 1, (1.05, -.6, 1.55), "black", "skin1"); arm(m, -1, (-1.1, -.4, .95), "black", "skin1")
    m.cylinder(.07, 1.3, (1.08, -.75, 1.9), "wood", sides=8); m.cylinder(.55, .14, (1.08, -.78, 2.75), "red", rot=(90, 0, 0), sides=28, bevel=.04)
    for r in (45, -45): m.box((.68, .08, .17), (1.08, -.88, 2.75), "white", rot=(0, r, 0), bevel=.03)
    m.box((.5, .12, .22), (0, -.5, 1.62), "red", bevel=.05)
    return m


def builder():
    m = person("builder", "orange", "skin2", None)
    m.lathe([(1.2, 0), (1.22, .1), (1.02, .14), (1.0, .45), (.75, .78), (.35, .93), (0, .95)], (0, 0, 2.98), "yellow", sides=28); m.box((.26, 1.7, .2), (0, 0, 3.86), "yellow", bevel=.08, segments=2)
    for x in (-.42, .42): m.box((.2, .1, 1.2), (x, -.48, 1.1), "yellow", bevel=.03)
    arm(m, 1, (1.05, -.7, 1.65), "orange", "skin2"); arm(m, -1, (-1.1, -.4, .95), "orange", "skin2")
    m.cylinder(.1, 1.5, (1.05, -.85, 1.95), "wood", rot=(10, 0, 0), sides=10); m.box((.9, .42, .42), (1.05, -.73, 2.75), "grey", rot=(10, 0, 0), bevel=.07, segments=2)
    return m


def modeler():
    m = person("modeler", "teal", "skin4", "brown")
    arm(m, 1, (.55, -1.0, 1.3), "teal", "skin4"); arm(m, -1, (-.55, -1.0, 1.3), "teal", "skin4")
    m.box((.92, .92, .92), (0, -1.45, 1.5), "yellow", rot=(0, 0, 32), bevel=.1, segments=2); m.box((.5, .5, .5), (0, -1.45, 2.18), "red", rot=(0, 0, 8), bevel=.07, segments=2)
    m.box((1.96, 1.72, .22), (0, 0, 2.98), "black", bevel=.08)
    for x in (-.4, .4): m.cylinder(.3, .24, (x, -.9, 3.0), "sky", rot=(90, 0, 0), sides=20)
    return m


def animator():
    m = person("animator", "red", "skin3", "brown")
    arm(m, 1, (.6, -1.0, 1.35), "red", "skin3"); arm(m, -1, (-.6, -1.0, 1.35), "red", "skin3")
    m.box((1.5, .16, .95), (0, -1.25, 1.1), "black", bevel=.05); m.box((1.5, .18, .26), (0.03, -1.25, 1.72), "white", rot=(0, -9, 0), bevel=.04)
    for i in range(3): m.box((.24, .2, .27), (-.45 + i * .5, -1.26, 1.645 + i * .079), "black", rot=(0, -9, 0), bevel=.02)
    m.prism([(-.16, -.2), (.22, 0), (-.16, .2)], .08, (0, -1.36, 1.08), "yellow", bevel=.02)
    return m


def star(m, r, at, color):
    pts = [(math.sin(a) * (r if i % 2 == 0 else r * .46), math.cos(a) * (r if i % 2 == 0 else r * .46)) for i in range(10) for a in [math.pi * i / 5]]
    m.prism(pts, r * .4, at, color, bevel=.04)


def vfx():
    m = person("vfx-artist", "navy", "skin1", "pink", legs="black")
    arm(m, 1, (1.05, -.7, 1.65), "navy", "skin1"); arm(m, -1, (-1.1, -.4, .95), "navy", "skin1")
    m.cylinder(.08, 1.2, (1.08, -.85, 1.95), "brown", rot=(10, 8, 0), sides=10); star(m, .52, (1.2, -.8, 2.8), "yellow")
    star(m, .2, (.5, -1.3, 1.5), "sky"); star(m, .26, (-.95, -1.1, 1.75), "pink"); star(m, .16, (1.55, -1.1, 1.75), "orange")
    return m


def scripter():
    m = person("scripter", "black", "skin4", None, legs="grey")
    m.box((2.12, 1.55, 1.95), (0, .32, 2.52), "black", bevel=.55, segments=5); glasses(m, "blue")
    m.box((1.2, .3, .3), (0, -.78, 3.05), "brown", bevel=.12, segments=3)
    arm(m, 1, (.6, -.95, 1.05), "black", "skin4"); arm(m, -1, (-.6, -.95, 1.05), "black", "skin4")
    m.box((1.5, .95, .1), (0, -1.2, .98), "grey", bevel=.04); m.box((1.5, .1, .98), (0, -1.62, 1.45), "grey", rot=(-14, 0, 0), bevel=.04)
    m.prism([(-.2, 0), (0, .2), (.2, 0), (0, -.2)], .06, (0, -1.7, 1.45), "yellow", rot=(-14, 0, 0), bevel=.01)
    return m


def ui():
    m = person("ui-artist", "yellow", "skin2", "teal")
    arm(m, 1, (.72, -1.0, 1.35), "yellow", "skin2"); arm(m, -1, (-.72, -1.0, 1.35), "yellow", "skin2")
    m.box((1.75, .16, 1.15), (0, -1.2, 1.35), "white", bevel=.07); m.box((1.55, .1, .2), (0, -1.28, 1.75), "blue", bevel=.03)
    m.box((.68, .1, .5), (-.42, -1.28, 1.27), "sky", bevel=.05); m.box((.68, .14, .22), (.42, -1.3, 1.42), "green", bevel=.05); m.box((.68, .14, .22), (.42, -1.3, 1.08), "red", bevel=.05)
    return m


def sound():
    m = person("sound-designer", "sky", "skin3", "black"); headphones(m, "red")
    arm(m, 1, (1.05, -.7, 1.6), "sky", "skin3"); arm(m, -1, (-1.1, -.4, .95), "sky", "skin3")
    for x in (.85, 1.45): m.ball(.21, (x, -1.0, 1.75 + (x - .85) * .2), "yellow", scale=(1.2, .7, .9)); m.cylinder(.05, .9, (x + .18, -1.0, 2.2 + (x - .85) * .2), "yellow", sides=8, bevel=0)
    m.box((.75, .14, .18), (1.33, -1.0, 2.68), "yellow", rot=(0, -11, 0), bevel=.03)
    return m


def tester():
    m = person("playtester", "red", "skin1"); cap(m, "blue", "blue")
    arm(m, 1, (.58, -1.02, 1.25), "red", "skin1"); arm(m, -1, (-.58, -1.02, 1.25), "red", "skin1")
    m.box((1.15, .5, .5), (0, -1.2, 1.32), "white", bevel=.18, segments=3)
    for s in (-1, 1): m.box((.4, .52, .72), (s * .52, -1.2, 1.17), "white", rot=(0, s * -14, 0), bevel=.18, segments=3)
    m.box((.34, .08, .11), (-.38, -1.49, 1.36), "black", bevel=.02); m.box((.11, .08, .34), (-.38, -1.49, 1.36), "black", bevel=.02)
    for x, z, c in ((.32, 1.36, "green"), (.52, 1.36, "red"), (.42, 1.5, "yellow"), (.42, 1.22, "blue")): m.ball(.08, (x, -1.48, z), c, detail=1)
    return m


def reviewer():
    m = person("reviewer", "navy", "skin2", "black", legs="black"); glasses(m, "yellow")
    arm(m, 1, (.7, -.9, 1.3), "navy", "skin2"); arm(m, -1, (-1.1, -.4, .95), "navy", "skin2")
    s = [(-.62, .55), (0, .75), (.62, .55), (.58, -.1), (.35, -.55), (0, -.82), (-.35, -.55), (-.58, -.1)]
    m.prism(s, .18, (.35, -1.25, 1.35), "blue", bevel=.05); m.prism([(x * .78, z * .78) for x, z in s], .1, (.35, -1.36, 1.35), "white", bevel=.03)
    m.tube([(.1, -1.45, 1.36), (.28, -1.45, 1.14), (.64, -1.45, 1.6)], .075, "green", sides=8)
    return m


def thumb():
    m = person("thumbnail-artist", "green", "skin3", "yellow")
    arm(m, 1, (.66, -1.0, 1.4), "green", "skin3"); arm(m, -1, (-.66, -1.0, 1.4), "green", "skin3")
    m.box((1.35, .6, .9), (0, -1.15, 1.45), "black", bevel=.1, segments=2); m.box((.45, .4, .2), (0, -1.15, 1.98), "black", bevel=.05)
    m.cylinder(.38, .35, (0, -1.55, 1.42), "grey", rot=(90, 0, 0), sides=24, bevel=.05); m.cylinder(.27, .1, (0, -1.74, 1.42), "sky", rot=(90, 0, 0), sides=24, bevel=.02); m.ball(.09, (.5, -1.47, 1.75), "red", detail=1)
    return m


def marketer():
    m = person("marketer", "yellow", "skin4", "red")
    arm(m, 1, (.75, -1.0, 1.7), "yellow", "skin4"); arm(m, -1, (-1.1, -.4, .95), "yellow", "skin4")
    m.cylinder(.62, 1.05, (.85, -1.6, 1.98), "red", rot=(-78, 0, 14), sides=26, top=.2, bevel=.04); m.cylinder(.68, .14, (.98, -2.1, 2.08), "white", rot=(-78, 0, 14), sides=26, bevel=.04); m.cylinder(.22, .3, (.7, -1.0, 1.86), "white", rot=(-78, 0, 14), sides=16)
    return m


def live():
    m = person("live-ops", "teal", "skin1", "black")
    arm(m, 1, (.72, -1.0, 1.35), "teal", "skin1"); arm(m, -1, (-.72, -1.0, 1.35), "teal", "skin1")
    m.box((1.75, .14, 1.25), (0, -1.2, 1.4), "white", bevel=.06)
    for i, (h, c) in enumerate(((.3, "red"), (.5, "orange"), (.72, "yellow"), (.98, "green"))): m.box((.26, .12, h), (-.57 + i * .38, -1.3, .9 + h / 2), c, bevel=.03)
    return m


bpy.context.scene.view_settings.exposure = 0.55
for make in (lead, scout, designer, critic, builder, modeler, animator, vfx, scripter, ui, sound, tester, reviewer, thumb, marketer, live):
    model = make()
    if ONLY and model.name not in ONLY:
        model.bm.free()
        continue
    obj = model.finish(budget=20000, sharp=60)
    rbx.render([obj], os.path.join(OUT, obj.name + ".png"), view=(-0.32, -1, 0.16), res=(400, 400), samples=40, zoom=1.12, transparent=True)
    bpy.data.objects.remove(obj, do_unlink=True)
