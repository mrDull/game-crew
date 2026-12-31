"""One file per game that says how it looks, so every crew member and every tool uses the same thing.

  python tools/style.py new diner --style studs --theme "50s diner at night" --accent "#ff7a2f" \\
      --palette "Counter=#d9552b Tile=#f2efe6 Teal=#1f9f7a Steel=#8b919c Cream=#e9cfa6 Ink=#1d1b2e" \\
      --light warm --shape "Fat, rounded, a little too big" --never "Neon, gray concrete, thin legs" --anchors library/camp/Chest.fbx
  python tools/style.py show diner        what everyone has to follow
  python tools/style.py check diner       is it complete, and do its files exist

Writes games/<slug>/style.json for the tools and style.md for people. Change it by running new again. The art-director owns it.
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STYLES = ("studs", "cartoon", "low-poly", "realistic", "painted", "anime", "voxel", "cozy", "old-roblox")
LIGHTS = ("day", "warm", "night", "gloomy", "neon")


def tone(code):
    r, g, b = (int(code[i:i + 2], 16) / 255 for i in (1, 3, 5))
    top, low = max(r, g, b), min(r, g, b)
    return .2126 * r + .7152 * g + .0722 * b, 0 if top == 0 else (top - low) / top


def problems(s):
    """What would make it look cheap before anything is made."""
    out = []
    colors = s.get("palette") or {}
    if s.get("style") not in STYLES:
        out.append("pick a style: " + ", ".join(STYLES))
    if not 5 <= len(colors) <= 14:
        out.append(f"{len(colors)} colors. Use 5 to 14")
    bad = [f"{n} {c}" for n, c in {**colors, "accent": s.get("accent", "")}.items() if not re.fullmatch(r"#[0-9a-f]{6}", str(c), re.I)]
    if bad:
        return out + ["not a color code: " + ", ".join(bad)]
    light = [tone(c)[0] for c in colors.values()]
    if light and max(light) - min(light) < .45:
        out.append("every color is about as bright as the others, so shapes will blend together. Add one much darker or lighter")
    loud = [n for n, c in colors.items() if tone(c)[1] > .75 and tone(c)[0] > .15]
    if len(loud) > 4:
        out.append(f"{len(loud)} loud colors ({', '.join(loud)}). Two or three can shout, the rest hold still")
    if s.get("style") == "realistic" and len(loud) > 1:
        out.append("realistic places have one strong color at most")
    if not s.get("theme"):
        out.append("say the theme in a few words")
    if not s.get("shape"):
        out.append("say what the shapes are like")
    if not s.get("never"):
        out.append("say what must never be in this game")
    out += [f"anchor {a} isn't there" for a in s.get("anchors", []) if not (ROOT / a).exists()]
    if not s.get("anchors"):
        out.append("no anchor models yet. Pick 2 or 3 finished ones everything gets compared to")
    return out


def page(s):
    rows = "\n".join(f"| {n} | `{c}` |" for n, c in s["palette"].items())
    anchors = "\n".join(f"- `{a}`" for a in s["anchors"]) or "- None yet"
    return f"""# How this game looks

Written by `tools/style.py`. Change it there, not here.

**{s['style']}**, {s['theme']}. The rules for this style are in `playbook/styles/{s['style']}.md`.

**Shapes.** {s['shape']}

**Light.** {s['light']}

**Never.** {s['never']}

| Color | Code |
|---|---|
{rows}
| Main buttons | `{s['accent']}` |

**Everything gets compared to these**

{anchors}
{chr(10) + s['notes'] + chr(10) if s['notes'] else ''}"""


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("do", choices=("new", "show", "check"))
    p.add_argument("game")
    p.add_argument("--style", choices=STYLES)
    p.add_argument("--light", choices=LIGHTS)
    for one in ("theme", "accent", "palette", "shape", "never", "notes"):
        p.add_argument("--" + one)
    p.add_argument("--anchors", nargs="*")
    args = p.parse_args()
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,60}", args.game):
        sys.exit("The game is its folder name in games, like burger-shop.")
    file = ROOT / "games" / args.game / "style.json"
    s = {"style": "studs", "theme": "", "accent": "#ff8a2a", "palette": {}, "light": "day", "shape": "", "never": "", "anchors": [], "notes": ""}
    if file.exists():
        s.update(json.loads(file.read_text(encoding="utf-8")))
    elif args.do != "new":
        sys.exit(f"There's no style yet for {args.game}. The art-director makes it with: python tools/style.py new {args.game} ...")
    if args.do == "new":
        for one in ("style", "light", "theme", "accent", "shape", "never", "notes", "anchors"):
            if getattr(args, one) is not None:
                s[one] = getattr(args, one)
        if args.palette:
            s["palette"] = dict(re.findall(r"([\w-]+)\s*=\s*(#[0-9a-fA-F]{6})", args.palette))
        wrong = [x for x in problems(s) if "color code" in x or "Use 5 to 14" in x]
        if wrong:
            sys.exit("Not saved: " + "; ".join(wrong))
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(json.dumps(s, indent=2), encoding="utf-8")
        file.with_name("style.md").write_text(page(s), encoding="utf-8")
        print(f"SAVED {file.relative_to(ROOT).as_posix()} and style.md")
    if args.do == "show":
        print(page(s))
    left = problems(s)
    for line in left:
        print(f"  FIX: {line}")
    if args.do == "check":
        sys.exit(1 if left else print("Complete."))


if __name__ == "__main__":
    main()
