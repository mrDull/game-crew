"""Gets the two free programs that open videos, the first time they're needed. They go in data/bin and nothing else on the computer changes.

ffmpeg is locked to one exact version. yt-dlp has to stay current or links stop working, so it's refreshed every two weeks.
"""
import hashlib
import io
import json
import os
import platform
import shutil
import stat
import subprocess
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

BIN = Path(__file__).resolve().parent.parent / "data" / "bin"
HOST = "https://files.pythonhosted.org/packages/"
FFMPEG = {
    "mac-arm": ("dc/4d/6dd3d55215c69761ffcdd5042ac761cc8b70f2777f363e0e7850336523d0/imageio_ffmpeg-0.8.2-py3-none-macosx_12_0_arm64.whl", "113f7c0b6ea4bbc67005ddb0d8b63ed27a35b01c13c79ea9c459442f627aa4f3"),
    "mac-intel": ("9a/ba/3fec33193ac1ac28eb1a096d753955fa1db6cb09affc9eb935f3f6abbb2f/imageio_ffmpeg-0.8.2-py3-none-macosx_10_13_x86_64.whl", "f9cbd6416cf0238f0e94167d91b3326b22d4588eeae1fd788c2e7cac9fc0c7c5"),
    "windows": ("d9/07/73b19acba7237928a8199c5526d9370b842bf51db457c4cbe835d7d2b9cd/imageio_ffmpeg-0.8.2-py3-none-win_amd64.whl", "c5d528e1daa9c17c71d7a600c31e1a0983ca739a20dd014159b2b7431b0b1ea7"),
    "linux": ("5d/14/3b70aad546d18016d41ab45f41046ea0ab857a9b353fdf12f3f07a7a6f15/imageio_ffmpeg-0.8.2-py3-none-manylinux_2_28_x86_64.whl", "4749aa8d7c46c0c194373e97d0dba0b8cee66cd1c4fcea84a91ac37d46f79dc1")}


def get(url, want):
    with urllib.request.urlopen(url, timeout=120) as res:
        data = res.read(120_000_000)
    if hashlib.sha256(data).hexdigest() != want:
        sys.exit("The download came through broken. Try again.")
    return data


def put(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(f"{path.name}.{os.getpid()}.part")
    part.write_bytes(data)
    part.replace(path)


def ffmpeg():
    """Where ffmpeg is. Yours if you have it, otherwise our own copy."""
    yours = shutil.which("ffmpeg")
    if yours:
        return yours
    ours = BIN / ("ffmpeg.exe" if os.name == "nt" else "ffmpeg")
    if not ours.exists():
        kind = "windows" if os.name == "nt" else "linux" if sys.platform != "darwin" else "mac-arm" if platform.machine() == "arm64" else "mac-intel"
        print("Getting ffmpeg, which opens videos. Only the first time.", flush=True)
        try:
            wheel = zipfile.ZipFile(io.BytesIO(get(HOST + FFMPEG[kind][0], FFMPEG[kind][1])))
        except OSError as err:
            sys.exit(f"Couldn't get ffmpeg: {err}. Check the internet and try again.")
        name = next(n for n in wheel.namelist() if "/binaries/ffmpeg" in n)
        put(ours, wheel.read(name))
        ours.chmod(ours.stat().st_mode | stat.S_IXUSR)
    return str(ours)


def ytdlp():
    """Makes `import yt_dlp` work and gives back the files it came from."""
    if sys.version_info < (3, 11):
        sys.exit("Video links need Python 3.11 or newer. The Afterdark app brings its own. Or download the video and attach the file.")
    mark = BIN / "yt-dlp.json"
    try:
        have = json.loads(mark.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        have = {"files": [], "at": 0}
    files = [BIN / f for f in have["files"]]
    fine = bool(files) and all(f.exists() for f in files)
    if not fine or time.time() - have["at"] > 14 * 86400:
        try:
            new = []
            for package in ("yt-dlp", "yt-dlp-ejs"):
                with urllib.request.urlopen(f"https://pypi.org/pypi/{package}/json", timeout=30) as res:
                    wheel = next(u for u in json.load(res)["urls"] if u["filename"].endswith("-py3-none-any.whl"))
                target = BIN / Path(wheel["filename"]).name
                if not wheel["url"].startswith(HOST):
                    sys.exit("The download address looked wrong, so nothing was downloaded.")
                if not target.exists():
                    put(target, get(wheel["url"], wheel["digests"]["sha256"]))
                new.append(target)
            put(mark, json.dumps({"files": [f.name for f in new], "at": time.time()}).encode())
            for old in BIN.glob("yt_dlp*.whl"):
                if old not in new:
                    try:
                        old.unlink()
                    except OSError:
                        pass  # Windows keeps a file that's in use
            files = new
        except (OSError, StopIteration, KeyError, ValueError) as err:
            if not fine:
                sys.exit(f"Couldn't get yt-dlp: {err}. Check the internet and try again.")
    sys.path[:0] = [str(f) for f in files]
    return files


def run_ytdlp(args, timeout=900):
    paths = [str(f) for f in ytdlp()]
    node = ["--js-runtimes", "node"] if shutil.which("node") else []
    return subprocess.run([sys.executable, "-c", f"import sys; sys.path[:0]={paths!r}; import yt_dlp; yt_dlp.main()", "--ignore-config", "--no-playlist", "--no-warnings", *node, *args],
                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
