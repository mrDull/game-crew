"""What the play bot measured. The numbers come straight out of Studio's answer, so nobody can write a nicer report."""
import json
import re
import time
import uuid

import desk
from store import DATA, ROOT, UserError, load, save

HOME = DATA / "plays"
SHORTEST, FIRST, GAP = 170, 45, 150  # seconds: a run that counts, the first number going up, and the longest stretch with nothing new


def ready(slug, minutes=5.0):
    """Puts the game's own moves into the bot. Gives the file to run."""
    game = ROOT / "games" / slug
    if not re.fullmatch(r"[a-z0-9][a-z0-9\-]{0,40}", slug) or not game.is_dir():
        raise UserError("There's no game called that.")
    minutes, run = min(max(float(minutes), 1), 14), uuid.uuid4().hex[:10]
    moves = game / "bot.luau"
    text = (ROOT / "roblox" / "PlayBot.luau").read_text(encoding="utf-8")
    text = text.replace("[[RUN]]", run).replace("[[MINUTES]]", f"{minutes:g}").replace("--[[MOVES]]", moves.read_text(encoding="utf-8") if moves.is_file() else "return {}")
    (game / "bot_run.luau").write_text(text, encoding="utf-8")
    known = load(HOME / "ready.json", {})
    known[run] = {"slug": slug, "t": int(time.time()), "moves": moves.is_file()}
    save(HOME / "ready.json", dict(list(known.items())[-40:]))
    return f"games/{slug}/bot_run.luau", minutes


def caught(text):
    """Every tool answer goes through here. Keeps it if it's the play bot's."""
    if "PLAYBOT " not in text:
        return None
    for found in re.finditer(r"PLAYBOT (\{)", text):
        try:
            got, _ = json.JSONDecoder().raw_decode(text[found.start(1):])
        except ValueError:
            try:  # some programs hand the answer over as text inside text
                got, _ = json.JSONDecoder().raw_decode(text[found.start(1):].replace('\\"', '"').replace("\\\\", "\\"))
            except ValueError:
                continue
        known = load(HOME / "ready.json", {})
        was = known.pop(str(got.get("run")), None) if isinstance(got, dict) else None
        if not was:
            continue
        save(HOME / "ready.json", known)
        got.update(t=time.time(), moves=was["moves"])
        rows = (load(HOME / f"{was['slug']}.json", []) + [got])[-30:]
        save(HOME / f"{was['slug']}.json", rows)
        return got
    return None


def last(slug):
    rows = load(HOME / f"{slug}.json", [])
    return rows[-1] if rows else None


def gaps(r):
    """The longest stretch with nothing new, and when it began."""
    marks = [0, *sorted(n[0] for n in r.get("news", []) if n), r.get("seconds", 0)]
    return max(((b - a, a) for a, b in zip(marks, marks[1:])), default=(0, 0))


def clock(s):
    return f"{int(s) // 60}:{int(s) % 60:02d}"


def rows_of(value):
    return value if isinstance(value, list) else []  # Luau sends an empty list as {} now and then


def wrong(r):
    """What the bot's run says has to be fixed, worst first."""
    out = []
    if r.get("seconds", 0) < SHORTEST:
        out.append(f"The bot only played {clock(r.get('seconds', 0))}. Give it at least 3 minutes.")
    if not r.get("watched"):
        out.append("Server errors weren't watched. Run `roblox/PlayBotServer.luau` in Server before the bot.")
    for e in rows_of(r.get("errors"))[:5]:
        out.append(f"Error in the {e.get('where')}, {e.get('times')} times, first at {clock(e.get('at', 0))}: {e.get('text')}")
    if not r.get("moves") or not r.get("acts"):
        out.append("The bot doesn't know this game's main move. Scripter writes `bot.luau` the way `playbook/playbot.md` says.")
    goals = rows_of(r.get("goals"))
    if r.get("moves") and len(goals) < 2:
        out.append("`bot.luau` needs at least two goals with a time, like the first reward and the first upgrade.")
    for g in goals:
        if g.get("broke"):
            out.append(f"The goal \"{g['name']}\" can't be checked: {g['broke']}")
        elif g.get("at") is None and r.get("seconds", 0) >= g.get("by", 0):
            out.append(f"\"{g['name']}\" never happened. It should by {clock(g['by'])}.")
        elif g.get("at") is not None and g["at"] > g.get("by", 0):
            out.append(f"\"{g['name']}\" came at {clock(g['at'])}. It should by {clock(g['by'])}.")
    first = r.get("first")
    if first is None:
        out.append("No number the player can see ever went up.")
    elif first > FIRST:
        out.append(f"The first number only went up after {clock(first)}. New players leave before that.")
    gap, at = gaps(r)
    if gap > GAP:
        out.append(f"Nothing new happened for {clock(gap)}, starting at {clock(at)}.")
    if r.get("fell", 0) >= 2:
        out.append(f"The bot fell out of the map {r['fell']} times.")
    if r.get("stuck", 0) >= 6 and r.get("walked", 0) < r.get("seconds", 1) * 4:
        out.append(f"The bot got stuck {r['stuck']} times while walking. Look for gaps and corners people can't get out of.")
    for key, says in (("cut", "These buttons run off the screen"), ("tiny", "These buttons are too small for a thumb")):
        if rows_of(r.get(key)):
            out.append(f"{says}: {', '.join(r[key][:8])}")
    had, has = (r.get("things") or [0, 0])[:2]
    if has > max(had * 1.6, had + 4000):
        out.append(f"The world went from {had:,} to {has:,} things while playing. Something is made and never cleaned up.")
    return out


def short(slug):
    """The newest runs, for the game's page."""
    rows = load(HOME / f"{slug}.json", [])
    return [{"t": r["t"], "seconds": r.get("seconds", 0), "first": r.get("first"), "gap": gaps(r), "errors": sum(e.get("times", 1) for e in rows_of(r.get("errors"))), "fps": r.get("fps"),
             "news": rows_of(r.get("news"))[:60], "goals": rows_of(r.get("goals")), "wrong": wrong(r)} for r in rows[-8:][::-1]]
