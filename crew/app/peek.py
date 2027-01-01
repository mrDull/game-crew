"""Keeps what each run was told, thought, did and got back, so the owner can look over their shoulder. It stays on this computer."""
import json
import re
import threading
import time

import plays
from store import DATA, UserError

FOLDER = DATA / "peek"
NAME = re.compile(r"\d{10,13}-[0-9a-z]{4,12}")
LONGEST, BIGGEST, KEPT = 20_000, 8_000_000, 60


class Peek:
    def __init__(self, key, label, engine, mode):
        FOLDER.mkdir(parents=True, exist_ok=True)
        for old in sorted(FOLDER.glob("*.jsonl"))[:-KEPT]:
            old.unlink(missing_ok=True)
        self.id = f"{int(time.time() * 1000)}-{key}"
        self.path, self.lock, self.size = FOLDER / f"{self.id}.jsonl", threading.Lock(), 0
        self.calls = {}  # tool call id -> who made it and what it was
        self.note("run", "", label[:300], engine=engine, mode=mode, key=key)

    def note(self, kind, who, text, **more):
        text = text if isinstance(text, str) else json.dumps(text, indent=1, ensure_ascii=False)
        if not text.strip() and kind not in ("end", "do", "got"):
            return
        if len(text) > LONGEST:
            text = text[:LONGEST] + f"\n\n[{len(text) - LONGEST:,} more letters left out]"
        line = json.dumps({"kind": kind, "who": who, "text": text, "t": time.time(), **more}, ensure_ascii=False) + "\n"
        with self.lock:
            self.size += len(line)
            if self.size > BIGGEST and kind != "end":
                return
            try:
                with open(self.path, "a", encoding="utf-8") as f:
                    f.write(line)
            except OSError:
                pass  # never worth stopping a job over

    def did(self, call, who, what, args):
        self.calls[call] = (who, what)
        self.note("do", who, args, what=what)

    def got(self, call, result, bad=False):
        who, what = self.calls.pop(call, ("", ""))
        if what:
            words = plain(result)
            try:
                plays.caught(words)
            except (UserError, OSError, ValueError, TypeError, KeyError):
                pass
            self.note("got", who, words, what=what, bad=bool(bad))


class Beside:
    """A helper's lines, written into the same story as whoever gave them the job."""
    def __init__(self, book, agent):
        self.book, self.agent, self.id = book, agent, book.id

    def name(self, who):
        return self.agent if who == "lead" else who

    def note(self, kind, who, text, **more):
        self.book.note(kind, self.name(who), text, **more)

    def did(self, call, who, what, args):
        self.book.did((self.agent, call), self.name(who), what, args)

    def got(self, call, result, bad=False):
        self.book.got((self.agent, call), result, bad)


def plain(result):
    """The words in a tool's answer."""
    if isinstance(result, list):
        return "\n".join(plain(r) for r in result)
    if isinstance(result, dict):
        if isinstance(result.get("text"), str):
            return result["text"]
        if result.get("type") == "image":
            return "[a picture]"
        if "content" in result:
            return plain(result["content"])
        return json.dumps(result, indent=1, ensure_ascii=False)
    return "" if result is None else str(result)


def runs():
    out = []
    for f in sorted(FOLDER.glob("*.jsonl"), reverse=True) if FOLDER.exists() else []:
        try:
            with open(f, encoding="utf-8") as file:
                first = json.loads(file.readline())
            out.append({"id": f.stem, "key": first["key"], "label": first["text"], "engine": first["engine"], "mode": first["mode"], "t": first["t"]})
        except (OSError, ValueError, KeyError):
            continue
    return out


def read(name, after):
    """Everything written after a spot in the file, and the new spot."""
    path = FOLDER / f"{name}.jsonl"
    if not NAME.fullmatch(name) or not path.is_file():
        raise UserError("That one's gone. Only the last 60 are kept.")
    with open(path, "rb") as f:
        f.seek(max(after, 0))
        data = f.read(1_500_000)
    data = data[:data.rfind(b"\n") + 1]  # the last line may still be on its way
    rows = []
    for line in data.splitlines():
        try:
            rows.append(json.loads(line))
        except ValueError:
            continue
    return {"rows": rows, "next": max(after, 0) + len(data)}
