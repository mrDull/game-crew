"""Packed inside the app. Puts Game Crew's files in the home folder the first time and after an update, then starts it."""
import hashlib, json, os, runpy, sys, zipfile
from pathlib import Path

home = Path(os.environ.get("GAMECREW_HOME") or Path.home() / "Game Crew")
mark = home / "data" / "installed.json"
YOURS = ("playbook/", ".claude/", "library/", "reports/")  # keep anything you changed here


def unpack():
    """True if the files changed."""
    with zipfile.ZipFile(Path(sys.argv[0]).resolve()) as z:
        version = z.read("version").decode()
        try:
            had = json.loads(mark.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            had = {}
        if had.get("version") == version and (home / "app" / "window.py").exists():
            return False
        files = {}
        for name in z.namelist():
            if not name.startswith("kit/") or name.endswith("/"):
                continue
            short, data = name[4:], z.read(name)
            files[short] = hashlib.sha256(data).hexdigest()
            target = home / short
            if target.exists() and short.startswith(YOURS):
                if hashlib.sha256(target.read_bytes()).hexdigest() != had.get("files", {}).get(short):
                    continue
            elif short.startswith(("library/", "reports/")) and short in had.get("files", {}):
                continue  # you deleted it
            try:
                if target.read_bytes() == data:
                    continue  # nothing new, so its date stays too. A new date would look like new work
            except OSError:
                pass
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        mark.parent.mkdir(parents=True, exist_ok=True)
        mark.write_text(json.dumps({"version": version, "files": files}), encoding="utf-8")
        return True


changed = unpack()
os.chdir(home)
window = home / "app" / "window.py"
sys.argv = [str(window), "--serve", *(["--fresh"] if changed else [])]
runpy.run_path(str(window), run_name="__main__")
