"""Turns .glb, .gltf and .obj models into one clean .glb that keeps its colors in Roblox.

Roblox gives a mesh one picture. Many free models use plain colors instead, or a picture in a file beside them, and come in gray.
This puts every picture inside the file, paints plain colors into one small picture, and joins what shares it. Nothing to install.
"""
import array
import base64
import json
import math
import struct
import sys
import zlib
from urllib.parse import unquote

SIZES = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}
KINDS = {5120: "b", 5121: "B", 5122: "h", 5123: "H", 5125: "I", 5126: "f"}


def split(data):
    """A .glb as (its description, its numbers)."""
    if data[:4] != b"glTF" or len(data) < 20:
        raise ValueError("not a .glb")
    size = struct.unpack("<I", data[12:16])[0]
    rest = data[20 + size:]
    return json.loads(data[20:20 + size]), bytearray(rest[8:8 + struct.unpack("<I", rest[:4])[0]]) if len(rest) >= 8 else bytearray()


def join(tree, body):
    body = bytes(body) + b"\0" * (-len(body) % 4)
    if body:
        tree["buffers"] = [{"byteLength": len(body)}]
    text = json.dumps(tree, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    out = struct.pack("<I", len(text)) + b"JSON" + text + (struct.pack("<I", len(body)) + b"BIN\0" + body if body else b"")
    return b"glTF" + struct.pack("<II", 2, 12 + len(out)) + out


def add(tree, body, data, **more):
    """Puts bytes in and returns the number of their view."""
    body += b"\0" * (-len(body) % 4)
    views = tree.setdefault("bufferViews", [])
    views.append({"buffer": 0, "byteOffset": len(body), "byteLength": len(data), **more})
    body += data
    return len(views) - 1


def keep(tree, body, values, kind, shape, **more):
    data = array.array(KINDS[kind], values)
    if sys.byteorder == "big":
        data.byteswap()
    tree.setdefault("accessors", []).append({"bufferView": add(tree, body, data.tobytes()), "componentType": kind, "count": len(data) // SIZES[shape], "type": shape, **more})
    return len(tree["accessors"]) - 1


def values(tree, body, number):
    """Every number of an accessor, in one flat list."""
    a = tree["accessors"][number]
    wide, kind = SIZES[a["type"]], KINDS[a["componentType"]]
    if "bufferView" not in a or "sparse" in a:
        raise ValueError("packed in a way this can't read")
    view = tree["bufferViews"][a["bufferView"]]
    start, item = view.get("byteOffset", 0) + a.get("byteOffset", 0), struct.calcsize(kind) * wide
    step = view.get("byteStride") or item
    out = array.array(kind)
    if step == item:
        out.frombytes(bytes(body[start:start + item * a["count"]]))
    else:
        for i in range(a["count"]):
            out.frombytes(bytes(body[start + i * step:start + i * step + item]))
    if sys.byteorder == "big":
        out.byteswap()
    if a.get("normalized") and kind != "f":
        top = {"b": 127, "B": 255, "h": 32767, "H": 65535}[kind]
        return [max(v / top, -1) for v in out]
    return out


def png(wide, high, rows):
    part = lambda name, data: struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name + data))
    raw = b"".join(b"\0" + row for row in rows)
    return b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", wide, high, 8, 2, 0, 0, 0)) + part(b"IDAT", zlib.compress(raw, 9)) + part(b"IEND", b"")


def embed(data, find):
    """find(name) gives a picture's bytes, or None. Returns the same bytes back if there's nothing to do."""
    if data[:4] != b"glTF":
        return data
    tree, body = split(data)
    return join(tree, body) if bring_in(tree, body, find) else data


def bring_in(tree, body, find):
    changed = False
    for image in tree.get("images", []):
        uri = image.get("uri") or ""
        if not uri:
            continue
        picture = base64.b64decode(uri.split(",", 1)[1]) if uri.startswith("data:") else find(unquote(uri))
        if not picture:
            continue
        image.pop("uri")
        image.update(bufferView=add(tree, body, picture), mimeType="image/jpeg" if picture[:2] == b"\xff\xd8" else "image/png")
        changed = True
    return changed


def from_gltf(text, find):
    tree, body, starts = json.loads(text), bytearray(), []
    for one in tree.get("buffers", []):
        uri = one.get("uri") or ""
        data = base64.b64decode(uri.split(",", 1)[1]) if uri.startswith("data:") else find(unquote(uri))
        if data is None:
            raise ValueError(f"{uri} is missing")
        body += b"\0" * (-len(body) % 4)
        starts.append(len(body))
        body += data
    for view in tree.get("bufferViews", []):
        view["byteOffset"] = view.get("byteOffset", 0) + starts[view.get("buffer", 0)]
        view["buffer"] = 0
    bring_in(tree, body, find)
    return tree, body


def light(v):
    """A color as Blender and glTF count it, as a byte for a picture."""
    v = min(max(v, 0), 1)
    return round(255 * (v * 12.92 if v <= .0031308 else 1.055 * v ** (1 / 2.4) - .055))


def paint(tree, body, as_is=False):
    """Plain colors become dots in one small picture, and pieces that share it get joined.

    as_is: some old exporters already saved colors the way a picture does."""
    skins, mats, colors = bool(tree.get("skins")), tree.get("materials", []), []

    def plain(p):
        if p.get("mode", 4) != 4 or p.get("targets") or p.get("extensions") or "POSITION" not in p["attributes"]:
            return None
        look = mats[p["material"]] if "material" in p else {}
        rough = look.get("pbrMetallicRoughness", {})
        if "baseColorTexture" in rough or look.get("extensions", {}).get("KHR_materials_pbrSpecularGlossiness"):
            return None
        return tuple(round(c * 255) if as_is else light(c) for c in rough.get("baseColorFactor", [1, 1, 1, 1])[:3])
    for mesh in tree.get("meshes", []):
        for p in mesh["primitives"]:
            c = plain(p)
            if c and c not in colors:
                colors.append(c)
    if not colors:
        return False
    side = max(math.ceil(math.sqrt(len(colors))), 1)
    cell = max(64 // side, 4)
    grid = [[colors[min(y * side + x, len(colors) - 1)] for x in range(side)] for y in range(side)]
    rows = [b"".join(bytes(c) * cell for c in row) for row in grid for _ in range(cell)]
    tree.setdefault("images", []).append({"bufferView": add(tree, body, png(side * cell, side * cell, rows)), "mimeType": "image/png", "name": "Colors"})
    tree.setdefault("samplers", []).append({"magFilter": 9728, "minFilter": 9728})
    tree.setdefault("textures", []).append({"source": len(tree["images"]) - 1, "sampler": len(tree["samplers"]) - 1})
    tree.setdefault("materials", []).append({"name": "Colors", "pbrMetallicRoughness": {"baseColorTexture": {"index": len(tree["textures"]) - 1}, "metallicFactor": 0, "roughnessFactor": .85}})
    new = len(tree["materials"]) - 1
    for mesh in tree["meshes"]:
        mine = [(p, plain(p)) for p in mesh["primitives"]]
        rest = [p for p, c in mine if c is None]
        mine = [(p, c) for p, c in mine if c is not None]
        if not mine:
            continue
        spot = lambda c: ((colors.index(c) % side + .5) / side, (colors.index(c) // side + .5) / side)
        try:
            if skins or len(mine) == 1:
                raise ValueError
            pos, nor, uv, tri = array.array("f"), array.array("f"), array.array("f"), array.array("I")
            for p, c in mine:
                at, start = p["attributes"], len(pos) // 3
                here = values(tree, body, at["POSITION"])
                pos.extend(here)
                nor.extend(values(tree, body, at["NORMAL"]))
                uv.extend(spot(c) * (len(here) // 3))
                tri.extend(start + i for i in (values(tree, body, p["indices"]) if "indices" in p else range(len(here) // 3)))
            one = {"attributes": {"POSITION": keep(tree, body, pos, 5126, "VEC3", min=[min(pos[i::3]) for i in range(3)], max=[max(pos[i::3]) for i in range(3)]),
                                  "NORMAL": keep(tree, body, nor, 5126, "VEC3"), "TEXCOORD_0": keep(tree, body, uv, 5126, "VEC2")},
                   "indices": keep(tree, body, tri, 5125, "SCALAR"), "material": new}
            mesh["primitives"] = [*rest, one]
        except (ValueError, KeyError):
            for p, c in mine:
                count = tree["accessors"][p["attributes"]["POSITION"]]["count"]
                p["attributes"]["TEXCOORD_0"] = keep(tree, body, spot(c) * count, 5126, "VEC2")
                p["attributes"].pop("COLOR_0", None)
                p["material"] = new
    return True


def from_obj(text, find):
    """One mesh from an .obj and its .mtl."""
    spots, norms, uvs, looks, now, groups = [], [], [], {}, None, {}
    for line in text.splitlines():
        w = line.split()
        if not w:
            continue
        if w[0] == "v":
            spots.append(tuple(map(float, w[1:4])))
        elif w[0] == "vn":
            norms.append(tuple(map(float, w[1:4])))
        elif w[0] == "vt":
            uvs.append((float(w[1]), 1 - float(w[2])))
        elif w[0] == "usemtl":
            now = line.split(None, 1)[1].strip()
        elif w[0] == "mtllib":
            data, mat = find(line.split(None, 1)[1].strip()), None
            for row in (data or b"").decode("utf-8", "replace").splitlines():
                k = row.split()
                if k and k[0] == "newmtl":
                    mat = looks.setdefault(row.split(None, 1)[1].strip(), {})
                elif k and mat is not None and k[0] == "Kd":
                    mat["color"] = list(map(float, k[1:4]))
                elif k and mat is not None and k[0] == "map_Kd":
                    mat["picture"] = find(row.split(None, 1)[1].strip().replace("\\", "/").rsplit("/", 1)[-1])
        elif w[0] == "f":
            face = []
            for corner in w[1:]:
                a = (corner.split("/") + ["", ""])[:3]
                face.append(tuple((int(v) - 1 if int(v) > 0 else int(v) + n) if v else None for v, n in zip(a, (len(spots), len(uvs), len(norms)))))
            groups.setdefault(now, []).extend((face[0], face[i], face[i + 1]) for i in range(1, len(face) - 1))
    tree, body = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0}], "meshes": [{"primitives": []}], "materials": []}, bytearray()
    for name, faces in groups.items():
        look, known, pos, nor, uv, tri = looks.get(name) or {}, {}, [], [], [], []
        for face in faces:
            flat = None
            for v, t, n in face:
                if n is None and flat is None:
                    a, b, c = (spots[x[0]] for x in face)
                    u, w = [b[i] - a[i] for i in range(3)], [c[i] - a[i] for i in range(3)]
                    flat = (u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0])
                    size = math.sqrt(sum(x * x for x in flat)) or 1
                    flat = tuple(x / size for x in flat)
                way = norms[n] if n is not None else flat
                key = (v, t, way)
                if key not in known:
                    known[key] = len(pos) // 3
                    pos += spots[v]
                    nor += way
                    uv += uvs[t] if t is not None else (0, 0)
                tri.append(known[key])
        if not tri:
            continue
        rough = {"baseColorFactor": [*look.get("color", [.8, .8, .8]), 1], "metallicFactor": 0, "roughnessFactor": .85}
        if look.get("picture"):
            tree.setdefault("images", []).append({"bufferView": add(tree, body, look["picture"]), "mimeType": "image/jpeg" if look["picture"][:2] == b"\xff\xd8" else "image/png"})
            tree.setdefault("textures", []).append({"source": len(tree["images"]) - 1})
            rough.update(baseColorTexture={"index": len(tree["textures"]) - 1}, baseColorFactor=[1, 1, 1, 1])
        tree["materials"].append({"name": str(name), "pbrMetallicRoughness": rough})
        tree["meshes"][0]["primitives"].append({"attributes": {"POSITION": keep(tree, body, pos, 5126, "VEC3", min=[min(pos[i::3]) for i in range(3)], max=[max(pos[i::3]) for i in range(3)]),
                                                               "NORMAL": keep(tree, body, nor, 5126, "VEC3"), "TEXCOORD_0": keep(tree, body, uv, 5126, "VEC2")},
                                                "indices": keep(tree, body, tri, 5125, "SCALAR"), "material": len(tree["materials"]) - 1})
    if not tree["meshes"][0]["primitives"]:
        raise ValueError("no faces in it")
    return tree, body


def tidy(tree, body):
    """Leaves out numbers nothing uses anymore."""
    used = {i["bufferView"] for i in tree.get("images", []) if "bufferView" in i}
    spots = set()
    for mesh in tree.get("meshes", []):
        for p in mesh["primitives"]:
            spots |= {*p["attributes"].values(), *([p["indices"]] if "indices" in p else []), *(v for t in p.get("targets", []) for v in t.values())}
    spots |= {s["inverseBindMatrices"] for s in tree.get("skins", []) if "inverseBindMatrices" in s}
    spots |= {v for a in tree.get("animations", []) for s in a["samplers"] for v in (s["input"], s["output"])}
    for i, a in enumerate(tree.get("accessors", [])):
        if i in spots or "sparse" in a:
            used |= {a["bufferView"]} if "bufferView" in a else set()
            used |= {a["sparse"][k]["bufferView"] for k in ("indices", "values")} if "sparse" in a else set()
    new = bytearray()
    for i, view in enumerate(tree.get("bufferViews", [])):
        start, size = view.get("byteOffset", 0), view["byteLength"]
        new += b"\0" * (-len(new) % 4)
        if i in used:
            view["byteOffset"] = len(new)
            new += body[start:start + size]
        else:  # keeps its number, so nothing else has to move
            view.update(byteOffset=0, byteLength=min(size, 4))
            view.pop("byteStride", None)
    for i, a in enumerate(tree.get("accessors", [])):
        if i not in spots and "sparse" not in a:
            a.update(count=1, componentType=5121, type="SCALAR", byteOffset=0)
            for k in ("min", "max", "normalized"):
                a.pop(k, None)
    return new


def slim(data):
    """Keeps the color pictures and drops bump, shine and the rest. They're most of the size, and phones can't spare it."""
    tree, body = split(data)
    for m in tree.get("materials", []):
        for k in ("normalTexture", "occlusionTexture", "emissiveTexture"):
            m.pop(k, None)
        m.get("pbrMetallicRoughness", {}).pop("metallicRoughnessTexture", None)
        m.pop("extensions", None)
    used = {m["pbrMetallicRoughness"]["baseColorTexture"]["index"] for m in tree.get("materials", []) if "baseColorTexture" in m.get("pbrMetallicRoughness", {})}
    images = {tree["textures"][t].get("source") for t in used}
    for i, image in enumerate(tree.get("images", [])):
        if i not in images and "bufferView" in image:  # a dot instead, so the numbers stay right
            image.update(bufferView=add(tree, body, png(1, 1, [b"\x80\x80\x80"])), mimeType="image/png")
    return join(tree, tidy(tree, body))


def clean(name, data, find, as_is=False):
    """Any of the three kinds as a finished .glb."""
    low = name.lower()
    if low.endswith(".obj"):
        tree, body = from_obj(data.decode("utf-8", "replace"), find)
    elif low.endswith(".gltf"):
        tree, body = from_gltf(data, find)
    else:
        tree, body = split(data)
        bring_in(tree, body, find)
    if paint(tree, body, as_is):
        body = tidy(tree, body)
    return join(tree, body)


def measure(data):
    """(wide, deep, tall) in the file's own units, and triangles."""
    tree, _ = split(data)
    low, high, tris = [1e30] * 3, [-1e30] * 3, 0

    def times(a, b):
        return [sum(a[k * 4 + r] * b[c * 4 + k] for k in range(4)) for c in range(4) for r in range(4)]

    def visit(number, above):
        nonlocal tris
        n = tree["nodes"][number]
        if "matrix" in n:
            here = n["matrix"]
        else:
            x, y, z, w = n.get("rotation", [0, 0, 0, 1])
            s, t = n.get("scale", [1, 1, 1]), n.get("translation", [0, 0, 0])
            here = [(1 - 2 * (y * y + z * z)) * s[0], 2 * (x * y + z * w) * s[0], 2 * (x * z - y * w) * s[0], 0, 2 * (x * y - z * w) * s[1], (1 - 2 * (x * x + z * z)) * s[1], 2 * (y * z + x * w) * s[1], 0,
                    2 * (x * z + y * w) * s[2], 2 * (y * z - x * w) * s[2], (1 - 2 * (x * x + y * y)) * s[2], 0, *t, 1]
        m = times(above, here)
        if "mesh" in n:
            for p in tree["meshes"][n["mesh"]]["primitives"]:
                a = tree["accessors"][p["attributes"]["POSITION"]]
                tris += (tree["accessors"][p["indices"]]["count"] if "indices" in p else a["count"]) // 3
                for i in range(8):
                    c = [a["max" if i >> k & 1 else "min"][k] for k in range(3)]
                    for k in range(3):
                        v = sum(m[j * 4 + k] * c[j] for j in range(3)) + m[12 + k]
                        low[k], high[k] = min(low[k], v), max(high[k], v)
        for kid in n.get("children", []):
            visit(kid, m)
    for root in tree["scenes"][tree.get("scene", 0)]["nodes"]:
        visit(root, [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1])
    size = [high[k] - low[k] for k in range(3)]
    return (size[0], size[2], size[1]), tris
