"""Makes real art for menus, in the style of the game. Runs inside Blender 5.x.

  python tools/blender.py blender/uikit.py kit games/diner/ui --style studs --accent "#ff7a2f"
      ui.png        every button, window, slot and bar on one picture, so there's only one upload
      Theme.luau    a module that builds menus out of it: Theme.Button, Window, Slot, Bar, Badge, Toast
      ui_look.png   what it all looks like put together

  python tools/blender.py blender/uikit.py icon library/diner/Burger.fbx library/diner/Coin.fbx --out games/diner/ui/icons
      an icon of each model, tilted, lit, with an outline, on a see-through background

  python tools/blender.py blender/uikit.py screen games/diner/board/hud.json
      a picture of a whole screen before anybody builds it. The file looks like this, in pixels on a 1280 by 720 screen:
      {"style": "studs", "accent": "#ff7a2f", "back": "games/diner/board/room_player.png", "items": [
        {"part": "button_green", "at": [20, 240], "size": [150, 62], "text": "SHOP", "icon": "games/diner/ui/icons/Coin.png", "badge": "3"},
        {"part": "slot", "at": [500, 640], "size": [64, 64]}, {"text": "$12.5K", "at": [24, 640], "high": 44, "color": "#6dff5c"}]}

  python tools/blender.py blender/uikit.py cut drawing.png --key "#ff00ff"      cuts a flat background away

Styles: studs, cartoon, low-poly, realistic, painted, anime, voxel, cozy, old-roblox.
"""
import argparse
import json
import math
import os
import sys

import bpy
import blf
import imbuf
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import rbx  # noqa: E402

# corner, outline, lip, how see-through, what's special, letters: (file here, font in Roblox, weight, slanted, outline)
STYLE = {
    "studs": dict(round=20, line=5, lip=11, skew=0, look="shine", font=("Fredoka", "FredokaOne", "Bold", False, 3.0), panel="#2b3350"),
    "cartoon": dict(round=38, line=6, lip=9, skew=0, look="shine", font=("Fredoka", "FredokaOne", "Bold", False, 3.5), panel="#fff3dc"),
    "low-poly": dict(round=8, line=0, lip=0, skew=0, look="facet", font=("MontserratPlain", "Montserrat", "Bold", False, 0), panel="#28343f"),
    "realistic": dict(round=5, line=0, lip=0, skew=0, look="glass", font=("MontserratPlain", "BuilderSans", "Medium", False, 0), panel="#0d1013"),
    "painted": dict(round=16, line=6, lip=9, skew=0, look="wood", font=("Fredoka", "Merriweather", "Heavy", False, 2.5), panel="#e9d3a4"),
    "anime": dict(round=0, line=4, lip=0, skew=0.26, look="cut", font=("Montserrat", "Montserrat", "Heavy", True, 2.5), panel="#12131a"),
    "voxel": dict(round=0, line=8, lip=8, skew=0, look="pixel", font=("Pixel", "PressStart2P", "Regular", False, 0), panel="#3b3f4d"),
    "cozy": dict(round=34, line=0, lip=6, skew=0, look="paper", font=("Fredoka", "Nunito", "ExtraBold", False, 0), panel="#fbf1df"),
    "old-roblox": dict(round=0, line=3, lip=0, skew=0, look="old", font=("MontserratPlain", "Arimo", "Bold", False, 0), panel="#20242a"),
}
COLORS = {"green": "#3ecf4a", "blue": "#35a4ff", "red": "#ff4b4b", "purple": "#a35bff", "orange": "#ff9d2e", "gray": "#8d95a6"}
SOFT = {"green": "#8fae7c", "blue": "#86a9b8", "red": "#cf7466", "purple": "#a58bb5", "orange": "#dd9a5b", "gray": "#b5a999"}
CLASSIC = {"green": "#4b974b", "blue": "#0d69ac", "red": "#c4281c", "purple": "#6b327c", "orange": "#da8541", "gray": "#a3a2a5"}


def col(code):
    return rbx._rgb(code).astype(np.float32)


def lift(c, k):
    """Lighter and warmer above 0, darker and cooler below."""
    c = np.asarray(c, np.float32)
    return np.clip(c + (1 - c) * k * np.array([1, .96, .86]), 0, 1) if k > 0 else np.clip(c * (1 + k) * np.array([.96, .97, 1.06]), 0, 1)


def edge(w, h, r, skew=0.0, box=None):
    """How far each pixel is from the edge of a rounded shape. Below 0 is inside. Rows go up."""
    x0, y0, x1, y1 = box or (0, 0, w, h)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32) + 0.5
    cx, cy, hw, hh = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
    x = x - cx - (y - cy) * skew
    hw = hw - abs(skew) * hh
    r = min(r, hw, hh)
    qx, qy = np.abs(x) - hw + r, np.abs(y - cy) - hh + r
    d = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r
    return d / math.sqrt(1 + skew * skew)


def over(base, color, alpha):
    a = np.clip(alpha, 0, 1)[..., None]
    c = np.broadcast_to(np.asarray(color, np.float32), base.shape[:2] + (3,))
    out = a + base[..., 3:] * (1 - a)
    base[..., :3] = np.where(out > 1e-5, (c * a + base[..., :3] * base[..., 3:] * (1 - a)) / np.maximum(out, 1e-5), c)
    base[..., 3:] = out
    return base


def ink(d, soft=0.75):
    return np.clip(0.5 - d / (soft * 2), 0, 1)


def grain(w, h, seed, nx, ny):
    dice = np.random.default_rng(seed)
    g = dice.random((ny + 1, nx + 1)).astype(np.float32)
    x, y = np.linspace(0, nx - 1e-3, w), np.linspace(0, ny - 1e-3, h)
    ix, iy = x.astype(int), y.astype(int)
    fx, fy = x - ix, (y - iy)[:, None]
    return (g[iy][:, ix] * (1 - fx) + g[iy][:, ix + 1] * fx) * (1 - fy) + (g[iy + 1][:, ix] * (1 - fx) + g[iy + 1][:, ix + 1] * fx) * fy


def plate(style, w, h, code, kind="button"):
    """One piece of menu: a button, a window, a slot."""
    s, look = STYLE[style], STYLE[style]["look"]
    if look == "pixel":  # drawn small, blown up in whole pixels
        k = 8
        a, b = h // k, w // k
        out, c = np.zeros((a, b, 4), np.float32), col(code)
        y, x = np.mgrid[0:a, 0:b]
        near = np.minimum(np.minimum(x, b - 1 - x), np.minimum(y, a - 1 - y))
        corner = (np.minimum(x, b - 1 - x) + np.minimum(y, a - 1 - y)) < 1
        out[~corner] = (*lift(c, -.72), 1)
        out[near >= 1] = (*c, 1)
        out[(near == 1) & (y >= a - 2)] = (*lift(c, .45), 1)
        out[(near == 1) & (x == 1)] = (*lift(c, .25), 1)
        out[(near >= 1) & (y == 1)] = (*lift(c, -.4), 1)
        out[(near == 1) & (x == b - 2)] = (*lift(c, -.25), 1)
        return np.repeat(np.repeat(out, k, 0), k, 1)
    out, c, r, line, lip, skew = np.zeros((h, w, 4), np.float32), col(code), s["round"], s["line"], s["lip"], s["skew"]
    big = kind == "panel"
    if big:
        r, skew, lip = r * 1.25, 0, lip * .8
    if kind == "slot":
        r, skew = r * .8, 0
    pad = 3
    y = np.mgrid[0:h, 0:w][0].astype(np.float32) / h
    full = (pad, pad, w - pad, h - pad)
    whole = edge(w, h, r, skew, full)
    if look == "glass":
        over(out, lift(c, -.55) if not big else c, ink(whole) * (.62 if kind == "slot" else .8))
        over(out, lift(c, .12), ink(whole) * np.clip(y - .55, 0, 1) * .35)
        over(out, (1, 1, 1), ink(np.abs(whole + 1.2) - .7) * (.18 + .3 * y))
        if kind == "button":
            over(out, c, ink(edge(w, h, 0, 0, (pad, pad, pad + 5, h - pad))) * ink(whole))
        return out
    if look == "old":
        over(out, c if kind != "slot" else (0, 0, 0), ink(whole) * (.95 if kind == "button" else .62))
        over(out, lift(c, .35) if kind == "button" else (.75, .75, .75), ink(np.abs(whole + line / 2) - line / 2))
        return out
    if look == "facet":
        over(out, c, ink(whole) * (1 if not kind == "slot" else .85))
        return out
    if look == "paper":
        for k in range(8):
            over(out, (.35, .22, .12), ink(edge(w, h, r + 2, 0, (pad + 3, pad, w - pad - 3, h - pad - 8)) - 6 + k * 2, 3) * .05)
        face = edge(w, h, r, 0, (pad + 3, pad + 7, w - pad - 3, h - pad))
        over(out, lift(c, -.18), ink(edge(w, h, r, 0, (pad + 3, pad + 7 - lip, w - pad - 3, h - pad - lip))))
        over(out, c, ink(face))
        over(out, (1, 1, 1), ink(np.abs(face + 2.4) - 1.1) * .5 * y)
        return out
    dark = lift(c, -.74) if look != "cut" else np.array([.03, .03, .05])
    if big:
        dark = lift(c, -.6) if np.mean(c) < .5 else col("#5b3a22")
    over(out, dark, ink(whole))
    inner = edge(w, h, max(r - line, 0), skew, (pad + line, pad + line, w - pad - line, h - pad - line))
    over(out, lift(c, -.36), ink(inner))
    face = edge(w, h, max(r - line, 0), skew, (pad + line, pad + line + lip, w - pad - line, h - pad - line))
    t = np.clip((y - .1) / .85, 0, 1)[..., None]
    over(out, lift(c, -.06) * (1 - t) + lift(c, .3 if not big else .08) * t, ink(face))
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    if look == "cut" and kind == "button":
        over(out, (1, 1, 1), ink(face) * ink(-(xx - (yy - h / 2) * -skew - w * .8)) * ink(xx - (yy - h / 2) * -skew - w * .86) * .35)
    if look in ("studs", "shine") and not big:
        gloss = edge(w, h, r, skew, (pad + line + 7, h * .56, w - pad - line - 7, h - pad - line - 5))
        over(out, (1, 1, 1), ink(gloss, 1.2) * (.3 if look == "shine" else .2) * np.clip((y - .5) * 2.4, 0, 1))
    rim = np.abs(face + 3.2) - 1.3
    over(out, (1, 1, 1), ink(rim) * ink(face) * (.2 + .65 * y) * (.9 if not big else .5))
    return out


def pattern(style, w=128, h=128):
    """The layer that repeats instead of stretching: studs or wood. None for the other styles."""
    out = np.zeros((h, w, 4), np.float32)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32) + .5
    if style == "studs":
        k = 32
        d = np.hypot((xx % k) - k / 2, (yy % k) - k / 2) - 9.5
        over(out, (0, 0, 0), ink(np.abs(d) - 1.1) * np.clip(-((yy % k) - k / 2) / 9, 0, 1) * .3)
        over(out, (1, 1, 1), ink(d) * .13)
        return over(out, (1, 1, 1), ink(np.abs(d + 1) - .8) * np.clip(((yy % k) - k / 2) / 9, 0, 1) * .3)
    if style == "painted":
        dice = np.random.default_rng(5)
        rows = dice.random(h).astype(np.float32)
        rows = (rows + np.roll(rows, 1) + np.roll(rows, 2)) / 3
        wave = (np.sin(xx / w * 2 * math.pi * 2 + yy * .3) * 2.2).astype(int)
        v = rows[(yy.astype(int) + wave) % h]
        over(out, (.24, .13, .05), np.clip(v - .55, 0, 1) * 1.5)
        return over(out, (1, .95, .8), np.clip(.4 - v, 0, 1) * .9)
    return None


def dress(px, style, big, tile={}):
    """Puts that layer on a finished piece, at its real size."""
    h, w = px.shape[:2]
    inside = np.minimum.reduce([np.roll(px[..., 3], k, a) for k in (-7, 7) for a in (0, 1)]) * (px[..., 3] > .9)
    inside[:8], inside[-8:], inside[:, :8], inside[:, -8:] = 0, 0, 0, 0
    if style == "low-poly":
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        t = (xx / w + (1 - yy / h)) / 2
        shade = np.where(t < .42, 1.1, np.where(t < .7, 1.0, .88))[..., None]
        px[..., :3] = np.clip(px[..., :3] * shade, 0, 1)
        return px
    if style not in tile:
        tile[style] = pattern(style)
    t = tile[style]
    if t is None:
        return px
    k = .6 if not big else .8
    ys, xs = (np.arange(h)[::-1] / k).astype(int) % t.shape[0], (np.arange(w) / k).astype(int) % t.shape[1]
    layer = t[::-1][ys][:, xs]
    keep = px[..., 3:].copy()
    over(px, layer[..., :3], layer[..., 3] * inside * (.45 if big else 1))
    px[..., 3:] = keep
    return px


def symbol(out, what, code):
    h, w = out.shape[:2]
    y, x = np.mgrid[0:h, 0:w].astype(np.float32) + .5
    x, y = x - w / 2, y - h / 2 - 3
    if what == "x":
        d = np.minimum(np.maximum(np.abs(x + y) / 1.414 - 7.5, np.abs(x - y) / 1.414 - 27), np.maximum(np.abs(x - y) / 1.414 - 7.5, np.abs(x + y) / 1.414 - 27))
    else:
        d = np.where(True, np.minimum(np.maximum(np.abs(x) - 7, np.abs(y) - 26), np.maximum(np.abs(y) - 7, np.abs(x) - 26)), 0)
    over(out, lift(col(code), -.7), ink(d - 4))
    return over(out, (1, 1, 1), ink(d))


def pieces(style, accent):
    pal = {**(SOFT if style in ("cozy", "painted") else CLASSIC if style == "old-roblox" else COLORS)}
    s, panel = STYLE[style], STYLE[style]["panel"]
    out = {f"button_{n}": plate(style, 256, 128, c) for n, c in pal.items()}
    out["button_accent"] = plate(style, 256, 128, accent)
    out["header"] = plate(style, 256, 128, accent)
    out["panel"] = plate(style, 256, 256, panel, "panel")
    out["slot"] = plate(style, 128, 128, panel if np.mean(col(panel)) < .5 else "#d9c3a0", "slot")
    out["slot_on"] = plate(style, 128, 128, accent, "slot")
    out["close"] = symbol(plate(style, 128, 128, pal["red"], "slot"), "x", pal["red"])
    out["plus"] = symbol(plate(style, 128, 128, pal["green"], "slot"), "plus", pal["green"])
    out["badge"] = plate(style, 128, 128, pal["red"], "slot") if style in ("voxel", "old-roblox", "anime") else over(over(np.zeros((128, 128, 4), np.float32), lift(col(pal["red"]), -.65), ink(edge(128, 128, 64, 0, (8, 8, 120, 120)))), col(pal["red"]), ink(edge(128, 128, 64, 0, (14, 14, 114, 114))))
    out["bar"] = plate(style, 256, 64, panel if np.mean(col(panel)) < .5 else "#b79a72", "slot")
    out["fill"] = plate(style, 256, 64, accent, "slot")
    return out


WHOLE = ("close", "plus", "badge")  # these get bigger and smaller in one piece


def cuts(style, w, h):
    """Which part stretches: left, bottom, right, top, counted from the top left like Roblox does."""
    side = min(int(max(STYLE[style]["round"] * 1.25, 12) + STYLE[style]["line"] + STYLE[style]["lip"] + 8), w // 2 - 4, h // 2 - 4)
    slant = int(STYLE[style]["skew"] * h / 2) if w >= 256 and h == 128 else 0
    side_x = min(side + slant, w // 2 - 4)
    return (side_x, side, w - side_x, h - side)


def pack(parts, size=1024):
    sheet, where, x, y, row = np.zeros((size, size, 4), np.float32), {}, 0, 0, 0
    for name, px in sorted(parts.items(), key=lambda p: (-p[1].shape[0], -p[1].shape[1], p[0])):
        h, w = px.shape[:2]
        if x + w + 4 > size:
            x, y, row = 0, y + row + 4, 0
        sheet[size - y - h:size - y, x:x + w] = px
        where[name] = (x, y, w, h)
        x, row = x + w + 4, max(row, h)
    return sheet, where


# letters ------------------------------------------------------------------------

FACE = {}


def words(text, high, code, style, outline=True):
    """Letters as a picture, with the outline this style uses."""
    file, _, _, _, line = STYLE[style]["font"]
    if file not in FACE:
        FACE[file] = blf.load(os.path.join(HERE, "fonts", file + ".ttf"))
    font, big = FACE[file], high * 1.0 if file != "Pixel" else high * .72
    blf.size(font, big)
    tw, _ = blf.dimensions(font, text)
    m = int(high * .3) + 6
    w, h = int(tw) + m * 2, int(high * 1.5) + m * 2
    buf = imbuf.new((w, h))
    with blf.bind_imbuf(font, buf):
        blf.position(font, m, m + high * .32, 0)
        blf.color(font, 1, 1, 1, 1)
        blf.draw_buffer(font, text)
    tmp = os.path.join(bpy.app.tempdir or "/tmp", "letters.png")
    imbuf.write(buf, filepath=tmp)
    px = rbx._pixels(tmp)
    os.remove(tmp)
    mask = px[..., 3] if px[..., 3].min() < .5 else px[..., 0]
    out, c = np.zeros((h, w, 4), np.float32), col(code)
    if outline and line:
        r = max(line * high / 34, 1.5)
        fat = np.zeros_like(mask)
        for k in range(20):
            a = k / 20 * 2 * math.pi
            fat = np.maximum(fat, np.roll(mask, (round(math.sin(a) * r), round(math.cos(a) * r)), (0, 1)))
        edge_c = lift(c, -.8) if np.mean(c) < .93 else np.array([.07, .07, .13])
        over(out, edge_c, np.roll(fat, -max(round(r * .9), 1), 0))
        over(out, edge_c, fat)
    y = np.mgrid[0:h, 0:w][0].astype(np.float32) / h
    over(out, c, mask)
    if line:
        over(out, lift(c, -.18), mask * np.clip(.55 - y, 0, 1) * 1.2)
    return out, tw


def stretch(px, w, h, cut):
    """9-slice, the way Roblox does it: corners stay, the middle stretches."""
    H, W = px.shape[:2]
    left, top, right, bottom = cut
    k = min(1, w / (left + W - right + 2), h / (top + H - bottom + 2))
    l, r, t, b = left * k, (W - right) * k, top * k, (H - bottom) * k
    def line(n, a, z, size, lo, hi):
        i = np.arange(n) + .5
        return np.where(i < a, i / k, np.where(i > n - z, size - (n - i) / k, lo + (i - a) / max(n - a - z, 1e-3) * (hi - lo)))
    xs = line(w, l, r, W, left, right)
    ys = line(h, b, t, H, H - bottom, H - top)
    return sample(px, xs, ys)


def sample(px, xs, ys):
    H, W = px.shape[:2]
    p = px.copy()
    p[..., :3] *= p[..., 3:]
    x, y = np.clip(xs - .5, 0, W - 1.001), np.clip(ys - .5, 0, H - 1.001)
    ix, iy = x.astype(int), y.astype(int)
    fx, fy = (x - ix)[None, :, None], (y - iy)[:, None, None]
    out = (p[iy][:, ix] * (1 - fx) + p[iy][:, ix + 1] * fx) * (1 - fy) + (p[iy + 1][:, ix] * (1 - fx) + p[iy + 1][:, ix + 1] * fx) * fy
    out[..., :3] = np.where(out[..., 3:] > 1e-4, out[..., :3] / np.maximum(out[..., 3:], 1e-4), 0)
    return out


def shrink(px, w, h):
    """Smaller without jagged edges."""
    H, W = px.shape[:2]
    n = max(int(min(W / w, H / h)), 1)
    if n > 1:
        a = px[:H // n * n, :W // n * n].copy()
        a[..., :3] *= a[..., 3:]
        a = a.reshape(H // n, n, W // n, n, 4).mean((1, 3))
        a[..., :3] = np.where(a[..., 3:] > 1e-4, a[..., :3] / np.maximum(a[..., 3:], 1e-4), 0)
        px, (H, W) = a, a.shape[:2]
    return sample(px, (np.arange(w) + .5) * W / w, (np.arange(h) + .5) * H / h)


def put(canvas, px, x, y, turn=0):
    """x, y is the top left corner, counted from the top."""
    H, W = canvas.shape[:2]
    h, w = px.shape[:2]
    if turn:
        a = math.radians(turn)
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32) - np.array([h / 2, w / 2], np.float32)[:, None, None]
        sx, sy = np.cos(a) * xx + np.sin(a) * yy + w / 2, -np.sin(a) * xx + np.cos(a) * yy + h / 2
        good = (sx >= 0) & (sx < w - 1) & (sy >= 0) & (sy < h - 1)
        px = px[np.clip(sy, 0, h - 1).astype(int), np.clip(sx, 0, w - 1).astype(int)] * good[..., None]
    x, low = int(round(x)), int(round(H - y - h))
    x0, y0, x1, y1 = max(x, 0), max(low, 0), min(x + w, W), min(low + h, H)
    if x1 > x0 and y1 > y0:
        bit = px[y0 - low:y1 - low, x0 - x:x1 - x]
        canvas[y0:y1, x0:x1] = over(canvas[y0:y1, x0:x1].copy(), bit[..., :3], bit[..., 3])


def label(canvas, text, x, y, high, code, style, middle=True):
    px, wide = words(text, high, code, style)
    put(canvas, px, x - px.shape[1] / 2 if middle else x - (px.shape[1] - wide) / 2, y - px.shape[0] / 2)


# what you can ask for --------------------------------------------------------------

def screen(plan, out):
    style = plan.get("style", "studs")
    W, H = plan.get("screen", [1280, 720])
    canvas = np.zeros((H, W, 4), np.float32)
    canvas[...] = (.42, .5, .62, 1)
    back = plan.get("back")
    if back:
        px = rbx._pixels(os.path.join(ROOT, back))
        k = max(W / px.shape[1], H / px.shape[0])
        px = shrink(px, int(px.shape[1] * k + 1), int(px.shape[0] * k + 1))
        canvas[...] = px[:H, :W]
        if plan.get("dim"):
            canvas[..., :3] *= 1 - plan["dim"]
    parts, notes = pieces(style, plan.get("accent", "#ff8a2a")), []
    light = np.mean(col(STYLE[style]["panel"])) > .5
    for i in plan.get("items", []):
        x, y = i["at"]
        w, h = i.get("size", (0, 0))
        if i.get("part"):
            px = parts[i["part"]]
            art = shrink(px, int(w), int(h)) if i["part"] in WHOLE else stretch(px, int(w), int(h), cuts(style, px.shape[1], px.shape[0]))
            put(canvas, art if i["part"] in WHOLE or min(w, h) < 40 else dress(art, style, i["part"] == "panel"), x, y)
            if i["part"].startswith(("button", "close", "plus")) and min(w, h) < 44:
                notes.append(f"{i.get('text') or i['part']} is {w} by {h}, under 44 for a thumb")
            if y < 58 and x < W * .36:
                notes.append(f"{i.get('text') or i['part']} sits where Roblox keeps its own buttons")
        side = 0
        if i.get("icon"):
            k = i.get("icon_size", h * (1.15 if STYLE[style]["line"] else .7))
            pic = shrink(rbx._pixels(os.path.join(ROOT, i["icon"])), int(k), int(k))
            alone = not i.get("text") or i.get("under")
            put(canvas, pic, x + (w - k) / 2 if alone else x - k * .12 * (1 if STYLE[style]["line"] else -1), y + (h - k) / 2 - (h * .1 if i.get("under") else 0), i.get("tilt", 8 if STYLE[style]["line"] and style != "voxel" else 0))
            side = 0 if alone else k * .72
        if i.get("text"):
            high = i.get("high", h * (.42 if not i.get("under") else .26))
            on = i.get("color") or ("#ffffff" if STYLE[style]["line"] or not light or str(i.get("part", "")).startswith(("button", "header")) else "#5a3b26")
            if w and not i.get("under"):
                room = (w - side - 14) / max(words(i["text"], high, on, style)[1], 1)
                high *= min(room, 1)
                if room < .75:
                    notes.append(f"\"{i['text']}\" barely fits, use fewer words")
                label(canvas, i["text"], x + side + (w - side) / 2, y + h / 2 - STYLE[style]["lip"] * h / 256, high, on, style)
            elif w:
                label(canvas, i["text"], x + w / 2, y + h - high * .45, high, on, style)
            else:
                label(canvas, i["text"], x, y + high / 2, high, on, style, middle=False)
        if i.get("badge"):
            put(canvas, shrink(parts["badge"], 30, 30), x + w - 20, y - 11)
            label(canvas, str(i["badge"]), x + w - 5, y + 4, 16, "#ffffff", style)
    rbx._save(canvas, out)
    for n in notes:
        print(f"  LOOK AT: {n}")
    print(f"SHEET {out}")


def look(style, accent, out):
    """A shop and a HUD with fake words, to judge the art."""
    b = lambda part, at, size, text="", **k: {"part": part, "at": at, "size": size, "text": text, **k}
    items = [b("button_accent", [24, 210], [160, 66], "SHOP", badge="3"), b("button_blue", [24, 290], [160, 66], "PETS"), b("button_purple", [24, 370], [160, 66], "PASS", badge="!"),
             {"text": "$12.5K", "at": [26, 600], "high": 46 if style != "voxel" else 34, "color": "#7dff62" if style != "cozy" else "#ffffff"}, b("panel", [330, 110], [620, 440]), b("header", [350, 82], [580, 84], "UPGRADES", high=38), b("close", [902, 74], [62, 62]),
             b("bar", [460, 580], [360, 34]), b("fill", [460, 580], [230, 34]), b("button_gray", [1080, 300], [150, 58], "SKIP"), b("plus", [200, 604], [46, 46]), b("button_red", [1080, 370], [150, 58], "LEAVE")]
    for n, (t, c) in enumerate((("$250", "button_green"), ("$1.2K", "button_green"), ("99", "button_orange"))):
        items += [b("slot_on" if n == 2 else "slot", [372 + n * 184, 196], [168, 190]), b(c, [380 + n * 184, 396], [152, 56], t)]
    items += [b("slot", [500 + n * 72, 632], [64, 64]) for n in range(4)]
    items += [b("slot_on", [500, 632], [64, 64])]
    screen({"style": style, "accent": accent, "items": items}, out)


def icon(path, out, code):
    import inspect_model as im
    rbx.reset()
    obj = im.load(path)
    size = max(obj.dimensions) or 1
    low = [min(c[k] for c in obj.bound_box) for k in range(3)]
    high = [max(c[k] for c in obj.bound_box) for k in range(3)]
    for v in obj.data.vertices:
        for k in range(3):
            v.co[k] = (v.co[k] - (low[k] + high[k]) / 2) / size * 4
    scene = bpy.context.scene
    for name, at, power, color, big in (("Key", (-5, -7, 8), 950, (1, .95, .86), 4), ("Fill", (7, -5, 2), 260, (.75, .85, 1), 6), ("Rim", (3, 7, 6), 900, (1, 1, 1), 3)):
        light = bpy.data.objects.new(name, bpy.data.lights.new(name, "AREA"))
        light.data.energy, light.data.color, light.data.size, light.location = power, color, big, at
        rbx._aim(light, (0, 0, 0))
        scene.collection.objects.link(light)
    world = bpy.data.worlds.new("W")
    world.node_tree.nodes["Background"].inputs[0].default_value = (.8, .86, 1, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = .55
    scene.world = world
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    cam.data.type, cam.data.ortho_scale = "ORTHO", 5.6
    cam.location = (-5.2, -9, 5.2)
    rbx._aim(cam, (0, 0, 0))
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.engine, scene.cycles.samples, scene.cycles.use_denoising = "CYCLES", 48, False
    scene.render.film_transparent, scene.view_settings.view_transform = True, "Standard"
    scene.render.resolution_x = scene.render.resolution_y = 512
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    px = rbx._pixels(out)
    mask, fat = px[..., 3], np.zeros((512, 512), np.float32)
    for r in (13, 9, 5):
        for k in range(36):
            a = k / 36 * 2 * math.pi
            fat = np.maximum(fat, np.roll(mask, (round(math.sin(a) * r), round(math.cos(a) * r)), (0, 1)))
    px[..., :3] = np.clip((px[..., :3] - .5) * 1.12 + .54, 0, 1)
    gray = px[..., :3].mean(-1, keepdims=True)
    px[..., :3] = np.clip(gray + (px[..., :3] - gray) * 1.2, 0, 1)
    done = over(np.zeros((512, 512, 4), np.float32), col(code), fat)
    over(done, px[..., :3], mask)
    rbx._save(done, out)
    print(f"ICON {out}")


def game_look(slug):
    path = os.path.join(os.path.dirname(HERE), "games", slug or "", "style.json")
    if slug and not os.path.exists(path):
        sys.exit(f"No style for {slug} yet. The art-director makes it with tools/style.py")
    return json.load(open(path, encoding="utf-8")) if slug else {}


THEME = open(os.path.join(HERE, "Theme.luau"), encoding="utf-8").read() if os.path.exists(os.path.join(HERE, "Theme.luau")) else ""


def kit(folder, style, accent):
    os.makedirs(folder, exist_ok=True)
    parts = pieces(style, accent)
    sheet, where = pack(parts)
    rbx._save(sheet, os.path.join(folder, "ui.png"))
    extra = pattern(style)
    if extra is not None:
        rbx._save(extra, os.path.join(folder, "pattern.png"))
    s, light = STYLE[style], np.mean(col(STYLE[style]["panel"])) > .5
    rows = []
    for name, (x, y, w, h) in sorted(where.items()):
        l, t, r, b = cuts(style, w, h) if name not in WHOLE else (0, 0, w, h)
        rows.append(f"\t{name} = {{ {x}, {y}, {w}, {h}, {l}, {t}, {r}, {b} }},")
    _, family, weight, slanted, line = s["font"]
    tone = lambda c: "Color3.fromRGB({}, {}, {})".format(*(int(round(v * 255)) for v in c))
    text = (THEME.replace("--[[PIECES]]", "\n".join(rows)).replace("[[FAMILY]]", family).replace("[[WEIGHT]]", weight).replace("[[ITALIC]]", "Italic" if slanted else "Normal").replace("[[STYLE]]", style)
            .replace("--[[LINE]]0", str(line)).replace("--[[INK]]Color3.new(1, 1, 1)", tone(col("#5a3b26")) if light and not line else "Color3.new(1, 1, 1)")
            .replace("--[[EDGE]]Color3.new(0, 0, 0)", tone(lift(col(s["panel"]), -.8) if not light else col("#4a2c18"))).replace("--[[ACCENT]]Color3.new(1, 0.5, 0)", tone(col(accent))))
    with open(os.path.join(folder, "Theme.luau"), "w", encoding="utf-8") as f:
        f.write(text)
    look(style, accent, os.path.join(folder, "ui_look.png"))
    print(f"KIT {folder}: upload ui.png" + (" and pattern.png" if extra is not None else "") + ", put their IDs at the top of Theme.luau")


def cut(path, key):
    px, k = rbx._pixels(path), col(key)
    d = np.linalg.norm(px[..., :3] - k, axis=-1)
    a = np.clip((d - .16) / .22, 0, 1)
    px[..., :3] = np.clip((px[..., :3] - k * (1 - a[..., None])) / np.maximum(a[..., None], .05), 0, 1)
    px[..., 3] = a
    out = os.path.splitext(path)[0] + "_cut.png"
    rbx._save(px, out)
    print(f"CUT {out}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    does = p.add_subparsers(dest="do", required=True)
    a = does.add_parser("kit")
    a.add_argument("folder")
    a.add_argument("--game", help="takes style and accent from games/<slug>/style.json")
    a.add_argument("--style", choices=STYLE)
    a.add_argument("--accent")
    a = does.add_parser("icon")
    a.add_argument("models", nargs="+")
    a.add_argument("--out", required=True)
    a.add_argument("--edge", default="#1d1b2e")
    does.add_parser("screen").add_argument("plan")
    a = does.add_parser("cut")
    a.add_argument("picture")
    a.add_argument("--key", default="#ff00ff")
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
    if args.do == "kit":
        own = game_look(args.game)
        kit(args.folder, args.style or own.get("style", "studs"), args.accent or own.get("accent", "#ff8a2a"))
    elif args.do == "icon":
        os.makedirs(args.out, exist_ok=True)
        for m in args.models:
            icon(m, os.path.join(args.out, os.path.splitext(os.path.basename(m))[0] + ".png"), args.edge)
    elif args.do == "screen":
        screen(json.load(open(args.plan, encoding="utf-8")), os.path.splitext(args.plan)[0] + ".png")
    else:
        cut(args.picture, args.key)
