"""Finds the most watched YouTube videos on a topic and saves what they say, so the crew can study them.

    python tools/study.py "roblox player retention" --top 20
    python tools/study.py --all --top 20        every topic in TOPICS
    python tools/study.py https://www.youtube.com/watch?v=...

Needs yt-dlp:  python -m pip install -U yt-dlp
Saves captions only, never the video. For your own study: don't repost them.
"""
import argparse, json, re, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "reports" / "videos"
TOPICS = ["roblox game development game design", "roblox player retention", "roblox core gameplay loop", "roblox ui design",
          "roblox monetization", "what makes a game fun game design"]


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:60]


def words(data):
    """YouTube's json3 captions to plain text, with a time every 30 seconds or so."""
    out, last = [], -30
    for event in data.get("events", []):
        line = "".join(s.get("utf8", "") for s in event.get("segs") or []).replace("\n", " ").strip()
        if not line:
            continue
        at = event.get("tStartMs", 0) // 1000
        if at - last >= 30:
            out.append(f"\n[{at // 60}:{at % 60:02d}]")
            last = at
        out.append(line)
    return " ".join(out).strip()


def pick(info):
    """Captions a person wrote if there are any, otherwise the automatic ones."""
    for group in (info.get("subtitles") or {}, info.get("automatic_captions") or {}):
        for lang in sorted((k for k in group if k == "en" or k.startswith("en-")), key=len):
            for item in group[lang]:
                if item.get("ext") == "json3":
                    return item["url"]
    return None


def save(ydl, url, folder):
    info = ydl.extract_info(url, download=False)
    caps = pick(info)
    if not caps:
        return None
    text = words(json.loads(ydl.urlopen(caps).read().decode("utf-8")))
    if len(text) < 300:
        return None
    folder.mkdir(parents=True, exist_ok=True)
    name = f"{info['id']}.md"
    (folder / name).write_text(f"# {info['title']}\n\n{info.get('channel') or ''}, {info.get('view_count') or 0:,} views, {info.get('upload_date') or ''}\n"
                               f"https://www.youtube.com/watch?v={info['id']}\n\n{text}\n", encoding="utf-8")
    return {"file": name, "title": info["title"], "channel": info.get("channel"), "views": info.get("view_count") or 0,
            "date": info.get("upload_date"), "url": f"https://www.youtube.com/watch?v={info['id']}"}


def study(topic, top, YoutubeDL):
    folder, saved = OUT / slug(topic), []
    print(f"\n{topic}")
    with YoutubeDL({"quiet": True, "no_warnings": True, "extract_flat": True}) as search:
        found = search.extract_info(f"ytsearch{min(top * 4, 100)}:{topic}", download=False)["entries"]
    # Most watched first. Shorts and livestreams don't teach much.
    found = sorted((v for v in found if v and 120 <= (v.get("duration") or 0) <= 5400), key=lambda v: -(v.get("view_count") or 0))
    with YoutubeDL({"quiet": True, "no_warnings": True, "skip_download": True, "ignoreerrors": False}) as ydl:
        for video in found:
            if len(saved) >= top:
                break
            try:
                item = save(ydl, f"https://www.youtube.com/watch?v={video['id']}", folder)
            except Exception as error:
                if "429" in str(error) or "not a bot" in str(error):
                    print("  YouTube says that's enough for now. Try again in an hour. What's saved is kept.")
                    break
                item = None
            if item:
                saved.append(item)
                print(f"  {len(saved)}/{top}  {item['views']:>12,}  {item['title'][:70]}")
            time.sleep(3)
    if saved:
        (folder / "index.json").write_text(json.dumps(saved, indent=1), encoding="utf-8")
    print(f"  saved {len(saved)} to {folder.relative_to(ROOT)}")
    return len(saved)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("topic", nargs="?")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--top", type=int, default=20)
    a = ap.parse_args()
    if not a.topic and not a.all:
        ap.error("give a topic, a video link, or --all")
    try:
        from yt_dlp import YoutubeDL
    except ImportError:
        sys.exit("This needs yt-dlp. Run: python -m pip install -U yt-dlp")
    if a.topic and re.match(r"https://(www\.)?(youtube\.com|youtu\.be)/", a.topic):
        with YoutubeDL({"quiet": True, "no_warnings": True, "skip_download": True}) as ydl:
            item = save(ydl, a.topic, OUT / "single")
        sys.exit(print(f"saved {OUT / 'single' / item['file']}") if item else "That video has no English captions.")
    total = sum(study(t, max(1, min(a.top, 25)), YoutubeDL) for t in (TOPICS if a.all else [a.topic]))
    sys.exit(0 if total else "Nothing saved.")


if __name__ == "__main__":
    main()
