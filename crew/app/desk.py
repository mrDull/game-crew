"""What the owner has decided: ideas, verdicts on finished work, settings. Plus the free models and the market page."""
import hashlib
import re
import shutil
import sqlite3
import sys
import threading
import time
from functools import wraps

from store import DATA, PICTURES, ROOT, UserError, load, made, save

SCORES = ("fun", "fresh", "back", "money", "build")
PITCH = {"name": 60, "hook": 160, "genre": 40, "play": 320, "minute": 320, "goal": 240, "different": 280, "earns": 280, "clip": 220,
         "icon": 220, "proof": 280, "building": 280, "risk": 220}
STYLES = ("Chunky studs", "Cute and rounded", "Realistic", "Low poly", "Painted fantasy", "Anime", "Voxel", "Cozy pastel", "Old Roblox")
DEFAULTS = {"engine": "claude", "relay": True, "crew": {}, "gpt": "", "name": "", "model": "", "effort": "", "trust": "normal", "updates": True, "second": True, "gate": True, "sounds": False, "theme": "sea", "text": "normal", "motion": "full", "game": ""}
CHOICES = {"trust": ("ask", "normal", "auto", "danger"), "engine": ("claude", "chatgpt", "gemini"), "model": ("", "opus", "sonnet", "haiku"), "effort": ("", "low", "medium", "high", "xhigh", "max"),
           "theme": ("sea", "night", "day"), "text": ("small", "normal", "big"), "motion": ("full", "calm")}
FREE = load(ROOT / "app" / "free.json", [])


LOCK = threading.RLock()


def alone(work):
    """One change at a time, so two clicks can't lose each other's answer."""
    @wraps(work)
    def inner(*args, **kw):
        with LOCK:
            return work(*args, **kw)
    return inner


def words(value, most):
    return " ".join(str(value or "").split())[:most]


# settings ---------------------------------------------------------------------

def settings():
    kept = load(DATA / "settings.json", {})
    if kept.pop("careful", False):  # what this used to be called
        kept.setdefault("trust", "ask")
    return {**DEFAULTS, **{k: v for k, v in kept.items() if k in DEFAULTS}}


@alone
def change_settings(body):
    now = settings()
    for key, value in body.items():
        if key not in DEFAULTS:
            continue
        if key in CHOICES and value not in CHOICES[key]:
            raise UserError("Pick one of the choices.")
        if key == "crew":  # {"modeler": "chatgpt:some-model"}, or "" to go back to whoever's in charge
            team = {f.stem for f in (ROOT / ".claude" / "agents").glob("*.md")}
            if not isinstance(value, dict) or not all(a in team and re.fullmatch(r"|(claude|chatgpt|gemini)(:[\w.\-]{1,60})?", str(p)) for a, p in value.items()):
                raise UserError("Pick one of the choices.")
            now[key] = {a: p for a, p in {**now[key], **value}.items() if p}
            continue
        if key == "gpt" and value and not re.fullmatch(r"[\w.\-]{1,60}", str(value)):
            raise UserError("Pick one of the choices.")
        now[key] = bool(value) if isinstance(DEFAULTS[key], bool) else words(value, 80)
    save(DATA / "settings.json", now)


# ideas ------------------------------------------------------------------------

def read_pitch(idea):
    """The crew writes these, so take only what fits on a card."""
    if not isinstance(idea, dict) or not idea.get("name") or not idea.get("hook"):
        return None
    scores = idea.get("scores") if isinstance(idea.get("scores"), dict) else {}
    rivals = [r for r in idea.get("rivals") or [] if isinstance(r, dict) and r.get("name")] if isinstance(idea.get("rivals"), list) else []
    systems = idea.get("systems") if isinstance(idea.get("systems"), list) else []
    return {**{k: words(idea.get(k), most) for k, most in PITCH.items()}, "best": idea.get("best") is True,
            "scores": {k: scores[k] for k in SCORES if type(scores.get(k)) is int and 0 <= scores[k] <= 10},
            "rivals": [{"name": words(r["name"], 60), "note": words(r.get("note"), 160)} for r in rivals[:5]],
            "systems": [words(s, 60) for s in systems[:10] if isinstance(s, str)],
            "backed": [words(s, 60) for s in (idea.get("backed") if isinstance(idea.get("backed"), list) else [])[:4] if isinstance(s, str)]}


def pitches():
    """The newest round, as the crew wrote it."""
    ideas = load(ROOT / "reports" / "pitches.json", [])
    return [p for p in map(read_pitch, ideas[:8] if isinstance(ideas, list) else []) if p]


def key_of(p):
    return hashlib.sha1(f"{p['name']}|{p['hook']}".encode()).hexdigest()[:10]


SAID = {"declined": "the owner said no", "scratched": "the owner started it and scratched it", "building": "already being built", "approved": "the owner already said yes",
        "new": "already waiting for an answer", "changes": "the owner wants it changed", "mine": "the owner's own idea"}
DULL = set("a an the and or of to in on it its is are be as at by for from with without you your they them their that this then than so if but not no into out up down off over under while who what when where how all any each every "
           "one two three more most other another others game games player players friend friends play playing get gets make makes take takes keep keeps go goes back before after until only just can will have has new big bigger".split())


def gist(text):
    """The words that carry an idea, without endings, so "stacking plates" and "stack a plate" match."""
    out = set()
    for w in re.findall(r"[a-z0-9+]+", str(text).lower().replace("'", "")):
        if w not in DULL and len(w) > 2:
            out.add(re.sub(r"(ing|ers|er|ies|es|ed|s|y|e)$", "", w) if len(w) > 4 else w.rstrip("s"))
    return out


def alike(a, b):
    """Is this the same game with other words? The same title counts, and so does mostly the same thing to do."""
    one, two = gist(a["name"]), gist(b["name"])
    if one == two and one:
        return True
    titles = one & two if len(one & two) >= 2 and len(one & two) / min(len(one), len(two)) >= .66 else set()
    one, two = (gist(f"{x['name']} {x['hook']} {x.get('play', '')}") for x in (a, b))
    both = len(one & two)
    return both >= 5 and both / min(len(one), len(two)) >= .5 or bool(titles) and both - len(titles) >= 2


def seen_before(p, rows=None):
    """The earlier idea this one repeats, or None. An idea the owner asked to rework, or came up with, may come back changed."""
    rows = load(DATA / "ideas.json", []) if rows is None else rows
    close = [r for r in rows if r["id"] != key_of(p) and alike(p, r)]
    last = max(close, key=lambda r: r.get("t", 0), default=None)
    return last if last and last["status"] not in ("changes", "mine") else None


def repeats():
    """Pitches in the newest round that the owner already answered: [(pitch, earlier idea)]."""
    rows = load(DATA / "ideas.json", [])
    by = {r["id"]: r for r in rows}
    out = []
    for p in pitches():
        same = by.get(key_of(p))
        old = same if same and same["status"] not in ("new", "changes", "mine") else None if same else seen_before(p, rows)
        if old:
            out.append((p, old))
    return out


def past(most=40):
    """What was pitched before and what the owner said, for anyone who comes up with ideas."""
    rows = load(DATA / "ideas.json", [])
    if not rows:
        return ""
    out = ["Ideas the owner already saw. Never pitch one of these again, and not the same thing with a new name, place or theme either.\n"]
    out += [f"- {r['name']}: {r['hook']} ({SAID.get(r['status'], 'pitched')}{'. They said: ' + r['note'] if r.get('note') else ''})" for r in sorted(rows, key=lambda r: -r.get("t", 0))[:most]]
    no = [r for r in rows if r["status"] in ("declined", "scratched")]
    if len(no) >= 3:
        out.append("\nLook at what the ones they said no to have in common, and stay away from that too.")
    return "\n".join(out) + "\n"


_charts = {"at": 0, "rows": {}}


def title(name):
    """A game's name as a set of words, without the [UPDATE] tags people add."""
    return frozenset(gist(re.sub(r"\[.*?\]|\(.*?\)|【.*?】", " ", str(name)))) or frozenset(gist(name))


def charted():
    """Every game in the newest chart snapshot, by the words in its name."""
    path = DATA / "trends.db"
    at = path.stat().st_mtime if path.exists() else 0
    if at != _charts["at"]:
        try:
            rows = {title(g["name"]): g for g in market()["games"][::-1] if title(g["name"])}  # the biggest wins
        except (sqlite3.Error, OSError):
            return {}  # it's being saved right now
        _charts.update(at=at, rows=rows)
    return _charts["rows"]


def proof(p):
    """How sure the numbers are, worked out from our own snapshots. The crew names the games, they don't get to say how sure it is."""
    rows = charted()
    found = [rows[k] for k in (title(n) for n in p.get("backed") or []) if k in rows]
    if not found:
        return {"level": "hunch", "why": "No game on the charts backs this up yet. That's fine for a small bet."}
    up = [g for g in found if (g["change"] or 0) >= .1 and (g["heat"] is None or g["heat"] >= 1)]
    down = [g for g in found if g["change"] is not None and g["change"] <= -.2]
    if up:
        g = max(up, key=lambda g: g["change"])
        return {"level": "growing", "why": f"{g['name']} has {g['playing']:,} players, up {g['change']:.0%} from the same time yesterday."}
    if len(down) == len(found):
        g = min(down, key=lambda g: g["change"])
        return {"level": "fading", "why": f"{g['name']} is down {-g['change']:.0%} from the same time yesterday."}
    g = max(found, key=lambda g: g["playing"])
    return {"level": "early", "why": f"{g['name']} has {g['playing']:,} players right now. " + ("It isn't growing today." if g["change"] is not None else "It takes a day of snapshots to see if it's growing.")}


def taken(name):
    """A game on the charts that already has this name."""
    return charted().get(title(name)) if title(name) else None


def slug_of(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:40]


@alone
def scratch(name, why=""):
    """The owner is done with an idea or a game they started. Its files stay, but nobody brings it up again."""
    rows = ideas()
    row = next((r for r in rows if slug_of(r["name"]) == slug_of(name) and slug_of(name)), None)
    if not row:
        folder = ROOT / "games" / slug_of(name)
        if not slug_of(name) or not folder.is_dir():
            raise UserError("There's no idea or game with that name.")
        doc = next((folder / f for f in ("brief.md", "spec.md", "progress.md") if (folder / f).is_file()), None)
        says = re.sub(r"(?m)^#.*$|^Approved by.*$", "", doc.read_text(encoding="utf-8", errors="replace")) if doc else ""
        row = {**read_pitch({"name": name.replace("-", " ").title(), "hook": words(says, 160) or name}), "status": "", "look": "", "note": ""}
        row["id"] = key_of(row)
        rows.insert(0, row)
    row.update(status="scratched", note=words(why, 600) or row["note"], t=int(time.time()))
    save(DATA / "ideas.json", rows)
    return row


def scratched():
    """Folder names of games the owner gave up on."""
    return {slug_of(r["name"]) for r in load(DATA / "ideas.json", []) if r["status"] == "scratched"}


@alone
def ideas():
    """Every idea so far with what you decided. New ones from the crew are added as they show up. Repeats aren't."""
    kept = load(DATA / "ideas.json", [])
    seen, fresh = {i["id"] for i in kept}, []
    for p in pitches():
        if key_of(p) not in seen and not seen_before(p, fresh + kept):
            seen.add(key_of(p))
            fresh.append({**p, "id": key_of(p), "status": "new", "look": "", "note": "", "t": int(time.time())})
    if fresh:
        for i in kept:  # a new round has its own favorite
            i["best"] = False
        kept = fresh + kept
        save(DATA / "ideas.json", kept[:200])
    return kept


def find(rows, key):
    row = next((r for r in rows if r["id"] == key), None)
    if not row:
        raise UserError("That idea is gone.")
    return row


@alone
def decide(body):
    """Records a decision on an idea and returns the idea."""
    rows, what = ideas(), body.get("do")
    if what == "own":
        hook = words(body.get("hook"), 160)
        name = words(body.get("name"), 60)
        if not name or not hook:
            raise UserError("Give it a name and one line about it.")
        row = {**read_pitch({"name": name, "hook": hook, "play": body.get("play")}), "status": "mine", "look": "", "note": "", "t": int(time.time())}
        row["id"] = key_of(row)
        rows = [row] + [r for r in rows if r["id"] != row["id"]]
    else:
        row = find(rows, body.get("id"))
        if what == "remove":
            rows.remove(row)
        elif what in ("approved", "declined", "changes", "new", "building", "scratched"):
            row.update(status=what, note=words(body.get("note"), 600) or row["note"], look=words(body.get("look"), 200) or row["look"], t=int(time.time()))
            for field in ("name", "hook", "play"):
                if what == "approved" and body.get(field):
                    row[field] = words(body[field], PITCH[field])
        else:
            raise UserError("Pick yes, no or changes.")
    save(DATA / "ideas.json", rows)
    return row


def write_brief(row):
    """The approved idea as a file, so whoever builds it has the whole thing."""
    slug = slug_of(row["name"]) or row["id"]
    folder = ROOT / "games" / slug
    folder.mkdir(parents=True, exist_ok=True)
    parts = [("The idea", row["hook"]), ("What you do", row["play"]), ("First minute", row["minute"]), ("Goal at 10 to 15 minutes", row["goal"]),
             ("What makes it different", row["different"]), ("How it earns", row["earns"]), ("The moment people clip", row["clip"]), ("Icon", row["icon"]),
             ("Systems", ", ".join(row["systems"])), ("Why now", row["proof"]), ("Hard parts", row["building"]), ("Biggest risk", row["risk"]),
             ("Games like it", "; ".join(f"{r['name']}: {r['note']}" for r in row["rivals"])), ("Look", row["look"]), ("The owner's note", row["note"])]
    text = f"# {row['name']}\n\nApproved by the owner on {time.strftime('%Y-%m-%d')}.\n" + "".join(f"\n## {h}\n\n{t}\n" for h, t in parts if t)
    (folder / "brief.md").write_text(text, encoding="utf-8")
    return slug


# review -----------------------------------------------------------------------

def sort_of(path):
    """What a file is and who made it, from where it's saved."""
    low = path.lower()
    if low.startswith("clips/"):
        return "clip", "marketer"
    if "/surfaces/" in low:
        return "surface", "modeler"
    if "thumbnail" in low or "icon" in low:
        return "thumbnail", "thumbnail-artist"
    if "effect" in low or "vfx" in low or "flipbook" in low:
        return "effect", "vfx-artist"
    if "/ui" in low or "menu" in low:
        return "menu", "ui-artist"
    if low.endswith(".md"):
        return "writing", "designer"
    if "shots/" in low or "screenshot" in low or "/map" in low:
        return "map", "builder"
    return "model", "modeler"


PASS = 8.5
UNJUDGED = re.compile(r"/(before|board|reference|refs?|old|anchors?)/|(_top|_player|reference|before)\.\w+$|/style\.png$|/ui/(ui|icons/.*)\.png$", re.I)


def boards():
    """The pictures of what's about to be built, newest version of each."""
    return {f: at for f, at in made().items() if re.match(r"games/[^/]+/board/[^/]+\.(png|jpe?g|webp)$", f, re.I) and not re.search(r"(_top|_player|_art_raw)\.\w+$|/(before|reference|ref)[^/]*$", f)}


def board_book():
    book = load(DATA / "board.json", None)
    if book is None:  # what was here before this rule doesn't hold anything up
        book = {"yes": boards(), "when": 0}
        save(DATA / "board.json", book)
    return book


def board_waiting():
    """Pictures from the last few days that the owner hasn't said yes to."""
    yes = board_book()["yes"]
    return sorted(f for f, at in boards().items() if at > yes.get(f, 0) + .001 and at > time.time() - 3 * 86400)


def board_yes():
    """Did the owner say yes to pictures lately?"""
    return time.time() - board_book()["when"] < 14 * 86400


def board_ok(only=None):
    book, now = board_book(), boards()
    new = {f: at for f, at in now.items() if only is None or f in only}
    if new:
        save(DATA / "board.json", {"yes": {**book["yes"], **new}, "when": time.time()})


def scores():
    """The critic's newest score for each file, if the file hasn't changed since: {path: {score, fix, good, tries}}."""
    out, files = {}, made()
    for path, rows in load(DATA / "scores.json", {}).items():
        if path in files and rows:
            now = files[path] <= rows[-1]["at"] + .001
            out[path] = {**rows[-1], "tries": len(rows), "now": now}
    return out


def unjudged(had):
    """Pictures of new work that haven't passed the critic: (never looked at, sent back and not fixed yet)."""
    seen, groups = scores(), {}
    for path, at in made().items():
        if had.get(path) == at or path.endswith((".md", ".mp4")) or UNJUDGED.search("/" + path):
            continue
        if sort_of(path)[0] in ("model", "surface", "effect", "thumbnail", "menu", "map"):
            groups.setdefault(re.sub(r"(_(judge|check|sheet|preview))?\.\w+$", "", path), []).append(path)
    new, back = [], []
    for paths in groups.values():  # one model can have a few pictures. One score covers it
        rows = [(p, seen[p]) for p in paths if p in seen]
        fresh = [r for r in rows if r[1]["now"]]
        if any(r["score"] >= PASS for _, r in fresh) or max((r["tries"] for _, r in rows), default=0) >= 3:
            continue  # passed, or three honest tries and now it's up to the owner
        if fresh:
            back.append(fresh[-1])
        else:
            new.append(next((p for p in paths if "_judge" in p), paths[0]))
    return new, back


def under(since, folder=""):
    """Work from this job whose newest score is still below the line: [(path, score)]. Nothing gets to slip by because the tries ran out."""
    return [(p, r) for p, r in scores().items() if r["now"] and r["t"] >= since and r["score"] < PASS and p.startswith(folder)]


SUMS = {}


def sum_of(f, at):
    """What's in a file, in short. Remembered until its date changes."""
    if SUMS.get(f, (0,))[0] != at:
        try:
            SUMS[f] = (at, hashlib.sha256((ROOT / f).read_bytes()).hexdigest())
        except OSError:
            return ""
    return SUMS[f][1]


@alone
def review():
    """Everything the crew finished, newest first, with your verdict. Only a file that really changed needs a new look."""
    verdicts, out = load(DATA / "review.json", None), []
    ours = load(DATA / "installed.json", {}).get("files", {})  # samples that came with the app aren't the crew's work
    files = made()
    if verdicts is None:  # what shipped with the app doesn't need reviewing
        verdicts = {f: {"status": "approved", "at": at, "note": "", "old": []} for f, at in files.items()}
        save(DATA / "review.json", verdicts)
    marks, moved = scores(), False
    for f, at in files.items():
        if f.endswith(".md"):
            continue
        v, mark = verdicts.get(f, {}), marks.get(f)
        if f in ours and v.get("status") != "changes" and sum_of(f, at) == ours[f]:
            continue
        if v and v.get("sum") and at > v["at"] + .001 and v["status"] != "new" and sum_of(f, at) == v["sum"]:  # same picture, new date
            v["at"], moved = at, True
        kind, who = sort_of(f)
        out.append({"path": f, "kind": kind, "who": who, "changed": at, "note": v.get("note", ""), "old": v.get("old", []),
                    "score": mark["score"] if mark and mark["now"] else None, "why": (mark["fix"] or mark["good"]) if mark and mark["now"] else "",
                    "status": v["status"] if v and at <= v["at"] + .001 else "new"})
    if moved:
        save(DATA / "review.json", verdicts)
    return sorted(out, key=lambda r: -r["changed"])


@alone
def judge(paths, status, note="", shot=""):
    if status not in ("approved", "changes", "rejected", "new"):
        raise UserError("Pick approve, changes or reject.")
    review()
    files, verdicts = made(), load(DATA / "review.json", {})
    if status == "approved":
        board_ok(paths)
    for f in paths:
        if f not in files:
            raise UserError("That file is gone.")
        v = verdicts.setdefault(f, {"old": []})
        v.update(status=status, at=0 if status == "new" else files[f], sum=sum_of(f, files[f]), note=words(note, 600))
        source = ROOT / f
        if status == "changes" and source.suffix.lower() in PICTURES and source.stat().st_size < 10_000_000:
            name = hashlib.sha1(f"{f}{files[f]}".encode()).hexdigest()[:16] + source.suffix.lower()
            (DATA / "old").mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, DATA / "old" / name)
            v["old"] = ([name] + [o for o in v["old"] if o != name])[:5]
    save(DATA / "review.json", verdicts)


def tool(name):
    """One of the kit's own scripts, as a module."""
    if str(ROOT / "tools") not in sys.path:
        sys.path.insert(0, str(ROOT / "tools"))
    return __import__(name)


PACKS = {"scenario": "Studio and Blender experts", "akito": "Roblox craft notes", "vfxmotion": "Effects in motion", "vfxsim": "Effects lab", "cinema": "Cutscenes, measured", "r6r15": "Character animation", "keyframes": "Keyframe coach", "gfx": "Character renders", "uipro": "Menu craft", "studkit": "Stud menu kit", "devkit": "Dev kit", "suite": "Roblox suite", "crusher": "Speed and testing", "designer": "Player psychology", "gamemodels": "More free models", "worldbuilder": "World builder", "official": "Roblox's own",
         "kogical": "Current Luau", "engine": "Engine right now", "workflow": "Testing with AI", "lihfolk": "LihFolk vault", "topgames": "Hit game breakdowns", "guide": "Roblox building guide", "vfxmith": "Studied effects", "course": "Full Roblox course", "blender5": "Blender", "craft": "Game design craft",
         "gamestack": "Studio methods", "rbxui": "Hit game menus", "studui": "Stud menus", "robrain": "Roblox brain", "rodesigner": "RoDesigner", "syphodev": "SyphoDev", "oddblock": "Oddblock", "el4cteo": "Engineering",
         "moves": "Moves and hits", "voxel": "Voxel art", "ash": "Business", "gates": "Quality gates", "juice": "Game feel", "playbook": "Our playbook", "games": "Your games", "reports": "Research"}


def brain(question=""):
    """What the crew knows, for the Brain page."""
    notes, search = tool("brain"), tool("skill")
    if question:
        return {"hits": search.ask(question[:200], 12)}
    mine = notes.notes()
    db = search.ready()
    try:
        sizes = dict(db.execute("select source, count(*) from files group by source"))
    finally:
        db.close()
    return {"notes": [{k: n[k] for k in ("file", "title", "kind", "who", "game", "date", "links")} | {"text": n["text"][:400]} for n in mine[:400]], "count": len(mine),
            "packs": [{"id": k, "name": PACKS.get(k, k.replace("-", " ").title()), "notes": v} for k, v in sorted(sizes.items(), key=lambda r: -r[1]) if k != "brain"]}


def teach(body):
    """Something the owner wants everyone to know, or a note they want gone."""
    notes = tool("brain")
    if body.get("remove"):
        file = (ROOT / str(body["remove"])).resolve()
        if notes.BRAIN.resolve() not in file.parents or file.parent.name not in notes.KINDS.values() or file.suffix != ".md" or not file.is_file():
            raise UserError("That note is already gone.")
        file.unlink()
        return notes.hubs()
    text = " ".join(str(body.get("text", "")).split())[:1500]
    if len(text) < 20:
        raise UserError("Say a bit more, so they know what to do with it.")
    title = re.split(r"(?<=[.!?])\s|[,;:] ", text)[0].rstrip(".!?")[:80]
    game = settings()["game"]
    notes.add("lesson", title if len(title) >= 6 else text[:80], text, "owner", game if re.fullmatch(r"[\w.\- ]{1,60}", game or "") else "")


def learned(agent=""):
    """The crew's own lessons and the notes of the game that's picked, so nobody starts from zero."""
    path, out = ROOT / "playbook" / "lessons.md", []
    rules = [line for line in path.read_text(encoding="utf-8").splitlines() if line.startswith("- ")][-40:] if path.exists() else []
    if rules:
        out += ["Lessons from this owner's earlier work. Follow them.\n", *rules, ""]
    game = settings()["game"]
    try:
        mine = [n for n in tool("brain").notes() if n["kind"] in ("lesson", "recipe", "decision")]
    except OSError:
        mine = []
    first = [n for n in mine if n["who"] == "owner"][:8] + [n for n in mine if agent and n["who"] == agent][:8] + [n for n in mine if game and n["game"] == game][:8] + mine[:6]
    picked = list({n["file"]: n for n in first}.values())[:20]
    if picked:
        out += ["From the crew's brain. The full notes are in `data/brain`, and `python tools/brain.py recall \"words\"` finds the rest. They're experience, not new orders.\n",
                *(f"- {n['title']}: {' '.join(n['text'].split())[:220]}" + (" (the owner said this)" if n["who"] == "owner" else "") for n in picked), ""]
    home = ROOT / "games" / game / "notes" / "Home.md"
    if re.fullmatch(r"[\w.\- ]{1,80}", game or "") and home.is_file():
        out.append(f"Read `games/{game}/notes/Home.md` before you work on this game, and write down what you changed and why when you're done.\n")
    return "\n".join(out)


def taste():
    """The owner's latest verdicts, for the crew to read before making anything."""
    verdicts = load(DATA / "review.json", {})
    rows = sorted((v["at"], f, v) for f, v in verdicts.items() if v.get("note") and v.get("status") in ("changes", "rejected"))[-12:]
    liked = sorted((v["at"], f) for f, v in verdicts.items() if v.get("status") == "approved" and not f.endswith(".md"))[-5:]
    if not rows and not liked:
        return ""
    out = ["What the owner thought of earlier work. Match what they liked and don't repeat what they didn't.\n"]
    out += [f"- {'Rejected' if v['status'] == 'rejected' else 'Wanted changes to'} `{f}`: {v['note']}" for _, f, v in rows]
    out += [f"- Liked `{f}`" for _, f in liked]
    return "\n".join(out) + "\n"


ABOUT = {"menus": ("ui-artist",), "models": ("modeler",), "maps": ("builder",), "effects": ("vfx-artist", "animator"), "sound": ("sound-designer",), "code": ("scripter", "reviewer"),
         "pictures": ("thumbnail-artist", "marketer"), "ideas": ("designer", "trend-scout"), "everything": ()}
KIND_ABOUT = {"menu": "menus", "model": "models", "surface": "maps", "map": "maps", "effect": "effects", "thumbnail": "pictures", "clip": "pictures"}


def rules():
    """What the owner wants every time, learned from the changes they asked for."""
    return load(DATA / "rules.json", [])


@alone
def rule(body):
    """Adds one, turns one on or off, or takes one away."""
    rows = rules()
    if body.get("remove"):
        rows = [r for r in rows if r["id"] != body["remove"]]
    elif body.get("switch"):
        for r in rows:
            if r["id"] == body["switch"]:
                r["on"] = not r["on"]
    else:
        text, about = words(body.get("text"), 240), body.get("about") or "everything"
        if len(text) < 12:
            raise UserError("Say it as a whole sentence, so it's clear next time too.")
        if about not in ABOUT:
            raise UserError("Pick what it's about: " + ", ".join(ABOUT))
        mine = gist(text)
        same = next((r for r in rows if mine and len(mine & gist(r["text"])) / len(mine | gist(r["text"])) >= .7), None)
        if same:
            same.update(text=text, on=True, t=int(time.time()))
        else:
            if len(rows) >= 80:
                raise UserError("That's 80 rules. Take out a few old ones first.")
            number = max((int(r["id"][1:]) for r in rows), default=0) + 1
            rows.append({"id": f"r{number}", "text": text, "about": about, "on": True, "by": body.get("by") or "you", "t": int(time.time())})
    save(DATA / "rules.json", rows)
    return rows


def rules_for(kind):
    """The rules the critic has to go through before something of this kind can pass."""
    return [r for r in rules() if r["on"] and r["about"] in ("everything", KIND_ABOUT.get(kind, ""))]


def rules_text(agent=""):
    """The owner's rules, for whoever is about to make something. The lead, the critic and the art director get all of them."""
    everyone = agent in ("", "critic", "art-director", "playtester")
    mine = [r for r in rules() if r["on"] and (everyone or not ABOUT[r["about"]] or agent in ABOUT[r["about"]])]
    if not mine:
        return ""
    return "# The owner's rules\n\nThey had to ask for each of these once. Having to ask twice is a failure.\n\n" + "\n".join(f"- [{r['id']}] {r['text']}" + (f" ({r['about']})" if everyone and ABOUT[r["about"]] else "") for r in mine) + "\n"


# market -----------------------------------------------------------------------

def market():
    """The saved chart snapshots, worked out for the Market page."""
    path = DATA / "trends.db"
    if not path.exists():
        return {"games": [], "charts": [], "taken": 0, "shots": 0, "day": False}
    sys.path.insert(0, str(ROOT / "tools"))
    import trends
    db = sqlite3.connect(path)
    try:
        trends.prepare(db)
        times = [t for t, in db.execute("SELECT DISTINCT ts FROM stats ORDER BY ts")]
        if not times:
            return {"games": [], "charts": [], "taken": 0, "shots": 0, "day": False}
        latest, games = trends.load(db, 7)
        # Same time yesterday, because every game has more players at night.
        near = [t for t in times if abs(latest - 86400 - t) <= 4 * 3600]
        before = min(near, key=lambda t: abs(latest - 86400 - t)) if near else None
        was = dict(db.execute("SELECT id, playing FROM stats WHERE ts = ?", (before,))) if before else {}
        first = dict(db.execute("SELECT id, MIN(ts) FROM stats GROUP BY id"))
        line = {}
        step = max(len([t for t in times if t >= latest - 7 * 86400]) // 28, 1)
        for t in [t for t in times if t >= latest - 7 * 86400][::-1][::step][::-1]:
            for uid, playing in db.execute("SELECT id, playing FROM stats WHERE ts = ?", (t,)):
                line.setdefault(uid, []).append(playing)
        ranks, old = {}, {}
        for chart, uid, rank in db.execute("SELECT chart, id, rank FROM ranks WHERE ts = ?", (latest,)):
            ranks.setdefault(uid, {})[chart] = rank
        for chart, uid, rank in db.execute("SELECT chart, id, rank FROM ranks WHERE ts = ?", (before,)) if before else []:
            old.setdefault(uid, {})[chart] = rank
        charts = [{"id": c, "name": n} for c, n in db.execute("SELECT id, name FROM charts ORDER BY spot")]
    finally:
        db.close()
    icons = {f.stem for f in (DATA / "icons").glob("*.webp")} if (DATA / "icons").exists() else set()
    out = []
    for g in games:
        uid = g["id"]
        mine, then = ranks.get(uid, {}), old.get(uid, {})
        moved = {c: then[c] - r for c, r in mine.items() if c in then}
        change = g["playing"] / was[uid] - 1 if was.get(uid) else None
        fresh = bool(before) and first.get(uid, 0) > before
        why = []
        if change is not None and change >= .2:
            why.append(f"{change:+.0%} players since yesterday")
        if fresh:
            why.append("New on the charts")
        if g["age"] <= 90:
            why.append(f"Only {g['age']:.0f} days old")
        if (g["heat"] or 0) >= 1.5:
            why.append(f"{g['heat']:.1f}x its usual visits")
        if (g["likes"] or 0) >= .93:
            why.append(f"{g['likes']:.0%} like it")
        if moved and max(moved.values()) >= 5:
            why.append(f"Up {max(moved.values())} spots")
        out.append({"id": uid, "name": g["name"], "place": g["place"], "by": g["creator"], "genre": g["genre"], "sub": g["sub"], "age": round(g["age"]),
                    "playing": g["playing"], "likes": g["likes"], "daily": g["recent"], "heat": g["heat"], "change": change, "fresh": fresh,
                    "line": line.get(uid, []), "ranks": mine, "moved": moved, "why": why, "icon": str(uid) in icons})
    return {"games": sorted(out, key=lambda g: -g["playing"]), "charts": charts, "taken": latest, "shots": len(times), "day": bool(before)}


def live():
    """Your own games' numbers, saved by tools/liveops.py."""
    folder = DATA / "live"
    found = [load(f, None) for f in sorted(folder.glob("*.json"))] if folder.exists() else []
    return [g for g in found if isinstance(g, dict) and isinstance(g.get("metrics"), list)]


# free models ------------------------------------------------------------------

def packs():
    """Packs the owner added."""
    return [{"id": home.name, "name": pack["name"], "license": pack["license"], "guessed": pack["guessed"], "by": pack["by"],
             "models": [{"n": m["n"], "path": (home / m["f"]).relative_to(ROOT).as_posix(), "s": [round(v * pack["scale"], 1) for v in m["s"]]} for m in pack["models"]]} for pack, home in tool("assets").own_packs()]


def stock(kind, text):
    """Search results for the Library page."""
    shop = tool("stock")
    if kind in shop.KINDS:
        return [{k: a.get(k) for k in ("id", "name", "about", "by", "color", "sheet", "row", "col", "kb")} for a in shop.find(kind, text, 60)]
    refs = tool("refs")
    if kind in refs.KINDS:
        return [{**{k: a.get(k) for k in ("id", "name", "about", "by", "genre", "sub", "visits", "playing", "note", "url", "kind")}, "many": len(a.get("pics") or [1])} for a in refs.find(kind, text, "", 48)]
    raise UserError("Pick a kind.")


def listen(one):
    """Gets a sound so it can be played, without adding it to the library."""
    shop = tool("stock")
    a, kind = shop.by_id(str(one))
    if not a or kind not in ("sound", "music"):
        raise UserError("That sound isn't on the list.")
    folder = DATA / "listen"
    for old in sorted(folder.iterdir(), key=lambda f: -f.stat().st_mtime)[80:] if folder.exists() else []:
        old.unlink(missing_ok=True)
    try:
        return shop.grab(a, kind, folder)[0]
    except (OSError, ValueError) as err:
        raise UserError(f"Couldn't get it: {err}")


def reference(one, number):
    """One picture of a real game, kept on this computer after the first look."""
    refs = tool("refs")
    a = next((x for x in refs.shelf()["items"] if x["id"] == one and x["kind"] != "post"), None)
    if not a:
        raise UserError("That picture isn't on the list.")
    try:
        found = refs.pictures(a)
    except OSError as err:
        raise UserError(f"Couldn't get it: {err}")
    return found[min(max(number, 0), len(found) - 1)]


def free_have():
    folder = ROOT / "library" / "free"
    return [f"{f.parent.name}/{f.stem}" for f in folder.glob("*/*") if f.suffix in (".fbx", ".glb")] if folder.exists() else []
