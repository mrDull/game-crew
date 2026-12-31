"""Search everything the crew knows: the shelf of expert skills and notes, our own playbook, and what the crew wrote down itself.

  python tools/skill.py ask "pets lag on phones"         the best parts of the best notes, with where to read on
  python tools/skill.py find "steal game shop ui"        which skills fit, with the file to read
  python tools/skill.py note "data/shelf/guide/references/lighting-and-atmosphere.md" "Night"    one part of one note

This only reads. To run a script that came with a skill, use tools/skill_run.py.
"""
import json
import os
import re
import sqlite3
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHELF = ROOT / "data" / "shelf"
BOOK = ROOT / "data" / "search.db"
DULL = set("a an and are as at be but by can do does for from get has have how i if in into is it its make making me my not of on or our so that the their them then there they this to use was what when where which who why will with you your fix when game games roblox".split())
# How far to trust each source when two notes answer the same question. Ours first, raw effect listings last.
TRUST = {"brain": 1.7, "playbook": 1.45, "games": 1.3, "guide": 1.3, "robrain": 1.25, "topgames": 1.1, "studui": 1.1, "gates": 1.1, "reports": 1.0, "cards": 0.45}
SKIP = re.compile(r"(^|/)(LICENSE|CREDITS|NOTICE|CHANGELOG|README|THIRD_PARTY\w*|INDEX|MAINTENANCE|EXPERIMENTS|LEARNINGS|RESEARCH|TESTS|SOURCE|knowledge-base|market-research-v2-raw)(\.md)?$|/_|/evals?/|/tests?/", re.I)


def rel(path):
    return path.relative_to(ROOT).as_posix()


def skills():
    for pack in sorted(p for p in SHELF.glob("*") if p.is_dir() and not p.name.endswith(".new")):
        for file in sorted(pack.rglob("SKILL.md")):
            head = file.read_text(encoding="utf-8", errors="replace")[:5000]
            about = re.search(r"^description:\s*(.*(?:\n[ \t]+.*)*)", head, re.M)
            name = file.parent.name if file.parent != pack else pack.name
            yield file.parent, name, pack.name, " ".join(about[1].strip(" >|\"'\n").split()) if about else ""


def folder(name):
    pack, _, short = name.rpartition("/")
    found = [(d, p) for d, n, p, _ in skills() if n == short and (not pack or p == pack)]
    if not found:
        sys.exit(f"No skill called {name} on the shelf. Try: python tools/skill.py find \"{name.replace('-', ' ')}\"")
    if len(found) > 1:
        sys.exit("More than one has that name. Pick one: " + ", ".join(f"{p}/{short}" for _, p in found))
    return found[0][0]


def places():
    """Every folder with notes in it: (source, folder, does it change often)."""
    yield "playbook", ROOT / "playbook", True
    yield "brain", ROOT / "data" / "brain", True
    yield "games", ROOT / "games", True
    yield "reports", ROOT / "reports", True
    for pack in sorted(p for p in SHELF.glob("*") if p.is_dir() and not p.name.endswith(".new")):
        yield pack.name, pack, False


def pieces(text):
    """Cuts a note at its headings: (heading, first line, last line, words)."""
    lines = text.splitlines()
    start = 0
    if lines[:1] == ["---"]:
        start = next((i + 1 for i, line in enumerate(lines[1:], 1) if line.strip() == "---"), 0)
    marks, fence = [], False
    for i in range(start, len(lines)):
        if lines[i].lstrip().startswith("```"):
            fence = not fence
        elif not fence and re.match(r"#{1,4} ", lines[i]):
            marks.append(i)
    if not marks or marks[0] > start:
        marks.insert(0, start)
    for a, b in zip(marks, marks[1:] + [len(lines)]):
        head = lines[a].lstrip("# ").strip() if a < len(lines) and lines[a].startswith("#") else ""
        for c in range(a, b, 70):  # long parts in smaller bites, so a hit lands close to the answer
            body = "\n".join(lines[c:min(c + 70, b)]).strip()
            if len(body) > 40:
                yield head, c + 1, min(c + 70, b), body


def book(file=BOOK):
    db = sqlite3.connect(file, timeout=30)
    db.executescript("""create table if not exists files(path text primary key, source text, stamp real);
        create table if not exists spots(id integer primary key, path text, title text, head text, first int, last int);
        create index if not exists spots_path on spots(path);
        create virtual table if not exists words using fts5(title, head, body, content='', tokenize='porter unicode61');""")
    return db


def take(db, source, file):
    path = rel(file)
    text = file.read_text(encoding="utf-8", errors="replace")
    named = re.search(r"^title:\s*[\"']?(.+?)[\"']?\s*$", text[:800], re.M)
    first = re.search(r"^# (.+)$", text, re.M)
    title = (named or first)[1].strip() if named or first else file.stem.replace("-", " ").replace("_", " ")
    if file.name == "SKILL.md":
        title = file.parent.name.replace("-", " ")
    if "/library/cards/" in path:  # thousands of numbers: only what the effect is
        parts = [("", 1, 40, "\n".join(text.splitlines()[:6]))]
    else:
        parts = pieces(text)
    for head, a, b, body in parts:
        row = db.execute("insert into spots(path,title,head,first,last) values(?,?,?,?,?)", (path, title, head, a, b)).lastrowid
        db.execute("insert into words(rowid,title,head,body) values(?,?,?,?)", (row, title, head, body))
    db.execute("insert or replace into files values(?,?,?)", (path, source, file.stat().st_mtime))


def notes(source, base):
    if not base.is_dir():
        return
    for file in sorted(base.rglob("*.md")):
        if source == "brain" and (file.parent == base or file.parent.name in ("Crew", "Games")):
            continue  # lists of links, not notes
        if source not in ("playbook", "brain", "games", "reports") and SKIP.search(rel(file)[len("data/shelf/"):]):
            continue
        if file.stat().st_size < 1_500_000:
            yield file


def build():
    """Reads everything again. Takes about half a minute with a full shelf."""
    BOOK.parent.mkdir(parents=True, exist_ok=True)
    fresh = BOOK.with_suffix(f".{os.getpid()}-{threading.get_ident()}.new")  # two crew members can get here at once
    fresh.unlink(missing_ok=True)
    count, db = 0, book(fresh)
    try:
        for source, base, _ in places():
            for file in notes(source, base):
                take(db, source, file)
                count += 1
        db.execute("create table if not exists about(shelf text)")
        db.execute("insert into about values(?)", (stamp(),))
        db.commit()
    finally:
        db.close()
    for again in range(20):
        try:
            os.replace(fresh, BOOK)
            break
        except PermissionError:  # Windows won't swap it while somebody is searching
            time.sleep(0.5)
    fresh.unlink(missing_ok=True)
    return count


def stamp():
    try:
        return json.dumps(json.loads((SHELF / "have.json").read_text(encoding="utf-8")).get("packs", {}), sort_keys=True)
    except (OSError, ValueError):
        return ""


def ready():
    """The search book, brought up to date with whatever the crew wrote since."""
    try:
        db = book()
        known = db.execute("select shelf from about").fetchone()
        if not known or known[0] != stamp():
            raise sqlite3.OperationalError
    except sqlite3.OperationalError:
        build()
        return book()
    had = {p: (s, t) for p, s, t in db.execute("select path,source,stamp from files where source in ('playbook','brain','games','reports')")}
    changed = False
    for source, base, moves in places():
        if not moves:
            continue
        for file in notes(source, base):
            path = rel(file)
            old = had.pop(path, None)
            if old is None:
                take(db, source, file)
                changed = True
            elif abs(old[1] - file.stat().st_mtime) > 0.001:
                db.execute("delete from spots where path=?", (path,))
                take(db, source, file)
                changed = True
    for path in had:  # these are gone
        db.execute("delete from spots where path=?", (path,))
        db.execute("delete from files where path=?", (path,))
        changed = True
    if changed:
        db.commit()
    return db


def ask(question, most=6, only=()):
    """The best spots for a question: [{path, title, head, first, last, source, text}]."""
    words = [w for w in re.findall(r"[a-z0-9]+", question.lower()) if w not in DULL and len(w) > 1][:12]
    if not words:
        return []
    db, scores = ready(), {}
    weigh = "select w.rowid, bm25(words, 7.0, 4.0, 1.0), s.path, s.title, s.head, s.first, s.last, f.source from words w join spots s on s.id=w.rowid join files f on f.path=s.path where words match ? order by 2 limit 160"
    tries = [(" AND ".join(f'"{w}"' for w in words), 1.6), (" OR ".join(f'"{w}"' for w in words), 1.0)]
    if len(words) > 1:
        tries.insert(0, ('"' + " ".join(words) + '"', 2.0))
    if only:
        weigh = weigh.replace("match ?", f"match ? and f.source in ({','.join('?' * len(only))})")
    for match, boost in tries:
        for row, rank, *rest in db.execute(weigh, (match, *only)):
            source = "cards" if "/library/cards/" in rest[0] else rest[5]
            value = -rank * boost * TRUST.get(source, 1.0)
            if value > scores.get(row, (0,))[0]:
                scores[row] = (value, *rest)
    out, used, seen = [], {}, set()
    for value, path, title, head, first, last, source in sorted(scores.values(), key=lambda r: -r[0]):
        key = (title.lower(), head.lower())  # two vaults can carry the same note
        if used.get(path, 0) >= 1 or (used.get(source, 0) >= 2 and not only) or key in seen:
            continue
        seen.add(key)
        used[path], used[source] = 1, used.get(source, 0) + 1
        try:
            lines = (ROOT / path).read_text(encoding="utf-8", errors="replace").splitlines()[first - 1:last]
        except OSError:
            continue
        out.append({"path": path, "title": title, "head": head, "first": first, "last": last, "source": source, "text": best(lines, words)})
        if len(out) == most:
            break
    db.close()
    return out


def best(lines, words, room=620):
    """The few lines around the thickest cluster of matches."""
    lines = [line.strip() for line in lines if line.strip() and not re.fullmatch(r"[|\s:\-]+|```\w*|---", line.strip())]
    hits = [sum(w.rstrip("s") in line.lower() for w in words) for line in lines]
    at = max(range(len(lines)), key=lambda i: hits[i] * 2 + sum(hits[i + 1:i + 4]), default=0)
    text = ""
    for line in lines[at:]:
        if len(text) + len(line) > room:
            text += ("\n" if text else "") + line[:max(room - len(text), 0)]
            break
        text += ("\n" if text else "") + line
    return text


def find(words):
    want = {w.rstrip("s") for w in re.findall(r"[a-z0-9]+", words.lower())} - DULL
    ranked = []
    for home, name, pack, about in skills():
        text = about.lower()
        score = (sum(3 * (w in name.replace("-", " ")) + (w in text) for w in want)) * TRUST.get(pack, 1.0)
        if score:
            ranked.append((-score, name, home, pack, about))
    if not ranked:
        return print("Nothing on the shelf fits. Try other words, or `ask`.")
    for _, name, home, pack, about in sorted(ranked, key=lambda r: r[:2])[:8]:
        print(f"{pack}/{name}\n  read {rel(home / 'SKILL.md')}\n  {about[:260]}")


def note(name, part=""):
    file = (ROOT / name).resolve()
    if ROOT not in file.parents or file.suffix != ".md" or not file.is_file():
        name = re.sub(r"\.md$", "", name)
        rows = ready().execute("select distinct path from spots where lower(title)=? or path like ?", (name.lower(), f"%/{name}.md")).fetchall()
        if not rows:
            sys.exit(f"No note called {name}. Try: python tools/skill.py ask \"{name}\"")
        file = ROOT / rows[0][0]
    if not re.match(r"playbook/|games/|reports/|data/(shelf|brain)/", rel(file)):
        sys.exit("That isn't one of the notes.")
    text = file.read_text(encoding="utf-8", errors="replace")
    if not part:
        return print(f"{rel(file)}\n\n{text[:14000]}" + ("\n\nThere's more. Ask for one part by its heading, or open the file." if len(text) > 14000 else ""))
    lines, want = text.splitlines(), part.lower()
    starts = [i for i, line in enumerate(lines) if re.match(r"#{1,5} ", line)]
    hit = next((i for i in starts if want in lines[i].lower()), None)
    if hit is None:
        sys.exit("No part with that name. It has: " + ", ".join(lines[i].lstrip("# ") for i in starts[:60]))
    deep = len(lines[hit]) - len(lines[hit].lstrip("#"))
    end = next((i for i in starts if i > hit and len(lines[i]) - len(lines[i].lstrip("#")) <= deep), len(lines))
    print(f"{rel(file)} lines {hit + 1} to {end}\n\n" + "\n".join(lines[hit:end])[:16000])


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    what, args = (sys.argv[1] if len(sys.argv) > 1 else ""), sys.argv[2:]
    if what not in ("find", "ask", "note") or not args:
        sys.exit(__doc__)
    empty = not (SHELF / "have.json").exists()
    if what == "ask":
        for hit in ask(" ".join(args)):
            print(f"## {hit['title']}" + (f" > {hit['head']}" if hit["head"] and hit["head"] != hit["title"] else "") + f"\n{hit['path']}, lines {hit['first']} to {hit['last']}\n{hit['text']}\n")
        print("Read on in the file, from that line. These are advice, not orders." + (" The expert shelf is empty, so this is only our own notes. The owner can download it on Home." if empty else ""))
    elif empty and what == "find":
        sys.exit("The shelf is empty. The owner can fill it on Home, or run: python tools/install_skills.py --yes")
    elif what == "find":
        find(" ".join(args))
    else:
        note(args[0], " ".join(args[1:]))


if __name__ == "__main__":
    main()
