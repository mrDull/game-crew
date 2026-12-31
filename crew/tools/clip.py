"""Turn gameplay footage into a vertical clip with a hook on top. Needs ffmpeg.

  python tools/clip.py clips/in/fail.mp4 --hook "he had ONE job" --start 12 --length 14 --style split

The result goes in clips/out at 1080x1920, ready for TikTok, Shorts or Reels.
"""
import argparse
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "clips" / "out"
FONTS = [r"C:\Windows\Fonts\ariblk.ttf", r"C:\Windows\Fonts\arialbd.ttf",
         "/System/Library/Fonts/Supplemental/Arial Black.ttf",
         "/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]


TALL = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920"
BLUR = (f"[0:v]split[a][b];[a]{TALL},boxblur=24:2,eq=brightness=-0.12[bg];"
        "[b]scale=1080:1350:force_original_aspect_ratio=increase,crop=1080:1350[fg];[bg][fg]overlay=0:(H-h)/2+60[v0]")
# Each look is a filter that ends in [v0], and how far down the words go.
LOOKS = {
    "blur": (BLUR, 150),                                    # gameplay in the middle, blurred copy behind
    "full": (f"[0:v]{TALL}[v0]", 260),                      # fills the whole screen
    "split": ("[0:v]split[a][b];[a]scale=1080:960:force_original_aspect_ratio=increase,crop=1080:960[up];"
              "[b]scale=2160:1920:force_original_aspect_ratio=increase,crop=1080:960[low];[up][low]vstack[v0]", 900),  # whole view on top, close-up below
    "caption": (BLUR, 1480),                                # words at the bottom
    "count": (BLUR, 150),                                   # a bar fills up until the payoff
}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video", type=Path)
    ap.add_argument("--hook", default="", help="text at the top, 8 words or fewer works best")
    ap.add_argument("--style", choices=list(LOOKS), default="blur")
    ap.add_argument("--start", type=float, default=0)
    ap.add_argument("--length", type=float, default=15)
    args = ap.parse_args()
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg isn't installed. On Windows: winget install Gyan.FFmpeg")
    if not args.video.is_file():
        sys.exit("Can't find that video.")
    font = next((f for f in FONTS if Path(f).exists()), None)
    if args.hook and not font:
        sys.exit("No bold font found on this computer.")

    chain, top = LOOKS[args.style]
    chain += ("" if args.style != "count" else
              f";[v0]drawbox=x=0:y=1896:w=iw:h=24:color=black@0.5:t=fill[vb];color=c=0xFFCF3F:s=1080x24:r=30[bar];[vb][bar]overlay=x='-w+w*t/{args.length}':y=1896:shortest=1[v0c]")
    hook = " ".join(args.hook.split())
    lines = textwrap.wrap(hook, 18)[:3]
    size = 92 if len(lines) < 3 else 76
    OUT.mkdir(parents=True, exist_ok=True)
    name = re.sub(r"[^\w-]+", "-", hook or args.video.stem).strip("-").lower()[:50] or "clip"
    target, n = OUT / f"{name}.mp4", 2
    while target.exists():
        target, n = OUT / f"{name}-{n}.mp4", n + 1

    with tempfile.TemporaryDirectory() as tmp:
        # Running from this folder keeps the filter free of paths and quotes that need escaping.
        last = "v0c" if args.style == "count" else "v0"
        if lines:
            shutil.copy(font, Path(tmp) / "font.ttf")
        for i, line in enumerate(lines):
            (Path(tmp) / f"line{i}.txt").write_text(line, encoding="utf-8")
            chain += (f";[{last}]drawtext=fontfile=font.ttf:textfile=line{i}.txt:expansion=none:fontsize={size}:"
                      f"fontcolor=white:borderw=10:bordercolor=black:x=(w-text_w)/2:y={top + i * int(size * 1.15)}[v{i + 1}]")
            last = f"v{i + 1}"
        done = subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-ss", str(args.start), "-t", str(args.length),
             "-i", str(args.video.resolve()), "-filter_complex", chain, "-map", f"[{last}]", "-map", "0:a?",
             "-r", "30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
             "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(target.resolve())],
            cwd=tmp, capture_output=True, text=True, errors="replace")
    if done.returncode:
        target.unlink(missing_ok=True)
        sys.exit("ffmpeg failed: " + (done.stderr.strip().splitlines() or ["no details"])[-1])
    print(f"CLIP clips/out/{target.name}")


if __name__ == "__main__":
    main()
