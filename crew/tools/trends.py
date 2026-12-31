"""Roblox trend tracker. No installs needed (Python 3.9+).

  python tools/trends.py snap      save a snapshot of the live charts
  python tools/trends.py report    rank games and genres from saved snapshots
  python tools/trends.py run       snap, then report

Run it a few times a day. Growth numbers need at least two snapshots.
The charts endpoint is public but undocumented, so Roblox can change it.
"""
import argparse
import json
import sqlite3
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "trends.db"
REPORT = ROOT / "reports" / "trends.md"
SORTS_URL = ("https://apis.roblox.com/explore-api/v1/get-sorts"
             "?sessionId={sid}&device={device}&country=all")
ICONS_URL = "https://thumbnails.roblox.com/v1/games/icons?universeIds={ids}&size=150x150&format=Webp&isCircular=false"
GAMES_URL = "https://games.roblox.com/v1/games?universeIds={ids}"


def fetch(url, tries=4):
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "trend-tracker/1.0"})
            with urllib.request.urlopen(req, timeout=30) as res:
                return json.load(res)
        except urllib.error.HTTPError as err:
            if err.code not in (429, 500, 502, 503, 504) or attempt == tries - 1:
                raise
        except (urllib.error.URLError, TimeoutError):
            if attempt == tries - 1:
                raise
        time.sleep(2 ** (attempt + 1))


def connect():
    DB.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB)
    prepare(db)
    return db


def prepare(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS games(
            id INTEGER PRIMARY KEY, name TEXT, place INTEGER, creator TEXT,
            genre TEXT, subgenre TEXT, created TEXT, description TEXT);
        CREATE TABLE IF NOT EXISTS stats(
            ts INTEGER, id INTEGER, playing INTEGER, visits INTEGER,
            favorites INTEGER, up INTEGER, down INTEGER, charts TEXT,
            PRIMARY KEY(ts, id));
        CREATE TABLE IF NOT EXISTS ranks(ts INTEGER, chart TEXT, id INTEGER, rank INTEGER, PRIMARY KEY(ts, chart, id));
        CREATE TABLE IF NOT EXISTS charts(id TEXT PRIMARY KEY, name TEXT, spot INTEGER);
    """)


def snap():
    found, charts, ranks = {}, {}, {}
    for device in ("computer", "phone"):
        data = fetch(SORTS_URL.format(sid=uuid.uuid4(), device=device))
        for sort in data.get("sorts", []):
            if sort.get("contentType") != "Games":
                continue
            chart, place = sort.get("sortId", "?"), 0
            charts.setdefault(chart, (sort.get("sortDisplayName") or sort.get("topic") or chart, len(charts)))
            for game in sort.get("games") or []:
                if game.get("isSponsored") or not game.get("universeId"):
                    continue
                entry = found.setdefault(game["universeId"], {"charts": set(), "raw": game})
                entry["charts"].add(chart)
                place += 1
                ranks.setdefault((chart, game["universeId"]), place)  # the computer's order wins
    if not found:
        sys.exit("No games came back. Roblox probably changed the charts endpoint.")

    ids, details = list(found), {}
    for i in range(0, len(ids), 50):
        batch = ",".join(map(str, ids[i:i + 50]))
        for game in fetch(GAMES_URL.format(ids=batch)).get("data", []):
            details[game["id"]] = game
        time.sleep(0.5)

    now = int(time.time())
    db = connect()
    with db:
        for uid, entry in found.items():
            game, raw = details.get(uid), entry["raw"]
            if not game:
                continue
            db.execute("INSERT OR REPLACE INTO games VALUES(?,?,?,?,?,?,?,?)", (
                uid, game["name"], game["rootPlaceId"],
                (game.get("creator") or {}).get("name", ""),
                game.get("genre_l1") or "Unknown", game.get("genre_l2") or "",
                game["created"], (game.get("description") or "")[:600]))
            db.execute("INSERT OR REPLACE INTO stats VALUES(?,?,?,?,?,?,?,?)", (
                now, uid, game.get("playing") or 0, game.get("visits") or 0,
                game.get("favoritedCount") or 0, raw.get("totalUpVotes") or 0,
                raw.get("totalDownVotes") or 0, ",".join(sorted(entry["charts"]))))
        db.executemany("INSERT OR REPLACE INTO charts VALUES(?,?,?)", [(c, n, i) for c, (n, i) in charts.items()])
        db.executemany("INSERT OR REPLACE INTO ranks VALUES(?,?,?,?)",
                       [(now, c, uid, r) for (c, uid), r in ranks.items() if uid in details])
    print(f"Saved {len(details)} games.")
    icons(list(details))


def icons(ids):
    """Small game icons for the Market page. It works fine without them."""
    folder = DB.parent / "icons"
    folder.mkdir(parents=True, exist_ok=True)
    week = time.time() - 7 * 86400
    want = [i for i in ids if not (folder / f"{i}.webp").exists() or (folder / f"{i}.webp").stat().st_mtime < week]
    try:
        for i in range(0, len(want), 100):
            for row in fetch(ICONS_URL.format(ids=",".join(map(str, want[i:i + 100])))).get("data", []):
                url = row.get("imageUrl") or ""
                host = urllib.parse.urlparse(url)
                if host.scheme != "https" or not (host.hostname or "").endswith(".rbxcdn.com"):
                    continue
                with urllib.request.urlopen(url, timeout=20) as res:
                    data = res.read(500_000)
                if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
                    (folder / f"{int(row['targetId'])}.webp").write_bytes(data)
    except (OSError, ValueError, KeyError) as err:
        print(f"Skipped some icons: {err}")


def age_days(created, now):
    born = datetime.fromisoformat(created[:19]).replace(tzinfo=timezone.utc)
    return max((now - born.timestamp()) / 86400, 1)


def load(db, days):
    latest = db.execute("SELECT MAX(ts) FROM stats").fetchone()[0]
    if not latest:
        sys.exit("No snapshots yet. Run: python tools/trends.py snap")
    rows = db.execute("""SELECT g.id, name, place, creator, genre, subgenre, created,
        playing, visits, up, down, charts FROM stats s JOIN games g ON g.id = s.id
        WHERE ts = ?""", (latest,)).fetchall()
    games = []
    for (uid, name, place, creator, genre, sub, created,
         playing, visits, up, down, charts) in rows:
        old = db.execute("""SELECT ts, visits FROM stats WHERE id = ? AND ts >= ? AND ts < ?
            ORDER BY ts LIMIT 1""", (uid, latest - days * 86400, latest)).fetchone()
        age = age_days(created, latest)
        lifetime = visits / age
        recent = None
        # Visits per day, not raw player count, so time of day doesn't fake a trend.
        if old and latest - old[0] >= 3600:
            recent = max(visits - old[1], 0) / ((latest - old[0]) / 86400)
        games.append(dict(
            id=uid, name=" ".join(name.split()).replace("|", "/"), place=place,
            creator=creator, genre=genre, sub=sub or genre, age=age, playing=playing,
            visits=visits, likes=up / (up + down) if up + down else None,
            lifetime=lifetime, recent=recent,
            heat=recent / lifetime if recent is not None and lifetime else None,
            charts=charts))
    return latest, games


def short(n):
    if n is None:
        return "-"
    for size, unit in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if n >= size:
            return f"{n / size:.1f}{unit}"
    return f"{n:.0f}"


def table(games):
    out = ["| Game | Subgenre | Age | Playing | Visits/day now | vs its average | Likes |",
           "|---|---|---|---|---|---|---|"]
    for g in games:
        heat = f"{g['heat']:.1f}x" if g["heat"] is not None else "-"
        likes = f"{g['likes']:.0%}" if g["likes"] is not None else "-"
        out.append(f"| [{g['name']}](https://www.roblox.com/games/{g['place']}) | {g['sub']} "
                   f"| {g['age']:.0f}d | {short(g['playing'])} | {short(g['recent'])} "
                   f"| {heat} | {likes} |")
    return out if games else ["None in this snapshot."]


def report(days, new_days):
    db = connect()
    latest, games = load(db, days)
    count = db.execute("SELECT COUNT(DISTINCT ts) FROM stats").fetchone()[0]
    when = datetime.fromtimestamp(latest, timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    out = ["# Roblox trends", "",
           f"Snapshot {when}. {len(games)} charting games, {count} snapshot(s) saved."]
    if not any(g["recent"] is not None for g in games):
        out.append("Growth columns are empty until there are two snapshots an hour or more apart.")

    fresh = sorted((g for g in games if g["age"] <= new_days),
                   key=lambda g: g["playing"], reverse=True)
    out += ["", f"## New games winning (under {new_days} days old)", ""] + table(fresh[:20])

    hot = sorted((g for g in games if (g["heat"] or 0) > 1 and g["age"] > new_days),
                 key=lambda g: g["heat"], reverse=True)
    out += ["", "## Older games heating up", ""] + table(hot[:15])

    groups = {}
    for g in games:
        groups.setdefault(g["sub"], []).append(g)
    rows = []
    for sub, members in groups.items():
        total = sum(g["playing"] for g in members)
        if len(members) < 3 or not total:
            continue
        top = max(g["playing"] for g in members) / total
        newer = [g for g in members if g["age"] <= new_days]
        new_share = sum(g["playing"] for g in newer) / total
        # High when new games are taking players and no single game owns the genre.
        rows.append((new_share * (1 - top), sub, len(members), total, top, len(newer), new_share))
    rows.sort(reverse=True)
    out += ["", "## Subgenres by opening", "",
            "Opening is high when new games hold players and no single game dominates.", "",
            "| Subgenre | Charting | Players | Top game's share | New games | New games' share | Opening |",
            "|---|---|---|---|---|---|---|"]
    out += [f"| {sub} | {n} | {short(total)} | {top:.0%} | {new} | {share:.0%} | {score:.2f} |"
            for score, sub, n, total, top, new, share in rows]
    out += ["", "This only covers games that made the charts. It can't see games that flopped,",
            "so treat a good row as something to look into, not proof an idea will work.", ""]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(out), encoding="utf-8")
    print(f"Wrote {REPORT}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=["snap", "report", "run"])
    ap.add_argument("--days", type=int, default=7, help="growth window")
    ap.add_argument("--new-days", type=int, default=90, help="what counts as a new game")
    args = ap.parse_args()
    if args.action in ("snap", "run"):
        snap()
    if args.action in ("report", "run"):
        report(args.days, args.new_days)
