"""Puts the pictures a .glb file points at inside the file, so it keeps its colors wherever it goes."""
import json
import struct


def embed(data, find):
    """find(name) gives the picture's bytes, or None. Returns the file unchanged if there's nothing to do."""
    if data[:4] != b"glTF" or len(data) < 20:
        return data
    size = struct.unpack("<I", data[12:16])[0]
    tree, rest = json.loads(data[20:20 + size]), data[20 + size:]
    body = bytearray(rest[8:8 + struct.unpack("<I", rest[:4])[0]]) if len(rest) >= 8 else bytearray()
    changed = False
    for image in tree.get("images", []):
        uri = image.get("uri") or ""
        picture = find(uri) if uri and not uri.startswith("data:") else None
        if not picture:
            continue
        body += b"\0" * (-len(body) % 4)
        views = tree.setdefault("bufferViews", [])
        views.append({"buffer": 0, "byteOffset": len(body), "byteLength": len(picture)})
        body += picture
        image.pop("uri")
        image.update(bufferView=len(views) - 1, mimeType="image/jpeg" if picture[:2] == b"\xff\xd8" else "image/png")
        changed = True
    if not changed:
        return data
    body += b"\0" * (-len(body) % 4)
    tree.setdefault("buffers", [{}])[0]["byteLength"] = len(body)
    text = json.dumps(tree, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    return (b"glTF" + struct.pack("<II", 2, 12 + 8 + len(text) + 8 + len(body)) + struct.pack("<I", len(text)) + b"JSON" + text
            + struct.pack("<I", len(body)) + b"BIN\0" + bytes(body))
