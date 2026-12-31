"""Makes repeating surfaces for Roblox: color, bumps, roughness and metal, four pictures each. Runs inside Blender 5.x.

  python tools/blender.py blender/surface.py library/surfaces brick planks concrete
  python tools/blender.py blender/surface.py library/surfaces brick=#7d3b2c --wear 0.7 --look painted --seed 4

Looks: real (default) and painted (brush-like, light edges, dark corners, for fantasy games).
Wear goes from 0 (new) to 1 (falling apart). A color after = replaces the main one.
Each surface also gets a _check.png: it repeated on a wall, a floor and a ball in low light. Look at it.
"""
import argparse
import math
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rbx  # noqa: E402

SIZE = 1024
Y, X = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32) / SIZE  # Y goes up, like the picture does


# building blocks. everything wraps around, so the edges always meet ------------

def smooth(t):
    return t * t * (3 - 2 * t)


def step(low, high, v):
    return smooth(np.clip((v - low) / (high - low), 0, 1))


def noise(dice, nx, ny=None):
    """Soft blobs, nx across and ny up, from 0 to 1."""
    ny = ny or nx
    grid = dice.random((ny, nx)).astype(np.float32)
    x, y = X * nx, Y * ny
    ix, iy = x.astype(int), y.astype(int)
    fx, fy = smooth(x - ix), smooth(y - iy)
    a, b = grid[iy % ny, ix % nx], grid[iy % ny, (ix + 1) % nx]
    c, d = grid[(iy + 1) % ny, ix % nx], grid[(iy + 1) % ny, (ix + 1) % nx]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def clouds(dice, nx, ny=None, layers=5, fade=0.5):
    ny, total, size, out = ny or nx, 0.0, 1.0, 0
    for _ in range(layers):
        if max(nx, ny) > SIZE // 2:
            break
        out, total = out + noise(dice, nx, ny) * size, total + size
        nx, ny, size = nx * 2, ny * 2, size * fade
    out = out / total
    return (out - out.min()) / (np.ptp(out) + 1e-6)


def cells(dice, n, jitter=0.85, warp=0.0):
    """Stones: how far to the edge between two, and a number for each stone."""
    px, py = (dice.random((2, n, n)) - 0.5) * jitter + 0.5
    ident = dice.random((n, n)).astype(np.float32)
    x, y = X * n, Y * n
    if warp:
        x, y = x + (clouds(dice, n * 2) - 0.5) * warp, y + (clouds(dice, n * 2) - 0.5) * warp
    ix, iy = np.floor(x).astype(int), np.floor(y).astype(int)
    near, second, who = np.full(X.shape, 9.0, np.float32), np.full(X.shape, 9.0, np.float32), np.zeros(X.shape, np.float32)
    for dy in range(-2, 3):
        for dx in range(-2, 3):
            cx, cy = (ix + dx) % n, (iy + dy) % n
            far = np.hypot(ix + dx + px[cy, cx] - x, iy + dy + py[cy, cx] - y)
            first = far < near
            second = np.where(first, near, np.minimum(second, far))
            who = np.where(first, ident[cy, cx], who)
            near = np.where(first, far, near)
    return second - near, who


def rows(dice, across, up, shift=0.5, gap=0.05, wobble=0.0):
    """Bricks, tiles or boards: distance to the gap, a number for each, and the place inside it."""
    y = Y * up + (clouds(dice, 6) - 0.5) * wobble
    row = np.floor(y).astype(int) % up
    x = X * across + (row * shift) % 1 + (clouds(dice, 6) - 0.5) * wobble
    col = np.floor(x).astype(int) % across
    u, v = x - np.floor(x), y - np.floor(y)
    away = np.minimum(np.minimum(u, 1 - u) * up / across, np.minimum(v, 1 - v))  # the same gap both ways
    ident = dice.random((up, across)).astype(np.float32)[row, col]
    return away - gap, ident, u, v


def blur(a, r):
    for axis in (0, 1):
        total = sum(np.roll(a, k, axis) * math.exp(-(k / r) ** 2 * 2) for k in range(-int(r), int(r) + 1))
        a = total / sum(math.exp(-(k / r) ** 2 * 2) for k in range(-int(r), int(r) + 1))
    return a


def tint(code, amount):
    """One color, darker or lighter by a picture of amounts around 0."""
    base = rbx._rgb(code)
    lit = np.clip(1 + amount, 0, 3)[..., None]
    return np.clip(base * lit, 0, 1)


def mix(a, b, t):
    return a * (1 - t[..., None]) + b * t[..., None]


# surfaces. each returns height, color, roughness, metal and how deep it is -------

def brick(d, c, wear):
    away, who, *_ = rows(d, 4, 12, gap=0.075, wobble=0.06 + wear * 0.1)
    grain, big = clouds(d, 32), clouds(d, 4)
    chips = step(0.62 - wear * 0.16, 0.72, clouds(d, 14)) * step(0.16, 0.0, away)
    solid = step(-0.02, 0.05, away) * (1 - chips * 0.8)
    height = solid * (0.8 + who * 0.12) + grain * 0.12
    face = tint(c, (who - 0.5) * 0.5 + (grain - 0.5) * 0.35)
    face = mix(face, tint("#3b2a26", grain - 0.5), step(0.9, 0.93, who) * 0.6)  # a few burnt ones
    color = mix(tint("#a39a8c", (grain - 0.5) * 0.5 - 0.1), face, solid)
    color = mix(color, tint("#cfc6b8", grain - 0.5), step(0.6, 0.85, big) * 0.35 * wear)  # white salt stains
    return height, color, 0.82 + grain * 0.14 - solid * 0.05, None, 9


def planks(d, c, wear):
    away, who, u, v = rows(d, 1, 6, shift=0.37, gap=0.02)
    grain = clouds(d, 3, 160, 3)
    ring = np.sin((v * 9 + who * 30 + (clouds(d, 2, 10) - 0.5) * 7) * math.pi) * 0.5 + 0.5
    split = step(0.8 - wear * 0.1, 0.86, clouds(d, 2, 90, 2)) * wear
    solid = step(-0.005, 0.03, away)
    height = solid * (0.72 + who * 0.15 + grain * 0.12 + ring * 0.05) - split * 0.25
    color = tint(c, (who - 0.5) * 0.4 + (grain - 0.5) * 0.45 + (ring - 0.5) * 0.18)
    color = mix(color, tint("#8d8a83", grain - 0.5), clouds(d, 3) * wear * 0.65)  # gone gray
    nails = sum(step(0.055, 0.035, np.hypot((u - x) * 6, v - y)) for x in (0.022, 0.978) for y in (0.24, 0.76))
    color = mix(color * (0.25 + 0.75 * solid[..., None]) * (1 - split[..., None] * 0.6), tint("#2c2a29", 0 * X), np.clip(nails, 0, 1))
    return height + nails * 0.05, color, 0.62 + grain * 0.2 + wear * 0.12, None, 7


def concrete(d, c, wear):
    big, fine = clouds(d, 3), clouds(d, 64)
    holes = step(0.78, 0.84, clouds(d, 48, layers=2)) * 0.6
    away, _ = cells(d, 3, warp=1.1)
    crack = step(0.02, 0.0, away) * step(0.55 - wear * 0.25, 0.7, clouds(d, 3)) * min(wear * 1.6, 1)
    height = 0.7 + big * 0.12 + fine * 0.07 - holes * 0.22 - crack * 0.5
    color = tint(c, (big - 0.5) * 0.35 + (fine - 0.5) * 0.14 - holes * 0.2 - crack * 0.55)
    color = mix(color, tint("#5b5248", fine - 0.5), step(0.55, 0.9, clouds(d, 5, 2)) * wear * 0.45)  # water stains
    return height, color, 0.78 + fine * 0.15 - big * 0.08, None, 6


def tile(d, c, wear):
    away, who, u, v = rows(d, 6, 6, shift=0, gap=0.03)
    grime, crackle = clouds(d, 5), step(0.015, 0.0, cells(d, 9, warp=0.8)[0])
    broken = step(0.86, 0.87, who) * wear
    solid = step(-0.005, 0.02, away)
    pillow = step(0, 0.1, away)
    height = solid * (0.75 + pillow * 0.1 + (who - 0.5) * 0.04) - broken * crackle * 0.3
    color = mix(tint("#6d675e", (grime - 0.5) * 0.8), tint(c, (who - 0.5) * 0.12 + (grime - 0.5) * 0.08), solid)
    dirt = step(0.12, 0.0, away) * step(0.35, 0.9, grime) * wear
    color = mix(color, tint("#4e4638", grime - 0.5), np.clip(dirt * 0.8 + broken * crackle * 0.7, 0, 1))
    return height, color, np.where(solid > 0.5, 0.18 + grime * 0.12 + dirt * 0.5, 0.9), None, 5


def plaster(d, c, wear):
    big, fine = clouds(d, 4), clouds(d, 40)
    stroke = clouds(d, 10, 26, 3)
    gone = step(0.74 - wear * 0.14, 0.75 - wear * 0.14, clouds(d, 9, layers=6)) * (wear > 0.25)
    under = cells(d, 14, warp=0.5)[1]
    height = (0.8 + stroke * 0.1 + fine * 0.05) * (1 - gone) + gone * (0.35 + under * 0.1)
    color = mix(tint(c, (big - 0.5) * 0.18 + (fine - 0.5) * 0.08), tint("#8f7f6b", (under - 0.5) * 0.4 + (fine - 0.5) * 0.3), gone)
    color = mix(color, tint("#77694f", fine - 0.5), step(0.6, 0.95, clouds(d, 9, 2)) * wear * 0.35)
    return height, color, 0.85 + fine * 0.1, None, 6


def cobble(d, c, wear):
    away, who = cells(d, 8, warp=0.35)
    grain = clouds(d, 40)
    dome = np.sqrt(np.clip(away / 0.55, 0, 1))
    solid = step(0.06, 0.14, away)
    height = solid * dome * (0.75 + who * 0.2) + grain * 0.1
    color = mix(tint("#4a4236", (grain - 0.5) * 0.8), tint(c, (who - 0.5) * 0.55 + (grain - 0.5) * 0.3 + (dome - 0.8) * 0.3), solid)
    moss = step(0.55, 0.8, clouds(d, 5)) * step(0.3, 0.05, away) * wear
    return height, mix(color, tint("#55682f", grain - 0.5), moss * 0.85), 0.72 + grain * 0.2, None, 14


def rock(d, c, wear):
    away, who = cells(d, 4, warp=1.0)
    crag, fine = clouds(d, 5, layers=7, fade=0.55), clouds(d, 48)
    ridge = 1 - np.abs(clouds(d, 6) * 2 - 1)
    height = crag * 0.6 + ridge * 0.25 + who * 0.25 - step(0.06, 0, away) * 0.2
    color = tint(c, (crag - 0.5) * 0.7 + (fine - 0.5) * 0.2 + (who - 0.5) * 0.15)
    return height, mix(color, tint("#6f7a4a", fine - 0.5), step(0.62, 0.8, clouds(d, 6)) * wear * 0.6), 0.8 + fine * 0.15, None, 22


def rust(d, c, wear):
    big, fine = clouds(d, 9, layers=7, fade=0.62), clouds(d, 60)
    eaten = step(0.75 - wear * 0.35, 0.86 - wear * 0.35, big)
    drip = step(0.55, 0.9, clouds(d, 30, 2)) * step(0.35, 0.8, big) * wear
    height = 0.6 - eaten * 0.08 + eaten * fine * 0.3 + (1 - eaten) * clouds(d, 200, 3, 1) * 0.02
    red = mix(tint("#52301e", (fine - 0.5) * 0.9), tint("#6e4530", (fine - 0.5) * 0.7), step(0.5, 0.75, big))
    color = mix(tint(c, (big - 0.5) * 0.15), red, np.clip(eaten + drip * 0.6, 0, 1))
    return height, color, 0.38 + np.clip(eaten + drip * 0.5, 0, 1) * 0.5 + fine * 0.08, 1 - np.clip(eaten * 1.2 + drip, 0, 1), 6


def painted_metal(d, c, wear):
    big, fine = clouds(d, 14, layers=6), clouds(d, 70)
    flake = step(0.79 - wear * 0.25, 0.8 - wear * 0.25, big)
    ring = step(0.74 - wear * 0.25, 0.79 - wear * 0.25, big) - flake
    height = 0.7 - flake * 0.18 + fine * 0.03 + ring * 0.05
    color = mix(tint(c, (clouds(d, 3) - 0.5) * 0.16), tint("#8b8d8f", (fine - 0.5) * 0.3), flake)
    color = mix(color, tint("#6b3a1e", (fine - 0.5) * 0.8), np.clip(ring * 0.8 + flake * step(0.45, 0.6, fine) * 0.7, 0, 1))
    return height, color, 0.42 + flake * 0.15 + fine * 0.1, flake * (1 - step(0.45, 0.6, fine)), 5


def panel(d, c, wear):
    away, who, u, v = rows(d, 2, 2, shift=0, gap=0.012)
    solid = step(-0.004, 0.008, away)
    inner = step(0.075, 0.08, away) * step(0.09, 0.085, away) * step(0.3, 0.31, who)
    bolts = np.zeros_like(X)
    for x in (0.07, 0.93):
        for y in (0.07, 0.93):
            bolts = np.maximum(bolts, step(0.02, 0.013, np.hypot(u - x, v - y)))
    fine, scratch = clouds(d, 60), step(0.86, 0.9, clouds(d, 4, 180, 2)) * wear
    rub = step(0.03, 0.0, away) * step(0.4, 0.7, clouds(d, 20)) * wear
    height = solid * 0.75 - inner * 0.14 + bolts * 0.14
    color = tint(c, (who - 0.5) * 0.14 + (clouds(d, 4) - 0.5) * 0.12 - inner * 0.35) * (0.25 + 0.75 * solid[..., None])
    color = mix(color, tint("#b9bcc0", (fine - 0.5) * 0.2), np.clip(rub + scratch * 0.6, 0, 1))
    return height, color, 0.36 + fine * 0.14 + clouds(d, 5) * 0.12, np.clip(0.0 + rub + scratch, 0, 1), 7


def ground(d, c, wear):
    big, fine = clouds(d, 4, layers=7), clouds(d, 70)
    away, who = cells(d, 22, warp=0.4)
    stone = step(0.86 - wear * 0.12, 0.88 - wear * 0.12, who) * step(0.1, 0.2, away)
    height = big * 0.55 + fine * 0.14 + stone * np.sqrt(np.clip(away, 0, 1)) * 0.5
    color = mix(tint(c, (big - 0.5) * 0.6 + (fine - 0.5) * 0.4), tint("#8d8475", (who - 0.92) * 4 + (fine - 0.5) * 0.3), stone)
    return height, color, 0.88 + fine * 0.1 - step(0.4, 0.2, big) * 0.2, None, 13


def grass(d, c, wear):
    out, shade = np.zeros_like(X), np.zeros_like(X)
    for k in range(9):  # blades, one layer over the other
        bend = (clouds(d, 6) - 0.5) * 0.5
        nx = 84 + k * 6
        x = X * nx + bend * (k - 4) * 3 + (clouds(d, 8) - 0.5) * 3
        i = np.floor(x).astype(int) % nx
        start = d.random(nx).astype(np.float32)[i]
        up = (Y * 7 + start * 7) % 1
        blade = step(0.5 * (1 - up) + 0.03, 0, np.abs(x - np.floor(x) - 0.5)) * step(0, 0.05, up)
        level = 0.25 + k * 0.05 + up * 0.35
        front = (blade > 0.3) & (level > out)
        out, shade = np.where(front, level, out), np.where(front, up * 0.7 + d.random(nx).astype(np.float32)[i] * 0.5 - 0.45, shade)
    dry = step(0.55, 0.85, clouds(d, 4))
    color = tint(c, shade * 1.1) * (0.35 + 0.65 * step(0.1, 0.5, out))[..., None]
    return out, mix(color, tint("#9a8d4a", shade), dry * wear * 0.6), 0.8 + 0 * X, None, 11


def sand(d, c, wear):
    bend = (clouds(d, 3) - 0.5) * 2.4
    wave = np.sin((Y * 14 + bend + (clouds(d, 9) - 0.5) * 0.8) * 2 * math.pi) * 0.5 + 0.5
    big, fine = clouds(d, 3), noise(d, 512)
    height = wave ** 1.5 * 0.4 * (0.4 + big * 0.6) + big * 0.3 + fine * 0.05
    return height, tint(c, (wave - 0.5) * 0.12 + (big - 0.5) * 0.15 + (fine - 0.5) * 0.18), 0.9 + fine * 0.08, None, 9


def asphalt(d, c, wear):
    away, who = cells(d, 90, warp=0.2)
    big = clouds(d, 3)
    crack = step(0.018, 0, cells(d, 3, warp=1.3)[0]) * step(0.6 - wear * 0.3, 0.7, clouds(d, 3)) * min(wear * 1.5, 1)
    height = np.sqrt(np.clip(away, 0, 1)) * (0.4 + who * 0.4) + big * 0.1 - crack * 0.6
    color = tint(c, (who - 0.5) * 0.7 + (big - 0.5) * 0.3 - crack * 0.6)
    return height, color, 0.86 - step(0.6, 0.85, big) * 0.25, None, 5


def shingles(d, c, wear):
    up, across = 8, 8
    _, who, u, v = rows(d, across, up, shift=0.5, gap=0)
    lift = (1 - v) * 0.7 + who * 0.12
    slit = step(0.0, 0.035, np.minimum(u, 1 - u))
    grain = clouds(d, 90, 5, 3)
    lip = step(0.0, 0.05, v)
    height = lift * slit * lip + grain * 0.06
    color = tint(c, (who - 0.5) * 0.5 + (grain - 0.5) * 0.35 - step(0.75, 1.0, v) * 0.55) * (0.4 + 0.6 * slit[..., None])
    moss = step(0.6, 0.8, clouds(d, 5)) * wear * step(0.2, 0, v)
    return height, mix(color, tint("#5d6b34", grain - 0.5), moss), 0.8 + grain * 0.12, None, 16


def wallpaper(d, c, wear):
    n = 6
    u, v = (X * n) % 1 - 0.5, (Y * n + (np.floor(X * n) % 2) * 0.5) % 1 - 0.5
    r, a = np.hypot(u, v), np.arctan2(v, u)
    flower = step(0.02, 0, r - 0.17 - 0.07 * np.cos(a * 6)) - step(0.02, 0, r - 0.06)
    stem = step(0.012, 0.004, np.abs(np.abs(u) - 0.42 + 0.03 * np.cos(v * 2 * math.pi)))
    fine, big = clouds(d, 120, 120, 2), clouds(d, 3)
    art = np.clip(flower + stem, 0, 1)
    torn = step(0.76 - wear * 0.12, 0.765 - wear * 0.12, clouds(d, 8, layers=6)) * (wear > 0.3)
    color = mix(tint(c, (fine - 0.5) * 0.08), tint(c, 0.38 + 0 * X), art * 0.75)
    color = mix(color, tint("#5a4a30", fine - 0.5), step(0.4, 0.95, clouds(d, 6, 2)) * wear * 0.6)
    color = mix(color, tint("#8b7c67", (fine - 0.5) * 0.3 + (big - 0.5) * 0.3), torn)
    return 0.7 + fine * 0.05 + art * 0.05 - torn * 0.3, color, 0.72 - art * 0.15 + torn * 0.2, None, 3


def carpet(d, c, wear):
    loops = noise(d, 256) * 0.6 + noise(d, 128) * 0.4
    big = clouds(d, 3)
    color = tint(c, (loops - 0.5) * 0.6 + (big - 0.5) * 0.2)
    return loops, mix(color, tint("#3d3528", loops - 0.5), step(0.6, 0.85, clouds(d, 4)) * wear * 0.6), 0.96 + 0 * X, None, 5


def snow(d, c, wear):
    big, fine = clouds(d, 3, layers=4), noise(d, 400)
    return big * 0.8 + fine * 0.06, tint(c, (big - 0.7) * 0.14 + (fine - 0.5) * 0.05), 0.55 + big * 0.2 + fine * 0.1, None, 14


#            color, studs one picture covers, Roblox material it goes over, repeats like
SURFACES = {
    brick: ("#7f4838", 8, "Brick", "Regular"), planks: ("#7a5636", 6, "WoodPlanks", "Regular"), concrete: ("#8f8d88", 12, "Concrete", "Organic"),
    tile: ("#e4e2da", 6, "CeramicTiles", "Regular"), plaster: ("#d8cbb4", 10, "Plaster", "Organic"), cobble: ("#7d7a74", 8, "Cobblestone", "Regular"),
    rock: ("#77726a", 14, "Rock", "Organic"), rust: ("#8e9294", 8, "CorrodedMetal", "Organic"), painted_metal: ("#3f6a72", 8, "Metal", "Organic"),
    panel: ("#aeb4b8", 8, "Metal", "Regular"), ground: ("#6a4f38", 10, "Ground", "Organic"), grass: ("#5f8a34", 8, "Grass", "Organic"),
    sand: ("#cfb286", 12, "Sand", "Organic"), asphalt: ("#4b4c4f", 10, "Asphalt", "Organic"), shingles: ("#6b4a3a", 8, "RoofShingles", "Regular"),
    wallpaper: ("#6d7f5c", 8, "Plaster", "Regular"), carpet: ("#7a2f2f", 6, "Carpet", "Organic"), snow: ("#eef3f8", 14, "Snow", "Organic"),
}


def paint(height, color, rough):
    """Turns a real surface into a hand-painted one: big calm shapes, light on the edges, dark in the gaps."""
    calm = blur(height, 7)
    calm = calm - blur(calm, 40) * 0.25
    edge = blur(height, 3) - blur(height, 16)
    flat = np.stack([blur(color[..., i], 8) for i in range(3)], -1)
    grey = flat.mean(-1, keepdims=True)
    flat = np.clip(grey + (flat - grey) * 1.3, 0, 1)
    light = np.clip(edge * 2.6, -0.45, 0.4)
    warm = np.array([1.06, 1.0, 0.9]) if light is not None else 1
    out = flat * (1 + light[..., None]) * np.where(light[..., None] > 0, warm, 2 - warm)
    steps = np.floor(out * 14 + 0.5) / 14
    return calm, np.clip(out * 0.55 + steps * 0.45, 0, 1), np.full_like(rough, 0.92)


def make(kind, folder, color=None, wear=0.35, look="real", seed=1, name=None):
    start, studs, base, repeats = SURFACES[kind]
    name = name or "".join(w.title() for w in kind.__name__.split("_")) + ("Painted" if look == "painted" else "")
    dice = np.random.default_rng(seed)
    height, col, rough, metal, deep = kind(dice, color or start, wear)
    if look == "painted":
        height, col, rough = paint(height, col, rough)
        metal, deep = None, deep * 1.2
    height = height.astype(np.float32)
    low = np.clip((blur(height, 14) - height) * 1.3, 0, 0.45)  # corners a touch darker, for phones with weak light
    col = np.clip(col * (1 - low[..., None]), 0.02, 0.94)
    sx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * deep
    sy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * deep
    size = np.sqrt(sx * sx + sy * sy + 1)
    normal = np.stack([-sx / size, -sy / size, 1 / size], -1) * 0.5 + 0.5  # green points up, the way Roblox reads it
    maps = {"color": col, "normal": normal, "rough": np.clip(rough, 0.05, 1), "metal": np.zeros_like(X) if metal is None else np.clip(metal, 0, 1)}
    os.makedirs(folder, exist_ok=True)
    paths = {}
    for what, px in maps.items():
        if what == "metal" and metal is None:
            continue  # Roblox treats a missing one as not metal
        px = np.repeat(px[..., None], 3, -1) if px.ndim == 2 else px
        for axis in (0, 1):  # the join between two copies can't be rougher than the roughest line inside
            lines = np.abs(np.diff(px, axis=axis)).mean((1 - axis, 2))
            join = np.abs(np.take(px, 0, axis) - np.take(px, -1, axis)).mean()
            jump = join / (lines.max() + 1e-4)
            if jump > 1.5:
                break
        if jump > 1.5:
            raise ValueError(f"{name} {what} doesn't repeat cleanly ({jump:.1f})")
        paths[what] = os.path.join(folder, f"{name}_{what}.png")
        rbx._save(np.concatenate([px, np.ones(px.shape[:2] + (1,))], -1), paths[what])
    print(f"SURFACE {name}: covers {studs} by {studs} studs. MaterialVariant on {base}, StudsPerTile {studs}, MaterialPattern {repeats}, maps {', '.join(paths)}")
    check(paths, studs, os.path.join(folder, f"{name}_check.png"))
    return paths


def check(paths, studs, out):
    """A wall, a floor, a ball and a 5 stud player, in light that comes from the side."""
    rbx.reset()
    scene = bpy.context.scene
    mat = bpy.data.materials.new("Surface")
    tree = mat.node_tree
    shader = tree.nodes["Principled BSDF"]
    shader.inputs["Metallic"].default_value = 0
    for what, path in paths.items():
        node = tree.nodes.new("ShaderNodeTexImage")
        node.image = bpy.data.images.load(path)
        if what != "color":
            node.image.colorspace_settings.name = "Non-Color"
        if what == "normal":
            bump = tree.nodes.new("ShaderNodeNormalMap")
            tree.links.new(node.outputs[0], bump.inputs["Color"])
            tree.links.new(bump.outputs[0], shader.inputs["Normal"])
        else:
            tree.links.new(node.outputs[0], shader.inputs[{"color": "Base Color", "rough": "Roughness", "metal": "Metallic"}[what]])

    def plane(size, at, rot):
        bpy.ops.mesh.primitive_plane_add(size=1, location=at, rotation=rot)
        obj = bpy.context.object
        obj.scale = (size[0], size[1], 1)
        for loop in obj.data.uv_layers[0].data:
            loop.uv = (loop.uv[0] * size[0] / studs, loop.uv[1] * size[1] / studs)
        obj.data.materials.append(mat)
    plane((36, 16), (0, 6, 8), (math.pi / 2, 0, 0))
    plane((36, 20), (0, -4, 0), (0, 0, 0))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=3, segments=64, ring_count=32, location=(6, 0, 3))
    ball = bpy.context.object
    bpy.ops.object.shade_smooth()
    for loop in ball.data.uv_layers[0].data:
        loop.uv = (loop.uv[0] * 18 / studs, loop.uv[1] * 9 / studs)
    ball.data.materials.append(mat)
    plain = bpy.data.materials.new("Player")
    plain.diffuse_color = (0.8, 0.8, 0.8, 1)
    for size, at in (((2, 1, 2), (-6, 0, 3)), ((1, 1, 2), (-6.5, 0, 1)), ((1, 1, 2), (-5.5, 0, 1)), ((1.2, 1.2, 1.2), (-6, 0, 4.6))):
        bpy.ops.mesh.primitive_cube_add(size=1, location=at)
        bpy.context.object.scale = size
        bpy.context.object.data.materials.append(plain)
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy, sun.data.angle, sun.data.color = 4.2, 0.03, (1, 0.93, 0.82)
    sun.rotation_euler = (math.radians(52), 0, math.radians(-48))
    scene.collection.objects.link(sun)
    world = bpy.data.worlds.new("Sky")
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.5, 0.62, 0.85, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.55
    scene.world = world
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    scene.collection.objects.link(cam)
    cam.location, cam.data.lens = (0, -19, 6), 30
    rbx._aim(cam, (0, 4, 4.6))
    scene.camera = cam
    scene.render.engine, scene.cycles.samples, scene.cycles.use_denoising = "CYCLES", 32, False
    scene.render.resolution_x, scene.render.resolution_y = 1100, 620
    scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print(f"SHEET {out}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("folder")
    p.add_argument("kinds", nargs="+", help="all, or any of: " + ", ".join(k.__name__ for k in SURFACES))
    p.add_argument("--wear", type=float, default=0.35)
    p.add_argument("--look", choices=("real", "painted"), default="real")
    p.add_argument("--seed", type=int, default=1)
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
    byname = {k.__name__: k for k in SURFACES}
    for want in (list(byname) if args.kinds == ["all"] else args.kinds):
        kind, _, code = want.partition("=")
        if kind not in byname:
            sys.exit(f"No surface called {kind}. There's " + ", ".join(byname))
        make(byname[kind], args.folder, code or None, min(max(args.wear, 0), 1), args.look, args.seed)
