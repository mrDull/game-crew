"""Pull your game's real numbers from Roblox's Analytics API (beta).

  python tools/liveops.py UNIVERSE_ID

Needs an API key in the ROBLOX_ANALYTICS_KEY environment variable. Make it on the
Creator Dashboard with only universe-analytics > universe.analytics:read.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

BASE = "https://apis.roblox.com/analytics-query-api/"
BENCH = "https://apis.roblox.com/analytics-benchmark/v1/universes/{}/benchmarks"
OUT = Path(__file__).resolve().parent.parent / "reports"
METRICS = [
    "DailyActiveUsers", "ForwardD1Retention", "ForwardD7Retention",
    "AverageSessionLengthMinutes", "AveragePlayTimeMinutesPerDAU",
    "UniqueUsersWithImpressions", "ClickCVR", "EndToEndCVR",
    "DailyRevenue", "PayingUsersCVR", "AverageRevenuePerPayingUser",
]


def call(path, key, body=None):
    req = urllib.request.Request(
        path if path.startswith("https://") else BASE + path, data=json.dumps(body).encode() if body else None,
        headers={"x-api-key": key, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as res:
        return json.load(res)


def query(universe, key, metric, start, end):
    res = call(f"v1/universes/{universe}/metrics", key, {
        "metric": metric, "granularity": "OneDay", "startTime": start, "endTime": end})
    for _ in range(30):
        if res.get("done"):
            break
        time.sleep(2)
        res = call(res["path"], key)
    else:
        raise RuntimeError("timed out")
    if "error" in res:
        raise RuntimeError(res["error"].get("message", "query failed"))
    values = (res.get("response") or {}).get("values") or []
    points = values[0].get("dataPoints", []) if values else []
    return [(p["time"][:10], p["value"]) for p in points if p.get("value") is not None]


def benchmark(universe, key, metric, start, end):
    """Median and 90th percentile for games in the same genre. Experimental, so failures are fine."""
    try:
        res = call(BENCH.format(universe), key, {
            "metric": metric, "startTime": start, "endTime": end,
            "benchmarkType": "BENCHMARK_TYPE_GENRE"})
    except (urllib.error.URLError, TimeoutError):
        return "-"
    found = []
    for series in (res.get("result") or {}).get("values") or []:
        points = [p["value"] for p in series.get("dataPoints", []) if p.get("value") is not None]
        if points:
            found.append(mean(points[-7:]))
    return " / ".join(f"{v:.4g}" for v in sorted(found)) or "-"


def name(universe):
    try:
        with urllib.request.urlopen(f"https://games.roblox.com/v1/games?universeIds={universe}", timeout=15) as res:
            return json.load(res)["data"][0]["name"]
    except (OSError, ValueError, KeyError, IndexError):
        return f"Game {universe}"


def mean(xs):
    return sum(xs) / len(xs) if xs else None


def main():
    key = os.environ.get("ROBLOX_ANALYTICS_KEY")
    if len(sys.argv) != 2 or not sys.argv[1].isdigit():
        sys.exit(__doc__)
    if not key:
        sys.exit("Set ROBLOX_ANALYTICS_KEY first. See the README.")
    universe = sys.argv[1]
    today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    start = (today - timedelta(days=28)).strftime("%Y-%m-%dT%H:%M:%SZ")
    end = today.strftime("%Y-%m-%dT%H:%M:%SZ")

    # Benchmarks include the end day, so stop at yesterday to match.
    bench_end = (today - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")

    kept = []
    out = [f"# Live numbers for {universe}", "",
           "Last 7 days with data against the 7 before. Values are raw from Roblox.",
           "Genre shows the median, then the top 10% line. Fix order is in playbook/growth.md.", "",
           "| Metric | Last 7 | Previous 7 | Change | Genre median / top 10% | Newest day |",
           "|---|---|---|---|---|---|"]
    for metric in METRICS:
        try:
            pts = query(universe, key, metric, start, end)
        except urllib.error.HTTPError as err:
            if err.code in (401, 403):
                sys.exit("Roblox rejected the key. Check its permission and that the game is added.")
            out.append(f"| {metric} | error {err.code} | | | | |")
            continue
        except (RuntimeError, urllib.error.URLError) as err:
            out.append(f"| {metric} | {err} | | | | |")
            continue
        if not pts:
            out.append(f"| {metric} | no data | | | | |")
            continue
        now, prev = mean([v for _, v in pts[-7:]]), mean([v for _, v in pts[-14:-7]])
        change = f"{(now - prev) / prev:+.0%}" if prev else "-"
        prev_text = f"{prev:.4g}" if prev is not None else "-"
        genre = benchmark(universe, key, metric, start, bench_end)
        out.append(f"| {metric} | {now:.4g} | {prev_text} | {change} | {genre} | {pts[-1][0]} |")
        lines = [float(v) for v in genre.split(" / ")] if genre != "-" else []
        kept.append({"id": metric, "now": now, "prev": prev, "days": pts, "median": lines[0] if lines else None,
                     "top": lines[-1] if len(lines) > 1 else None})
    OUT.mkdir(exist_ok=True)
    path = OUT / f"liveops-{universe}.md"
    path.write_text("\n".join(out) + "\n", encoding="utf-8")
    folder = OUT.parent / "data" / "live"  # the app draws these
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{universe}.json").write_text(json.dumps({"id": universe, "name": name(universe), "t": int(time.time()), "metrics": kept}), encoding="utf-8")
    print(f"Wrote {path}")


if __name__ == "__main__":
    main()
