"""Build matching low-poly Roblox models in Blender. Runs inside Blender 5.x.

1 Blender unit = 1 stud. Z is up. The front of a model faces -Y.
Every model is one mesh with one material and one small palette texture, so models
from the same palette always match and stay cheap in Roblox.
"""
import math
import os

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

ROBLOX_CAP = 20000
CELL = 64


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _rgb(hexcode):
    h = hexcode.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


class Palette:
    """Named hex colors. Each one becomes a dark-to-light strip in a shared texture."""

    def __init__(self, name, colors, depth=0.30):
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
            low = np.clip(base * (1 - depth) + np.array([-0.02, 0.0, 0.04]) * depth, 0, 1)
            high = np.clip(base + (1 - base) * depth * 0.35 + np.array([0.03, 0.01, -0.02]) * depth, 0, 1)
            strip = low * (1 - ramp) + high * ramp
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


class Model:
    """Add shapes, then call finish(). Every shape is a closed solid."""

    def __init__(self, name, palette):
        self.name, self.palette = name, palette
        self.bm = bmesh.new()
        self.layer = self.bm.loops.layers.uv.new("UVMap")

    # shapes -----------------------------------------------------------------

    def box(self, size, at=(0, 0, 0), color=None, rot=(0, 0, 0), bevel=0.06, taper=1.0, segments=1):
        """Block centered on `at`. taper scales the top face: 0.8 narrows it, 1.2 flares it."""
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1)
        for v in bm.verts:
            k = taper if v.co.z > 0 else 1
            v.co = Vector((v.co.x * size[0] * k, v.co.y * size[1] * k, v.co.z * size[2]))
        return self._add(bm, at, rot, color, min(bevel, min(size) * 0.45), segments)

    def cylinder(self, radius, height, at=(0, 0, 0), color=None, rot=(0, 0, 0), sides=16, top=None, bevel=0.05):
        """Cylinder or cone centered on `at`. top is the top radius."""
        bm = bmesh.new()
        top = radius if top is None else top
        bmesh.ops.create_cone(bm, cap_ends=True, segments=sides, radius1=radius, radius2=max(top, 0.001), depth=height)
        return self._add(bm, at, rot, color, min(bevel, height * 0.4, max(min(radius, top), 0) * 0.4), 1, 60)

    def ball(self, radius, at=(0, 0, 0), color=None, scale=(1, 1, 1), rot=(0, 0, 0), detail=2):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=detail, radius=radius)
        for v in bm.verts:
            v.co = Vector((v.co.x * scale[0], v.co.y * scale[1], v.co.z * scale[2]))
        return self._add(bm, at, rot, color, 0)

    def prism(self, points, depth, at=(0, 0, 0), color=None, rot=(0, 0, 0), bevel=0.05):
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
        return self._add(bm, at, rot, color, min(bevel, depth * 0.4), 1, 35)

    def lathe(self, profile, at=(0, 0, 0), color=None, rot=(0, 0, 0), sides=20):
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
        return self._add(bm, at, rot, color, 0)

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

    # -------------------------------------------------------------------------

    def _add(self, bm, at, rot, color, bevel, segments=1, angle=30):
        color = color or next(iter(self.palette.colors))
        if bevel > 0.001:
            bm.normal_update()
            edges = [e for e in bm.edges if len(e.link_faces) == 2
                     and e.calc_face_angle(0) > math.radians(angle)]
            bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=segments, profile=0.7,
                            affect="EDGES", clamp_overlap=True)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-4)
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
            for loop in new.loops:
                p = [(loop.vert.co[i] - lo[i]) / span[i] for i in range(3)]
                # Height picks the shade. A slight slant keeps every face's UVs from collapsing.
                shade = min(max(p[2] * 0.86 + (p[0] + p[1]) * 0.07, 0), 1)
                loop[self.layer].uv = self.palette.uv(color, (p[0] * 0.6 + p[1] * 0.4), shade)
        bm.free()
        return self

    def finish(self, budget=1500, sharp=40, keep_origin=False):
        """Make the object. Origin goes to the bottom center unless keep_origin is set."""
        if not keep_origin:
            vs = [v.co for v in self.bm.verts]
            mid = [(min(c[i] for c in vs) + max(c[i] for c in vs)) / 2 for i in range(2)]
            self.bm.transform(Matrix.Translation((-mid[0], -mid[1], -min(c.z for c in vs))))
        holes = sum(1 for e in self.bm.edges if len(e.link_faces) != 2)
        if holes:
            raise ValueError(f"{self.name} has {holes} open edges. Roblox needs closed meshes.")
        for f in self.bm.faces:
            f.smooth = True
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
        flag = "" if tris <= budget else f"  OVER BUDGET ({budget})"
        print(f"MODEL {self.name}: {tris} triangles, {size[0]} x {size[1]} x {size[2]} studs{flag}")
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


def bounds(objects):
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in objects for c in o.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    return lo, hi


def render(objects, path, view=(-0.7, -1.0, 0.55), res=(1280, 720), samples=48, zoom=1.0,
           background="#B7D3E6", floor="#AFC9DA", transparent=False):
    """Three-point lit render framed on `objects`. view is the direction toward the camera."""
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
    sky.inputs[1].default_value = 0.6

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
                       mid, 2.3, (1, 0.94, 0.85), 0.12))
    made.append(_light("rim", "SUN", mid - front * reach * 3 + right * reach * 2 + Vector((0, 0, reach * 2)),
                       mid, 1.2, (0.75, 0.87, 1), 0.2))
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
