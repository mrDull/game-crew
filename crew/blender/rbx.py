"""Build matching low-poly Roblox models in Blender. Runs inside Blender 5.x.

1 Blender unit = 1 stud. Z is up. The front of a model faces -Y.
Every model is one mesh with one material and one small palette texture, so models
from the same palette always match and stay cheap in Roblox.
"""
import base64
import math
import os
import random
import re
import struct

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

ROBLOX_CAP = 20000
CELL = 64
MIDDLE = 0.6  # where on a color's strip the plain color sits


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _rgb(hexcode):
    h = hexcode.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


class Palette:
    """Named hex colors. Each one becomes a dark-to-light strip in a shared texture."""

    def __init__(self, name, colors, depth=0.42):
        self.name, self.colors = name, dict(colors)
        self.grid = max(2, 2 ** math.ceil(math.log2(math.ceil(math.sqrt(len(colors))))))
        size = self.grid * CELL
        px = np.ones((size, size, 4), dtype=np.float32)
        ramp = np.linspace(0, 1, CELL)[:, None]
        self.cells = {}
        for i, (key, code) in enumerate(self.colors.items()):
            row, col = divmod(i, self.grid)
            base = _rgb(code)
            # Shadows lean cool and highlights lean warm, which reads less flat than plain darkening.
            # Bottom of the strip: where parts touch. Middle: the color itself. Top: edges catching light.
            low = np.clip(base * (1 - depth * 1.35) + np.array([-0.02, 0.0, 0.07]) * depth, 0, 1)
            high = np.clip(base + (1 - base) * depth * 0.95 + np.array([0.05, 0.02, -0.03]) * depth, 0, 1)
            strip = np.where(ramp < MIDDLE, low + (base - low) * (ramp / MIDDLE) ** 0.85, base + (high - base) * ((ramp - MIDDLE) / (1 - MIDDLE)))
            y, x = row * CELL, col * CELL
            px[y:y + CELL, x:x + CELL, :3] = strip[:, None, :]
            self.cells[key] = (col, row)
        self.image = bpy.data.images.new(f"{name}_palette", size, size)
        self.image.pixels.foreach_set(px.ravel())
        self.image.update()
        mat = self.material = bpy.data.materials.new(f"{name}_mat")
        if not mat.node_tree:
            mat.use_nodes = True
        nt = mat.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Roughness"].default_value = 0.65
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = self.image
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

    def save(self, folder):
        path = os.path.join(folder, f"{self.name}_palette.png")
        self.image.filepath_raw = path
        self.image.file_format = "PNG"
        self.image.save()
        return path

    def uv(self, key, u, v):
        if key not in self.cells:
            raise KeyError(f"'{key}' isn't in the palette. Use one of: {', '.join(self.cells)}")
        col, row = self.cells[key]
        pad = 0.12
        return ((col + pad + u * (1 - 2 * pad)) / self.grid,
                (row + pad + v * (1 - 2 * pad)) / self.grid)


# measuring -------------------------------------------------------------------

def pieces(bm):
    """The separate closed shapes in a mesh, as lists of faces."""
    seen, out = set(), []
    for start in bm.faces:
        if start in seen:
            continue
        seen.add(start)
        group, todo = [], [start]
        while todo:
            face = todo.pop()
            group.append(face)
            for edge in face.edges:
                for other in edge.link_faces:
                    if other not in seen:
                        seen.add(other)
                        todo.append(other)
        out.append(group)
    return out


def clashes(bm, gap=0.004):
    """Places where two faces lie in the same spot and look the same way. Those flicker in Roblox (z-fighting).

    Returns [(piece, other piece, where, which way it faces)]. The first one is the smaller of the two.
    """
    bm.faces.ensure_lookup_table()
    bm.faces.index_update()
    bm.normal_update()
    tree = BVHTree.FromBMesh(bm)
    owner, size = {}, []
    for i, group in enumerate(pieces(bm)):
        size.append(sum(f.calc_area() for f in group))
        for face in group:
            owner[face.index] = i
    found = {}
    for face in bm.faces:
        if face.calc_area() < 0.004:
            continue
        middle = face.calc_center_median()
        spots = [middle] + [middle.lerp(v.co, 0.75) for v in face.verts] + [middle.lerp((e.verts[0].co + e.verts[1].co) / 2, 0.8) for e in face.edges]
        for spot in spots:
            for where, normal, index, _ in tree.find_nearest_range(spot, gap):
                a, b = owner[face.index], owner[index]
                if a == b or normal.dot(face.normal) < 0.999 or abs((where - spot).dot(face.normal)) > gap or (where - spot).length > gap:
                    continue
                # Only what can be seen counts: nothing right in front of it.
                if tree.ray_cast(spot + face.normal * gap * 2, face.normal, 0.03)[0] is not None:
                    continue
                pair = (a, b) if size[a] <= size[b] else (b, a)
                found.setdefault(pair, (*pair, spot.copy(), face.normal.copy()))
    return list(found.values())


def loose(bm, gap=0.03):
    """Pieces that touch nothing else: [(piece, where, how far away the nearest one is)]."""
    groups = pieces(bm)
    if len(groups) < 2:
        return []
    trees = []
    for group in groups:
        verts, index = [], {}
        for face in group:
            for v in face.verts:
                if v not in index:
                    index[v] = len(verts)
                    verts.append(v.co.copy())
        trees.append((verts, BVHTree.FromPolygons(verts, [[index[v] for v in f.verts] for f in group])))
    joined = list(range(len(groups)))

    def root(i):
        while joined[i] != i:
            i = joined[i]
        return i
    boxes = [([min(v[k] for v in vs) - gap for k in range(3)], [max(v[k] for v in vs) + gap for k in range(3)]) for vs, _ in trees]
    inside = lambda i, j: all(boxes[i][0][k] <= boxes[j][1][k] and boxes[j][0][k] <= boxes[i][1][k] for k in range(3))
    for i in range(len(trees)):
        for j in range(i + 1, len(trees)):
            if root(i) == root(j) or not inside(i, j):
                continue
            (va, ta), (vb, tb) = trees[i], trees[j]
            touch = bool(ta.overlap(tb)) or any(tb.find_nearest(v, gap)[0] is not None for v in va) or any(ta.find_nearest(v, gap)[0] is not None for v in vb)
            if not touch:  # one can sit fully inside the other
                hit = tb.ray_cast(va[0], Vector((0.31, 0.27, 0.91)))
                touch = hit[0] is not None and hit[1].dot(Vector((0.31, 0.27, 0.91))) > 0
            if touch:
                joined[root(i)] = root(j)
    clumps = {}
    for i in range(len(groups)):
        clumps.setdefault(root(i), []).append(i)
    main = max(clumps.values(), key=lambda c: sum(f.calc_area() for i in c for f in groups[i]))
    out, floor = [], min(v.z for verts, _ in trees for v in verts)
    for clump in clumps.values():
        if clump is not main and min(v.z for i in clump for v in trees[i][0]) > floor + 0.15:  # stones on the ground are fine
            spot = sum((v for v in trees[clump[0]][0]), Vector()) / len(trees[clump[0]][0])
            out.append((clump[0], spot, min((near[3] for near in (trees[i][1].find_nearest(spot) for i in main) if near[0] is not None), default=0.0)))
    return out


class Model:
    """Add shapes, then call finish(). Every shape is a closed solid."""

    def __init__(self, name, palette, seed=1, wonk=1.0):
        """wonk is how handmade it looks: 0 is machine perfect, 1 is a little crooked, 2 is very."""
        self.name, self.palette, self.wonk = name, palette, wonk
        self.keys, self.dice = list(palette.colors), random.Random(seed)
        self.bm = bmesh.new()
        self.layer = self.bm.loops.layers.uv.new("UVMap")
        self.shade = self.bm.loops.layers.float.new("shade")
        self.which = self.bm.faces.layers.int.new("which")

    # shapes -----------------------------------------------------------------

    def box(self, size, at=(0, 0, 0), color=None, rot=(0, 0, 0), bevel=0.06, taper=1.0, segments=1, tone=0.0):
        """Block centered on `at`. taper scales the top face: 0.8 narrows it, 1.2 flares it."""
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1)
        for v in bm.verts:
            k = taper if v.co.z > 0 else 1
            v.co = Vector((v.co.x * size[0] * k, v.co.y * size[1] * k, v.co.z * size[2]))
        return self._add(bm, at, rot, color, min(bevel, min(size) * 0.45), segments, tone=tone)

    def cylinder(self, radius, height, at=(0, 0, 0), color=None, rot=(0, 0, 0), sides=16, top=None, bevel=0.05, tone=0.0):
        """Cylinder or cone centered on `at`. top is the top radius."""
        bm = bmesh.new()
        top = radius if top is None else top
        bmesh.ops.create_cone(bm, cap_ends=True, segments=sides, radius1=radius, radius2=max(top, 0.001), depth=height)
        return self._add(bm, at, rot, color, min(bevel, height * 0.4, max(min(radius, top), 0) * 0.4), 1, 60, tone=tone)

    def ball(self, radius, at=(0, 0, 0), color=None, scale=(1, 1, 1), rot=(0, 0, 0), detail=2, tone=0.0):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=detail, radius=radius)
        for v in bm.verts:
            v.co = Vector((v.co.x * scale[0], v.co.y * scale[1], v.co.z * scale[2]))
        return self._add(bm, at, rot, color, 0, tone=tone)

    def prism(self, points, depth, at=(0, 0, 0), color=None, rot=(0, 0, 0), bevel=0.05, tone=0.0):
        """Extrude a flat outline. points are (x, z) pairs seen from the front, depth runs along Y."""
        bm = bmesh.new()
        front = [bm.verts.new((x, -depth / 2, z)) for x, z in points]
        back = [bm.verts.new((x, depth / 2, z)) for x, z in points]
        n = len(points)
        bm.faces.new(front)
        bm.faces.new(back[::-1])
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((front[j], front[i], back[i], back[j]))
        return self._add(bm, at, rot, color, min(bevel, depth * 0.4), 1, 35, tone=tone)

    def lathe(self, profile, at=(0, 0, 0), color=None, rot=(0, 0, 0), sides=20, tone=0.0, flat=False):
        """Spin (radius, z) pairs, bottom to top. Good for bottles, domes, bowls and lamps."""
        bm = bmesh.new()
        rings = []
        for r, z in profile:
            if r < 1e-4:
                rings.append([bm.verts.new((0, 0, z))])
            else:
                rings.append([bm.verts.new((r * math.cos(a), r * math.sin(a), z))
                              for a in (2 * math.pi * i / sides for i in range(sides))])
        for low, high in zip(rings, rings[1:]):
            for i in range(sides):
                j = (i + 1) % sides
                if len(low) == 1 and len(high) > 1:
                    bm.faces.new((low[0], high[j], high[i]))
                elif len(high) == 1 and len(low) > 1:
                    bm.faces.new((low[i], low[j], high[0]))
                elif len(low) > 1:
                    bm.faces.new((low[i], low[j], high[j], high[i]))
        if len(rings[0]) > 1:
            bm.faces.new(rings[0][::-1])
        if len(rings[-1]) > 1:
            bm.faces.new(rings[-1])
        return self._add(bm, at, rot, color, 0, tone=tone, flat=flat)

    def tube(self, path, radius, color=None, sides=8):
        """Round pipe along a list of points. Good for handles, cables, rails and frames."""
        pts = [Vector(p) for p in path]
        bm, rings, side = bmesh.new(), [], None
        for i, p in enumerate(pts):
            ahead = (pts[i + 1] - p).normalized() if i + 1 < len(pts) else None
            behind = (p - pts[i - 1]).normalized() if i else None
            along = ((ahead or behind) + (behind or ahead)).normalized()
            ref = side if side is not None else (Vector((0, 0, 1)) if abs(along.z) < 0.9 else Vector((1, 0, 0)))
            side = (ref - along * ref.dot(along)).normalized()
            other = along.cross(side)
            widen = 1 / max(along.dot(ahead or behind), 0.5)
            rings.append([bm.verts.new(p + (side * math.cos(a) + other * math.sin(a)) * radius * widen)
                          for a in (2 * math.pi * k / sides for k in range(sides))])
        for low, high in zip(rings, rings[1:]):
            for k in range(sides):
                m = (k + 1) % sides
                bm.faces.new((low[k], low[m], high[m], high[k]))
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])
        return self._add(bm, (0, 0, 0), (0, 0, 0), color, 0)

    # built things: what makes a model look made instead of stretched -----------------

    def _off(self, much):
        return self.dice.uniform(-much, much) * self.wonk

    def planks(self, width, height, at=(0, 0, 0), color=None, count=5, thick=0.22, rot=(0, 0, 0), upright=True):
        """A wall, door, lid or floor of separate boards. It faces -Y before `rot`."""
        turn, step = Euler([math.radians(a) for a in rot]).to_matrix(), (width if upright else height) / count
        for i in range(count):
            slide = (i + 0.5) * step - (width if upright else height) / 2
            long = (height if upright else width) * (1 + self._off(0.025))
            size = (step * 0.94, thick * (1 + self._off(0.22)), long) if upright else (long, thick * (1 + self._off(0.22)), step * 0.94)
            spot = Vector(at) + turn @ Vector((slide, self._off(thick * 0.12), 0) if upright else (0, self._off(thick * 0.12), slide))
            self.box(size, spot, color, (rot[0], rot[1] + self._off(0.8), rot[2]), bevel=min(0.07, step * 0.16, thick * 0.35), tone=self._off(0.16))
        return self

    def shingles(self, width, length, at=(0, 0, 0), color=None, rows=5, across=6, slope=35, turn=0, thick=0.2):
        """One roof slope of overlapping tiles. `at` is the middle of the lower edge, and it climbs toward +Y before `turn`."""
        spin, up = Matrix.Rotation(math.radians(turn), 3, "Z"), math.radians(slope)
        tall, wide = length / rows, width / across
        for row in range(rows):
            shift = wide / 2 if row % 2 else 0
            for col in range(across + (1 if row % 2 else 0)):
                x = (col + 0.5) * wide - width / 2 - shift
                left, right = max(x - wide * 0.48, -width / 2), min(x + wide * 0.48, width / 2)
                if right - left < wide * 0.2:
                    continue
                along = (row + 0.5) * tall
                spot = Vector(((left + right) / 2, along * math.cos(up), along * math.sin(up))) + Vector((0, -math.sin(up), math.cos(up))) * (thick * 0.5 + self._off(thick * 0.12))
                self.box((right - left, tall * 1.32, thick), Vector(at) + spin @ spot, color, (slope - 5 + self._off(1.5), self._off(1.5), turn + self._off(2)), bevel=min(0.07, thick * 0.35), tone=self._off(0.2))
        return self

    def stones(self, width, height, at=(0, 0, 0), color=None, rows=3, thick=0.35, rot=(0, 0, 0), curve=0.0):
        """A wall of rounded blocks with offset joints. `curve` is a radius that wraps it into a round tower."""
        turn = Euler([math.radians(a) for a in rot]).to_matrix()
        tall = height / rows
        for row in range(rows):
            left, end = -width / 2, width / 2
            first = True
            while left < end - 0.02:
                wide = tall * self.dice.uniform(1.15, 1.9) * (0.6 if first and row % 2 else 1)
                wide = end - left if end - left - wide < tall * 0.7 else wide
                x, z, first = left + wide / 2, (row + 0.5) * tall - height / 2, False
                angle = x / curve if curve else 0
                spot = Vector((math.sin(angle) * curve, -math.cos(angle) * curve, z)) if curve else Vector((x, self._off(thick * 0.12), z))
                self.box((wide * 0.95, thick * (1 + self._off(0.15)), tall * 0.94), Vector(at) + turn @ spot, color,
                         (rot[0] + self._off(1.2), rot[1] + self._off(1.2), rot[2] + math.degrees(angle)), bevel=min(tall * 0.2, thick * 0.35), segments=1, tone=self._off(0.2))
                left += wide
        return self

    def rivets(self, points, radius=0.09, color=None, facing=(90, 0, 0)):
        for at in points:
            self.cylinder(radius, radius * 0.9, at, color, facing, sides=8, top=radius * 0.6, bevel=0, tone=0.12)
        return self

    def crystal(self, height, radius, at=(0, 0, 0), color=None, lean=(0, 0), sides=6):
        """A gem shard standing on `at`, with a chipped tip."""
        points = [(radius * 0.62, 0), (radius, height * 0.22), (radius * 0.86, height * 0.7), (0, height)]
        return self.lathe(points, at, color, (lean[0], lean[1], self.dice.uniform(0, 360)), sides, flat=True)

    def pebbles(self, count, ring, at=(0, 0, 0), color=None, size=0.3):
        """Little stones or tufts around a base, in uneven groups instead of an even ring."""
        ground = min([at[2], *(v.co.z for v in self.bm.verts)])  # on the ground the model stands on, never above it
        at = (at[0], at[1], ground)
        for _ in range(count):
            a, big = self.dice.choice((0.4, 2.3, 4.4)) + self.dice.uniform(-0.6, 0.6), size * self.dice.uniform(0.55, 1.15)
            self.ball(big, (at[0] + math.cos(a) * ring * self.dice.uniform(0.95, 1.12), at[1] + math.sin(a) * ring * self.dice.uniform(0.95, 1.12), at[2] + big * 0.35), color,
                      (1, self.dice.uniform(0.75, 1), 0.72), (0, 0, self.dice.uniform(0, 360)), detail=1, tone=self._off(0.18))
        return self

    # -------------------------------------------------------------------------

    def _add(self, bm, at, rot, color, bevel, segments=1, angle=30, tone=0.0, flat=False):
        color = color or self.keys[0]
        self.palette.uv(color, 0, 0)  # stops here if that color isn't in the palette
        rim = set()
        if bevel > 0.001:
            bm.normal_update()
            edges = [e for e in bm.edges if len(e.link_faces) == 2
                     and e.calc_face_angle(0) > math.radians(angle)]
            done = bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=segments, profile=0.7,
                                   affect="EDGES", clamp_overlap=True)
            rim = set(done["faces"])
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-4)
        mark = bm.faces.layers.int.new("rim")
        for f in rim:
            if f.is_valid:
                f[mark] = 1
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        turn = Euler([math.radians(a) for a in rot]).to_matrix().to_4x4()
        bm.transform(Matrix.Translation(Vector(at)) @ turn)
        bm.normal_update()
        lo = [min(v.co[i] for v in bm.verts) for i in range(3)]
        span = [max(max(v.co[i] for v in bm.verts) - lo[i], 1e-6) for i in range(3)]
        remap = {v: self.bm.verts.new(v.co) for v in bm.verts}
        for face in bm.faces:
            new = self.bm.faces.new([remap[v] for v in face.verts])
            new[self.which] = self.keys.index(color)
            new.tag = flat
            facet = (face.normal.z * 0.5 + face.normal.x * -0.3 + face.normal.y * -0.35) * 0.3 if flat else 0
            for loop in new.loops:
                p = [(loop.vert.co[i] - lo[i]) / span[i] for i in range(3)]
                # A bit darker low down, lighter on top, lighter again on the edges.
                shade = MIDDLE - 0.12 + p[2] * 0.2 + tone + facet
                if face[mark]:
                    shade += 0.3 if face.normal.z > -0.35 else 0.04
                loop[self.shade] = shade
                loop[self.layer].uv = (p[0] * 0.6 + p[1] * 0.4, 0)
        bm.free()
        return self

    def _touch(self, contact):
        """Darkens where parts meet or tuck under each other, then writes every shade into the texture coordinates."""
        self.bm.normal_update()
        self.bm.verts.index_update()
        tree = BVHTree.FromBMesh(self.bm)
        far = max(max(v.co[i] for v in self.bm.verts) - min(v.co[i] for v in self.bm.verts) for i in range(3)) * 0.16
        rays = []
        for i in range(20):  # spread evenly over a half dome
            z, a = 1 - (i + 0.5) / 20 * 0.92, i * 2.399963
            w = math.sqrt(1 - z * z)
            rays.append(Vector((w * math.cos(a), w * math.sin(a), z)))
        for face in self.bm.faces:
            turn, middle = face.normal.to_track_quat("Z", "Y"), face.calc_center_median()
            for loop in face.loops:
                near = 0.0
                if contact:
                    start = loop.vert.co.lerp(middle, 0.12) + face.normal * far * 0.02
                    for ray in rays:
                        hit = tree.ray_cast(start, turn @ ray, far)
                        if hit[0] is not None:
                            near += 1 - hit[3] / far
                    near = max(near / len(rays) - 0.12, 0) * 1.15  # a light brush of a neighbor doesn't count
                shade = min(max(loop[self.shade] - near * contact, 0), 1)
                loop[self.layer].uv = self.palette.uv(self.keys[face[self.which]], loop[self.layer].uv.x, shade)
        self.bm.loops.layers.float.remove(self.shade)
        self.bm.faces.layers.int.remove(self.which)

    def _settle(self, floating):
        """Moves flickering faces apart and stops on pieces that hang in the air."""
        moved = 0
        for _ in range(6):
            bad = clashes(self.bm)
            if not bad:
                break
            groups, done = pieces(self.bm), set()
            for small, _, _, way in bad:
                if small not in done:  # a hair above the bigger one, so it's clearly on top
                    done.add(small)
                    for v in {v for f in groups[small] for v in f.verts}:
                        v.co += way * 0.02
                    moved += 1
        else:
            spots = "; ".join(f"({w.x:.2f}, {w.y:.2f}, {w.z:.2f})" for _, _, w, _ in clashes(self.bm)[:6])
            raise ValueError(f"{self.name} has faces in the same spot that will flicker, near {spots}. Move one of the shapes at least 0.03 in or out.")
        if moved:
            print(f"FIXED {self.name}: moved {moved} shapes 0.02 apart so they don't flicker")
        air = [] if floating or self.name.endswith("_Glow") else loose(self.bm)  # glowing parts go with another model
        if air:
            spots = "; ".join(f"({w.x:.2f}, {w.y:.2f}, {w.z:.2f}), {far:.2f} away" for _, w, far in air[:6])
            raise ValueError(f"{self.name} has {len(air)} pieces that touch nothing: {spots}. Push them into what they belong to. If they're meant to float, use finish(floating=True).")

    def finish(self, budget=1500, sharp=40, keep_origin=False, contact=0.95, floating=False):
        """Make the object. Origin goes to the bottom center unless keep_origin is set. contact is how dark the corners get.

        Stops on holes, flickering faces and pieces in the air. floating=True is for things that are meant to hover."""
        if not keep_origin:
            vs = [v.co for v in self.bm.verts]
            mid = [(min(c[i] for c in vs) + max(c[i] for c in vs)) / 2 for i in range(2)]
            self.bm.transform(Matrix.Translation((-mid[0], -mid[1], -min(c.z for c in vs))))
        holes = sum(1 for e in self.bm.edges if len(e.link_faces) != 2)
        if holes:
            raise ValueError(f"{self.name} has {holes} open edges. Roblox needs closed meshes.")
        self._settle(floating)
        self._touch(contact)
        for f in self.bm.faces:
            f.smooth = not f.tag
        for e in self.bm.edges:
            e.smooth = not (len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(sharp))
        mesh = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(mesh)
        self.bm.free()
        mesh.materials.append(self.palette.material)
        obj = bpy.data.objects.new(self.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        weighted = obj.modifiers.new("Normals", "WEIGHTED_NORMAL")
        weighted.keep_sharp = True
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        bpy.ops.object.modifier_apply(modifier=weighted.name)
        mesh = obj.data
        mesh.calc_loop_triangles()
        tris = len(mesh.loop_triangles)
        if tris > ROBLOX_CAP:
            raise ValueError(f"{self.name} has {tris} triangles. Roblox stops at {ROBLOX_CAP} per mesh.")
        size = tuple(round(d, 2) for d in obj.dimensions)
        if tris > budget:
            raise ValueError(f"{self.name} has {tris} triangles and its budget is {budget}. Use fewer sides on round shapes, drop details nobody sees from 20 studs, or pass finish(budget=...) with a reason if it's a hero piece.")
        print(f"MODEL {self.name}: {tris} triangles, {size[0]} x {size[1]} x {size[2]} studs")
        return obj


def export(objects, folder):
    """One FBX per object, exported at the origin with its texture embedded."""
    os.makedirs(folder, exist_ok=True)
    paths = []
    for obj in objects:
        home = obj.location.copy()
        obj.location = (0, 0, 0)
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        for slot in obj.material_slots:
            for node in slot.material.node_tree.nodes:
                if node.type == "TEX_IMAGE" and not node.image.filepath_raw:
                    node.image.filepath_raw = os.path.join(folder, node.image.name + ".png")
                    node.image.file_format = "PNG"
                    node.image.save()
        path = os.path.join(folder, f"{obj.name}.fbx")
        bpy.ops.export_scene.fbx(
            filepath=path, use_selection=True, object_types={"MESH"}, global_scale=1.0,
            apply_unit_scale=True, apply_scale_options="FBX_SCALE_UNITS", axis_forward="Z",
            axis_up="Y", mesh_smooth_type="OFF", path_mode="COPY", embed_textures=True,
            add_leaf_bones=False, bake_anim=False)
        obj.location = home
        paths.append(path)
        print(f"EXPORTED {path}")
    return paths


# rendering -------------------------------------------------------------------

def _aim(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def _light(name, kind, at, target, energy, color, size):
    data = bpy.data.lights.new(name, kind)
    data.energy, data.color = energy, color
    if kind == "AREA":
        data.size = size
    else:
        data.angle = size
    obj = bpy.data.objects.new(name, data)
    obj.location = at
    bpy.context.scene.collection.objects.link(obj)
    _aim(obj, target)
    return obj


def glow(obj, color, strength=2.5):
    """For lamps, runes, lava and crystals: a separate model you set to Neon in Studio. This only makes it glow in pictures."""
    mat = obj.data.materials[0].copy()
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Emission Color"].default_value = (*(_rgb(color) ** 2.2), 1)
    bsdf.inputs["Emission Strength"].default_value = strength
    obj.data.materials[0] = mat
    return obj


def studio(objects, path, view=(-0.55, -1.0, 0.42), res=(1600, 900), samples=64, zoom=1.0, backdrop="#2B2A4C"):
    """The shot that sells it: a dark seamless backdrop, warm light in front, cool light behind."""
    return render(objects, path, view, res, samples, zoom, background=backdrop, floor=backdrop, dramatic=True)


def lineup(objects, gap=0.6, columns=None):
    """Stands models side by side, biggest at the back, so nothing hides anything."""
    rows = [objects] if not columns else [objects[i:i + columns] for i in range(0, len(objects), columns)]
    back = 0.0
    for row in rows:
        wide = sum(o.dimensions.x for o in row) + gap * (len(row) - 1)
        x, deep = -wide / 2, max(o.dimensions.y for o in row)
        for o in row:
            o.location = (x + o.dimensions.x / 2, -back - deep / 2, 0)
            x += o.dimensions.x + gap
        back += deep + gap
    bpy.context.view_layer.update()


def bounds(objects):
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in objects for c in o.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    return lo, hi


def render(objects, path, view=(-0.7, -1.0, 0.55), res=(1280, 720), samples=48, zoom=1.0,
           background="#B7D3E6", floor="#AFC9DA", transparent=False, dramatic=False, plain=False):
    """Three-point lit render framed on `objects`. view is the direction toward the camera.

    plain=True is about what Roblox does: one white sun, even light from the sky, and no light bouncing between things. Judge in that one."""
    scene = bpy.context.scene
    made = []
    lo, hi = bounds(objects)
    mid, reach = (lo + hi) / 2, max((hi - lo).length / 2, 0.1)
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = transparent
    scene.view_settings.view_transform = "Standard"
    world = scene.world or bpy.data.worlds.new("World")
    scene.world = world
    if not world.node_tree:
        world.use_nodes = True
    sky = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    sky.inputs[0].default_value = (*(_rgb(background) ** 2.2), 1)
    sky.inputs[1].default_value = 1.1 if dramatic else 0.6
    if plain:
        sky.inputs[0].default_value, sky.inputs[1].default_value = (0.8, 0.84, 0.9, 1), 0.55
    scene.cycles.max_bounces = 0 if plain else 12

    cam_data = bpy.data.cameras.new("cam")
    cam_data.lens = 50
    cam = bpy.data.objects.new("cam", cam_data)
    scene.collection.objects.link(cam)
    cam.location = mid + Vector(view).normalized() * reach * 4
    cam_data.clip_end = 5000
    _aim(cam, mid)
    scene.camera = cam
    bpy.context.view_layer.update()
    corners = [c for o in objects for b in o.bound_box for c in o.matrix_world @ Vector(b)]
    fit, _ = cam.camera_fit_coords(bpy.context.evaluated_depsgraph_get(), corners)
    look = cam.matrix_world.to_quaternion() @ Vector((0, 0, -1))
    cam.location = fit - look * (mid - fit).length * (1.12 / zoom - 1)
    made.append(cam)

    right = Vector(view).cross(Vector((0, 0, 1))).normalized()
    front = Vector((view[0], view[1], 0)).normalized()
    made.append(_light("key", "SUN", mid + (front - right * 0.9) * reach * 3 + Vector((0, 0, reach * 4)),
                       mid, 3.6 if dramatic else 2.3, (1, 0.9, 0.76) if dramatic else (1, 1, 0.97) if plain else (1, 0.94, 0.85), 0.02 if plain else 0.12))
    if not plain:
        made.append(_light("rim", "SUN", mid - front * reach * 3 + right * reach * 2 + Vector((0, 0, reach * 2)),
                           mid, 3.2 if dramatic else 1.2, (0.55, 0.72, 1) if dramatic else (0.75, 0.87, 1), 0.2))
    if floor and not transparent:
        mesh = bpy.data.meshes.new("floor")
        s = reach * 60
        mesh.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)])
        plane = bpy.data.objects.new("floor", mesh)
        plane.location = (mid.x, mid.y, lo.z - 0.002)
        mat = bpy.data.materials.new("floor")
        if not mat.node_tree:
            mat.use_nodes = True
        bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Base Color"].default_value = (*(_rgb(floor) ** 2.2), 1)
        bsdf.inputs["Roughness"].default_value = 0.9
        mesh.materials.append(mat)
        scene.collection.objects.link(plane)
        made.append(plane)
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    for obj in made:
        bpy.data.objects.remove(obj, do_unlink=True)
    print(f"RENDERED {path}")
    return path


def _pixels(path):
    img = bpy.data.images.load(path)
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return px.reshape(h, w, 4)


def _save(px, path):
    h, w = px.shape[:2]
    img = bpy.data.images.new("sheet", w, h, alpha=True)
    img.pixels.foreach_set(px.astype(np.float32).ravel())
    img.filepath_raw, img.file_format = path, "PNG"
    img.save()
    bpy.data.images.remove(img)


def check_sheet(obj, path, res=512, samples=24):
    """Front, side, back and a player's-eye view in one image. Look at this before calling it done."""
    others = [o for o in bpy.context.scene.objects if o is not obj and not o.hide_render]
    for o in others:
        o.hide_render = True
    shots = []
    for i, view in enumerate([(0, -1, 0.12), (1, 0, 0.12), (0, 1, 0.12), (-0.7, -1, 0.6)]):
        tmp = f"{path}.{i}.png"
        render([obj], tmp, view=view, res=(res, res), samples=samples)
        shots.append(_pixels(tmp))
        os.remove(tmp)
    for o in others:
        o.hide_render = False
    _save(np.concatenate([np.concatenate(shots[2:], 1), np.concatenate(shots[:2], 1)], 0), path)
    print(f"SHEET {path}")
    return path


def flipbook(draw, path, grid=4, size=1024, samples=16, span=2.0):
    """Particle flipbook. draw(t) returns that frame's objects, with t going from 0 to 1.

    Use the square texture in a ParticleEmitter with FlipbookLayout Grid2x2, Grid4x4 or Grid8x8.
    span is how many studs wide each frame is, centered on the world origin.
    """
    scene = bpy.context.scene
    cell = size // grid
    cam_data = bpy.data.cameras.new("flip")
    cam_data.type, cam_data.ortho_scale = "ORTHO", span
    cam = bpy.data.objects.new("flip", cam_data)
    cam.location, cam.rotation_euler = (0, -50, 0), (math.radians(90), 0, 0)
    scene.collection.objects.link(cam)
    key = _light("flipkey", "SUN", (-4, -5, 8), (0, 0, 0), 3, (1, 1, 1), 0.3)
    scene.camera = cam
    scene.render.engine, scene.cycles.samples = "CYCLES", samples
    scene.render.resolution_x = scene.render.resolution_y = cell
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Standard"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    sheet = np.zeros((cell * grid, cell * grid, 4), dtype=np.float32)
    tmp = path + ".tmp.png"
    count = grid * grid
    for i in range(count):
        objects = draw(i / (count - 1))
        scene.render.filepath = tmp
        bpy.ops.render.render(write_still=True)
        row, col = divmod(i, grid)
        y = (grid - 1 - row) * cell
        sheet[y:y + cell, col * cell:(col + 1) * cell] = _pixels(tmp)
        for obj in objects:
            bpy.data.objects.remove(obj, do_unlink=True)
    os.remove(tmp)
    for obj in (cam, key):
        bpy.data.objects.remove(obj, do_unlink=True)
    _save(sheet, path)
    print(f"FLIPBOOK {path}: {count} frames, Grid{grid}x{grid}")
    return path


# seeing it in Studio without uploading ----------------------------------------

def _colors(obj):
    """For each material: a small version of its picture, or one plain color."""
    out = []
    for slot in obj.material_slots or [None]:
        look = np.array([[[0.64, 0.64, 0.65]]])
        shader = next((n for n in slot.material.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if slot and slot.material and slot.material.node_tree else None
        if shader:
            todo, seen, image = [shader.inputs["Base Color"]], 0, None
            while todo and seen < 40 and not image:
                link, seen = todo.pop(0), seen + 1
                for line in link.links:
                    if line.from_node.type == "TEX_IMAGE" and line.from_node.image:
                        image = line.from_node.image
                        break
                    todo += list(line.from_node.inputs)
            if image and image.size[0] and image.size[1]:
                wide, high = image.size
                px = np.empty(wide * high * 4, dtype=np.float32)
                image.pixels.foreach_get(px)
                px = px.reshape(high, wide, 4)[:, :, :3]
                step = max(1, math.ceil(max(wide, high) / 256))
                px = px[:high // step * step, :wide // step * step]
                look = px.reshape(px.shape[0] // step, step, px.shape[1] // step, step, 3).mean(axis=(1, 3)) if step > 1 else px
            elif not shader.inputs["Base Color"].links:
                c = np.array(shader.inputs["Base Color"].default_value[:3])
                look = np.where(c <= 0.0031308, c * 12.92, 1.055 * np.maximum(c, 0) ** (1 / 2.4) - 0.055)[None, None]
        out.append(look)
    return out


def _pack(obj):
    """One model as text: corners, sides and colors. Turned the same way as the real import."""
    mesh = obj.data
    mesh.calc_loop_triangles()
    looks, uv = _colors(obj), mesh.uv_layers.active
    turn = lambda v: (-v[0], v[2], v[1])
    spots = [turn(v.co) for v in mesh.vertices]
    low = [min(s[k] for s in spots) for k in range(3)]
    size = [max(max(s[k] for s in spots) - low[k], 1e-4) for k in range(3)]
    normals, colors, corners = {}, {}, []
    smooth = mesh.corner_normals
    for tri in mesh.loop_triangles:
        look = looks[min(tri.material_index, len(looks) - 1)]
        high, wide = look.shape[:2]
        for loop in tri.loops:
            u, v = uv.data[loop].uv if uv else (0, 0)
            c = look[min(int(v % 1 * high), high - 1), min(int(u % 1 * wide), wide - 1)]
            c = tuple(int(round(float(x) * 255)) & 252 for x in np.clip(c, 0, 1))
            n = tuple(int(round(x * 127)) for x in turn(smooth[loop].vector))
            corners += [mesh.loops[loop].vertex_index, normals.setdefault(n, len(normals)), colors.setdefault(c, len(colors))]
    if max(len(spots), len(normals), len(colors)) > 65535 or len(corners) // 9 > 20000:
        return None
    data = struct.pack("<4H6f", len(spots), len(normals), len(colors), len(corners) // 9, *low, *size)
    data += b"".join(struct.pack("<3H", *(int(round((s[k] - low[k]) / size[k] * 65535)) for k in range(3))) for s in spots)
    data += b"".join(struct.pack("<3b", *n) for n in normals) + b"".join(bytes(c) for c in colors) + struct.pack(f"<{len(corners)}H", *corners)
    return base64.b64encode(data).decode()


def preview(objects, folder, limit=150_000):
    """Scripts that put these models in Studio for a look, with no upload. They land in ServerStorage.Kit, where place.luau looks for them."""
    os.makedirs(folder, exist_ok=True)
    for old in os.listdir(folder):
        if re.fullmatch(r"preview_\d+\.luau", old):
            os.remove(os.path.join(folder, old))
    source = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "Preview.luau"), encoding="utf-8").read()
    groups, paths = [[]], []
    for obj in objects:
        text = _pack(obj)
        if not text or len(text) > 380_000 - len(source):
            print(f"PREVIEW skipped {obj.name}, it has too many sides")
            continue
        if groups[-1] and sum(len(t) for _, t in groups[-1]) + len(text) > limit:
            groups.append([])
        groups[-1].append((obj.name.split(".")[0], text))
    for i, group in enumerate(g for g in groups if g):
        path = os.path.join(folder, f"preview_{i + 1}.luau")
        with open(path, "w", encoding="utf-8") as f:
            f.write(source.replace("--[[MODELS]]", "\n".join(f'\t{{ "{n}", "{t}" }},' for n, t in group)))
        paths.append(path)
        print(f"PREVIEW {path}")
    return paths
