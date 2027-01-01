"""Builds a whole game as many small steps. Every step is a fresh worker who's told only what matters, and gets checked before the next one starts.

What's kept for each game, in data/builds/<game>/:
  state.json   the steps, how each one went, what the owner said, and the facts nobody may forget
  saves/       a list of every file after each finished step, so the owner can go back
  files/       the saved files themselves, one copy each
  inbox/       what the crew reported with tools/plan.py, picked up by the app
"""
import hashlib
import os
import re
import shutil
import threading
import time
import uuid

import desk
import plays
from store import DATA, ROOT, UserError, load, save

HOME = DATA / "builds"
LOCK = threading.RLock()
STAGES = {"plan": "Plan", "look": "Pictures", "core": "Rough version", "corner": "First finished corner", "world": "The map", "systems": "How it works",
          "menus": "Menus", "feel": "Effects and sound", "polish": "Polish", "ship": "Last checks"}
MODES = ("plan", "make", "build")
TRIES, KEEP, SAVES = 3, 40, 30
PLACES = (".rbxl", ".rbxlx")
LOOK_BACK = 8  # finished steps between two looks at everything that must not be forgotten

GUESS = (("horror", r"horror|scary|survive the night|hide"), ("story", r"story|mystery|roleplay|narrative"), ("tycoon", r"tycoon|factory|shop|farm|build"), ("coop", r"co-?op|team|heist|survival|dungeon|tower defen[sc]e"),
         ("rounds", r"round|party|minigame|battle|fighting|race|racing|pvp|shooter|hide and seek|social deduction"))


def guess(idea):
    """Which starting game is closest. Empty means the throw and collect one."""
    for text in (idea.get("genre"), idea.get("hook"), idea.get("play")):
        for kind, words in GUESS:
            if re.search(words, str(text or ""), re.I):
                return kind
    return ""


ASK = """Work out what to ask the owner before this game gets planned. Nothing gets built or planned in this step.

Read `games/{slug}/brief.md`, `playbook/questions.md`, the owner's rules and `python tools/ideas.py past`. Picture the whole game, and find the places where two good designers would build it differently. Those are the questions.

Write `games/{slug}/questions.json` the way the guide says: 5 to 8 questions that only make sense for this game. They get answered once, by tapping, and then nobody asks again, so make each one count."""
SPEC = """Plan this game properly. Nothing gets built in this step.

It starts from the working game in `{base}`, which already has saving, a shop and its own loop. Read its `Config.luau` and `Game.luau` or `Main.server.luau` first, so the plan says what stays, what changes and what's new.

1. Designer writes `games/{slug}/spec.md` from `games/{slug}/brief.md` and the owner's answers in the Never forget list, following their own guide: the twist, the loop with seconds, the first 60 seconds, the first 15 minutes, every system, every number in tables, every zone with its size and why people go there, and what was left out.
2. Critic reads it against the brief and sends it back once if anything in the brief is missing or it reads like another game.
3. Save the 10 to 20 things that must never get lost, one at a time: `python tools/plan.py keep {slug} "The twist: ..."`. Names, numbers other parts depend on, what the owner asked for, and what the game must never do. Write each so someone who knows nothing else understands it."""
STEPS = """Split the whole game into small steps. Nothing gets built in this step.

Read `games/{slug}/spec.md` and `playbook/steps.md`. Write `games/{slug}/steps.json` the way that guide says, then run `python tools/plan.py set {slug}` and fix what it complains about until it says it's saved.

Then go through the spec line by line and make sure every system, zone, menu, number and sound in it belongs to a step. Anything without one never gets built."""
LOOK = """Make the pictures the owner says yes to before anything goes into Studio.

Art-director writes `games/{slug}/style.json` with `tools/style.py`. Builder makes the first area: a room with `blender/mockup.py`, or an outdoor map with `blender/world.py`. Ui-artist draws the main screen over it with `blender/uikit.py screen`. Modeler makes the 3 things players will remember.
Everything goes in `games/{slug}/board/`. Critic compares it with two top games and it goes back until it holds up next to them."""
BACK = """Check that nothing got lost. Don't build anything in this step.

Send critic and playtester. For every fact below they open the real files, or the place in Studio, and look for themselves. What someone wrote in a report doesn't count.
Then mark each one: `python tools/plan.py fact {slug} <id> ok --note "where you saw it"` or `broken --note "what's wrong and where"`. The app turns every broken one into a step by itself.
Also look for two things that do the same job, two names for one thing, and numbers that don't match the spec. Add those as new facts marked broken."""
SHIP = """Last checks before the owner plays it. Fix nothing big here, report it.

1. Playtester runs the whole ship list in `playbook/quality.md` and the play bot (`playbook/playbot.md`).
2. Reviewer audits the code. Scripter fixes what's unsafe.
3. Run `roblox/LookCheck.luau`.
4. Mark every fact below with `python tools/plan.py fact {slug} <id> ok|broken --note "..."`.
5. Write `games/{slug}/ready.md`: what's in the game, what to try first, what's weak, and what the owner has to do themselves (ids, uploads, publishing)."""


def step(key, title, stage, mode, job, **more):
    return {"id": key, "title": title, "stage": stage, "mode": mode, "job": job, "who": "", "done": [], "files": [], "after": [], "must": False, "play": False,
            "status": "waiting", "tries": 0, "notes": [], "made": [], "said": "", "cost": 0.0, **more}


def folder(slug):
    if not re.fullmatch(r"[a-z0-9][a-z0-9\-]{0,40}", str(slug)):
        raise UserError("That isn't a game's folder name.")
    return HOME / slug


def get(slug):
    return load(folder(slug) / "state.json", None)


def put(b):
    save(folder(b["slug"]) / "state.json", b)


def every():
    return [b for f in sorted(HOME.glob("*/state.json")) if (b := load(f, None))] if HOME.exists() else []


def note(b, text):
    b["log"] = (b.get("log", []) + [{"t": int(time.time()), "text": text[:300]}])[-80:]


# questions before anything gets planned -------------------------------------------------

def questions(slug):
    """What the crew wants to know, and what's wrong with how they wrote it."""
    rows, out, wrong = load(ROOT / "games" / slug / "questions.json", []), [], []
    if not isinstance(rows, list) or not rows:
        return [], ["`questions.json` isn't a list of questions."]
    for n, r in enumerate(rows[:8], 1):
        ask = desk.words(r.get("ask"), 160) if isinstance(r, dict) else ""
        pick = [{"say": desk.words(p["say"], 70), "means": desk.words(p.get("means"), 150)} for p in (r.get("pick") or [] if ask and isinstance(r.get("pick"), list) else []) if isinstance(p, dict) and p.get("say")][:5]
        best = r.get("best") if isinstance(r, dict) else None
        if not ask or len(pick) < 2:
            wrong.append(f"Question {n} needs `ask` and at least 2 in `pick`.")
        elif type(best) is not int or not 0 <= best < len(pick):
            wrong.append(f"Question {n} needs `best`, the number of the answer you'd pick, counting from 0.")
        else:
            out.append({"ask": ask, "pick": pick, "best": best, "many": r.get("many") is True})
    if len(out) < 4 and not wrong:
        wrong.append("That's fewer than 4 questions. There's more to decide in a whole game than that.")
    return out, wrong


def answered(b, rows):
    """Turns the owner's taps into facts everyone gets. What they skipped is the crew's pick, and says so."""
    b["facts"] = [f for f in b["facts"] if f["id"] not in b.get("asked", [])]
    b["asked"], rows = [], rows if isinstance(rows, list) else []
    for n, q in enumerate(questions(b["slug"])[0]):
        mine = rows[n] if n < len(rows) and isinstance(rows[n], dict) else {}
        taps = [q["pick"][i] for i in dict.fromkeys(mine.get("pick") or []) if type(i) is int and 0 <= i < len(q["pick"])] if isinstance(mine.get("pick"), list) else []
        taps = taps if q["many"] else taps[:1]
        own = desk.words(mine.get("own"), 160)
        says = [p["say"] for p in taps] + ([own] if own else [])
        b["asked"].append(fact(b, f"{q['ask']} {', '.join(says) or q['pick'][q['best']]['say']}", "you" if says else "crew")["id"])


# what nobody may forget ------------------------------------------------------------

def fact(b, text, by="crew", state="", why=""):
    text = desk.words(text, 320)
    if len(text) < 8:
        raise UserError("Write it as a whole sentence.")
    same = next((f for f in b["facts"] if desk.gist(f["text"]) == desk.gist(text)), None)
    if same:
        same.update({"state": state, "note": why} if state else {})
        return same
    if len(b["facts"]) >= KEEP:
        raise UserError(f"{KEEP} facts is the most. More than that and nobody reads them. Put two together or leave it in the spec.")
    b["last"] = b.get("last", 0) + 1
    row = {"id": f"f{b['last']}", "text": text, "by": by, "state": state, "note": why, "t": int(time.time())}
    b["facts"].append(row)
    return row


def remember(slug):
    """The part every worker on this game gets, whichever AI they are and however long they've been at it."""
    b = get(slug) if re.fullmatch(r"[a-z0-9][a-z0-9\-]{0,40}", str(slug or "")) else None
    if not b or not (b["facts"] or b["said"]):
        return ""
    out = [f"# Never forget, for {b['name']}", "", "These are decided. If your job seems to clash with one, the fact wins, and you say so in your report.", ""]
    out += [f"- [{f['id']}] {f['text']}" + (" (the owner said this)" if f["by"] == "you" else "") + (f" BROKEN RIGHT NOW: {f['note']}" if f["state"] == "broken" else "") for f in b["facts"]]
    if b["said"]:
        out += ["", "What the owner said about it, newest last, in their own words. Newer beats older:", ""] + [f"- {s['text']}" for s in b["said"][-14:]]
    return "\n".join(out) + "\n"


def heard(text, slug=""):
    """Keeps what the owner says about a game, word for word, so a summary can't lose it."""
    text = " ".join(str(text).split())[:500]
    with LOCK:
        if len(text) < 12 or text.startswith("/"):
            return
        live = [b for b in every() if b["status"] != "finished"]
        b = next((b for b in every() if b["slug"] == slug), None) if slug else live[0] if len(live) == 1 and live[0]["on"] else None
        if b and not any(s["text"] == text for s in b["said"]):
            b["said"] = (b["said"] + [{"t": int(time.time()), "text": text}])[-60:]
            put(b)


# saves ----------------------------------------------------------------------------

def checkpoint(b, label, before=""):
    """Remembers every file of the game as it is now. The same file is only stored once."""
    home, game = folder(b["slug"]), ROOT / "games" / b["slug"]
    (home / "files").mkdir(parents=True, exist_ok=True)
    (home / "saves").mkdir(exist_ok=True)
    files = {}
    for f in sorted(game.rglob("*")) if game.is_dir() else []:
        name = f.relative_to(game).as_posix()
        try:
            if not f.is_file() or f.stat().st_size > 250_000_000 or f.suffix in (".lock", ".part", ".tmp"):
                continue
            data = f.read_bytes()
        except OSError:
            continue
        sum_ = hashlib.sha256(data).hexdigest()
        if not (home / "files" / sum_).exists():
            part = home / "files" / (sum_ + ".part")
            part.write_bytes(data)
            part.replace(home / "files" / sum_)
        files[name] = sum_
    key = f"{int(time.time() * 1000)}"
    save(home / "saves" / f"{key}.json", {"id": key, "label": label[:120], "t": int(time.time()), "files": files, "steps": {s["id"]: s["status"] for s in b["steps"]}, "facts": b["facts"]})
    old = sorted((home / "saves").glob("*.json"))
    for f in old[1:-SAVES] if len(old) > SAVES + 1 else []:  # the very first one always stays
        f.unlink()
    used = {x for f in (home / "saves").glob("*.json") for x in load(f, {}).get("files", {}).values()}
    for f in (home / "files").iterdir():
        if f.name not in used:
            f.unlink(missing_ok=True)
    return key


def saves(slug):
    return [{k: s[k] for k in ("id", "label", "t")} | {"files": len(s["files"])} for f in sorted((folder(slug) / "saves").glob("*.json"), reverse=True) if (s := load(f, None))]


def go_back(slug, key):
    """Puts the game's files back to an earlier save. Saves how it is now first, so this can be undone too."""
    with LOCK:
        b = get(slug)
        if not b or not re.fullmatch(r"\d{10,16}", str(key)):
            raise UserError("That save is gone.")
        old = load(folder(slug) / "saves" / f"{key}.json", None)
        if not old:
            raise UserError("That save is gone.")
        if any(s["status"] == "working" for s in b["steps"]):
            raise UserError("Pause the build first, so nobody is working on the files.")
        now = checkpoint(b, "Before going back")
        mine = load(folder(slug) / "saves" / f"{now}.json", {})["files"]
        game = ROOT / "games" / slug
        for name, sum_ in old["files"].items():
            target = (game / name).resolve()
            if game.resolve() not in target.parents or mine.get(name) == sum_:
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            try:
                shutil.copyfile(folder(slug) / "files" / sum_, target)
            except OSError:
                raise UserError(f"Couldn't put back {name}. Close the place in Studio first, without saving, then try again.")
        for name in set(mine) - set(old["files"]):
            (game / name).unlink(missing_ok=True)  # it's in the save that was just made
        for s in b["steps"]:
            was = old["steps"].get(s["id"], "waiting")
            if s["status"] in ("done", "weak") and was not in ("done", "weak"):
                s.update(status="waiting", tries=0, notes=[], made=[], said="")
        b["facts"], b["on"], b["gate"] = old["facts"], False, None
        b["status"] = "building"
        note(b, f"Went back to: {old['label']}")
        put(b)
        return place(slug)


def place(slug):
    """The game's own place file, if it has one."""
    found = [f for f in (ROOT / "games" / slug).glob("*") if f.suffix.lower() in PLACES and not f.name.startswith("~")]
    return max(found, key=lambda f: (f.stem == slug, f.stat().st_mtime), default=None)


# starting -------------------------------------------------------------------------

def kinds():
    return load(ROOT / "base" / "kinds" / "kinds.json", [])


def start(slug, name="", idea=None, kind="", limit=None):
    """Turns an approved idea into a build, or picks an old one back up."""
    with LOCK:
        b = get(slug)
        if b:
            if b["status"] == "finished":
                b["status"] = "building"
            b["on"], b["pause"] = True, ""
            put(b)
            return b
        if not (ROOT / "games" / slug).is_dir():
            raise UserError("Say yes to an idea first, then build it.")
        known = [k["id"] for k in kinds()]
        b = {"slug": slug, "name": name or slug.replace("-", " ").title(), "on": True, "status": "building", "gate": None, "pause": "", "kind": kind if kind in known else "", "made": int(time.time()),
             "limit": limit or 150, "spent": 0.0, "lanes": 2, "facts": [], "said": [], "log": [], "since": 0, "backs": 0,
             "steps": [step("ask", "Think of what to ask you", "plan", "plan", ASK.format(slug=slug), files=["questions.json"], who="designer"),
                       step("spec", "Write the full plan", "plan", "plan", SPEC.format(slug=slug, base=f"base/kinds/{kind}/" if kind in known else "base/"), files=["spec.md"], after=["ask"], must=True, who="designer"),
                       step("steps", "Split it into steps", "plan", "plan", STEPS.format(slug=slug), files=["steps.json"], after=["spec"], must=True, who="lead"),
                       step("look", "Make the pictures", "look", "make", LOOK.format(slug=slug), files=["style.json"], after=["spec"], must=True, who="art-director")]}
        for label, text in (("The idea", (idea or {}).get("hook")), ("What you do", (idea or {}).get("play")), ("What makes it different", (idea or {}).get("different")), ("The look", (idea or {}).get("look"))):
            if text:
                fact(b, f"{label}: {text}", "you" if label in ("The idea", "The look") else "idea")
        if (idea or {}).get("note"):
            b["said"].append({"t": int(time.time()), "text": idea["note"]})
        old = ROOT / "games" / slug / "progress.md"
        if old.is_file():  # it was being built the old way
            b["said"].append({"t": int(time.time()), "text": f"Work on this already started before this plan. Read games/{slug}/progress.md and keep what's good."})
        note(b, "Started")
        checkpoint(b, "Before the first step")
        put(b)
        return b


def ground(b):
    """Copies the starting game in, once. The crew never begins from an empty place."""
    game = ROOT / "games" / b["slug"]
    if place(b["slug"]):
        return
    pick = next((k for k in kinds() if k["id"] == b["kind"]), None)
    source = ROOT / (pick["place"] if pick else "base/BaseGame.rbxlx")
    spot = game / f"{b['slug']}{source.suffix}"
    shutil.copyfile(source, spot)
    os.utime(spot, (time.time() - 3600,) * 2)  # nobody worked on it yet, so it can't look like they did
    code = ROOT / (pick["src"] if pick else "base/src")
    if code.is_dir() and not (game / "src").exists():
        shutil.copytree(code, game / "src")
    if pick and not (game / "bot.luau").exists():  # its first moves for the play bot. The crew changes them with the game
        shutil.copyfile(ROOT / pick["bot"], game / "bot.luau")


# the crew's side -------------------------------------------------------------------

def read_steps(slug, rows, have=()):
    """Checks a list of steps the lead wrote. Gives (steps, what's wrong)."""
    wrong, out, seen = [], [], set(have)
    crew = {f.stem for f in (ROOT / ".claude" / "agents").glob("*.md")} | {"lead"}
    if not isinstance(rows, list):
        return [], ["It has to be a list of steps."]
    for i, r in enumerate(rows):
        r = r if isinstance(r, dict) else {}
        key = str(r.get("id") or "")
        at = key or f"step {i + 1}"
        if not re.fullmatch(r"[a-z0-9][a-z0-9\-]{1,40}", key):
            wrong.append(f"{at}: give it a short id like shop-menu")
            continue
        if key in seen:
            wrong.append(f"{at}: that id is used twice")
            continue
        seen.add(key)
        if r.get("stage") not in STAGES or r.get("stage") in ("plan", "look"):
            wrong.append(f"{at}: stage has to be one of " + ", ".join(s for s in STAGES if s not in ("plan", "look")))
        if r.get("mode") not in MODES:
            wrong.append(f"{at}: mode is plan, make or build")
        if r.get("who") not in crew:
            wrong.append(f"{at}: who has to be someone on the crew")
        if len(desk.words(r.get("job"), 4000)) < 60:
            wrong.append(f"{at}: the job is too short for someone who knows nothing else")
        done = [desk.words(d, 240) for d in r.get("done") or [] if isinstance(d, str) and len(d.strip()) > 7] if isinstance(r.get("done"), list) else []
        if not done:
            wrong.append(f"{at}: say in `done` what someone can check when it's finished")
        files = [str(f).replace("\\", "/").removeprefix(f"games/{slug}/").lstrip("/")[:160] for f in r.get("files") or [] if isinstance(f, str) and ".." not in f] if isinstance(r.get("files"), list) else []
        after = [str(a) for a in r.get("after") or []] if isinstance(r.get("after"), list) else []
        out.append(step(key, desk.words(r.get("title"), 90) or key.replace("-", " ").capitalize(), r.get("stage"), r.get("mode"), str(r.get("job") or "").strip()[:4000],
                        who=str(r.get("who") or ""), done=done[:8], files=files[:12], after=after, must=r.get("must") is True, play=r.get("play") is True))
    for s in out:
        for a in s["after"]:
            if a not in seen:
                wrong.append(f"{s['id']}: it waits for {a}, which doesn't exist")
    left, free = {s["id"]: set(s["after"]) & {x["id"] for x in out} for s in out}, set()
    while True:
        ready = [k for k, need in left.items() if need <= free]
        if not ready:
            break
        for k in ready:
            free.add(k)
            left.pop(k)
    if left and not wrong:
        wrong.append("These wait for each other in a circle: " + ", ".join(sorted(left)))
    return out, wrong


def whole(rows):
    """Is this enough for a full game? What's missing, in words."""
    wrong, stages = [], [s["stage"] for s in rows]
    if len(rows) < 20:
        wrong.append(f"{len(rows)} steps isn't a full game. 35 to 80 small ones is normal")
    for need in ("core", "corner", "world", "systems", "menus", "feel", "polish"):
        if need not in stages:
            wrong.append(f"no step has the stage {need} ({STAGES[need]})")
    if not any(s["play"] for s in rows if s["stage"] == "core"):
        wrong.append("the last core step needs \"play\": true, so the play bot checks it")
    if sum(s["play"] for s in rows) < 4:
        wrong.append("put \"play\": true on at least four steps, spread out, so the whole game gets played while it grows")
    return wrong


def collect():
    """Picks up what the crew reported."""
    with LOCK:
        for b in every():
            box = folder(b["slug"]) / "inbox"
            found = sorted(box.glob("*.json")) if box.exists() else []
            for f in found:
                wish = load(f, {})
                f.unlink(missing_ok=True)
                try:
                    take(b, wish)
                except (UserError, KeyError, TypeError):
                    continue
            if found:
                put(b)


def take(b, wish):
    do = wish.get("do")
    if do == "set":
        rows, wrong = read_steps(b["slug"], wish["steps"], [s["id"] for s in b["steps"] if s["stage"] in ("plan", "look")])
        if wrong or any(s["status"] in ("done", "working") and s["stage"] not in ("plan", "look") for s in b["steps"]):
            return
        b["steps"] = [s for s in b["steps"] if s["stage"] in ("plan", "look")] + rows
        note(b, f"Split into {len(rows)} steps")
    elif do == "add":
        rows, wrong = read_steps(b["slug"], [wish["step"]], [s["id"] for s in b["steps"]])
        if not wrong and len(b["steps"]) < 160:
            b["steps"].append(rows[0])
            note(b, f"Added a step: {rows[0]['title']}")
    elif do == "keep":
        fact(b, wish["text"])
    elif do == "fact":
        row = next(f for f in b["facts"] if f["id"] == wish["id"]) if any(f["id"] == wish["id"] for f in b["facts"]) else None
        if row and wish["state"] in ("ok", "broken"):
            row.update(state=wish["state"], note=desk.words(wish.get("note"), 240), seen=time.time())
    elif do == "report":
        s = find(b, wish["id"])
        game = ROOT / "games" / b["slug"]
        s["said"] = desk.words(wish.get("text"), 500)
        s["made"] = [f for f in (str(x).replace("\\", "/").removeprefix(f"games/{b['slug']}/")[:160] for x in wish.get("made") or []) if ".." not in f and (game / f).exists()][:12]


def find(b, key):
    found = next((s for s in b["steps"] if s["id"] == key), None)
    if not found:
        raise UserError("That step is gone.")
    return found


# running --------------------------------------------------------------------------

def over(s):
    return s["status"] in ("done", "weak", "skipped")


def ready(b):
    """Steps that can start now, in order."""
    by = {s["id"]: s for s in b["steps"]}
    order = list(STAGES)
    out = []
    if (gate(b) or {}).get("kind") == "questions":
        return out
    for s in b["steps"]:
        if s["status"] != "waiting" or not all(over(by[a]) for a in s["after"] if a in by):
            continue
        at = order.index(s["stage"])
        if at > 1 and not all(over(x) for x in b["steps"] if order.index(x["stage"]) < 2):
            continue  # no building before the plan and the pictures are done
        if at > 2 and not all(over(x) for x in b["steps"] if x["stage"] == "core"):
            continue  # nothing on top of a core nobody played
        if s["stage"] == "ship" and not all(over(x) for x in b["steps"] if x["stage"] != "ship"):
            continue
        out.append(s)
    return sorted(out, key=lambda s: (not s["id"].startswith(("fix-", "back-")), order.index(s["stage"])))


def brief(b, s):
    """Everything one worker gets. Short on purpose: what to do, what's done, what's coming, what went wrong before."""
    slug = b["slug"]
    done = [x for x in b["steps"] if x["status"] in ("done", "weak") and x["id"] != s["id"]]
    later = [x for x in b["steps"] if x["status"] == "waiting" and x["id"] != s["id"]]
    spot = place(slug)
    out = [f"You're doing one step of building {b['name']}. Other people did the steps before it and others will do the ones after, so do this one completely and nothing else.",
           f"\n# This step: {s['title']}\n", s["job"]]
    if s["who"] and s["who"] != "lead":
        out.append(f"\nGive it to {s['who']}.")
    if s["done"]:
        out += ["\n## It's done when\n", *(f"- {d}" for d in s["done"])]
    if s["files"]:
        out.append("\nIt leaves these files behind: " + ", ".join(f"`games/{slug}/{f}`" for f in s["files"]))
    if s["play"]:
        out.append("\nPlaytester runs the play bot at the end, the way `playbook/playbot.md` says. The app reads the bot's own numbers, so a report in words doesn't count. Fix what it finds and run it again.")
    if s["id"] != "ask":
        out.append(f"\nRead `games/{slug}/spec.md`" + (f" and `games/{slug}/style.json`" if (ROOT / "games" / slug / "style.json").exists() else "") + " for the parts this step touches, and pass those parts on. Never work from memory of them.")
    if s["mode"] == "build":
        out.append(f"\nThe place is `{spot}`. " if spot else "\nThe place is the one in this game's folder. ")
        out.append("If it isn't open, open it with `open_place` and that path. Never change any other place. When the work is done and nobody is playtesting, save with `save_place`, or the app won't count it.")
        if (ROOT / "games" / slug / "src").is_dir():
            out.append(f"The code lives in `games/{slug}/src` and in the place. Change both, so they stay the same.")
    if done:
        out += ["\n## Already done. Use it, don't make it again\n", *(f"- {x['title']}{' (weak: ' + x['notes'][-1][:120] + ')' if x['status'] == 'weak' and x['notes'] else ''}: {x['said'][:180] or 'done'}{' Files: ' + ', '.join(x['made'][:5]) if x['made'] else ''}" for x in done[-30:])]
    if later:
        out += ["\n## Coming later. Leave these alone\n", ", ".join(x["title"] for x in later[:24]) + "."]
    if s["notes"] and not s["tries"]:
        out += ["\n## It was done once, and it has to change\n", *(f"- {n}" for n in s["notes"][-4:]), "\nChange that and keep the rest the way it is."]
    if s["tries"]:
        out += [f"\n## This is try {s['tries'] + 1}. What went wrong before\n", *(f"- {n}" for n in s["notes"][-4:])]
        out.append("Keep what was good. " + ("If it was the way it was made and not a detail, make it a different way this time." if s["tries"] == 1 else
                   "The last two ways didn't work, so don't do either again. Say in one line what's different this time, then do that. Look at how the best example in the library, the shelf or a top game does this exact thing first."))
    if s["id"].startswith("back-") or s["stage"] == "ship":
        out += ["\n## The facts to check\n", *(f"- {f['id']}: {f['text']}" for f in b["facts"])]
    out.append(f"\n## Before you stop\n\nRun `python tools/plan.py report {slug} {s['id']} --text \"what's there now, in two sentences the next person can use\" --made file1 file2`. "
               f"If you decided something others depend on, save it: `python tools/plan.py keep {slug} \"...\"`. If you found something broken that isn't yours, add a step with `python tools/plan.py add {slug} ...` and don't fix it here.")
    return "\n".join(out)


def check(b, s, job, left=""):
    """What's wrong with a step somebody says is finished. An empty list means it counts."""
    wrong, game, began = [], ROOT / "games" / b["slug"], job.get("started") or 0
    for f in s["files"]:
        hits = list(game.glob(f)) if "*" in f else [game / f]
        if not any(h.exists() for h in hits):
            wrong.append(f"`games/{b['slug']}/{f}` isn't there.")
        elif s["tries"] == 0 and not any(h.exists() and h.stat().st_mtime >= began - 2 for h in hits) and s["id"] not in ("steps",):
            wrong.append(f"`games/{b['slug']}/{f}` was there already and didn't change.")
    if s["id"] == "steps" and not any(x["stage"] == "core" for x in b["steps"]):
        wrong.append("The steps were never saved. Run `python tools/plan.py set` and fix what it says.")
    if s["id"] == "ask" and not wrong:
        wrong += questions(b["slug"])[1]
    if s["id"] == "spec" and sum(f["by"] == "crew" and f["id"] not in b.get("asked", []) for f in b["facts"]) < 8:
        wrong.append("Fewer than 8 facts were saved with `python tools/plan.py keep`. Someone building step 40 has nothing else to go on.")
    spot = place(b["slug"])
    if s["mode"] == "build" and spot and not (s["id"].startswith("back-") or s["stage"] == "ship") and spot.stat().st_mtime < began:
        wrong.append("The place was never saved, so the work isn't in the file. Save it with `save_place`.")
    if s["play"] or s["stage"] == "ship":
        last = plays.last(b["slug"])
        if not last or last["t"] < began:
            wrong.append("The play bot never ran to the end, so nobody knows if this works. See `playbook/playbot.md`.")
        else:
            wrong += plays.wrong(last)[:6]
    if s["id"].startswith("back-") or s["stage"] == "ship":
        skipped = [f["id"] for f in b["facts"] if f.get("seen", 0) < began]
        if skipped:
            wrong.append("These facts weren't checked: " + ", ".join(skipped))
    weak = desk.under(began, f"games/{b['slug']}/")
    if weak:
        wrong.append("The critic scored these under 8.5: " + "; ".join(f"{p} got {r['score']}, {r['fix'][:140]}" for p, r in weak[:5]))
    elif left:
        wrong.append(left.replace("Not finished yet. ", ""))
    return wrong


def finished(b, s, job, left="", error="", cost=0.0):
    """One step ended. Decides if it counts, gets another try, or waits for the owner."""
    s["cost"] = round(s["cost"] + cost, 2)
    b["spent"] = round(b["spent"] + cost, 2)
    wrong = [error] if error else check(b, s, job, left)
    if not s["said"]:
        s["said"] = desk.words(job.get("result"), 300)
    if not wrong:
        s["status"], s["ended"] = "done", int(time.time())
        b["since"] = b.get("since", 0) + (not s["id"].startswith("back-"))
        note(b, f"Done: {s['title']}")
        checkpoint(b, s["title"])
        for f in [f for f in b["facts"] if f["state"] == "broken"]:
            key = f"fix-{f['id']}-{b.get('fixes', 0) + 1}"
            if any(x["id"].startswith(f"fix-{f['id']}-") and not over(x) for x in b["steps"]) or sum(x["id"].startswith(f"fix-{f['id']}-") for x in b["steps"]) >= 2:
                continue  # already being fixed, or two fixes didn't hold and the owner should see it
            b["fixes"] = b.get("fixes", 0) + 1
            b["steps"].append(step(key, f"Put back: {f['text'][:60]}", "polish", "build", f"Something that must never get lost isn't right in the game anymore.\n\nThe fact: {f['text']}\nWhat's wrong: {f['note']}\n\n"
                                   f"Find out why it broke, fix that, look at it in the place, then run `python tools/plan.py fact {b['slug']} {f['id']} ok --note \"where you saw it\"`.", who="scripter", done=[f["text"]]))
        return
    s["tries"] += 1
    s["notes"] = (s["notes"] + [" ".join(wrong)[:900]])[-6:]
    if s["tries"] < TRIES:
        s["status"] = "waiting"
        note(b, f"Not good enough yet, trying again: {s['title']}")
        return
    s["status"], s["ended"] = ("weak" if s["id"] == "ask" else "stuck" if s["must"] or s["stage"] in ("plan", "look", "core", "ship") else "weak"), int(time.time())
    note(b, f"{'Needs you' if s['status'] == 'stuck' else 'Left as not good enough'} after {TRIES} tries: {s['title']}")
    checkpoint(b, s["title"] + " (not good enough)")


def gate(b):
    """The few moments that wait for the owner. None when there's nothing to decide."""
    steps, yes = b["steps"], b.get("yes", [])
    stuck = next((s for s in steps if s["status"] == "stuck"), None)
    if stuck:
        return {"kind": "stuck", "step": stuck["id"], "title": f"{stuck['title']} didn't work out after {TRIES} tries", "text": stuck["notes"][-1] if stuck["notes"] else ""}
    if "questions" not in yes and any(s["id"] == "ask" and s["status"] == "done" for s in steps):
        asks = questions(b["slug"])[0]
        if asks:
            return {"kind": "questions", "title": f"{len(asks)} questions before they start", "text": "Tap what you want. Skip any you don't care about and they'll pick.", "asks": asks}
    if "pictures" not in yes and any(s["id"] == "look" and over(s) for s in steps):
        return {"kind": "pictures", "title": "Is this how it should look?", "text": "Nothing goes into Studio until you say yes."}
    core = [s for s in steps if s["stage"] == "core"]
    if "play" not in yes and core and all(over(s) for s in core):
        return {"kind": "play", "title": "Play the rough version for 5 minutes", "text": "It's gray blocks on purpose. Only one thing matters: is the main thing you do fun? After this it builds the rest without you."}
    if steps and any(s["stage"] == "ship" for s in steps) and all(over(s) for s in steps):
        return {"kind": "review", "title": f"{b['name']} is ready for you to play", "text": "Say what you'd change and it goes back to work on exactly that."}
    return None


def more(b):
    """Steps the app adds by itself: looking back every few steps, and the last checks."""
    steps = b["steps"]
    if not any(s["stage"] == "core" for s in steps):
        return
    real = [s for s in steps if s["stage"] not in ("plan", "look", "ship")]
    if b.get("since", 0) >= LOOK_BACK and not any(s["id"].startswith("back-") and not over(s) for s in steps) and any(not over(s) for s in real):
        b["backs"], b["since"] = b.get("backs", 0) + 1, 0
        steps.append(step(f"back-{b['backs']}", "Check nothing got lost", next(s["stage"] for s in real if not over(s)), "build", BACK.format(slug=b["slug"]), who="critic"))
    if real and all(over(s) for s in real) and not any(s["stage"] == "ship" and not over(s) for s in steps) and "ship" not in b.get("yes", []):
        b.setdefault("yes", []).append("ship")
        steps.append(step(f"ship-{sum(s['stage'] == 'ship' for s in steps) + 1}", "Last checks", "ship", "build", SHIP.format(slug=b["slug"]), files=["ready.md"], who="playtester", play=True))


def answer(slug, yes, text="", rows=None):
    """The owner answered a gate."""
    with LOCK:
        b = get(slug)
        g = b and gate(b)
        if not g:
            raise UserError("There's nothing to answer right now.")
        text = str(text or "").strip()[:1500]
        kind = g["kind"]
        if not yes and not text and kind != "stuck":
            raise UserError("Say what to change.")
        if text:
            b["said"] = (b["said"] + [{"t": int(time.time()), "text": " ".join(text.split())[:500]}])[-60:]
        if kind == "stuck":
            s = find(b, g["step"])
            s.update({"status": "skipped"} if yes == "skip" else {"status": "waiting", "tries": 1 if s["tries"] else 0})
            if text:
                s["notes"].append("The owner says: " + text)
        elif yes:
            b.setdefault("yes", []).append(kind)
            if kind == "questions":
                answered(b, rows)
                note(b, "You answered their questions")
            if kind == "pictures":
                desk.board_ok([f for f in desk.boards() if f.startswith(f"games/{slug}/")])
                ground(b)
            if kind == "review":
                b["status"], b["on"] = "finished", False
                note(b, "You said it's done")
        elif kind == "pictures":
            s = find(b, "look")
            s.update(status="waiting", tries=0, notes=["The owner looked at the pictures and says: " + text])
        else:
            b["fixes"] = b.get("fixes", 0) + 1
            b["steps"].append(step(f"fix-owner-{b['fixes']}", f"You asked: {text[:60]}", "core" if kind == "play" else "polish", "build",
                                   f"The owner played it and says:\n\n{text}\n\nFix the reason behind it, not only the exact spot. Then look for the same problem in the rest of the game.", who="lead", done=["What the owner described is gone when playtester does the same thing"], must=True, play=True))
            b["yes"] = [y for y in b.get("yes", []) if y != "ship"]
        b["on"] = b["status"] != "finished"
        put(b)
        return b


def change(slug, body):
    """Pause, keep going, edit the facts and limits, or redo one step."""
    with LOCK:
        b = get(slug)
        if not b:
            raise UserError("That game isn't being built.")
        do = body.get("do")
        if do == "pause":
            b["on"], b["pause"] = False, ""
        elif do == "go":
            b["on"], b["pause"] = True, ""
        elif do == "keep":
            fact(b, body.get("text"), "you")
        elif do == "forget":
            b["facts"] = [f for f in b["facts"] if f["id"] != body.get("id")]
        elif do == "redo":
            s = find(b, body.get("id"))
            if s["status"] == "working":
                raise UserError("It's being worked on right now.")
            said = desk.words(body.get("text"), 600)
            s.update(status="waiting", tries=0, notes=["The owner wants this redone" + (": " + said if said else ".")])
            b["yes"] = [y for y in b.get("yes", []) if y != "ship" and not (y == "questions" and s["id"] == "ask")]
            b["on"], b["status"] = True, "building"
        elif do == "skip":
            s = find(b, body.get("id"))
            if s["status"] not in ("waiting", "stuck", "weak"):
                raise UserError("It's being worked on or already done.")
            s["status"] = "skipped"
        elif do == "limit":
            try:
                b["limit"], b["lanes"] = min(max(float(body.get("limit", b["limit"])), 5), 2000), min(max(int(body.get("lanes", b["lanes"])), 1), 3)
            except (TypeError, ValueError):
                raise UserError("Use numbers for the limits.")
        else:
            raise UserError("That doesn't apply here.")
        put(b)
        return b


def public():
    """For the pages: everything except the long job texts."""
    out = []
    for b in every():
        steps = [{k: s.get(k) for k in ("id", "title", "stage", "who", "status", "tries", "said", "made", "done", "notes", "cost", "must", "play")} for s in b["steps"]]
        out.append({k: b.get(k) for k in ("slug", "name", "on", "status", "pause", "kind", "limit", "lanes", "spent", "facts", "said")} | {
            "steps": steps, "gate": gate(b), "log": b["log"][-12:], "saves": saves(b["slug"])[:SAVES], "play": plays.short(b["slug"])})
    return out
