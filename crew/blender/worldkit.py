"""Buildings, trees and props out of plain Roblox parts, and the land they stand on. blender/world.py draws them and puts them in Studio.

Everything is in Studio's own directions: x to the side, y up, z toward the back, in studs. A building faces -z, toward you.
One list of parts makes both the picture and the real thing, so what the owner says yes to is what they get. Nothing needs uploading.
"""
import math
import random

import numpy as np

STYLES = {  # wood, plaster, second plaster, roof, roof ridge, stone, window light, trim, and how it's put together
    "japanese": dict(wood="#4a2f22", wall="#e9dfc9", wall2="#b9926b", roof="#3c4650", ridge="#2b323a", stone="#8b8a84", glow="#ffcf87", trim="#a63a2b", pitch=.62, over=4.2, hip=True, lattice=True, skirt=True, curl=True),
    "medieval": dict(wood="#5a3d28", wall="#e3d3b0", wall2="#c9a878", roof="#8e4a35", ridge="#6d3526", stone="#85807a", glow="#ffd58a", trim="#3f5d48", pitch=1.05, over=2.4, hip=False, braces=True, jut=1.4, chimney=True),
    "western": dict(wood="#6e4a30", wall="#b98d5f", wall2="#9c6f48", roof="#6b5446", ridge="#54402f", stone="#a08a6d", glow="#ffdd98", trim="#8c3f2c", pitch=.5, over=1.6, hip=False, boards=True, front=True, porch=True),
    "modern": dict(wood="#3b4048", wall="#e8e6e0", wall2="#c8704a", roof="#4b5058", ridge="#35393f", stone="#a9adb2", glow="#bfe3f5", trim="#2f6f8f", pitch=0, over=.8, flat=True, glass=True, awning=True),
    "spooky": dict(wood="#2c2530", wall="#6d6676", wall2="#4f4a5c", roof="#3a2f45", ridge="#241c2c", stone="#595663", glow="#ffb347", trim="#5d2f46", pitch=1.35, over=1.8, hip=False, braces=True, lean=2.2, chimney=True),
    "tropical": dict(wood="#8a6239", wall="#d9b98a", wall2="#7fc0b2", roof="#b89556", ridge="#8f7040", stone="#c9b592", glow="#ffe3a0", trim="#e0664a", pitch=.9, over=3.6, hip=True, stilts=3.5, boards=True),
}
LEAVES = {"autumn": ["#d9622b", "#e8892f", "#c8432a", "#edb13f"], "spring": ["#f3b6c8", "#f7ccd9", "#eda0b8", "#fbe0e8"], "summer": ["#4f9a45", "#62ad4c", "#3f8741", "#7cbb55"],
          "winter": ["#e9f0f5", "#dbe6ee", "#f5f9fb", "#cfdde7"], "dead": ["#5b5048", "#4b433e", "#675a50", "#3f3834"], "desert": ["#8c9a55", "#a3a866", "#7a8a4b", "#b5ad72"]}
LAND = {"autumn": ("#9a9a48", "#b08a4a"), "spring": ("#7fb35a", "#9a7c58"), "summer": ("#5fa04a", "#8f7048"), "winter": ("#e8eef2", "#a9a6a2"), "dead": ("#5f6350", "#5d5048"), "desert": ("#d3a873", "#b98555")}


def turn(y=0, x=0, z=0):
    """Degrees around up, then side, then forward."""
    a, b, c = (math.radians(v) for v in (y, x, z))
    ry = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    rx = np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])
    rz = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return ry @ rx @ rz


def shade(color, by):
    """Lighter above 0, darker below."""
    rgb = [int(color[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(min(max(c + (255 - c) * by if by > 0 else c * (1 + by), 0), 255)):02x}" for c in rgb)


class Kit:
    """A pile of parts: [shape, size, middle, turn, color, material]. Shapes are block, wedge, tube (along x) and ball."""
    def __init__(self, seed=1):
        self.parts, self.rng = [], random.Random(seed)

    def add(self, shape, size, at, color, mat="SmoothPlastic", rot=None):
        self.parts.append([shape, tuple(max(float(s), .05) for s in size), np.array(at, float), np.eye(3) if rot is None else rot, color, mat])

    def box(self, size, at, color, mat="SmoothPlastic", rot=None):
        self.add("block", size, at, color, mat, rot)

    def beam(self, a, b, thick, color, mat="Wood", shape="block"):
        """A straight piece from one point to another."""
        a, b = np.array(a, float), np.array(b, float)
        along = b - a
        far = np.linalg.norm(along)
        if far < .01:
            return
        x = along / far
        up = np.array([0, 1, 0]) if abs(x[1]) < .95 else np.array([0, 0, 1])
        z = np.cross(x, up)
        z /= np.linalg.norm(z)
        rot = np.stack([x, np.cross(z, x), z], 1)
        t = thick if isinstance(thick, tuple) else (thick, thick)
        self.add(shape, (far, t[0], t[1]), (a + b) / 2, color, mat, rot)

    def post(self, at, tall, wide, color, mat="Wood", round_=False):
        """Something standing up, from its foot."""
        if round_:
            self.add("tube", (tall, wide, wide), (at[0], at[1] + tall / 2, at[2]), color, mat, turn(0, 0, 90))
        else:
            self.box((wide, tall, wide), (at[0], at[1] + tall / 2, at[2]), color, mat)

    def tri(self, a, b, c, thick, color, mat):
        """Any triangle, made of two wedges the way Studio builders do it."""
        p = [np.array(v, float) for v in (a, b, c)]
        sides = [np.linalg.norm(p[(i + 2) % 3] - p[(i + 1) % 3]) for i in range(3)]
        i = int(np.argmax(sides))  # the corner across from the longest side
        top, one, two = p[i], p[(i + 1) % 3], p[(i + 2) % 3]
        along = (two - one) / max(sides[i], 1e-6)
        foot = one + along * np.dot(top - one, along)
        up = top - foot
        tall = np.linalg.norm(up)
        if tall < .05:
            return
        up /= tall
        for corner, back in ((one, along), (two, -along)):
            long = np.linalg.norm(foot - corner)
            if long > .05:
                self.add("wedge", (thick, tall, long), (top + corner) / 2, color, mat, np.stack([np.cross(up, back), up, back], 1))

    def quad(self, a, b, c, d, thick, color, mat):
        self.tri(a, b, c, thick, color, mat)
        self.tri(a, c, d, thick, color, mat)

    def put(self, other, at=(0, 0, 0), yaw=0, size=1):
        r = turn(yaw)
        for shape, s, p, rot, color, mat in other.parts:
            self.parts.append([shape, tuple(v * size for v in s), r @ (p * size) + np.array(at, float), r @ rot, color, mat])


# buildings --------------------------------------------------------------------------

def roof(k, st, w, d, y, pitch=None, over=None, hip=None, flat_top=0.0):
    """A roof over a w by d box whose walls end at y. Covers, tile rows, ridge, edge boards and turned-up corners. Gives its height."""
    pitch, over = st["pitch"] if pitch is None else pitch, st["over"] if over is None else over
    hip = st.get("hip") if hip is None else hip
    side = w >= d  # the ridge runs along the longer side
    long, deep = (w, d) if side else (d, w)
    half, run = long / 2 + over, deep / 2 + over
    rise = run * pitch * (1 - flat_top)
    low, high = y - over * pitch * .55, y - over * pitch * .55 + rise
    ridge = max(half - run * (1 - flat_top) * .85, half * .12) if hip else half
    inner = run * flat_top
    spin = np.eye(3) if side else turn(90)
    at = lambda u, h, v: spin @ np.array([u, h, v])
    color, dark = st["roof"], shade(st["roof"], -.16)
    mat = "WoodPlanks" if st is STYLES["tropical"] else "Slate"
    for s in (1, -1):
        k.quad(at(-half, low, s * run), at(half, low, s * run), at(ridge, high, s * inner), at(-ridge, high, s * inner), .7, color, mat)
        rows = max(int(half * 2 / (2.1 if st.get("curl") else 2.8)), 3)
        for i in range(rows + 1):  # tile rows running up the slope
            u = -half + .4 + (half * 2 - .8) * i / rows
            t = 1 if half - ridge < .01 else min((half - abs(u)) / (half - ridge), 1)
            if t > .08:
                up = np.array([0, .42, 0])
                k.beam(at(u, low, s * run) + up, at(u * (1 if t < 1 else 1), low + rise * t, s * (run + (inner - run) * t)) + up, (.5, .62), dark if i % 2 else shade(color, .05), mat)
        k.beam(at(-half, low - .25, s * run), at(half, low - .25, s * run), (.8, .55), st["wood"])
        if hip:
            k.quad(at(s * half, low, -run), at(s * half, low, run), at(s * ridge, high, inner), at(s * ridge, high, -inner), .7, color, mat)
            ends = max(int(run * 2 / 2.1), 3)
            for i in range(1, ends):
                v = -run + run * 2 * i / ends
                t = min((run - abs(v)) / max(run - inner, .1), 1)
                up = np.array([0, .42, 0])
                k.beam(at(s * half, low, v) + up, at(s * (half + (ridge - half) * t), low + rise * t, v) + up, (.5, .62), dark if i % 2 else shade(color, .05), mat)
            k.beam(at(s * half, low - .25, -run), at(s * half, low - .25, run), (.8, .55), st["wood"])
            for q in (1, -1):  # the seams, and corners that turn up
                k.beam(at(s * half, low + .45, q * run), at(s * ridge, high + .45, q * inner), (.9, .9), st["ridge"], mat)
                if st.get("curl"):
                    out = at(s * half, low + .5, q * run)
                    k.beam(out, out + at(s * 1.5, .95, q * 1.5), (.8, .8), st["ridge"], mat)
                    k.beam(out + at(s * 1.5, .95, q * 1.5), out + at(s * 2.1, 2.1, q * 2.1), (.55, .55), st["ridge"], mat)
        else:  # gable ends: a wall up to the ridge and boards along the edge
            e = long / 2
            base, peak = y, y + (deep / 2) * pitch
            k.tri(at(s * (e - .3), base, -deep / 2), at(s * (e - .3), base, deep / 2), at(s * (e - .3), peak, 0), .6, st["wall"], "Plastic")
            k.beam(at(s * e, base + .3, -deep / 2), at(s * e, base + .3, deep / 2), (.9, .7), st["wood"])
            k.beam(at(s * e, base, 0), at(s * e, peak - .6, 0), (.7, .7), st["wood"])
            for q in (1, -1):
                k.beam(at(s * (half - .1), low + .1, q * run), at(s * (half - .1), high + .1, 0), (1.1, .5), st["wood"])
                k.beam(at(s * e, base + .3, q * deep * .3), at(s * e, peak - (deep * .18) * pitch, 0), (.5, .5), st["wood"])
    if flat_top:
        k.box((ridge * 2, .7, inner * 2) if side else (inner * 2, .7, ridge * 2), (0, high, 0), color, mat)
    else:
        k.beam(at(-ridge - .3, high + .5, 0), at(ridge + .3, high + .5, 0), (1.3, 1.2), st["ridge"], mat)
        k.beam(at(-ridge - .5, high + 1.25, 0), at(ridge + .5, high + 1.25, 0), (.5, .7), shade(st["ridge"], .15), mat)
        if st.get("curl"):
            for s in (1, -1):
                k.beam(at(s * (ridge + .2), high + .8, 0), at(s * (ridge + 1), high + 2.9, 0), (.9, .7), st["ridge"], mat)
    return high - y


def window(k, st, at, wide, tall, rot, lit=True):
    """A window in a wall: frame, pane, bars, sill. `at` is its middle on the outside of the wall, `rot` faces it outward along -z."""
    on = lambda x, y, z: np.array(at, float) + rot @ np.array([x, y, z])
    pane = st["glow"] if lit else "#5f7480"
    k.box((wide, tall, .25), on(0, 0, .1), pane, "Neon" if lit and not st.get("glass") else "Glass", rot)
    for x in (-1, 1):
        k.box((.45, tall + .8, .6), on(x * (wide / 2 + .1), 0, -.1), st["wood"], "Wood", rot)
    k.box((wide + 1.1, .45, .7), on(0, tall / 2 + .2, -.1), st["wood"], "Wood", rot)
    k.box((wide + 1.5, .4, 1.1), on(0, -tall / 2 - .2, -.3), st["wood"] if not st.get("glass") else st["stone"], "Wood", rot)
    ups = max(int(wide / (1.1 if st.get("lattice") else 2.4)), 1)
    for i in range(1, ups):
        k.box((.16, tall, .22), on(-wide / 2 + wide * i / ups, 0, -.12), st["wood"], "Wood", rot)
    for y in ((-tall / 6, tall / 6) if st.get("lattice") else () if st.get("glass") else (0,)):
        k.box((wide, .16, .22), on(0, y, -.12), st["wood"], "Wood", rot)
    if st.get("braces"):  # shutters
        for x in (-1, 1):
            k.box((wide * .42, tall, .25), on(x * (wide * .5 + .35 + wide * .21), 0, -.3), st["trim"], "WoodPlanks", rot)


def wall(k, st, a, b, y, tall, door=None, kind="wall", lit=.7, out=0):
    """One wall from a to b (x, z on the ground), posts and all. Its outside is to the right when you walk from a to b.. facing -z local."""
    a, b = np.array([a[0], 0, a[1]], float), np.array([b[0], 0, b[1]], float)
    along = b - a
    long = np.linalg.norm(along)
    x = along / long
    z = np.cross(x, [0, 1, 0])  # points inside
    rot = np.stack([x, np.array([0, 1, 0]), z], 1)
    on = lambda u, h, v: a + x * u + np.array([0, y + h, 0]) + z * v
    bays = max(round(long / 7), 1)
    step = long / bays
    plaster, rng = st["wall"] if kind != "low" else st["wall2"], k.rng
    for i in range(bays):
        mid, wide = step * (i + .5), step - 1
        if door is not None and i == door:
            gap, high = min(wide, 6.4), 8.6
            k.box((wide, tall - high, .8), on(mid, high + (tall - high) / 2, .1), plaster, "Plastic", rot)
            for s in (-1, 1):
                if wide - gap > .3:
                    k.box(((wide - gap) / 2, high, .8), on(mid + s * (gap / 2 + (wide - gap) / 4), high / 2, .1), plaster, "Plastic", rot)
                k.box((.7, high, 1.2), on(mid + s * gap / 2, high / 2, -.1), st["wood"], "Wood", rot)
                if st.get("lattice"):  # sliding doors, pushed open
                    k.box((gap * .3, high - .6, .25), on(mid + s * gap * .36, high / 2 - .1, .35), "#f4ead2", "Plastic", rot)
                    for q in (-1, 0, 1):
                        k.box((.14, high - .6, .3), on(mid + s * gap * .36 + q * gap * .1, high / 2 - .1, .35), st["wood"], "Wood", rot)
            k.box((gap + 1.6, .8, 1.4), on(mid, high + .3, -.1), st["wood"], "Wood", rot)
            if st.get("lattice"):  # cloth over the door
                for q in range(4):
                    k.box((gap / 4 - .12, 2.3, .12), on(mid - gap / 2 + gap * (q + .5) / 4, high - 1.2, -.5), st["trim"], "Fabric", rot)
            elif not st.get("glass"):
                k.box((gap - .6, high - .4, .4), on(mid - gap / 2 + .4, high / 2 - .2, gap / 2 - .2), st["trim"], "WoodPlanks", rot @ turn(80))
            continue
        k.box((wide, tall, .8), on(mid, tall / 2, .1), plaster, "Plastic", rot)
        if st.get("boards"):
            for q in range(1, int(tall / 1.6)):
                k.box((wide, .14, .3), on(mid, q * 1.6, -.35), shade(plaster, -.18), "Wood", rot)
        if wide > 3.5 and rng.random() < (.95 if st.get("glass") else .66):
            window(k, st, on(mid, tall * .54, -.35), min(wide - 1.6, 5.2) if not st.get("glass") else wide - .4, tall * (.42 if not st.get("glass") else .66), rot, rng.random() < lit)
        elif st.get("braces"):
            s = rng.choice((-1, 1))
            k.beam(on(mid - s * wide / 2, .8, -.4), on(mid + s * wide / 2, tall - .8, -.4), (.7, .45), st["wood"])
        if st.get("lattice") or st.get("braces"):
            k.box((wide, .55, .5), on(mid, tall * .2, -.35), st["wood"], "Wood", rot)
            if st.get("lattice"):
                k.box((wide, tall * .2, .3), on(mid, tall * .1, -.3), st["wall2"], "WoodPlanks", rot)
    for i in range(bays + 1):
        k.box((1, tall, 1.1), on(step * i, tall / 2, 0), st["wood"], "Wood", rot)
    for h in (.35, tall - .4):
        k.box((long + 1, .8, 1.3), on(long / 2, h, 0), st["wood"], "Wood", rot)


def building(style, kind="house", size=(26, 20), floors=1, seed=1, lit=.7):
    """A whole building you can walk into. Kinds: house, shop, hall, tower, keep, shrine."""
    st, k = STYLES[style], Kit(seed)
    rng = k.rng
    w, d = size
    tall = 11 if kind != "hall" else 14
    floors = {"tower": max(floors, 3), "keep": max(floors, 4)}.get(kind, floors)
    y = st.get("stilts", 0) + (5 if kind == "keep" else 1.6)
    if st.get("stilts"):
        for x in np.linspace(-w / 2 + .6, w / 2 - .6, max(int(w / 8), 2)):
            for z in np.linspace(-d / 2 + .6, d / 2 - .6, max(int(d / 8), 2)):
                k.post((x, -2, z), y + 2, 1, st["wood"], round_=True)
        k.box((w + 7, .8, d + 7), (0, y - .4, 0), st["wood"], "WoodPlanks")
    else:
        pad = 2 if kind != "keep" else 7
        k.box((w + pad, y + 5, d + pad), (0, (y - 5) / 2, 0), st["stone"], "Cobblestone" if not st.get("flat") else "Concrete")
        for i in range(int((w + d) * (.35 if kind != "keep" else .8))):  # loose stones along the foot
            s, side = rng.uniform(1.2, 2.6), rng.choice((-1, 1))
            on_x = rng.random() < w / (w + d)
            x, z = (rng.uniform(-w / 2, w / 2), side * (d + pad) / 2) if on_x else (side * (w + pad) / 2, rng.uniform(-d / 2, d / 2))
            if not (on_x and side < 0 and abs(x) < 5):
                k.box((s, s * .7, s), (x, rng.uniform(.1, max(y * .7, .4)), z), shade(st["stone"], rng.uniform(-.15, .12)), "Slate", turn(rng.uniform(0, 90)))
    steps = max(int(math.ceil(y / .9)), 1)
    for i in range(steps):  # up to the door
        k.box((8, y * (i + 1) / steps + 2, 1.4), (0, y * (i + 1) / steps / 2 - 1, -(d / 2 + (1 if kind != "keep" else 3.5)) - (steps - i) * 1.3 + (3.5 if st.get("stilts") else 0) * -1), st["stone"] if not st.get("stilts") else st["wood"], "Slate" if not st.get("stilts") else "WoodPlanks")
    fw, fd = w, d
    for f in range(floors):
        k.box((fw, .6, fd), (0, y - .3 if f else y + .05, 0), st["wall2"], "WoodPlanks")
        doorway = max(round(fw / 7), 1) // 2 if f == 0 else None
        hw, hd = fw / 2, fd / 2
        wall(k, st, (-hw, -hd), (hw, -hd), y, tall, doorway, lit=lit)
        wall(k, st, (hw, -hd), (hw, hd), y, tall, lit=lit)
        wall(k, st, (hw, hd), (-hw, hd), y, tall, lit=lit)
        wall(k, st, (-hw, hd), (-hw, -hd), y, tall, lit=lit)
        y += tall
        if f < floors - 1:
            if st.get("skirt") or kind in ("tower", "keep") and not st.get("flat"):
                shrink = 1 if kind not in ("tower", "keep") else .84
                inside = .74 if kind not in ("tower", "keep") else .70
                roof(k, st, fw, fd, y, st["pitch"] * .8, st["over"] * .9, True, inside)
                y += 2.2
                fw, fd = fw * (shrink if shrink < 1 else .86), fd * (shrink if shrink < 1 else .86)
            elif st.get("jut"):
                k.box((fw + st["jut"] * 2, .9, fd + st["jut"] * 2), (0, y + .2, 0), st["wood"], "WoodPlanks")
                for x in np.linspace(-fw / 2, fw / 2, max(int(fw / 5), 3)):
                    k.box((.8, .8, fd + st["jut"] * 2 + 1), (x, y - .4, 0), st["wood"], "Wood")
                fw, fd, y = fw + st["jut"] * 1.6, fd + st["jut"] * 1.6, y + .6
            else:
                k.box((fw + 1.2, 1, fd + 1.2), (0, y + .2, 0), st["wood"], "Wood")
                y += .7
    if st.get("flat"):
        k.box((fw + 1, 1, fd + 1), (0, y + .3, 0), st["roof"], "Concrete")
        for s in (-1, 1):
            k.box((fw + 1.6, 2.4, .8), (0, y + 1.4, s * (fd / 2 + .4)), st["trim"] if s < 0 else st["wall"], "Concrete")
            k.box((.8, 2.4, fd + 1.6), (s * (fw / 2 + .4), y + 1.4, 0), st["wall"], "Concrete")
        for i in range(3):
            s = rng.uniform(2, 4.5)
            k.box((s, rng.uniform(1.5, 3), s), (rng.uniform(-fw / 3, fw / 3), y + 1.8, rng.uniform(-fd / 4, fd / 3)), "#b9bec3", "Metal")
    else:
        high = roof(k, st, fw, fd, y)
        if st.get("chimney"):
            x, z = fw * .28, fd * .18
            k.box((3, high + 5, 3), (x, y + high / 2 + 1, z), st["stone"], "Cobblestone")
            k.box((3.8, .8, 3.8), (x, y + high + 3.6, z), shade(st["stone"], -.2), "Slate")
        if kind in ("tower", "keep", "shrine") and st.get("curl"):
            k.post((0, y + high, 0), 7, .5, "#c99a3f", "Metal", True)
            for i in range(3):
                k.add("ball", (1.5 - i * .3,) * 3, (0, y + high + 2 + i * 1.7, 0), "#c99a3f", "Metal")
    front = -d / 2
    ground = st.get("stilts", 0) + (5 if kind == "keep" else 1.6)
    if st.get("front") and kind not in ("tower", "keep", "shrine"):  # a tall false front
        k.box((w + 2, 8, .9), (0, ground + tall * floors + 3, front - .2), st["wall"], "WoodPlanks")
        k.box((w + 3, .9, 1.7), (0, ground + tall * floors + 7.2, front - .4), st["trim"], "Wood")
        k.box((w * .6, 2.8, .4), (0, ground + tall * floors + 3.4, front - .9), st["trim"], "WoodPlanks")
    if st.get("porch") or kind == "shrine":
        deep = 7
        k.box((w + 1, .8, deep), (0, ground - .4, front - deep / 2), st["wall2"], "WoodPlanks")
        for x in np.linspace(-w / 2, w / 2, max(int(w / 9), 2) + 1):
            if abs(x) > 3.5:
                k.post((x, ground, front - deep + .6), tall - 1.5, .9, st["trim"] if kind == "shrine" else st["wood"], round_=kind == "shrine")
        k.box((w + 2.5, .7, deep + 1.5), (0, ground + tall - 1.1, front - deep / 2 - .3), st["roof"], "WoodPlanks", turn(0, -6))
    if kind == "shop":  # something to sell, and a cover over it
        out = front - 4.5
        for i, x in enumerate((-w * .32, w * .32)):
            k.box((w * .26, 2.6, 3), (x, ground - .3, out + 1.5), st["wall2"], "WoodPlanks")
            for q in range(8):
                c = ["#d8502f", "#e8a63a", "#6fa84a", "#e9dcc0"][(q + i) % 4]
                k.add("ball", (1.05,) * 3, (x - w * .1 + (q % 4) * w * .067, ground + 1.45, out + .9 + (q // 4) * 1.2), c)
            for q in range(6):
                k.box((w * .3 / 6, .2, 5.4), (x - w * .15 + w * .3 * (q + .5) / 6, ground + 7.7, out + 1.7), st["trim"] if q % 2 else "#efe5d0", "Fabric", turn(0, -18))
            for s in (-1, 1):
                k.post((x + s * w * .15, ground - 1.6, out - .7), 8.4, .4, st["wood"])
        k.box((6, 2, .5), (w * .36, ground + tall - 1.6, front - 1.2), st["wood"], "WoodPlanks")
        k.box((5.4, 1.4, .2), (w * .36, ground + tall - 1.6, front - 1.5), "#efe0b8", "SmoothPlastic")
    if not st.get("flat"):
        for s in (-1, 1):  # a light on each side of the door
            x = s * 5.2
            k.box((.3, .3, 1.8), (x, ground + 8.4, front - 1), st["wood"], "Wood")
            if st.get("lattice"):
                k.add("ball", (1.7, 2.3, 1.7), (x, ground + 6.8, front - 1.7), "#ff9a4a" if kind != "shrine" else "#ffd9a0", "Neon")
                k.box((.9, .3, .9), (x, ground + 8, front - 1.7), "#2b2320")
            else:
                k.box((1, 1.5, 1), (x, ground + 7.3, front - 1.7), st["glow"], "Neon")
                k.box((1.4, .3, 1.4), (x, ground + 8.2, front - 1.7), "#2b2523", "Metal")
    return k


# things outside ------------------------------------------------------------------------

def prop(style, kind, seed=1, season="summer", size=1.0):
    st, k = STYLES[style], Kit(seed)
    rng = k.rng
    if kind == "lantern" and style == "japanese":
        s = st["stone"]
        k.box((2.6, .8, 2.6), (0, .2, 0), s, "Slate")
        k.post((0, .5, 0), 3.4, 1.1, shade(s, .06), "Slate")
        k.box((2.5, .6, 2.5), (0, 4.1, 0), s, "Slate")
        k.box((1.5, 1.6, 1.5), (0, 5.2, 0), "#ffc272", "Neon")
        for x in (-1, 1):
            for z in (-1, 1):
                k.post((x * .85, 4.4, z * .85), 1.7, .35, s, "Slate")
        k.box((3.4, .6, 3.4), (0, 6.3, 0), shade(s, -.12), "Slate")
        k.box((2, .6, 2), (0, 6.85, 0), s, "Slate")
        k.add("ball", (.9,) * 3, (0, 7.5, 0), s, "Slate")
    elif kind == "lantern":
        dark = "#2e2f33" if style in ("modern", "spooky") else st["wood"]
        k.post((0, 0, 0), 11, .55, dark, "Metal" if style in ("modern", "spooky") else "Wood")
        k.box((1.6, .9, 1.6), (0, .4, 0), st["stone"], "Slate")
        k.box((3, .35, .35), (1.3, 10.6, 0), dark, "Metal")
        k.box((1.2, 1.7, 1.2), (2.5, 9.3, 0), st["glow"], "Neon")
        k.box((1.7, .4, 1.7), (2.5, 10.3, 0), dark, "Metal")
    elif kind == "gate" and style == "japanese":
        red = "#b8392a"
        for s in (-1, 1):
            k.post((s * 8, -1, 0), 19, 1.7, red, "Wood", True)
            k.post((s * 8, -1, 0), 2.6, 2.4, "#2d2a2b", "Wood", True)
            k.beam((s * 6.9, 19.1, 0), (s * 12.5, 20.3, 0), (1.5, 2), "#2d2a2b")
            k.beam((s * 6.9, 17.8, 0), (s * 11.9, 18.8, 0), (1.2, 1.6), red)
        k.box((14, 1.5, 2), (0, 19.1, 0), "#2d2a2b", "Wood")
        k.box((14, 1.2, 1.6), (0, 17.8, 0), red, "Wood")
        k.box((19.5, 1.3, 1.1), (0, 14, 0), red, "Wood")
        k.box((1.5, 3, .9), (0, 16, 0), red, "Wood")
    elif kind == "gate" and style in ("western", "tropical", "modern"):  # two posts and a big sign
        metal = style == "modern"
        for s in (-1, 1):
            k.post((s * 10, -1, 0), 20, 1.8, st["wood"], "Metal" if metal else "Wood", not metal)
            k.box((3.6, 2.4, 3.6), (s * 10, .6, 0), st["stone"], "Concrete" if metal else "Cobblestone")
            if not metal:
                k.beam((s * 10, 12.5, 0), (s * 6, 16.6, 0), .9, st["wood"])
        k.beam((-13, 17.6, 0), (13, 17.6, 0), 1.4, st["wood"], "Metal" if metal else "Wood", "block" if metal else "tube")
        k.box((13, 3.6, .7), (0, 14.4, 0), st["trim"], "Metal" if metal else "WoodPlanks")
        k.box((13.8, .5, 1), (0, 16.3, 0), st["wood"], "Metal" if metal else "Wood")
        k.box((13.8, .5, 1), (0, 12.5, 0), st["wood"], "Metal" if metal else "Wood")
    elif kind == "gate":
        for s in (-1, 1):
            k.box((5, 20, 5), (s * 10, 8, 0), st["stone"], "Cobblestone")
            for q in range(4):
                k.box((1.6, 1.8, 1.6), (s * 10 + (q % 2 * 2 - 1) * 2, 18.8, (q // 2 * 2 - 1) * 2), st["stone"], "Cobblestone")
        k.box((15.5, 3.4, 3), (0, 15.5, 0), st["wood"], "WoodPlanks")
        k.box((9, 2.4, .4), (0, 15.5, -1.8), st["trim"], "WoodPlanks")
    elif kind == "well":
        for i in range(12):
            a = i / 12 * math.tau
            k.box((1.9, 3.4, 1.1), (math.cos(a) * 3.2, 1.2, math.sin(a) * 3.2), shade(st["stone"], rng.uniform(-.1, .1)), "Cobblestone", turn(-math.degrees(a) + 90))
        k.add("tube", (.3, 5.6, 5.6), (0, 1.6, 0), "#2f5f74", "Glass", turn(0, 0, 90))
        for s in (-1, 1):
            k.post((s * 3.4, 0, 0), 9, .7, st["wood"])
        r = Kit(seed)
        roof(r, {**st, "over": 1.2, "skirt": False, "curl": False}, 7.4, 4, 9, .7, 1.2, False)
        k.put(r)
        k.beam((-3.4, 7, 0), (3.4, 7, 0), (.5, .5), st["wood"], shape="tube")
        k.beam((0, 7, 0), (0, 4.6, 0), .16, "#c8b184", "Fabric")
        k.add("tube", (1.5, 1.5, 1.5), (0, 4, 0), st["wood"], "WoodPlanks", turn(0, 0, 90))
    elif kind == "stall":
        for x in (-1, 1):
            for z in (-1, 1):
                k.post((x * 4.6, 0, z * 2.6), 8.5 + z, .45, st["wood"])
        k.box((9.6, .5, 4), (0, 3.2, -.4), st["wall2"], "WoodPlanks")
        k.box((9.4, 3, .4), (0, 1.5, -2.3), st["wood"], "WoodPlanks")
        for i in range(8):
            k.box((1.32, .22, 7.2), (-4.62 + i * 1.32, 8.8, -.2), st["trim"] if i % 2 else "#efe5d0", "Fabric", turn(0, -11))
        for i in range(14):
            k.add("ball", (1.05,) * 3, (-4 + (i % 7) * 1.33, 3.95, -1.5 + (i // 7) * 1.3), ["#d8502f", "#e8a63a", "#6fa84a"][i % 7 % 3])
    elif kind == "barrel":
        k.add("tube", (3.4, 2.5, 2.5), (0, 1.7, 0), st["wood"], "WoodPlanks", turn(0, 0, 90))
        k.add("tube", (1.8, 2.8, 2.8), (0, 1.7, 0), shade(st["wood"], .1), "WoodPlanks", turn(0, 0, 90))
        for y in (.7, 2.7):
            k.add("tube", (.3, 2.9, 2.9), (0, y, 0), "#4a4a4d", "Metal", turn(0, 0, 90))
    elif kind == "crates":
        for x, y, z, s, a in ((0, 0, 0, 3, 8), (3.1, 0, .4, 2.5, -14), (.3, 3, .1, 2.3, 24)):
            k.box((s, s, s), (x, y + s / 2, z), shade(st["wood"], .25), "WoodPlanks", turn(a))
            for e in (-1, 1):
                for h in (-1, 1):
                    k.box((s + .15, .35, .35), np.array((x, y + s / 2, z)) + turn(a) @ np.array((0, h * s * .45, e * s * .48)), st["wood"], "Wood", turn(a))
    elif kind == "bench":
        k.box((6.4, .45, 1.9), (0, 2, 0), shade(st["wood"], .15), "WoodPlanks")
        for x in (-2.4, 2.4):
            k.box((.5, 2, 1.6), (x, 1, 0), st["wood"], "Wood")
        if style != "japanese":
            k.box((6.4, 1.3, .35), (0, 3.5, .9), shade(st["wood"], .15), "WoodPlanks", turn(0, 10))
    elif kind == "sign":
        k.post((0, 0, 0), 7, .6, st["wood"])
        for i, s in enumerate((1, -1)):
            k.box((4.4, 1.3, .35), (s * 1.3, 6 - i * 1.7, -.3), shade(st["wood"], .3), "WoodPlanks", turn(0, 0, rng.uniform(-5, 5)))
    elif kind == "fence":  # 8 studs of it, along x
        for x in (-4, 0, 4):
            k.post((x, -1, 0), 4.9, .55, st["wood"])
        for y in (1.5, 3.1):
            k.box((8.4, .4, .32), (0, y, 0), shade(st["wood"], .1), "Wood")
    elif kind == "banner":
        k.post((0, 0, 0), 13, .4, st["wood"])
        k.box((2.6, .25, .25), (1.2, 12.4, 0), st["wood"])
        k.box((2.2, 8.4, .12), (1.45, 8, 0), st["trim"], "Fabric")
        k.add("tube", (.16, 1.5, 1.5), (1.45, 10.4, 0), "#f2e6cc", "SmoothPlastic", turn(90))
    elif kind == "rock":
        for i in range(rng.randint(2, 4)):
            s = rng.uniform(2, 4.6)
            k.box((s, s * rng.uniform(.6, 1), s * rng.uniform(.7, 1.1)), (rng.uniform(-1.8, 1.8), s * .25, rng.uniform(-1.8, 1.8)), shade(st["stone"], rng.uniform(-.18, .1)), "Slate", turn(rng.uniform(0, 90), rng.uniform(-22, 22), rng.uniform(-22, 22)))
    elif kind == "bush":
        colors = LEAVES[season] if season != "spring" else LEAVES["summer"]
        for i in range(9):
            s = rng.uniform(1.5, 2.4)
            x, z = rng.uniform(-1.7, 1.7), rng.uniform(-1.5, 1.5)
            k.box((s, s * .8, s), (x, max(2 - math.hypot(x, z), .5) * .8, z), shade(rng.choice(colors), rng.uniform(-.25, .05)), "Grass", turn(rng.uniform(0, 90), rng.uniform(-35, 35), rng.uniform(-35, 35)))
    elif kind == "grass":
        g = LAND[season][0]
        for i in range(7):
            k.box((.16, rng.uniform(1, 2.2), .36), (rng.uniform(-1.2, 1.2), .6, rng.uniform(-1.2, 1.2)), shade(g, rng.uniform(-.1, .25)), "Grass", turn(rng.uniform(0, 180), rng.uniform(-22, 22), rng.uniform(-14, 14)))
    elif kind == "flowers":
        for i in range(7):
            x, z, h = rng.uniform(-1.6, 1.6), rng.uniform(-1.6, 1.6), rng.uniform(.9, 1.7)
            k.box((.12, h, .12), (x, h / 2, z), "#5d8a45", "Grass")
            k.add("ball", (.62, .4, .62), (x, h, z), rng.choice(["#f4d35e", "#ee6c8a", "#f7f3e8", "#b889e0"]))
    elif kind == "leaves":
        for i in range(9):
            k.box((rng.uniform(.5, .9), .06, rng.uniform(.4, .7)), (rng.uniform(-4, 4), .06 + i * .004, rng.uniform(-4, 4)), rng.choice(LEAVES[season]), "SmoothPlastic", turn(rng.uniform(0, 180)))
    else:
        raise SystemExit(f"There's no prop called {kind}. There's " + ", ".join(PROPS))
    return k


PROPS = ("lantern", "gate", "well", "stall", "barrel", "crates", "bench", "sign", "fence", "banner", "rock", "bush", "grass", "flowers", "leaves")
TREES = ("leafy", "pine", "palm", "bare", "bamboo", "cactus")


def tree(kind, season="summer", seed=1, look="soft"):
    k = Kit(seed)
    rng = k.rng
    bark = {"bamboo": "#7ea34f", "palm": "#a98658", "bare": "#4d423c"}.get(kind, "#5f4634")
    if kind == "pine":
        tall = rng.uniform(22, 32)
        k.post((0, -1, 0), tall * .9, 1.7, bark, "Wood", True)
        green = {"winter": "#8fa9a0", "autumn": "#47603f", "dead": "#4a4f45"}.get(season, "#3f6b45")
        for i in range(7):  # boughs that hang down, smaller toward the top
            f = i / 6
            r, y, n = (1 - f) * 8 + 1.8, tall * (.2 + .74 * f), 7 if i < 4 else 5
            for q in range(n):
                a = (q + (i % 2) * .5) / n * 360 + rng.uniform(-9, 9)
                spin = turn(a) @ turn(0, 0, -(24 + f * 24) + rng.uniform(-4, 4))
                wide = r * math.tau / n * .78
                mid = np.array([0, y, 0]) + spin @ np.array([r * .52, 0, 0])
                k.box((r * 1.05, 1.1, wide * .82), mid, shade(green, f * .18 - (q % 2) * .07 + rng.uniform(-.04, .04)), "Grass", spin)
                if i < 5:
                    k.box((r * .34, .8, wide * .5), np.array([0, y - .25, 0]) + spin @ np.array([r * 1.12, 0, 0]), shade(green, f * .18 + .09), "Grass", spin)
        for i, (wide, y) in enumerate(((2.6, .95), (1.7, 1.01), (.8, 1.06))):  # a point, not a stump
            k.box((wide, tall * .07, wide), (0, tall * y, 0), shade(green, .16 + i * .05), "Grass", turn(i * 30))
        return k
    if kind == "cactus":
        tall, green = rng.uniform(9, 16), "#5f8a4c"
        k.post((0, -1, 0), tall + 1, 2.4, green, "Grass", True)
        k.add("ball", (2.4,) * 3, (0, tall, 0), shade(green, .08), "Grass")
        for s in (-1, 1)[:rng.randint(1, 2)]:
            y, out, up = tall * rng.uniform(.35, .55), s * rng.uniform(2.8, 3.8), rng.uniform(3, 5)
            k.beam((0, y, 0), (out, y, 0), 1.6, green, "Grass", "tube")
            k.add("ball", (1.7,) * 3, (out, y, 0), green, "Grass")
            k.post((out, y, 0), up, 1.6, green, "Grass", True)
            k.add("ball", (1.6,) * 3, (out, y + up, 0), shade(green, .1), "Grass")
        return k
    if kind == "bamboo":
        for i in range(9):
            x, z, h = rng.uniform(-3.5, 3.5), rng.uniform(-3.5, 3.5), rng.uniform(17, 27)
            lean = (x + rng.uniform(-2.5, 2.5), h, z + rng.uniform(-2.5, 2.5))
            k.beam((x, -1, z), lean, .7, shade(bark, rng.uniform(-.12, .12)), "SmoothPlastic", "tube")
            for q in range(3):
                k.add("ball", (4, 1.1, 2), (lean[0] + rng.uniform(-1.5, 1.5), h - q * 3, lean[2] + rng.uniform(-1.5, 1.5)), shade("#86b255", rng.uniform(-.12, .1)), "Grass", turn(rng.uniform(0, 180), 0, rng.uniform(-20, 20)))
        return k
    if kind == "palm":
        at, lean = np.array([0., -1, 0]), rng.uniform(.5, 1.3)
        for i in range(6):
            new = at + np.array([lean * i * .35, 4, 0])
            k.beam(at, new, 1.7 - i * .14, shade(bark, -.08 * (i % 2)), "Wood", "tube")
            at = new
        for i in range(9):
            a = i / 9 * math.tau + rng.uniform(-.15, .15)
            out = np.array([math.cos(a), 0, math.sin(a)])
            a1, a2 = at + out * 5 + [0, 1.5, 0], at + out * 10 + [0, -2.4, 0]
            for p, q, wide in ((at, a1, 2.6), (a1, a2, 2)):
                k.beam(p, q, (.25, wide), shade("#5c9c46", rng.uniform(-.12, .1)), "Grass")
        for i in range(3):
            k.add("ball", (1.3,) * 3, at + np.array([math.cos(i * 2.1) * 1.1, -.9, math.sin(i * 2.1) * 1.1]), "#6b4a2e")
        return k
    tall = rng.uniform(9, 13)
    bend = np.array([rng.uniform(-1.6, 1.6), tall, rng.uniform(-1.6, 1.6)])
    mid = bend * [.2, .5, .2]
    k.beam((0, -1.5, 0), mid, 2.3, bark, "Wood", "tube")
    k.beam(mid - [0, .4, 0], bend, 1.8, shade(bark, .05), "Wood", "tube")
    tips = []
    for i in range(6 if kind == "leafy" else 8):
        a = i / (6 if kind == "leafy" else 8) * math.tau + rng.uniform(-.3, .3)
        out = bend + np.array([math.cos(a) * rng.uniform(4, 6.5), rng.uniform(1.5, 6), math.sin(a) * rng.uniform(4, 6.5)])
        k.beam(bend - [0, 1.2, 0], out, .85, shade(bark, .08), "Wood", "tube")
        tips.append(out)
        if kind == "bare":
            k.beam(out, out + np.array([math.cos(a + .6) * 3, 2.6, math.sin(a + .6) * 3]), .45, bark, "Wood", "tube")
    if kind == "bare" or season == "dead":
        return k
    tips += [bend + np.array([0, 6.5, 0]), bend + np.array([rng.uniform(-2, 2), 4, rng.uniform(-2, 2)])]
    for n, t in enumerate(tips):
        s = rng.uniform(4.4, 5.8)
        p = t + np.array([rng.uniform(-.8, .8), rng.uniform(0, 1.2), rng.uniform(-.8, .8)])
        tone = rng.choice(LEAVES[season])
        lift = (p[1] - bend[1] - 3) * .014
        if look == "blocks":
            k.box((s, s * .8, s), p, shade(tone, lift), "SmoothPlastic", turn(rng.choice((0, 90))))
            k.box((s * .6, s * .5, s * .6), p + np.array([rng.choice((-1, 1)) * s * .45, s * .3, rng.choice((-1, 1)) * s * .4]), shade(tone, lift + .08), "SmoothPlastic")
            continue
        k.add("ball", (s * 1.2, s * .8, s * 1.2), p, shade(tone, lift - .16), "Grass", turn(rng.uniform(0, 180)))
        for q in range(4 if n < 6 else 6):  # clumps of leaves around it, so the edge isn't a smooth ball
            a, up = rng.uniform(0, math.tau), rng.uniform(-.15, .9)
            out = np.array([math.cos(a) * s * .5 * (1 - max(up, 0) * .5), up * s * .42, math.sin(a) * s * .5 * (1 - max(up, 0) * .5)])
            c = rng.uniform(1.7, 2.9)
            k.box((c, c * .72, c), p + out, shade(rng.choice(LEAVES[season]), lift + rng.uniform(-.06, .14)), "Grass", turn(rng.uniform(0, 90), rng.uniform(-35, 35), rng.uniform(-35, 35)))
    return k


def bridge(style, long, wide=9, arch=.16):
    """Along x, its ends on the ground at y 0."""
    st, k = STYLES[style], Kit(3)
    red = "#a83a2a" if style == "japanese" else st["wood"]
    n = max(int(long / 2), 6)
    lift = lambda u: math.sin(u * math.pi) * long * arch * .5 + .3
    for i in range(n):
        u = (i + .5) / n
        slope = math.degrees(math.atan2(lift(u + .5 / n) - lift(u - .5 / n), long / n))
        k.box((long / n + .12, .5, wide), (-long / 2 + long * u, lift(u), 0), shade(st["wood"], .22 if i % 2 else .3), "WoodPlanks", turn(0, 0, slope))
    for s in (-1, 1):
        z = s * (wide / 2 - .2)
        spots = [(-long / 2 + long * i / 8, lift(i / 8), z) for i in range(9)]
        for a, b in zip(spots, spots[1:]):
            k.beam(np.array(a) + [0, 3.4, 0], np.array(b) + [0, 3.4, 0], (.5, .6), red)
            k.beam(np.array(a) + [0, 1.9, 0], np.array(b) + [0, 1.9, 0], (.3, .3), red)
            k.beam(np.array(a) - [0, .7, 0], np.array(b) - [0, .7, 0], (1.3, .7), red)
        for i, p in enumerate(spots):
            k.post((p[0], p[1] - .4, z), 4.4 if i % 4 else 5.2, .7, red)
            if i % 4 == 0:
                k.add("ball", (1, 1.2, 1), (p[0], p[1] + 5.1, z), "#c99a3f" if style == "japanese" else st["stone"], "Metal")
    return k


# land -----------------------------------------------------------------------------------

def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def noise(nx, nz, cells, rng):
    """Soft random hills between -1 and 1."""
    grid = rng.uniform(-1, 1, (cells + 2, cells + 2))
    x, z = np.linspace(0, cells, nx), np.linspace(0, cells, nz)
    ix, iz = x.astype(int), z.astype(int)
    fx, fz = smooth(x - ix)[:, None], smooth(z - iz)[None, :]
    a, b, c, d = grid[np.ix_(ix, iz)], grid[np.ix_(ix + 1, iz)], grid[np.ix_(ix, iz + 1)], grid[np.ix_(ix + 1, iz + 1)]
    return (a * (1 - fx) + b * fx) * (1 - fz) + (c * (1 - fx) + d * fx) * fz


def curve(points, step=3.0):
    """A smooth line through the points, as dense spots."""
    p = np.array(points, float)
    if len(p) < 2:
        return p
    ends = np.vstack([p[0] * 2 - p[1], p, p[-1] * 2 - p[-2]])
    out = []
    for i in range(len(p) - 1):
        a, b, c, d = ends[i:i + 4]
        for t in np.linspace(0, 1, max(int(np.linalg.norm(c - b) / step), 2), endpoint=False):
            out.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out + [p[-1]])


def away(line, xs, zs):
    """For every spot of the grid: how far it is from a line, and which of its points is nearest."""
    gx, gz = np.meshgrid(xs, zs, indexing="ij")
    best, which = np.full(gx.shape, 1e9), np.zeros(gx.shape, int)
    for i, (x, z) in enumerate(line):
        far = (gx - x) ** 2 + (gz - z) ** 2
        hit = far < best
        best[hit], which[hit] = far[hit], i
    return np.sqrt(best), which
