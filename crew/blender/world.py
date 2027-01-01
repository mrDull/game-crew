"""Builds a whole outdoor map from a plan: land, water, paths, streets of buildings, trees and light. Pictures first, then the same thing in Studio.

  python tools/blender.py blender/world.py games/maple/board/world.json                     pictures from every named camera, and what to fix
  python tools/blender.py blender/world.py games/maple/board/world.json --quick             only from above and from spawn, in seconds
  python tools/blender.py blender/world.py games/maple/board/world.json --export games/maple/world   also the scripts that build it in Studio

world.json, in studs, [x, z] from the middle, and -z is toward you:
 {"name": "Maple Village", "style": "japanese", "season": "autumn", "light": "gold", "size": [560, 560], "seed": 4,
  "land": {"hills": 6, "edge": "mountains", "raise": [{"at": [0, 170], "r": 70, "h": 46}]},
  "water": [{"river": [[-280, -60], [-90, -30], [60, -80], [280, -50]], "wide": 26}, {"pond": [120, 60], "r": 30}],
  "paths": [{"name": "Main street", "points": [[0, -230], [0, -90], [10, 20], [0, 130]], "wide": 14, "kind": "stone"}],
  "buildings": [{"kind": "keep", "name": "The keep", "at": [0, 176], "size": [44, 38], "floors": 4}],
  "rows": [{"path": "Main street", "from": 0.45, "to": 0.8, "kinds": ["house", "shop"], "floors": [1, 2], "gap": 7}],
  "props": [{"kind": "gate", "at": [0, -170]}, {"kind": "well", "at": [34, 30]}],
  "along": [{"path": "Main street", "kind": "lantern", "every": 34}],
  "trees": {"leafy": 110, "pine": 50}, "ground": {"bush": 60, "rock": 30, "grass": 160, "flowers": 30, "leaves": 60},
  "spawn": [0, -215], "views": [{"name": "pond", "from": [90, 20], "look": [125, 65]}]}

styles: japanese, medieval, western, modern, spooky, tropical     seasons: autumn, spring, summer, winter, dead, desert
light: gold, day, dusk, night, fog      edge: mountains, hills, cliffs, sea or none      path kinds: stone, dirt, wood, road, sand
building kinds: house, shop, hall, tower, keep, shrine           add "turn" in degrees, or it faces the nearest path
props: lantern, gate, well, stall, barrel, crates, bench, sign, fence, banner, rock, bush, grass, flowers, leaves
trees: leafy, pine, palm, bare, bamboo, cactus          "blocks": true gives square leaves for studs and voxel looks
Bridges appear by themselves where a path crosses water. The land is made flat under every building.
"""
import argparse
import base64
import json
import math
import os
import random
import struct
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import worldkit as wk  # noqa: E402

CELL = 4  # studs, the size of one piece of Roblox terrain
SKY = {  # sun color, power, height in degrees, direction, sky, sky power, haze, then Studio: ClockTime, Brightness, Ambient, OutdoorAmbient, haze, glare, tint
    "gold": dict(sun=(1, .72, .44), power=5, high=26, way=-52, sky=(1, .7, .46), fill=.6, clock=16.9, bright=2.9, amb="#4a3f46", out="#8a7568", dense=.32, haze=1.9, air="#ffd9b0", decay="#a06a55", tint="#fff1de", sat=.12),
    "day": dict(sun=(1, .95, .86), power=4.2, high=52, way=-38, sky=(.56, .76, 1), fill=.72, clock=13.4, bright=2.7, amb="#55606e", out="#8c99a6", dense=.26, haze=1.1, air="#cfe4f7", decay="#7f9db8", tint="#ffffff", sat=.1),
    "dusk": dict(sun=(1, .5, .34), power=2.8, high=9, way=-60, sky=(.52, .42, .68), fill=.5, clock=18.1, bright=2, amb="#3f3550", out="#65587d", dense=.38, haze=2.2, air="#e2a0a0", decay="#5d4a7a", tint="#ffe9e2", sat=.1),
    "night": dict(sun=(.55, .68, 1), power=.85, high=42, way=30, sky=(.07, .1, .22), fill=.6, clock=0.4, bright=1.6, amb="#232a45", out="#3a456b", dense=.34, haze=1.4, air="#33406b", decay="#161c38", tint="#e4ecff", sat=.05),
    "fog": dict(sun=(.9, .93, 1), power=1.5, high=38, way=-20, sky=(.72, .77, .8), fill=.8, clock=8.2, bright=1.8, amb="#565d62", out="#8a9297", dense=.55, haze=2.8, air="#c5ced2", decay="#8d989e", tint="#f2f6f7", sat=-.12),
}
GROUND = {"stone": ("Cobblestone", "#9a958c"), "dirt": ("Ground", "#8d6f4e"), "wood": ("WoodPlanks", "#8f6a48"), "road": ("Asphalt", "#55575c"), "sand": ("Sand", "#d8c194")}
MATS = ["Grass", "LeafyGrass", "Ground", "Rock", "Sand", "Snow", "Cobblestone", "WoodPlanks", "Asphalt", "Slate"]


class World:
    def __init__(self, plan):
        self.plan, self.notes = plan, []
        self.style, self.season = plan.get("style", "medieval"), plan.get("season", "summer")
        for value, known, what in ((self.style, wk.STYLES, "style"), (self.season, wk.LEAVES, "season"), (plan.get("light", "day"), SKY, "light")):
            if value not in known:
                sys.exit(f"There's no {what} called {value}. There's " + ", ".join(known))
        self.rng, self.nrng = random.Random(plan.get("seed", 1)), np.random.default_rng(plan.get("seed", 1))
        wide, deep = (int(round(v / CELL)) * CELL for v in plan.get("size", [480, 480]))
        if not 160 <= wide <= 1400 or not 160 <= deep <= 1400:
            sys.exit("Keep the size between 160 and 1400 studs each way. 400 to 700 is a good village.")
        self.wide, self.deep = wide, deep
        self.xs, self.zs = np.arange(-wide / 2, wide / 2 + 1, CELL), np.arange(-deep / 2, deep / 2 + 1, CELL)
        self.models, self.placed, self.taken = {}, [], []  # every different thing once, where copies go, and the space they use
        self.paths = [{**p, "line": wk.curve(p["points"])} for p in plan.get("paths", [])]
        self.water_y = None
        self.land()
        self.streets()
        self.things()
        self.nature()

    # the ground
    def land(self):
        land, nx, nz = self.plan.get("land", {}), len(self.xs), len(self.zs)
        gx, gz = np.meshgrid(self.xs, self.zs, indexing="ij")
        hills = land.get("hills", 4)
        h = wk.noise(nx, nz, max(int(self.wide / 130), 2), self.nrng) * hills + wk.noise(nx, nz, max(int(self.wide / 45), 3), self.nrng) * hills * .25
        for r in land.get("raise", []):
            far = np.hypot(gx - r["at"][0], gz - r["at"][1])
            flat = r.get("flat", r["r"] * .55)
            h = h + r["h"] * wk.smooth((r["r"] * 1.25 - far) / max(r["r"] * 1.25 - flat, 1))
        edge = land.get("edge", "hills")
        inside = np.minimum(self.wide / 2 - np.abs(gx), self.deep / 2 - np.abs(gz))
        rim = wk.smooth(1 - inside / (70 if edge != "mountains" else 95))
        bumps = wk.noise(nx, nz, max(int(self.wide / 60), 4), self.nrng) * .5 + .8
        ridges = np.abs(wk.noise(nx, nz, max(int(self.wide / 28), 6), self.nrng))
        h = h + rim * {"mountains": 78, "hills": 26, "cliffs": 0, "sea": -26, "none": 0}.get(edge, 26) * (bumps + (ridges * .55 if edge == "mountains" else 0))
        if edge == "cliffs":
            h = h + np.where(inside < 34, 58 * bumps, 0) + np.where(inside < 18, 20 * ridges, 0)
        # water cuts in, and everything near it slopes down to it
        self.wet, lows = np.zeros(h.shape, bool), []
        bodies = [(wk.curve(w["river"]), w.get("wide", 22) / 2) if "river" in w else (wk.curve([w["pond"], [w["pond"][0] + .1, w["pond"][1]]]), w.get("r", 24)) for w in self.plan.get("water", [])]
        if bodies or edge == "sea":
            self.water_y = -3.0
        self.bodies = bodies
        for line, half in bodies:
            far, _ = wk.away(line, self.xs, self.zs)
            wob = far + wk.noise(nx, nz, max(int(self.wide / 24), 6), self.nrng) * min(half * .2, 4)
            bank = wk.smooth((wob - half) / 34)
            h = np.minimum(h, 1.2 + (np.maximum(h, 1.2) - 1.2) * bank)
            h = np.where(wob < half + 5, -3 - 7 * wk.smooth((half + 4 - wob) / 9) + 4 * wk.smooth((wob - half) / 5), h)
            lows.append(wob < half + 1)
        self.h, self.mat = h, np.zeros(h.shape, int)
        for low in lows:
            self.wet |= low
        # paths: level across, gentle along
        self.cross, self.on_path = [], np.full(h.shape, 1e9)
        for p in self.paths:
            line, half = p["line"], p.get("wide", 10) / 2
            base = np.array([self.at(x, z) for x, z in line])
            over = np.array([min((np.min(np.hypot(*(b - (x, z)).T)) - half_ for b, half_ in bodies), default=99) < 1.5 for x, z in line])
            i = 0
            while i < len(line):  # a bridge wherever it meets water
                if over[i]:
                    j = i
                    while j + 1 < len(line) and over[j + 1]:
                        j += 1
                    a, b = line[max(i - 2, 0)], line[min(j + 2, len(line) - 1)]
                    self.cross.append((a, b, p.get("wide", 10), p.get("name", "path")))
                    base[max(i - 2, 0):j + 3] = 1.6
                    i = j
                i += 1
            for _ in range(60):
                base[1:-1] = base[1:-1] * .4 + (base[:-2] + base[2:]) * .3
            base = np.where(over, 1.6, base)
            far, which = wk.away(line, self.xs, self.zs)
            mix = wk.smooth((half + 15 - far) / 13)
            dry = ~self.wet
            self.h = np.where(dry, self.h * (1 - mix) + base[which] * mix, self.h)
            mark = (far < half + .6) & dry
            self.mat[mark] = MATS.index(GROUND[p.get("kind", "dirt")][0]) if p.get("kind", "dirt") in GROUND else 2
            self.on_path = np.minimum(self.on_path, far - half)
        self.dress()

    def dress(self):
        """Which ground goes where: rock on steep parts, sand by water, patches in the grass."""
        gx, gz = np.gradient(self.h, CELL)
        steep = np.hypot(gx, gz)
        free = self.mat <= 1
        patch = wk.noise(*self.h.shape, max(int(self.wide / 36), 4), np.random.default_rng(self.plan.get("seed", 1) + 5))
        cold = self.season == "winter"
        bare = 5 if cold else 4 if self.season == "desert" else None
        self.mat[free] = 0 if bare is None else bare
        self.mat[free & (patch > .25)] = 1 if bare is None else bare
        self.mat[free & (patch < -.62)] = 2
        self.mat[free & (steep > .95)] = 3
        if self.water_y is not None:
            self.mat[free & (self.h < 1) & (self.h > -4)] = 4 if self.season != "winter" else 9
            self.mat[free & (self.h <= -4)] = 9

    def at(self, x, z):
        fx, fz = (x + self.wide / 2) / CELL, (z + self.deep / 2) / CELL
        ix, iz = int(min(max(fx, 0), len(self.xs) - 2)), int(min(max(fz, 0), len(self.zs) - 2))
        tx, tz = min(max(fx - ix, 0), 1), min(max(fz - iz, 0), 1)
        h = self.h
        return float((h[ix, iz] * (1 - tx) + h[ix + 1, iz] * tx) * (1 - tz) + (h[ix, iz + 1] * (1 - tx) + h[ix + 1, iz + 1] * tx) * tz)

    def look(self, grid, x, z):
        return grid[int(min(max(round((x + self.wide / 2) / CELL), 0), len(self.xs) - 1)), int(min(max(round((z + self.deep / 2) / CELL), 0), len(self.zs) - 1))]

    # putting things down
    def put(self, key, kit, x, z, yaw=0, size=1.0, y=None, name="", r=None):
        if key not in self.models:
            self.models[key] = kit() if callable(kit) else kit
        self.placed.append(dict(key=key, x=x, z=z, y=self.at(x, z) if y is None else y, yaw=yaw, size=size, name=name))
        if r:
            self.taken.append((x, z, r))

    def clear(self, x, z, r):
        return all((x - a) ** 2 + (z - b) ** 2 > (r + c) ** 2 for a, b, c in self.taken)

    def facing(self, x, z):
        """Turns a front door toward the nearest path."""
        best, spot = 1e9, (x, z - 10)
        for p in self.paths:
            far = np.hypot(p["line"][:, 0] - x, p["line"][:, 1] - z)
            if far.min() < best:
                best, spot = far.min(), p["line"][int(far.argmin())]
        return math.degrees(math.atan2(-(spot[0] - x), -(spot[1] - z)))

    def flatten(self, x, z, yaw, w, d, y):
        gx, gz = np.meshgrid(self.xs - x, self.zs - z, indexing="ij")
        a = math.radians(yaw)
        u, v = gx * math.cos(a) - gz * math.sin(a), gx * math.sin(a) + gz * math.cos(a)
        out = np.maximum(np.abs(u) - w / 2 - 3, np.abs(v) - d / 2 - 4)
        mix = wk.smooth(1 - out / 16) * (~self.wet) * np.where(self.on_path < 1, .25, 1)
        self.h = self.h * (1 - mix) + y * mix

    def house(self, b, loud=True):
        kind = b.get("kind", "house")
        if kind not in ("house", "shop", "hall", "tower", "keep", "shrine"):
            sys.exit(f"There's no building called {kind}")
        x, z = b["at"]
        w, d = b.get("size") or {"house": (24, 18), "shop": (24, 18), "hall": (42, 26), "tower": (20, 20), "keep": (44, 38), "shrine": (30, 24)}[kind]
        yaw = b["turn"] if "turn" in b else self.facing(x, z)
        r = math.hypot(w, d) / 2
        if not self.clear(x, z, r * .78):
            if loud:
                self.notes.append(f"{b.get('name') or kind} at {x:.0f}, {z:.0f} stands in another building")
            return False
        if self.look(self.wet, x, z) or abs(x) > self.wide / 2 - r or abs(z) > self.deep / 2 - r:
            if loud:
                self.notes.append(f"{b.get('name') or kind} at {x:.0f}, {z:.0f} is in the water or off the map")
            return False
        y = self.at(x, z)
        self.flatten(x, z, yaw, w, d, y)
        style, floors, seed = b.get("style", self.style), b.get("floors", 1), b.get("seed", self.rng.randrange(3))
        self.put(f"{style}_{kind}_{w:g}x{d:g}_{floors}_{seed}", lambda: wk.building(style, kind, (w, d), floors, seed + 11, .9 if self.plan.get("light") in ("night", "dusk") else .6), x, z, yaw, y=y, name=b.get("name", ""), r=r * .92)
        if b.get("name") or kind in ("keep", "tower", "hall", "shrine"):
            self.spots.append((b.get("name") or kind, x, z, yaw, r, y))
        return True

    def streets(self):
        self.spots = []
        for a, b, wide, name in self.cross:
            long = float(np.hypot(*(b - a))) + 4
            mid = (a + b) / 2
            self.put(f"bridge_{long:.0f}_{wide:g}", lambda: wk.bridge(self.style, long, wide), mid[0], mid[1], math.degrees(math.atan2(-(b - a)[1], (b - a)[0])), y=1.7, name="Bridge", r=None)
            self.taken.append((mid[0], mid[1], long / 2 + 3))
            self.spots.append(("bridge", mid[0], mid[1], None, long * .6, 1.7))
        for b in self.plan.get("buildings", []):
            self.house(b)
        for row in self.plan.get("rows", []):
            p = next((p for p in self.paths if p.get("name") == row.get("path")), None) or sys.exit(f"There's no path called {row.get('path')}")
            line, half = p["line"], p.get("wide", 10) / 2
            run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
            for side in (-1, 1) if row.get("side", "both") == "both" else (-1,) if row["side"] == "left" else (1,):
                spot, end, misses = run[-1] * row.get("from", 0) + 6, run[-1] * row.get("to", 1), 0
                while spot < end:
                    w, d = self.rng.choice([(20, 16), (24, 18), (28, 18), (22, 20)])
                    i = min(int(np.searchsorted(run, spot + w / 2)), len(line) - 2)
                    way = line[i + 1] - line[i]
                    way = way / max(np.hypot(*way), .01)
                    out = np.array([-way[1], way[0]]) * side
                    x, z = line[i] + out * (half + d / 2 + 6 + self.rng.uniform(0, 3))
                    kind, fl = self.rng.choice(row.get("kinds", ["house"])), self.rng.choice(row.get("floors", [1, 2]))
                    yaw = math.degrees(math.atan2(out[0], out[1])) + self.rng.uniform(-4, 4)
                    misses += not self.house({"kind": kind, "at": [float(x), float(z)], "size": [w, d], "floors": fl, "turn": yaw}, False)
                    spot += w + row.get("gap", 8) + self.rng.uniform(0, 5)

    def things(self):
        n = 0
        for t in self.plan.get("props", []):
            x, z = t["at"]
            yaw = t["turn"] if "turn" in t else self.facing(x, z)
            kind = t["kind"]
            self.put(f"{kind}_{t.get('seed', 1)}", lambda: wk.prop(self.style, kind, t.get("seed", 1), self.season), x, z, yaw, t.get("size", 1), name=t.get("name", ""), r=10 if kind == "gate" else 4)
        for a in self.plan.get("along", []):
            p = next((p for p in self.paths if p.get("name") == a.get("path")), None) or sys.exit(f"There's no path called {a.get('path')}")
            line, half, kind = p["line"], p.get("wide", 10) / 2, a["kind"]
            run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
            for k, spot in enumerate(np.arange(a.get("every", 30) / 2, run[-1], a.get("every", 30))):
                i = min(int(np.searchsorted(run, spot)), len(line) - 2)
                way = line[i + 1] - line[i]
                way = way / max(np.hypot(*way), .01)
                for side in ((-1, 1) if a.get("side") == "both" else (1 if k % 2 else -1,)):
                    out = np.array([-way[1], way[0]]) * side
                    x, z = line[i] + out * (half + 2.2)
                    if self.clear(x, z, 1) and not self.look(self.wet, x, z):
                        self.put(f"{kind}_1", lambda: wk.prop(self.style, kind, 1, self.season), x, z, math.degrees(math.atan2(-way[1], way[0])) if kind == "fence" else math.degrees(math.atan2(out[0], out[1])), r=1.5)
                        n += 1

    def nature(self):
        soft = "blocks" if self.plan.get("blocks") else "soft"
        groves = wk.noise(len(self.xs), len(self.zs), max(int(self.wide / 70), 3), self.nrng)
        spawn = self.plan.get("spawn", [0, 0])
        gx, gz = np.gradient(self.h, CELL)
        steep = np.hypot(gx, gz)
        ax, az = np.meshgrid(self.xs, self.zs, indexing="ij")
        rim = wk.smooth(1 - np.minimum(self.wide / 2 - np.abs(ax), self.deep / 2 - np.abs(az)) / 90) if self.plan.get("land", {}).get("edge") in ("mountains", "cliffs") else np.zeros(self.h.shape)
        for kind, many in self.plan.get("trees", {"leafy": 60}).items():
            if kind not in wk.TREES:
                sys.exit(f"There's no tree called {kind}. There's " + ", ".join(wk.TREES))
            left, tries = many, 0
            while left > 0 and tries < many * 60:
                tries += 1
                x, z = self.rng.uniform(-self.wide / 2 + 8, self.wide / 2 - 8), self.rng.uniform(-self.deep / 2 + 8, self.deep / 2 - 8)
                size = self.rng.uniform(.8, 1.35)
                if (self.look(self.wet, x, z) or self.look(self.on_path, x, z) < 6 or self.look(steep, x, z) > 1.1 or (self.water_y is not None and self.at(x, z) < (self.water_y + 1.6 if kind == "palm" else .2))
                        or self.look(groves, x, z) < self.rng.uniform(-.9, .5) or math.hypot(x - spawn[0], z - spawn[1]) < 30 or abs(self.look(rim, x, z)) > .55 or not self.clear(x, z, 4.5 * size)):
                    continue
                v = self.rng.randrange(5)
                self.put(f"{kind}_{v}", lambda: wk.tree(kind, self.season, v + 1, soft), x, z, self.rng.uniform(0, 360), size, r=4 * size)
                left -= 1
            if left > many / 2:
                self.notes.append(f"only {many - left} of {many} {kind} trees found room. Ask for fewer, or leave more open land")
        trees = [(p["x"], p["z"]) for p in self.placed if p["key"].split("_")[0] in wk.TREES]
        for kind, many in self.plan.get("ground", {"bush": 30, "rock": 15, "grass": 80}).items():
            left, tries = many, 0
            while left > 0 and tries < many * 40:
                tries += 1
                if trees and self.rng.random() < .55:  # things gather around trees
                    a, b = self.rng.choice(trees)
                    x, z = a + self.rng.uniform(-9, 9), b + self.rng.uniform(-9, 9)
                else:
                    x, z = self.rng.uniform(-self.wide / 2 + 6, self.wide / 2 - 6), self.rng.uniform(-self.deep / 2 + 6, self.deep / 2 - 6)
                near = self.look(self.on_path, x, z)
                if self.look(self.wet, x, z) or self.water_y is not None and self.at(x, z) < self.water_y + .8 or near < (-3 if kind == "leaves" else 1.5) or kind in ("bush", "rock") and math.hypot(x - spawn[0], z - spawn[1]) < 26 or self.look(steep, x, z) > .9 or (kind != "leaves" and not self.clear(x, z, -1)) or abs(x) > self.wide / 2 - 4 or abs(z) > self.deep / 2 - 4:
                    continue
                v = self.rng.randrange(4)
                self.put(f"{kind}_{v}", lambda: wk.prop(self.style, kind, v + 1, self.season), x, z, self.rng.uniform(0, 360), self.rng.uniform(.75, 1.3))
                left -= 1

    # what's wrong with it
    def check(self):
        notes, spawn = self.notes, self.plan.get("spawn", [0, 0])
        count = sum(len(self.models[p["key"]].parts) for p in self.placed)
        if count > 22000:
            notes.append(f"{count:,} parts is heavy for phones. Under 15,000 is good. Fewer trees or grass helps most")
        homes = [p for p in self.placed if "_" in p["key"] and p["key"].split("_")[0] in wk.STYLES]
        for p in homes:
            if p["key"].split("_")[1] in ("house", "shop") and self.look(self.on_path, p["x"], p["z"]) > 40:
                notes.append(f"{p['name'] or 'a building'} at {p['x']:.0f}, {p['z']:.0f} has no path to it")
        for p in self.paths:
            line = p["line"]
            h = np.array([self.at(x, z) for x, z in line])
            far = np.hypot(*np.diff(line, axis=0).T)
            tilt = np.abs(np.diff(h)) / np.maximum(far, .1)
            dry = np.array([all(math.hypot(x - (a + b)[0] / 2, z - (a + b)[1] / 2) > math.hypot(*(b - a)) / 2 + 5 for a, b, *_ in self.cross) for x, z in line[1:]])
            tilt = tilt * dry
            if tilt.max() > .75:
                x, z = line[int(tilt.argmax())]
                notes.append(f"{p.get('name', 'a path')} is too steep to walk around {x:.0f}, {z:.0f}. Move it or lower the hill")
            crowd = [min((math.hypot(q["x"] - x, q["z"] - z) for q in self.placed if q["key"].split("_")[0] not in ("grass", "leaves", "flowers")), default=99) for x, z in line[::8]]
            run = best = 0
            for c in crowd:
                run = run + 1 if c > 34 else 0
                best = max(best, run)
            if best >= 3:
                notes.append(f"{p.get('name', 'a path')} has a stretch of about {best * 24} studs with nothing beside it")
        marks = [s for s in self.spots if s[0] != "bridge"]
        if not marks:
            notes.append("there's no landmark. Give one big building a name and put it where spawn can see it")
        else:
            big = max(marks, key=lambda s: s[5] + s[4])
            top, eye = big[5] + 34, self.at(*spawn) + 6
            for t in np.linspace(.06, .9, 40):
                x, z = spawn[0] + (big[1] - spawn[0]) * t, spawn[1] + (big[2] - spawn[1]) * t
                if self.at(x, z) > eye + (top - eye) * t:
                    notes.append(f"the land hides {big[0]} from spawn around {x:.0f}, {z:.0f}")
                    break
        if self.look(self.wet, *spawn):
            notes.append("spawn is in the water")
        return count, homes


# pictures ---------------------------------------------------------------------------

def draw(world, start, quick):
    import bpy
    import rbx
    rbx.reset()
    scene, sky = bpy.context.scene, SKY[world.plan.get("light", "day")]
    flip = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)  # Studio's directions into Blender's

    def linear(c):
        v = np.array([int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)])
        return np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)

    shapes = {"block": ([(x, y, z) for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]),
              "wedge": ([(-.5, -.5, -.5), (.5, -.5, -.5), (-.5, -.5, .5), (.5, -.5, .5), (-.5, .5, .5), (.5, .5, .5)], [(0, 1, 3, 2), (2, 3, 5, 4), (0, 4, 5, 1), (0, 2, 4), (1, 5, 3)])}
    n = 12
    ring = [(math.cos(i / n * math.tau) / 2, math.sin(i / n * math.tau) / 2) for i in range(n)]
    shapes["tube"] = ([(x, a, b) for x in (-.5, .5) for a, b in ring], [tuple(range(n)), tuple(reversed(range(n, n * 2)))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)])
    rows, cols = 6, 10
    ball = [(0, .5, 0)] + [(math.sin(r / rows * math.pi) * math.cos(c / cols * math.tau) / 2, math.cos(r / rows * math.pi) / 2, math.sin(r / rows * math.pi) * math.sin(c / cols * math.tau) / 2) for r in range(1, rows) for c in range(cols)] + [(0, -.5, 0)]
    idx = lambda r, c: 1 + (r - 1) * cols + c % cols
    shapes["ball"] = (ball, [(0, idx(1, c + 1), idx(1, c)) for c in range(cols)] + [(idx(r, c), idx(r, c + 1), idx(r + 1, c + 1), idx(r + 1, c)) for r in range(1, rows - 1) for c in range(cols)] + [(len(ball) - 1, idx(rows - 1, c), idx(rows - 1, c + 1)) for c in range(cols)])
    shapes = {k: (np.array(v, float), f) for k, (v, f) in shapes.items()}

    def material(name, glow=False, clear=False):
        mat = bpy.data.materials.new(name)
        tree, bsdf = mat.node_tree, mat.node_tree.nodes["Principled BSDF"]
        col = tree.nodes.new("ShaderNodeVertexColor")
        col.layer_name = "Col"
        bsdf.inputs["Roughness"].default_value = .82 if not clear else .08
        if glow:
            tree.links.new(col.outputs[0], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = 2.2 if world.plan.get("light") in ("night", "dusk") else 1.1
        else:  # a little unevenness, so big faces don't look like plastic
            spot, dirt, mix = tree.nodes.new("ShaderNodeTexCoord"), tree.nodes.new("ShaderNodeTexNoise"), tree.nodes.new("ShaderNodeHueSaturation")
            dirt.inputs["Scale"].default_value = .9
            dirt.inputs["Detail"].default_value = 4
            ramp = tree.nodes.new("ShaderNodeMapRange")
            ramp.inputs["To Min"].default_value, ramp.inputs["To Max"].default_value = .74, 1.22
            tree.links.new(spot.outputs["Object"], dirt.inputs["Vector"])
            tree.links.new(dirt.outputs[0], ramp.inputs["Value"])
            tree.links.new(ramp.outputs[0], mix.inputs["Value"])
            tree.links.new(col.outputs[0], mix.inputs["Color"])
            tree.links.new(mix.outputs[0], bsdf.inputs["Base Color"])
        return mat

    solid, neon, glass = material("Solid"), material("Neon", glow=True), material("Glass", clear=True)

    def mesh(name, verts, faces, colors, mats, which, soft=None):
        m = bpy.data.meshes.new(name)
        m.from_pydata(verts.tolist(), [], faces)
        for x in mats:
            m.materials.append(x)
        m.polygons.foreach_set("material_index", which)
        layer = m.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
        sizes = np.array([len(f) for f in faces])
        layer.data.foreach_set("color", np.repeat(np.hstack([colors, np.ones((len(colors), 1))]), sizes, 0).ravel())
        if soft is not None:
            m.polygons.foreach_set("use_smooth", soft)
        m.update()
        return m

    made = {}
    for key, kit in world.models.items():
        verts, faces, colors, which, soft, base = [], [], [], [], [], 0
        for shape, size, at, rot, color, mat in kit.parts:
            v, f = shapes[shape]
            verts.append(((v * size) @ rot.T + at) @ flip.T)
            faces += [tuple(i + base for i in q) for q in f]
            colors += [linear(color)] * len(f)
            which += [1 if mat == "Neon" else 2 if mat == "Glass" else 0] * len(f)
            soft += [shape in ("ball", "tube") and len(q) < 5 for q in f]
            base += len(v)
        made[key] = mesh(key, np.vstack(verts), faces, np.array(colors), (solid, neon, glass), which, soft)
    for p in world.placed:
        o = bpy.data.objects.new(p["key"], made[p["key"]])
        o.location, o.rotation_euler, o.scale = (p["x"], -p["z"], p["y"]), (0, 0, math.radians(p["yaw"])), (p["size"],) * 3
        scene.collection.objects.link(o)
    # land and water
    grass, dirt = wk.LAND[world.season]
    tones = {"Grass": grass, "LeafyGrass": wk.shade(grass, -.1), "Ground": dirt, "Rock": wk.STYLES[world.style]["stone"], "Sand": "#cdb98e", "Snow": "#eef3f7", "Cobblestone": wk.shade(wk.STYLES[world.style]["stone"], .08), "WoodPlanks": "#8f6a48", "Asphalt": "#55575c", "Slate": "#6f7068"}
    nx, nz = world.h.shape
    verts = np.array([(x, -z, world.h[i, j]) for i, x in enumerate(world.xs) for j, z in enumerate(world.zs)])
    faces = [(i * nz + j, i * nz + j + 1, (i + 1) * nz + j + 1, (i + 1) * nz + j) for i in range(nx - 1) for j in range(nz - 1)]
    spots = np.array([linear(tones[m]) for m in MATS])[world.mat]
    rough = spots * np.random.default_rng(2).uniform(.92, 1.08, world.mat.shape)[..., None]
    soft = (spots * 2 + rough * 2 + np.roll(rough, 1, 0) + np.roll(rough, -1, 0) + np.roll(rough, 1, 1) + np.roll(rough, -1, 1)) / 8
    colors = np.zeros((len(faces), 3))
    ground = bpy.data.objects.new("Land", mesh("Land", verts, faces, colors, (solid,), [0] * len(faces), [True] * len(faces)))
    corner = np.array(faces).ravel()
    ground.data.color_attributes["Col"].data.foreach_set("color", np.hstack([soft.reshape(-1, 3)[corner], np.ones((len(corner), 1))]).ravel())
    scene.collection.objects.link(ground)
    if world.water_y is not None:
        w = bpy.data.materials.new("Water")
        b = w.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (.03, .16, .19, 1)
        b.inputs["Roughness"].default_value = .06
        wave, bump = w.node_tree.nodes.new("ShaderNodeTexNoise"), w.node_tree.nodes.new("ShaderNodeBump")
        wave.inputs["Scale"].default_value = 90
        bump.inputs["Strength"].default_value = .14
        w.node_tree.links.new(wave.outputs[0], bump.inputs["Height"])
        w.node_tree.links.new(bump.outputs[0], b.inputs["Normal"])
        big = 3000 if world.plan.get("land", {}).get("edge") == "sea" else 1
        bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, world.water_y + 1.2))
        bpy.context.object.scale = (max(world.wide, big), max(world.deep, big), 1)
        bpy.context.object.data.materials.append(w)
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.color, sun.data.energy, sun.data.angle = sky["sun"], sky["power"], .02
    sun.rotation_euler = (math.radians(90 - sky["high"]), 0, math.radians(sky["way"]))
    scene.collection.objects.link(sun)
    air = bpy.data.worlds.new("Sky")
    nodes, links = air.node_tree.nodes, air.node_tree.links
    back = nodes["Background"]
    spot, split, ramp = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeSeparateXYZ"), nodes.new("ShaderNodeValToRGB")
    s = np.array(sky["sky"])
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = .5, (*np.clip(s * 1.12, 0, 1), 1)
    ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = .78, (*({"gold": (.3, .5, .82), "day": (.16, .42, .86), "dusk": (.16, .17, .42)}.get(world.plan.get("light", "day")) or tuple(s * np.array([.5, .6, .85]))), 1)
    links.new(spot.outputs["Generated"], split.inputs[0])
    half = nodes.new("ShaderNodeMapRange")
    half.inputs["From Min"].default_value = -1
    links.new(split.outputs[2], half.inputs["Value"])
    links.new(half.outputs[0], ramp.inputs[0])
    links.new(ramp.outputs[0], back.inputs[0])
    back.inputs[1].default_value = sky["fill"]
    scene.world = air
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    cam.data.clip_end = 6000
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.engine, scene.cycles.samples, scene.cycles.max_bounces = "CYCLES", 20 if quick else 40, 3
    try:  # a graphics card makes this many times faster
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for kind in ("OPTIX", "METAL", "CUDA", "HIP", "ONEAPI"):
            try:
                prefs.compute_device_type = kind
            except TypeError:
                continue
            prefs.get_devices()
            cards = [d for d in prefs.devices if d.type == kind]
            if cards:
                for d in prefs.devices:
                    d.use = d.type == kind
                scene.cycles.device = "GPU"
                break
    except (KeyError, AttributeError, RuntimeError):
        pass
    try:
        scene.cycles.use_denoising = True
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    except TypeError:
        scene.cycles.use_denoising = False
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.exposure = .1
    shots = views(world)
    if quick:
        shots = shots[:2]
    done = []
    for name, eye, look, lens in shots:
        cam.location, cam.data.lens = (eye[0], -eye[2], eye[1]), lens
        rbx._aim(cam, (look[0], -look[2], look[1]))
        scene.render.resolution_x, scene.render.resolution_y = (1400, 800)
        scene.render.filepath = f"{start}_{name}.png"
        try:
            bpy.ops.render.render(write_still=True)
        except RuntimeError:  # no denoiser in this Blender
            scene.cycles.use_denoising = False
            scene.cycles.samples = 96
            bpy.ops.render.render(write_still=True)
        done.append((name, eye, look))
        print(f"SHEET {start}_{name}.png")
    return shots


def views(world):
    """Where the pictures are taken from: above, spawn, along every path, and in front of every landmark. Names stay the same, so before and after match."""
    w, d, spawn = world.wide, world.deep, world.plan.get("spawn", [0, 0])
    marks = [s for s in world.spots if s[0] != "bridge"]
    big = max(marks, key=lambda s: s[5] + s[4]) if marks else ("middle", 0, 0, 0, 20, world.at(0, 0))
    out = [("aerial", (spawn[0] + w * .3, max(w, d) * .42, spawn[1] - d * .22), (big[1] * .4, 0, big[2] * .25), 30),
           ("spawn", (spawn[0], world.at(*spawn) + 7.5, spawn[1]), (big[1], big[5] + 14, big[2]), 24)]

    def open_eye(x, z, tx, tz, high=7):
        """Moves a camera that ended up inside something."""
        for push in range(0, 24, 4):
            far = math.hypot(tx - x, tz - z) or 1
            px, pz = x + (tx - x) / far * push, z + (tz - z) / far * push
            if world.clear(px, pz, 0) and not world.look(world.wet, px, pz):
                return (px, world.at(px, pz) + high, pz)
        return (x, world.at(x, z) + high + 9, z)
    for v in world.plan.get("views", []):
        (x, z), (tx, tz) = v["from"], v["look"]
        eye = (x, world.at(x, z) + v["high"], z) if v.get("high", 7) > 12 else open_eye(x, z, tx, tz, v.get("high", 7))
        out.append((v["name"], eye, (tx, world.at(tx, tz) + v.get("aim", 6), tz), v.get("lens", 26)))
    for n, p in enumerate(world.paths):
        line, slug = p["line"], "".join(c if c.isalnum() else "_" for c in p.get("name", f"path{n + 1}").lower())
        for tail, a, b in (("", .3, .5), ("_far", .68, .9)) if len(line) > 50 else (("", .25, .7),):
            (x, z), (tx, tz) = line[int(len(line) * a)], line[min(int(len(line) * b), len(line) - 1)]
            out.append((slug + tail, open_eye(x, z, tx, tz), (tx, world.at(tx, tz) + 7, tz), 24))
    seen = set()
    for name, x, z, yaw, r, y in world.spots:
        slug = "".join(c if c.isalnum() else "_" for c in name.lower())
        if slug in seen:
            continue
        seen.add(slug)
        a = math.radians(yaw if yaw is not None else 60)
        px, pz = x - math.sin(a + .42) * (r * 2 + 20), z - math.cos(a + .42) * (r * 2 + 20)
        out.append((slug, open_eye(px, pz, x, z), (x, y + min(r * .55, 15), z), 26))
    names, clean = set(), []
    for v in out:
        if v[0] not in names:
            names.add(v[0])
            clean.append(v)
    return clean[:14]


def contact(start, shots):
    import rbx
    rows = [rbx._pixels(f"{start}_{name}.png")[::2, ::2] for name, *_ in shots]
    while len(rows) % 2:
        rows.append(np.zeros_like(rows[0]))
    lines = [np.hstack(rows[i:i + 2]) for i in range(0, len(rows), 2)]
    rbx._save(np.vstack(lines[::-1]), f"{start}_judge.png")
    print(f"SHEET {start}_judge.png: " + ", ".join(name for name, *_ in shots))


# Studio ------------------------------------------------------------------------------

def quaternion(m):
    t = np.trace(m)
    if t > 0:
        s = math.sqrt(t + 1) * 2
        return (m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s, s / 4
    i = int(np.argmax(np.diag(m)))
    j, k = (i + 1) % 3, (i + 2) % 3
    s = math.sqrt(max(1 + m[i, i] - m[j, j] - m[k, k], 1e-9)) * 2
    q = [0, 0, 0, (m[k, j] - m[j, k]) / s]
    q[i], q[j], q[k] = s / 4, (m[j, i] + m[i, j]) / s, (m[k, i] + m[i, k]) / s
    return tuple(q)


def export(world, folder, shots):
    """Writes the scripts: the land, the pieces, where they go, then light and cameras. Each one is small enough for one call."""
    os.makedirs(folder, exist_ok=True)
    for old in os.listdir(folder):
        if old.startswith("world_") and old.endswith(".luau"):
            os.remove(os.path.join(folder, old))
    name, files = world.plan.get("name", "World").replace('"', ""), []
    template = open(os.path.join(ROOT, "blender", "World.luau"), encoding="utf-8").read()
    parts = {k: v for k, v in zip(("land", "pieces", "place", "light"), template.split("--[[CUT]]"))}

    def write(kind, **fill):
        text = parts[kind].strip() + "\n"
        for key, value in {"NAME": name, **fill}.items():
            text = text.replace(f"--[[{key}]]", str(value)).replace(f"[[{key}]]", str(value))
        file = f"world_{len(files) + 1:02d}_{kind}.luau"
        with open(os.path.join(folder, file), "w", encoding="utf-8") as f:
            f.write(text)
        files.append(file)

    nx, nz = world.h.shape
    body = b"".join(struct.pack("<h", int(round(min(max(v, -600), 600) * 50))) for v in world.h.ravel()) + bytes(int(v) for v in world.mat.ravel()) + bytes(int(v) for v in world.wet.ravel())
    grass, dirt = wk.LAND[world.season]
    stone = wk.STYLES[world.style]["stone"]
    kinds = {p.get("kind", "dirt") for p in world.paths}
    tones = {"Grass": grass, "LeafyGrass": wk.shade(grass, -.1), "Ground": dirt, "Rock": stone, "Cobblestone": wk.shade(stone, .08), "Slate": "#6f7068", **{GROUND[k][0]: GROUND[k][1] for k in kinds if k in GROUND and k not in ("stone",)}}
    write("land", NX=nx, NZ=nz, CELL=CELL, WATER=world.water_y if world.water_y is not None else "nil", SEA="true" if world.plan.get("land", {}).get("edge") == "sea" else "false",
          MATS=", ".join(f'"{m}"' for m in MATS), COLORS=", ".join(f'{k} = "{v}"' for k, v in tones.items()), DATA=base64.b64encode(body).decode())
    colors, mats, rows = [], [], []
    for key, kit in world.models.items():
        data = bytearray()
        for shape, size, at, rot, color, mat in kit.parts:
            if color not in colors:
                colors.append(color)
            if mat not in mats:
                mats.append(mat)
            far = max(float(np.abs(at).max()), 0)
            if far > 160 or max(size) > 320:
                sys.exit(f"{key} is too big for one piece")
            data += struct.pack("<BHB3H3h4h", ("block", "wedge", "tube", "ball").index(shape), colors.index(color), mats.index(mat), *(int(round(min(s, 320) * 200)) for s in size),
                                *(int(round(v * 200)) for v in at), *(int(round(q * 32000)) for q in quaternion(rot)))
        rows.append((key, len(kit.parts), base64.b64encode(bytes(data)).decode()))
    batch, size = [], 0
    for row in rows + [None]:
        if batch and (row is None or size + len(row[2]) > 250_000):
            write("pieces", COLORS=", ".join(f'"{c}"' for c in colors), MATS=", ".join(f'"{m}"' for m in mats), ROWS="\n".join(f'\t{{ "{k}", {n}, "{d}" }},' for k, n, d in batch))
            batch, size = [], 0
        if row:
            batch.append(row)
            size += len(row[2])
    group = lambda key: "Buildings" if key.split("_")[0] in wk.STYLES or key.startswith("bridge") else "Trees" if key.split("_")[0] in wk.TREES else "Props"
    spots = [f'\t{{ "{p["key"]}", {p["x"]:.2f}, {p["y"]:.2f}, {p["z"]:.2f}, {p["yaw"]:.1f}, {p["size"]:.2f}, "{group(p["key"])}", "{p["name"]}" }},' for p in world.placed]
    for i in range(0, len(spots), 1500):
        write("place", ROWS="\n".join(spots[i:i + 1500]), FIRST="true" if i == 0 else "false")
    sky, spawn = SKY[world.plan.get("light", "day")], world.plan.get("spawn", [0, 0])
    look = views(world)[1][2]
    write("light", CLOCK=sky["clock"], BRIGHT=sky["bright"], AMBIENT=sky["amb"], OUT=sky["out"], DENSE=sky["dense"], HAZE=sky["haze"], AIR=sky["air"], DECAY=sky["decay"], TINT=sky["tint"], SAT=sky["sat"],
          SPAWN=f"{spawn[0]:.1f}, {world.at(*spawn) + .5:.2f}, {spawn[1]:.1f}", LOOK=f"{look[0]:.1f}, {look[2]:.1f}",
          VIEWS="\n".join(f'\t{{ "{n}", Vector3.new({e[0]:.1f}, {e[1]:.1f}, {e[2]:.1f}), Vector3.new({t[0]:.1f}, {t[1]:.1f}, {t[2]:.1f}) }},' for n, e, t, _ in shots))
    with open(os.path.join(folder, "cameras.json"), "w", encoding="utf-8") as f:
        json.dump([{"name": n, "from": [round(float(v), 1) for v in e], "look": [round(float(v), 1) for v in t]} for n, e, t, _ in shots], f, indent=1)
    at = os.path.relpath(folder, ROOT).replace("\\", "/")
    print(f"WORLD {len(files)} scripts. Run them in this order with execute_luau, one call each:")
    for f in files:
        print(f"  --run {at}/{f}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("plan")
    p.add_argument("--quick", action="store_true")
    p.add_argument("--export")
    p.add_argument("--no-pictures", action="store_true", help="only the scripts, when the pictures are already right")
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
    world = World(json.load(open(args.plan, encoding="utf-8")))
    count, homes = world.check()
    print(f"WORLD {world.wide} by {world.deep} studs: {len(homes)} buildings, {len(world.cross)} bridges, {sum(1 for q in world.placed if q['key'].split('_')[0] in wk.TREES)} trees, {len(world.placed)} things, {count:,} parts, {len(world.models)} different ones")
    for line in world.notes[:20]:
        print(f"  LOOK AT: {line}")
    start, shots = os.path.splitext(args.plan)[0], views(world)
    if not args.no_pictures:
        shots = draw(world, start, args.quick)
        if not args.quick:
            contact(start, shots)
    if args.export:
        export(world, args.export, views(world))


if __name__ == "__main__":
    main()
