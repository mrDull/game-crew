"""Runs the base game's tests with the Luau command line tool (https://github.com/luau-lang/luau/releases).

    python base/tests/run.py pace      how long each goal takes
    python base/tests/run.py server    joins, throws, buys, leaves and rejoins on a pretend server
    python base/tests/run.py horror    the same for one of the other starting games: rounds, coop, tycoon, horror, story
"""
import json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "src"
LUAU = os.environ.get("LUAU") or shutil.which("luau") or sys.exit("Put luau on your PATH first. It's in luau-windows.zip on the Luau releases page.")


def read(p):
    return Path(p).read_text(encoding="utf-8")


def module(name, path, env):
    body = re.sub(r"^export type", "type", read(path).replace("--!strict", "", 1), flags=re.M)
    # Types from other modules don't exist once everything is in one file.
    body = re.sub(r"\b(Config|Rules|Ui)\.(Critter|Zone|Tier|Variant|Pet|Profile|Boosts|Button|Panel)\b", "any", body)
    return f"local function make_{name}({env})\n{body}\nend\n"


def place():
    """Turns default.project.json into Luau that builds the same objects."""
    lines, count = [], [0]

    def add(name, cls, props, kids, parent):
        v = f"I[{count[0] + 1}]"
        count[0] += 1
        lines.append(f'{v}=Instance.new("{cls}");{v}.Name="{name}"')
        for k in ("Size", "Color"):
            if k in props:
                lines.append(f"{v}.{k}={'Vector3' if k == 'Size' else 'Color3'}.new({props[k][0]},{props[k][1]},{props[k][2]})")
        if "CFrame" in props:
            lines.append(f"{v}.CFrame=CFrame.new({','.join(map(str, props['CFrame'][:3]))})")
        lines.append(f"{v}.Parent={parent}")
        for kid in kids:
            add(kid["Name"], kid["ClassName"], kid.get("Properties", {}), kid.get("Children", []), v)

    root = HERE.parent
    for name, service, file in (("Map", "Workspace", "Map"), ("Critters", "ReplicatedStorage", "Critters"), ("Icons", "ReplicatedStorage", "Icons")):
        m = json.loads(read(root / f"map/{file}.model.json"))
        add(name, m["ClassName"], {}, m["Children"], f"services.{service}")
    # Luau limits the size of one function, so build it in pieces.
    out = "local I={}\n" + "".join("(function()\n" + "\n".join(lines[i:i + 400]) + "\nend)();\n" for i in range(0, len(lines), 400))
    out += """local shared = Instance.new("Folder") shared.Name = "Shared" shared.Parent = services.ReplicatedStorage
for _, name in {"Config", "Rules"} do local m = Instance.new("ModuleScript") m.Name = name m.Parent = shared end
local remotes = Instance.new("Folder") remotes.Name = "Remotes" remotes.Parent = services.ReplicatedStorage
for _, name in {"Throw", "Act", "Show", "State", "Toast"} do remote(name, remotes) end
"""
    return out


def kind(name):
    """One of the games in base/kinds, with its own map."""
    home = HERE.parent / "kinds" / name
    lines, n = [], [0]

    def add(item, parent):
        n[0] += 1
        v, props = f"I[{n[0]}]", item.get("Properties", {})
        lines.append(f'{v}=Instance.new("{item["ClassName"]}");{v}.Name="{item.get("Name")}"')
        if "Size" in props:
            lines.append(f"{v}.Size=Vector3.new({','.join(map(str, props['Size']))})")
        if "CFrame" in props:
            lines.append(f"{v}.CFrame=CFrame.new({','.join(map(str, props['CFrame'][:3]))})")
        lines.append(f"{v}.Parent={parent}")
        for kid in item.get("Children", []):
            add(kid, v)

    for file, service, title in (("Map", "Workspace", "Map"), ("Pieces", "ReplicatedStorage", "Pieces")):
        add({**json.loads(read(home / f"{file}.model.json")), "Name": title}, f"services.{service}")
    out = read(HERE / "fake_roblox.luau") + read(HERE / "fake_more.luau") + "local failed = false\nlocal I={}\n" + "".join("(function()\n" + "\n".join(lines[i:i + 400]) + "\nend)();\n" for i in range(0, len(lines), 400))
    out += """local shared = Instance.new("Folder") shared.Name = "Shared" shared.Parent = services.ReplicatedStorage
for _, name in {"Config", "Rules"} do local m = Instance.new("ModuleScript") m.Name = name m.Parent = shared end
local remotes = Instance.new("Folder") remotes.Name = "Remotes" remotes.Parent = services.ReplicatedStorage
for _, name in {"Act", "Show", "State", "Toast"} do remote(name, remotes) end
"""
    for m, path, env in (("Config", "shared/Config.luau", "script"), ("Rules", "shared/Rules.luau", "script, require"), ("Data", "server/Data.luau", "script, require, game, task, os"),
                         ("Game", "server/Game.luau", "script, require, game, task, os, Instance"), ("Main", "server/Main.server.luau", "script, require, game, task, os, Instance")):
        out += module(m, home / "src" / path, env)
    out += "local Config = make_Config(nil)\nlocal Rules = make_Rules({Parent = {Config = 1}}, function() return Config end)\n"
    return out + f"local function test(...)\n{read(HERE / 'kinds.luau')}\nend\ntest(\"{name}\", Config, Rules, make_Data, make_Game, make_Main)\n"


def play(text):
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "test.luau"
        f.write_text(text, encoding="utf-8")
        sys.exit(subprocess.run([LUAU, str(f)]).returncode)


def main():
    which = sys.argv[1] if len(sys.argv) > 1 else "pace"
    if (HERE.parent / "kinds" / which / "Game.luau").is_file():
        play(kind(which))
    fake = read(HERE / "fake_roblox.luau")
    out = fake + module("Config", SRC / "shared/Config.luau", "script") + module("Rules", SRC / "shared/Rules.luau", "script, require")
    out += "local Config = make_Config(nil)\nlocal Rules = make_Rules({Parent = {Config = 1}}, function() return Config end)\n"
    out += "local failed = false\n"
    if which == "server":
        out += place()
        out += module("Data", SRC / "server/Data.luau", "script, require, game, task, os")
        out += module("Funnel", SRC / "server/Funnel.luau", "script, require, game")
        out += module("Main", SRC / "server/Main.server.luau", "script, require, game, task, os, Instance")
    out += f"local function test(...)\n{read(HERE / (which + '.luau'))}\nend\ntest(Config, Rules)\n"
    play(out)


main()
