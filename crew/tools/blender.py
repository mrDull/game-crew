"""Run a script in Blender without opening its window.

  python tools/blender.py blender/example_pizza.py models/pizza

Looks for Blender in the usual install folders. To pick one, set BLENDER_EXE to its full path.
"""
import glob
import os
import re
import shutil
import subprocess
import sys


def opened_with():
    """The Blender that Windows opens .blend files with, wherever it's installed."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, r"blendfile\shell\open\command") as key:
            line = winreg.QueryValueEx(key, "")[0]
    except (ImportError, OSError):
        return []
    folder = os.path.dirname(re.match(r'"?([^"]+?\.exe)', line, re.I)[1]) if re.match(r'"?([^"]+?\.exe)', line, re.I) else ""
    exe = os.path.join(folder, "blender.exe")
    return [exe] if os.path.exists(exe) else []


def find():
    chosen = os.environ.get("BLENDER_EXE")
    if chosen:
        return chosen
    found = glob.glob(r"C:\Program Files\Blender Foundation\Blender *\blender.exe")
    found += glob.glob("/Applications/Blender*.app/Contents/MacOS/Blender")
    found += [p for p in (r"C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe",) if os.path.exists(p)] + opened_with()
    if found:
        return max(found, key=lambda p: [int(n) for n in re.findall(r"\d+", p)])
    return shutil.which("blender")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    exe = find()
    if not exe or not os.path.exists(exe):
        sys.exit("Blender not found. Install it from blender.org, or set BLENDER_EXE to blender.exe.")
    sys.exit(subprocess.call([exe, "-b", "--factory-startup", "--python-exit-code", "1",
                              "-P", sys.argv[1], "--", *sys.argv[2:]]))
