"""Builds the map and the placeholder critters.

    python base/map/make_map.py            writes Map.model.json and Critters.model.json
    python base/map/make_map.py --look     also renders pictures of them with Blender

Colors, zones and shapes are all in here. Names have to match src/shared/Config.luau.
"""
import json, math, random, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
rng = random.Random(7)
PLOTS, WIDE, DEEP = 6, 64, 60


def rgb(code):
    return [round(int(code[i:i + 2], 16) / 255, 4) for i in (1, 3, 5)]


def turn(yaw=0, pitch=0, roll=0):
    y, p, r = (math.radians(a) for a in (yaw, pitch, roll))
    cy, sy, cp, sp, cr, sr = math.cos(y), math.sin(y), math.cos(p), math.sin(p), math.cos(r), math.sin(r)
    return [cy * cr + sy * sp * sr, -cy * sr + sy * sp * cr, sy * cp, cp * sr, cp * cr, -sp,
            -sy * cr + cy * sp * sr, sy * sr + cy * sp * cr, cy * cp]


def part(name, shape, size, at, color, rot=(0, 0, 0), material="SmoothPlastic", solid=False, shadow=True, **more):
    props = {"Size": list(size), "CFrame": [round(v, 4) for v in list(at) + turn(*rot)], "Color": rgb(color), "Material": material,
             "Anchored": True, "CanCollide": solid, "CanTouch": False, "CanQuery": solid, "CastShadow": shadow,
             "TopSurface": "Smooth", "BottomSurface": "Smooth", **more}
    item = {"Name": name, "ClassName": "Part", "Properties": props}
    if shape == "cylinder":
        props["Shape"] = "Cylinder"
    elif shape == "ball":
        item["Children"] = [{"Name": "Mesh", "ClassName": "SpecialMesh", "Properties": {"MeshType": "Sphere"}}]
    return item


def disc(name, across, tall, at, color, **more):
    return part(name, "cylinder", (tall, across, across), at, color, (0, 0, 90), **more)


def group(name, children, kind="Model", pivot=None, **attributes):
    item = {"Name": name, "ClassName": kind, "Children": children}
    if pivot:
        item["Properties"] = {"WorldPivotData": {"OptionalCFrame": {"position": list(pivot), "orientation": [[1, 0, 0], [0, 1, 0], [0, 0, 1]]}}}
    if attributes:
        item["Attributes"] = attributes
    return item


# Props. Each takes a spot on the ground and a size.
def tree(x, z, s, leaf="#4FA84B", trunk="#8A5A3C"):
    return [part("Trunk", "cylinder", (7 * s, 1.6 * s, 1.6 * s), (x, 3.5 * s, z), trunk, (0, 0, 90), solid=True),
            part("Leaves", "ball", (9 * s, 7.5 * s, 9 * s), (x, 9 * s, z), leaf),
            part("Leaves", "ball", (6 * s, 5 * s, 6 * s), (x + 2.6 * s, 12 * s, z + 1 * s), leaf)]


def palm(x, z, s):
    out = [part("Trunk", "cylinder", (11 * s, 1.3 * s, 1.3 * s), (x, 5.4 * s, z), "#B98A56", (0, 0, 84), solid=True)]
    for i in range(6):
        a = i * 60
        out.append(part("Leaf", "ball", (2.4 * s, .6 * s, 7.5 * s), (x - .6 * s + 3 * s * math.sin(math.radians(a)), 10.6 * s, z + 3 * s * math.cos(math.radians(a))), "#3FA45F", (a, 18, 0)))
    return out


def rock(x, z, s, color="#8E9AA3"):
    return [part("Rock", "ball", (6 * s, 4.4 * s, 5 * s), (x, 1.2 * s, z), color, (rng.uniform(0, 180), 0, 8)),
            part("Rock", "ball", (3.2 * s, 2.6 * s, 3 * s), (x + 3 * s, .7 * s, z + 1.2 * s), color)]


def cactus(x, z, s):
    g = "#3E9468"
    return [part("Cactus", "cylinder", (9 * s, 2.2 * s, 2.2 * s), (x, 4.5 * s, z), g, (0, 0, 90)), part("Top", "ball", (2.2 * s,) * 3, (x, 9 * s, z), g),
            part("Arm", "cylinder", (3 * s, 1.4 * s, 1.4 * s), (x + 1.9 * s, 4.4 * s, z), g), part("Arm", "cylinder", (3 * s, 1.4 * s, 1.4 * s), (x + 3.2 * s, 5.8 * s, z), g, (0, 0, 90)),
            part("Flower", "ball", (1.5 * s, 1 * s, 1.5 * s), (x, 10.2 * s, z), "#F0608F")]


def mushroom(x, z, s, cap="#7A5CE0"):
    return [part("Stem", "cylinder", (6 * s, 1.8 * s, 1.8 * s), (x, 3 * s, z), "#E9DFC8", (0, 0, 90)),
            part("Cap", "ball", (8 * s, 4.4 * s, 8 * s), (x, 6.6 * s, z), cap), part("Glow", "ball", (6 * s, 1.2 * s, 6 * s), (x, 5.3 * s, z), "#8CF5D2", material="Neon")]


def pine(x, z, s):
    out = [part("Trunk", "cylinder", (3 * s, 1.4 * s, 1.4 * s), (x, 1.5 * s, z), "#6E5242", (0, 0, 90))]
    for i, (w, h) in enumerate(((8, 4), (6.2, 7), (4.2, 10))):
        out += [part("Branches", "ball", (w * s, 3.6 * s, w * s), (x, h * s, z), "#3B7F78"), part("Snow", "ball", (w * .8 * s, 1.6 * s, w * .8 * s), (x, (h + 1.3) * s, z), "#F6FBFF")]
    return out


def crater(x, z, s):
    return [disc("Rim", 12 * s, .9, (x, .3, z), "#A9A6C4"), disc("Hole", 9.4 * s, .92, (x, .34, z), "#6F6B92")]


ZONES = [("Meadow", "#7CC95A", "#71BD50", lambda x, z, s: tree(x, z, s) if rng.random() < .65 else rock(x, z, s)),
         ("Beach", "#F3DA9A", "#ECCF88", lambda x, z, s: palm(x, z, s) if rng.random() < .7 else rock(x, z, s, "#D9B98A")),
         ("Canyon", "#E08F57", "#D58148", lambda x, z, s: cactus(x, z, s) if rng.random() < .6 else rock(x, z, s * 1.4, "#B9603A")),
         ("Glowwood", "#3F6F75", "#38656B", lambda x, z, s: mushroom(x, z, s * 1.2, rng.choice(["#7A5CE0", "#E0568E", "#3A8FD8"]))),
         ("Snowfield", "#E6F1F8", "#D8E8F2", lambda x, z, s: pine(x, z, s * 1.15) if rng.random() < .75 else rock(x, z, s, "#A9C7DA")),
         ("Moon", "#8D89AE", "#827EA3", lambda x, z, s: crater(x, z, s) if rng.random() < .6 else rock(x, z, s, "#A9A6C4"))]
TRIM = ["#F2614B", "#3E9BE0", "#FFC233", "#37B58A", "#F07FB0", "#8C6BE0"]


def make_map():
    full = PLOTS * WIDE
    ground, scenery, plots = [], [], []
    for n, (name, color, other, prop) in enumerate(ZONES):
        z = -DEEP * n - DEEP / 2
        ground.append(part(name, "block", (full, 4, DEEP), (0, -2, z), color, solid=True, shadow=False))
        for lane in range(PLOTS):
            x = (lane - (PLOTS - 1) / 2) * WIDE
            ground.append(part("Lane", "block", (22, .2, DEEP), (x, .05, z), other, shadow=False))
            for side in (-1, 1):
                for row in range(2):
                    if side == 1 and lane < PLOTS - 1 and rng.random() < .3:
                        continue
                    scenery += prop(x + side * rng.uniform(18, 28), z + (row - .5) * 28 + rng.uniform(-8, 8), rng.uniform(.8, 1.25))
        ground.append(part("Line", "block", (full, .3, 1.2), (0, .1, -DEEP * n), "#FFFFFF", shadow=False))
    ground.append(part("Yard", "block", (full, 4, 96), (0, -2, 48), "#8FD36B", solid=True, shadow=False))
    ground.append(part("Path", "block", (full, .3, 16), (0, .1, 76), "#EBD3A3", solid=True, shadow=False))
    for i in range(15):
        scenery += tree((i - 7) * 27 + rng.uniform(-5, 5), 90 + rng.uniform(-3, 3), rng.uniform(1, 1.5), rng.choice(["#4FA84B", "#5DB94F", "#3F9A55"]))
    for x, z, sx, sz in ((-full / 2 - 1, -132, 2, 456), (full / 2 + 1, -132, 2, 456), (0, 97, full, 2), (0, -361, full, 2)):
        ground.append(part("Edge", "block", (sx, 60, sz), (x, 28, z), "#FFFFFF", solid=True, shadow=False, Transparency=1))

    for number in range(PLOTS):
        x, trim = (number - (PLOTS - 1) / 2) * WIDE, TRIM[number]
        kids = [part("Floor", "block", (58, .8, 50), (x, .4, 35), "#F4E9D0", solid=True),
                part("Back", "block", (58, 5, 1.6), (x, 3.2, 60), trim, solid=True)]
        for side in (-1, 1):
            kids.append(part("Rail", "block", (1.4, 2.2, 50), (x + side * 29, 1.8, 35), trim, solid=True))
            kids += [part("Post", "cylinder", (9, 2, 2), (x + side * 29, 4.5, 10), trim, (0, 0, 90), solid=True), part("Knob", "ball", (3.2,) * 3, (x + side * 29, 9.6, 10), "#FFFFFF")]
        kids.append(part("Step", "block", (56, 2, 13), (x, 1.8, 52.5), "#E6D5B0", solid=True))
        slots = []
        for slot in range(12):
            row, col = divmod(slot, 6)
            # Middle first, so a new player's critters stand together.
            cx = [-4.6, 4.6, -13.8, 13.8, -23, 23][col]
            slots.append(disc(f"Slot{slot + 1}", 7.6, .6, (x + cx, [1.1, 3.1][row], [39, 52][row]), "#FFFFFF", solid=True))
        # Slots are discs on their side, so give the server a flat spot to stand critters on.
        for s in slots:
            s["Properties"]["Shape"] = "Block"
            s["Properties"]["Size"] = [7.2, .6, 7.2]
            s["Properties"]["CFrame"][3:] = turn()
        kids += [part("Pad", "block", (12, 1, 9), (x, .7, 5), trim, solid=True), part("PadTop", "block", (10, .3, 7), (x, 1.3, 5), "#FFFFFF", solid=True),
                 part("Home", "block", (8, .3, 6), (x, .9, 21), "#E6D5B0", solid=True, shadow=False),
                 part("Collect", "block", (10, .8, 10), (x - 17, 1.1, 22), "#3FBF5F", solid=True, CanTouch=True), part("CollectRim", "block", (11.6, .5, 11.6), (x - 17, .95, 22), "#2B8E45", solid=True),
                 disc("NestRim", 11, 1.6, (x + 17, 1.4, 22), "#A8713F", solid=True), disc("Nest", 8.4, 1.7, (x + 17, 1.5, 22), "#E9C46A", solid=True),
                 part("Sign", "block", (24, 7, 1), (x, 11.5, 60), "#FFFFFF"), part("SignLeg", "block", (1, 5, 1), (x - 9, 6.5, 60), trim), part("SignLeg", "block", (1, 5, 1), (x + 9, 6.5, 60), trim)]
        plots.append(group(f"Plot{number + 1}", kids + [group("Slots", slots, "Folder"), group("Pets", [], "Folder")]))
    return group("Map", [group("Ground", ground, "Folder"), group("Scenery", scenery, "Folder"), group("Plots", plots, "Folder")], "Folder")


def critter(name, main, second, size=1.0, body=(4, 3.6, 4), ears=None, tail=None, feet=True, extra=(), eyes=2, belly=True, glow=False):
    """Faces -Z, feet on the ground."""
    s, (w, h, d) = size, body
    lift = .7 if feet else .1
    mid = lift + h / 2
    mat = "Neon" if glow else "SmoothPlastic"
    p = [("Body", "ball", (w, h, d), (0, mid, 0), main, (0, 0, 0), mat)]
    if belly:
        p.append(("Belly", "ball", (w * .66, h * .62, d * .5), (0, mid - h * .1, -d * .285), second, (0, 0, 0), "SmoothPlastic"))
    if feet:
        p += [("Foot", "ball", (1.3, .9, 1.7), (i * w * .25, .45, -d * .16), second, (0, 0, 0), "SmoothPlastic") for i in (-1, 1)]
    ey, ez = mid + h * .17, -d * .43
    for i in ([-1, 1] if eyes == 2 else [0] if eyes == 1 else [-1.25, 0, 1.25]):
        big = .95 if eyes == 2 else 1.5 if eyes == 1 else .75
        p += [("Eye", "ball", (big, big * 1.2, .6), (i * w * .17, ey, ez), "#FFFFFF", (0, 0, 0), "SmoothPlastic"),
              ("Pupil", "ball", (big * .55, big * .75, .4), (i * w * .16, ey, ez - .2), "#23232E", (0, 0, 0), "SmoothPlastic"),
              ("Glint", "ball", (big * .2, big * .2, .2), (i * w * .16 + .1, ey + big * .2, ez - .36), "#FFFFFF", (0, 0, 0), "Neon")]
    top = mid + h * .42
    for i in (-1, 1):
        x = i * w * .27
        if ears == "round":
            p += [("Ear", "ball", (1.4, 1.4, .8), (i * w * .36, top, 0), main, (0, 0, 0), mat), ("EarIn", "ball", (.8, .8, .4), (i * w * .36, top, -.3), second, (0, 0, 0), "SmoothPlastic")]
        elif ears == "long":
            p += [("Ear", "ball", (1, 3.2, .8), (x, top + 1.1, .1), main, (0, 0, -i * 12), mat), ("EarIn", "ball", (.5, 2.2, .4), (x, top + 1.1, -.2), second, (0, 0, -i * 12), "SmoothPlastic")]
        elif ears == "floppy":
            p.append(("Ear", "ball", (1, 2.5, 1.5), (i * w * .49, mid + h * .2, 0), second, (0, 0, i * 14), "SmoothPlastic"))
        elif ears == "horns":
            p.append(("Horn", "ball", (.8, 2.2, .8), (x, top + .5, 0), second, (0, 0, -i * 24), "SmoothPlastic"))
        elif ears == "antlers":
            p += [("Antler", "ball", (.55, 3.4, .55), (x * 1.1, top + 1.3, 0), second, (0, 0, -i * 24), "Neon"), ("Antler", "ball", (.45, 1.8, .45), (i * (w * .3 + 1.2), top + 1.9, 0), second, (0, 0, -i * 62), "Neon")]
        elif ears == "feelers":
            p += [("Feeler", "ball", (.3, 2, .3), (x * .8, top + .7, -.3), "#3A3344", (0, 0, -i * 16), "SmoothPlastic"), ("Tip", "ball", (.7, .7, .7), (x * .8 + i * .3, top + 1.7, -.3), second, (0, 0, 0), "Neon")]
        elif ears == "wings":
            p.append(("Wing", "ball", (2.8, 1.8, .4), (i * w * .62, mid + h * .18, .6), second, (0, 0, i * 28), "SmoothPlastic"))
    if tail == "puff":
        p.append(("Tail", "ball", (1.5, 1.5, 1.5), (0, mid - .4, d * .5), second, (0, 0, 0), "SmoothPlastic"))
    elif tail == "long":
        p += [("Tail", "ball", (.9, .9, 3), (.4, mid - .5, d * .62), main, (14, 24, 0), mat), ("TailTip", "ball", (1.1, 1.1, 1.1), (.7, mid - .1, d * .62 + 1.3), second, (0, 0, 0), "SmoothPlastic")]
    for name_, shape, sz, at, color, rot, m in extra:
        p.append((name_, shape, sz, at, color, rot, m))
    out = []
    for n_, shape, sz, at, color, rot, m in p:
        out.append(part(n_, shape, [round(v * s, 3) for v in sz], [round(v * s, 3) for v in at], color, rot, m, shadow=n_ == "Body"))
    return group(name, out, pivot=(0, 0, 0))


S = "SmoothPlastic"
N0 = (0, 0, 0)


def crown(y, color="#FFC83A", r=1.05):
    out = [("Crown", "cylinder", (.8, r * 2, r * 2), (0, y, 0), color, (0, 0, 90), S)]
    for i in range(5):
        a = math.radians(i * 72 + 90)
        out.append(("Point", "ball", (.5, 1.1, .5), (math.cos(a) * r * .85, y + .7, -math.sin(a) * r * .85), color, N0, S))
    return out


def spikes(color, h, d):
    return [("Spike", "ball", (.7, 1.5, .7), (0, h + .5 - abs(i) * .35, i * d * .2), color, (0, 20 * i, 0), S) for i in (-1, 0, 1, 2)]


def spots(color, w, h, d, m=S):
    return [("Spot", "ball", (.9, .9, .5), (sx * w * .4, h * f, -d * .15), color, (sx * -60, 0, 0), m) for sx, f in ((-1, .7), (1, .85), (1, .5))]


def make_critters():
    shell = lambda c, w, h: [("Shell", "ball", (w, h, w), (0, h * .55, .7), c, N0, S), ("ShellRim", "ball", (w * 1.06, .9, w * 1.06), (0, h * .32, .7), "#FFE3B0", N0, S)]
    c = [
        critter("Clod", "#9C6B45", "#C99A6B", .85, ears="round", extra=[("Sprout", "ball", (.3, 1.4, .3), (0, 4.9, 0), "#5DB94F", N0, S), ("Leaf", "ball", (1.3, .4, .8), (.6, 5.5, 0), "#5DB94F", (0, 0, 20), S)]),
        critter("Mossbun", "#6FB85A", "#DDF0B8", .9, ears="long", tail="puff"),
        critter("Buzzle", "#FFC93C", "#FFF3C9", .9, (3.8, 3.4, 4.4), ears="feelers", feet=False, extra=[("Stripe", "ball", (3.75, 3.3, .8), (0, 1.8, 1), "#40343A", N0, S), ("Wing", "ball", (2.6, .3, 1.6), (-1.7, 3.6, .8), "#D9F4FF", (20, 0, -28), S), ("Wing", "ball", (2.6, .3, 1.6), (1.7, 3.6, .8), "#D9F4FF", (-20, 0, 28), S)]),
        critter("Honeymutt", "#E9A13B", "#FFE9BE", 1.05, (4.4, 3.8, 4.8), ears="floppy", tail="long", extra=[("Nose", "ball", (.8, .55, .5), (0, 2.5, -2.5), "#40343A", N0, S)]),
        critter("CloverKing", "#3FAE5C", "#E8FBD0", 1.25, (4.8, 4.4, 4.6), ears="round", extra=crown(5.3)),
        critter("Pebbit", "#A7B4BD", "#E3EAEE", .85, (4.2, 3, 4), ears="round", extra=spots("#8796A1", 4.2, 3.4, 4)),
        critter("Snapper", "#F0563D", "#FFD2B8", .9, (4.8, 2.8, 3.6), ears="feelers", extra=[("Claw", "ball", (1.7, 1.4, 1.9), (i * 3.1, 1.9, -1.3), "#F0563D", N0, S) for i in (-1, 1)]),
        critter("Coconug", "#7B4F35", "#F6EAD8", .9, (4, 4, 4), extra=[("Leaf", "ball", (.8, .3, 2.6), (math.sin(math.radians(a)) * 1, 4.9, math.cos(math.radians(a)) * 1), "#3FA45F", (a, 20, 0), S) for a in (0, 120, 240)]),
        critter("Drifter", "#4FC3D9", "#D4F7F5", 1.05, (4.4, 3.4, 4.2), feet=False, extra=shell("#2B7FA8", 4.7, 4.6)),
        critter("Tidelord", "#2C6FD1", "#BDE8FF", 1.25, (5, 4.6, 4.8), ears="wings", extra=crown(5.4, "#FF8A6B")),
        critter("Dustpup", "#D9A066", "#F7DFC0", .85, ears="floppy", tail="puff"),
        critter("Prickle", "#3E9468", "#CFEBC0", .9, (3.6, 4.4, 3.6), extra=spikes("#F0608F", 4.9, 3.6)),
        critter("Rattlebun", "#E27D4B", "#FFE0B5", .95, ears="long", tail="long"),
        critter("Emberox", "#8E2F2B", "#FFB347", 1.1, (5, 4, 5), ears="horns", extra=spots("#FF8A2A", 5, 4, 5, "Neon")),
        critter("Sunhorn", "#FFB52E", "#FFF1C2", 1.25, (4.8, 4.4, 4.8), ears="horns", extra=[("Ray", "ball", (.7, 1.8, .5), (math.sin(math.radians(a)) * 3.1, 3 + math.cos(math.radians(a)) * 2.9, .9), "#FF7A3D", (0, 0, -a), S) for a in range(-120, 121, 40)]),
        critter("Capling", "#F2E3C6", "#FFFFFF", .85, (3.4, 3.4, 3.4), extra=[("Cap", "ball", (5.4, 2.8, 5.4), (0, 4.4, .2), "#E0568E", N0, S), ("Dot", "ball", (1, .5, 1), (.9, 5.6, -.8), "#FFFFFF", N0, S), ("Dot", "ball", (.8, .5, .8), (-1.3, 5.3, -.9), "#FFFFFF", N0, S)]),
        critter("Glimmer", "#58D6B5", "#E2FFF4", .9, (3.6, 3.4, 3.6), ears="feelers", feet=False),
        critter("Wispurr", "#7F6BE8", "#DCD4FF", .95, (3.8, 3.8, 3.8), ears="round", tail="long", feet=False),
        critter("Nightcap", "#33407A", "#A9B8FF", 1.1, (4, 3.8, 4), extra=[("Cap", "ball", (6, 3.2, 6), (0, 4.7, .3), "#5B3FC4", N0, S)] + [("Star", "ball", (.7, .5, .7), at, "#8CF5D2", N0, "Neon") for at in ((1.2, 6, -.9), (-1.6, 5.7, -.9), (.1, 6.2, .6))]),
        critter("Moonstag", "#3C5E8C", "#BFF6FF", 1.25, (4.6, 4.2, 5), ears="antlers", tail="puff"),
        critter("Flurry", "#EDF7FD", "#BFE0F2", .85, (4, 3.8, 4), tail="puff", extra=[("Nose", "ball", (.5, .5, 1.3), (0, 2.6, -2.2), "#FF9A3D", N0, S)]),
        critter("Icepup", "#8CCBEA", "#F2FBFF", .9, ears="floppy", tail="long"),
        critter("Mittens", "#F4F1EA", "#F0797B", .95, ears="round", tail="long", extra=[("Scarf", "cylinder", (.9, 3.9, 3.9), (0, 1.8, 0), "#E5484D", (0, 0, 90), S)], belly=False),
        critter("Frostback", "#5C88B8", "#DDF1FF", 1.1, (5, 4, 5), ears="horns", extra=spikes("#C9F1FF", 4.6, 5)),
        critter("OldYeti", "#F7FBFF", "#8FB6D6", 1.35, (5, 5, 4.6), ears="horns", extra=[("Arm", "ball", (1.6, 3.4, 1.7), (i * 2.7, 2.5, -.3), "#F7FBFF", (0, 0, i * 16), S) for i in (-1, 1)]),
        critter("Dusty", "#A9A6C4", "#DEDCEE", .85, (4.2, 3.2, 4.2), eyes=3, extra=spots("#827EA3", 4.2, 3.6, 4.2)),
        critter("Beeper", "#4AD0C0", "#2E3350", .9, (3.8, 3.6, 3.8), ears="feelers", eyes=1),
        critter("Craterling", "#8D89AE", "#C9F36B", .95, (4.2, 3.6, 4.2), ears="horns", eyes=1),
        critter("Starpup", "#FF7FB2", "#FFF0B3", 1.05, ears="floppy", tail="long", extra=[("Star", "ball", (.9, .9, .5), (0, 4.5, -1.2), "#FFE45C", N0, "Neon")]),
        critter("BigOrbit", "#6A54D9", "#FFD36B", 1.3, (5, 5, 5), feet=False, extra=[("Ring", "cylinder", (.35, 8.6, 8.6), (0, 2.6, 0), "#FFC857", (0, 0, 78), S)] + spots("#8E7BF0", 5, 5, 5)),
    ]
    return group("Critters", c, "Folder")


def make_icons():
    """Little 3D models the interface shows as pictures. They face -Z like the critters."""
    def thing(name, parts):
        return group(name, [part("Body" if i == 0 else "Bit", sh, sz, at, c, rot, m) for i, (sh, sz, at, c, rot, m) in enumerate(parts)], pivot=(0, 0, 0))

    clover = [("ball", (2.6, 2.6, 1), (x, y, 0), "#3FBF4F", N0, S) for x, y in ((-1.15, 3.9), (1.15, 3.9), (-1.15, 1.7), (1.15, 1.7))]
    bolt = "#FFC62E"
    return group("Icons", [
        thing("cash", [("block", (5, 1.3, 2.7), (0, 1.3 * i + .7, 0), g, (28, 0, 0), S) for i, g in enumerate(("#2FA84A", "#38BC55", "#45CF62"))] + [("block", (1.3, 4.1, 2.8), (0, 2, 0), "#FFB52E", (28, 0, 0), S), ("cylinder", (.2, 1.3, 1.3), (1.25, 4, -.7), "#D9F7C8", (28, 0, 90), S)]),
        thing("power", [("block", (1.9, 3.4, 1.1), (-.75, 4.3, 0), bolt, (0, 0, -28), S), ("block", (4, 1.1, 1.1), (0, 2.9, 0), bolt, (0, 0, 14), S), ("block", (1.3, 3.3, 1.1), (.8, 1.5, 0), "#FFAE2B", (0, 0, -28), S)]),
        thing("luck", clover + [("block", (.5, 2.4, .5), (.5, -.1, .1), "#2B8E45", (0, 0, 20), S)]),
        thing("slots", [("block", (5.2, .9, 5.2), (0, .5, 0), "#F4E9D0", N0, S), ("block", (5.4, 1.5, .5), (0, 1.2, 2.6), "#F2614B", N0, S), ("block", (.5, 1.5, 5.4), (2.6, 1.2, 0), "#F2614B", N0, S), ("block", (.5, 1.5, 5.4), (-2.6, 1.2, 0), "#F2614B", N0, S), ("block", (.9, 3, .9), (0, 2.8, 0), "#5CCB4B", N0, S), ("block", (3, .9, .9), (0, 2.8, 0), "#5CCB4B", N0, S)]),
        thing("index", [("block", (4, 5.2, 1.3), (0, 2.6, 0), "#3A8FE8", N0, S), ("block", (3.6, 4.8, 1), (.35, 2.6, 0), "#FFFFFF", N0, S), ("block", (.7, 5.3, 1.45), (-1.9, 2.6, 0), "#2467B8", N0, S), ("ball", (1.6, 1.6, .4), (.2, 3.4, -.65), "#FFC62E", N0, S), ("block", (.7, 2, .3), (1.2, .6, -.6), "#E5484D", N0, S)]),
        thing("shop", [("block", (4.6, 2.6, 3), (0, 1.8, 0), "#E5484D", N0, S), ("block", (5.2, .8, 3.6), (0, 3.2, 0), "#FF7A76", N0, S)] + [("block", (.35, 2, .2), (x, 1.7, -1.5), "#B52B38", N0, S) for x in (-1.4, 0, 1.4)] + [("cylinder", (.5, .5, .5), (x, 4.1, 0), "#DCE5EA", N0, S) for x in (-2, 2)] + [("block", (4.4, .5, .5), (0, 5.2, 0), "#DCE5EA", N0, S), ("block", (.5, 1.9, .5), (-2, 4.4, 0), "#DCE5EA", N0, S), ("block", (.5, 1.9, .5), (2, 4.4, 0), "#DCE5EA", N0, S)]),
        thing("arrow", [("block", (3.4, 1.9, 1.2), (1.3, 2.6, 0), "#45CF62", N0, S), ("block", (3.1, 1.6, 1.2), (-1.1, 3.55, 0), "#45CF62", (0, 0, 45), S), ("block", (3.1, 1.6, 1.2), (-1.1, 1.65, 0), "#38BC55", (0, 0, -45), S)]),
    ], "Folder")


def walk(item):
    if item["ClassName"] == "Part":
        yield item
    for kid in item.get("Children", []):
        yield from walk(kid)


def look(world, critters):
    import bpy
    from mathutils import Matrix, Vector
    out = HERE / "look"
    out.mkdir(exist_ok=True)
    flip = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene, mats, meshes = bpy.context.scene, {}, {}
    for shape in ("block", "ball", "cylinder"):
        if shape == "block":
            bpy.ops.mesh.primitive_cube_add(size=1)
        elif shape == "ball":
            bpy.ops.mesh.primitive_uv_sphere_add(radius=.5, segments=32, ring_count=16)
        else:
            bpy.ops.mesh.primitive_cylinder_add(radius=.5, depth=1, vertices=40, rotation=(0, math.pi / 2, 0))
            bpy.ops.object.transform_apply(rotation=True)
        o = bpy.context.object
        if shape != "block":
            bpy.ops.object.shade_auto_smooth()
        meshes[shape] = o.data
        bpy.data.objects.remove(o)

    def add(items, move=Matrix()):
        for it in items:
            pr = it["Properties"]
            if pr.get("Transparency") == 1:
                continue
            shape = "ball" if it.get("Children") else "cylinder" if pr.get("Shape") else "block"
            key = (tuple(pr["Color"]), pr["Material"])
            if key not in mats:
                m = bpy.data.materials.new("m"); m.use_nodes = True
                b = m.node_tree.nodes["Principled BSDF"]
                col = [v ** 2.2 for v in key[0]] + [1]
                b.inputs["Base Color"].default_value = col; b.inputs["Roughness"].default_value = .55
                if key[1] == "Neon":
                    b.inputs["Emission Color"].default_value = col; b.inputs["Emission Strength"].default_value = 1.2
                mats[key] = m
            o = bpy.data.objects.new(it["Name"], meshes[shape].copy())
            o.data.materials.clear(); o.data.materials.append(mats[key])
            f = pr["CFrame"]
            m4 = Matrix(((f[3], f[4], f[5], f[0]), (f[6], f[7], f[8], f[1]), (f[9], f[10], f[11], f[2]), (0, 0, 0, 1)))
            o.matrix_world = flip @ move @ m4 @ Matrix.Diagonal((*pr["Size"], 1))
            scene.collection.objects.link(o)

    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")); sun.data.energy = 3.4; sun.data.angle = .1
    sun.rotation_euler = (.75, .25, .6)
    w = bpy.data.worlds.new("w"); scene.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (.45, .72, .95, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .75
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); cam.data.clip_end = 2000
    scene.camera = cam
    scene.render.engine = "CYCLES"; scene.cycles.samples = 24; scene.cycles.use_denoising = False
    scene.view_settings.view_transform = "Standard"

    def shot(name, eye, at, lens, size):
        for o in (sun, cam):
            if o.name not in scene.collection.objects:
                scene.collection.objects.link(o)
        e, t = (flip @ Vector((*v, 1)) for v in (eye, at))
        cam.location = e.xyz; cam.rotation_euler = (t.xyz - e.xyz).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = lens
        scene.render.resolution_x, scene.render.resolution_y = size
        scene.render.filepath = str(out / name); bpy.ops.render.render(write_still=True)

    kids = critters["Children"]
    floor = part("Floor", "block", (90, 1, 70), (0, -.5, 0), "#CFE8F2")
    add([floor])
    for i, k in enumerate(kids):
        row, col = divmod(i, 5)
        add(walk(k), Matrix.Translation(((2 - col) * 10, 0, (row - 2.5) * -9.5)))
    shot("critters.png", (0, 44, -62), (0, 1, 1), 42, (1100, 1150))
    for o in list(scene.collection.objects):
        if o.type == "MESH":
            bpy.data.objects.remove(o)
    add(walk(world))
    plots = [c for c in world["Children"] if c["Name"] == "Plots"][0]["Children"]
    for plot in plots:
        slots = [c for c in plot["Children"] if c["Name"] == "Slots"][0]["Children"]
        for i, k in enumerate(rng.sample(kids, 9)):
            f = slots[i]["Properties"]["CFrame"]
            add(walk(k), Matrix.Translation((f[0], f[1] + .3, f[2])))
    x = WIDE * .5
    shot("plot.png", (x + 2, 17, -14), (x, 3, 40), 24, (1280, 720))
    shot("lane.png", (x, 17, 40), (x, 2, -50), 24, (1280, 720))
    shot("map.png", (260, 190, 190), (0, 0, -110), 30, (1280, 800))


if __name__ == "__main__":
    world, critters = make_map(), make_critters()
    for name, model in (("Map", world), ("Critters", critters), ("Icons", make_icons())):
        # Rojo names it after the file.
        (HERE / f"{name}.model.json").write_text(json.dumps({k: v for k, v in model.items() if k != "Name"}, separators=(",", ":")))
    print("parts in the map:", sum(1 for _ in walk(world)), " critters:", len(critters["Children"]))
    if "--look" in sys.argv:
        look(world, critters)
