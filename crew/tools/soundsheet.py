"""Turn what roblox/SoundCheck.luau printed into spectrograms and a table.

  python tools/soundsheet.py reports/sound/mygame.txt
"""
import math
import re
import struct
import sys
import zlib
from pathlib import Path


def png(path, rows):
    raw = b"".join(b"\0" + bytes(c for p in row for c in p) for row in rows)
    chunk = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", len(rows[0]), len(rows), 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def heat(v):
    stops = [(8, 20, 34), (18, 78, 104), (255, 125, 92), (255, 207, 63), (255, 255, 240)]
    at = min(max(v, 0), 0.9999) * (len(stops) - 1)
    a, b, f = stops[int(at)], stops[int(at) + 1], at % 1
    return tuple(int(x + (y - x) * f) for x, y in zip(a, b))


def loud(v):
    return 20 * math.log10(max(v, 1e-6))


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    source, sounds, missing = Path(sys.argv[1]), {}, []
    for line in source.read_text(encoding="utf-8", errors="replace").splitlines():
        parts = line[line.find("SOUNDCHECK|"):].split("|") if "SOUNDCHECK|" in line else []
        if len(parts) == 5:
            missing.append(parts[2])
        elif len(parts) == 8:
            sounds.setdefault(parts[1], (parts[2], parts[3], []))[2].append((float(parts[4]), float(parts[5]), float(parts[6]), [float(x) for x in parts[7].split(",")]))
    if not sounds:
        sys.exit("No SOUNDCHECK lines in that file.")
    out = source.with_suffix("")
    out.mkdir(parents=True, exist_ok=True)
    table = []
    for number, (name, sound, frames) in sounds.items():
        top = max(max(f[3]) for f in frames) or 1
        rows = [[heat(1 + loud(f[3][band] / top) / 60) for f in frames for _ in range(8)] for band in range(len(frames[0][3]) - 1, -1, -1) for _ in range(8)]
        file = out / f"{int(number):03d}-{re.sub(r'[^A-Za-z0-9]+', '-', name.split('.')[-1])[:40]}.png"
        png(file, rows)
        heard = [f for f in frames if f[1] > 1e-4] or frames
        level = loud(math.sqrt(sum(f[1] ** 2 for f in heard) / len(heard)))
        total = sum(sum(f[3]) for f in frames) or 1
        harsh = sum(sum(f[3][-6:]) for f in frames) / total
        table.append((level, name, sound, loud(max(f[2] for f in frames)), harsh, file.name))
    middle = sorted(t[0] for t in table)[len(table) // 2]
    lines = ["| Sound | Loudness | Against the middle | Peak | Energy up high | Picture |", "|---|---|---|---|---|---|"]
    lines += [f"| {n} (`{s}`) | {lv:.1f} dB | {lv - middle:+.1f} | {pk:.1f} dB | {h:.0%} | {f} |" for lv, n, s, pk, h, f in sorted(table, reverse=True)]
    lines += [""] + [f"Didn't load: {m}" for m in missing]
    (out / "table.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print(f"\nPictures are in {out}")


if __name__ == "__main__":
    main()
