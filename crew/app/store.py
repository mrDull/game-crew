"""Where things are kept, and reading and saving them."""
import json
import os
import time
import uuid
from pathlib import Path

APP = Path(__file__).resolve().parent
ROOT = APP.parent
DATA = ROOT / "data"
PICTURES = {".png", ".jpg", ".jpeg", ".webp"}


class UserError(Exception):
    pass


def load(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(f"{path.name}.{uuid.uuid4().hex[:8]}.part")
    part.write_text(json.dumps(value, indent=1), encoding="utf-8")
    for attempt in range(20):
        try:
            return os.replace(part, path)
        except PermissionError:  # Windows won't swap a file while something is reading it
            time.sleep(.05)
    part.unlink(missing_ok=True)
    raise UserError(f"Couldn't save {path.name}. Something else has it open.")


def made():
    """Things the crew makes that are worth showing, with when each last changed."""
    found = {}
    for base, kinds in (("library", PICTURES), ("games", PICTURES | {".md"}), ("reports", {".md"}), ("clips/out", {".mp4"})):
        for f in (ROOT / base).rglob("*") if (ROOT / base).exists() else []:
            name = f.relative_to(ROOT).as_posix()
            if f.suffix.lower() in kinds and "palette" not in f.name and "texture" not in f.name and f.name not in ("colormap.png", "pattern.png") and f.name != "trends.md" and not name.startswith(("library/free/", "library/packs/")) and not f.stem.endswith(("_color", "_normal", "_rough", "_metal")):
                try:
                    found[name] = f.stat().st_mtime
                except OSError:
                    continue  # it moved while we were looking
    return found
