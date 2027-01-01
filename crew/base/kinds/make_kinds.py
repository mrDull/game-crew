"""Puts each starting game together: its own code, the shared code, a plain map, and the place file.

    python base/kinds/make_kinds.py        needs Rojo on your PATH, or set ROJO, for the .rbxlx files

Edit the files in shared/ and in each kind's folder, not the copies in src/.
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "map"))
from make_map import part, tree  # noqa: E402

KINDS = [("rounds", "Rounds", "Lobby, vote, a short round, results, again", "Party games, minigames, battles"),
         ("coop", "Team up", "One team, one run, everybody has a job", "Co-op, heists, survival, dungeons"),
         ("tycoon", "Build and earn", "Claim a spot, build it up, start over stronger", "Tycoons, shops, farms, factories"),
         ("horror", "Something's in here", "Find what you need and get out while it listens", "Horror, hiding, escape"),
         ("story", "Story", "Talk, choose, move on together, collect endings", "Story, mystery, roleplay")]
GRAY, DARK, GREEN, WARM, BLUE, YELLOW = "#A9AFB8", "#6B7280", "#7BB661", "#D9A066", "#6FA8DC", "#F2C84B"


def block(name, size, at, color=GRAY, **more):
    """A plain part people can stand on and touch."""
    p = part(name, more.pop("shape", "block"), size, at, color, more.pop("rot", (0, 0, 0)), solid=more.pop("solid", True), **more)
    p["Properties"]["CanTouch"] = True
    return p


def ghost(name, at, size=(4, 1, 4)):
    return block(name, size, at, GRAY, solid=False, Transparency=1)


def folder(name, kids, kind="Folder"):
    return {"Name": name, "ClassName": kind, "Children": kids}


def prompt(text):
    return {"Name": "Use", "ClassName": "ProximityPrompt", "Properties": {"ActionText": text, "ObjectText": "", "HoldDuration": .5, "MaxActivationDistance": 12, "RequiresLineOfSight": False}}


def spread(n, wide, y, z=0, x=0):
    return [ghost(f"Spot{i + 1}", (x + (i - (n - 1) / 2) * wide / max(n - 1, 1), y, z)) for i in range(n)]


def rounds():
    walls = [block(f"Wall{i}", s, a, DARK) for i, (s, a) in enumerate([((70, 10, 2), (0, 65, 35)), ((70, 10, 2), (0, 65, -35)), ((2, 10, 70), (35, 65, 0)), ((2, 10, 70), (-35, 65, 0))])]
    lobby = folder("Lobby", [block("Floor", (70, 2, 70), (0, 59, 0), BLUE), *walls, folder("Spawns", spread(6, 40, 61))])
    arena = folder("Arena", [block("Floor", (90, 2, 90), (0, 0, 160), GREEN), folder("Spawns", spread(8, 60, 2, 160))])
    return [lobby, arena, folder("Live", [])], [block("Star", (3, 3, 3), (0, 0, 0), YELLOW, solid=False, material="Neon"), block("Tile", (8, 2, 8), (0, 0, 0), BLUE)]


def coop():
    plates = folder("Plates", [block(f"Plate{i}", (7, .6, 7), (x, .3, -18), "#D25A50") for i, x in enumerate((-24, -8, 8, 24))])
    gate = folder("Gate", [block("Floor", (90, 2, 70), (0, -1, 0), GREEN), ghost("Start", (0, 1, 24)), plates, folder("Live", [])])
    yard = folder("Yard", [block("Floor", (120, 2, 90), (0, -1, -140), WARM), ghost("Start", (0, 1, -104)), folder("Spots", [ghost(f"Spot{i}", (-48 + (i % 6) * 19, .5, -150 - (i // 6) * 18)) for i in range(12)]),
                           block("Truck", (14, 8, 10), (0, 4, -116), "#C8553D"), folder("Live", [])])
    camp = folder("Camp", [block("Floor", (130, 2, 130), (0, -1, -300), "#5E7F58"), ghost("Start", (0, 1, -290)), block("Fire", (5, 3, 5), (0, 1.5, -300), "#FF8A3D", material="Neon"),
                           folder("From", [ghost(f"From{i}", (x, 1, -300 + z)) for i, (x, z) in enumerate(((58, 0), (-58, 0), (0, -58), (40, -42), (-40, -42)))]), folder("Live", [])])
    return [folder("Zones", [gate, yard, camp])], [block("Box", (3.4, 3, 3.4), (0, 0, 0), "#B5834E", solid=False, material="WoodPlanks"), block("Enemy", (4, 5, 3), (0, 0, 0), "#5B3A78", solid=False)]


def tycoon():
    plots = []
    for i in range(6):
        x, z = -90 + (i % 3) * 90, -60 + (i // 3) * 120
        plots.append(folder(f"Plot{i + 1}", [block("Base", (64, 1, 76), (x, .5, z), GRAY), block("Collect", (10, .6, 6), (x + 20, 1.3, z + 30), YELLOW), folder("Buttons", []), folder("Built", [])], "Model"))
    pieces = [block("Button", (6, .6, 6), (0, 0, 0), "#78D68C")]

    def piece(name, *kids):
        m = folder(name, list(kids), "Model")
        m["Properties"] = {"WorldPivotData": {"OptionalCFrame": {"position": [0, 0, 0], "orientation": [[1, 0, 0], [0, 1, 0], [0, 0, 1]]}}}
        pieces.append(m)
    for n, (x, color, tall) in enumerate(((-20, BLUE, 6), (-8, BLUE, 6), (6, "#C8553D", 9), (21, YELLOW, 9)), 1):
        up = 16 if n == 4 else 0
        piece(f"Maker{n}", block("Body", (8, tall, 8), (x, .5 + up + tall / 2, -18), color), block("Top", (5, 2, 5), (x, .5 + up + tall + 1, -18), DARK), block("Spout", (3, 2, 4), (x, 2.5 + up, -12.5), DARK))
    piece("Walls", block("Back", (62, 15, 1.5), (0, 8, -37), WARM), block("Left", (1.5, 15, 50), (-31, 8, -12), WARM), block("Right", (1.5, 15, 50), (31, 8, -12), WARM))
    piece("Helper", block("Body", (2, 3, 1.2), (13, 4, -4), GREEN), block("Head", (1.6, 1.6, 1.6), (13, 6.3, -4), "#F0C9A0"), block("Legs", (1.8, 2, 1), (13, 1.5, -4), DARK))
    piece("Upstairs", block("Floor", (62, 1, 36), (0, 16, -19), "#B5834E", material="WoodPlanks"), *[block(f"Step{i}", (6, 1, 2.2), (-27, .9 + i * 1.07, 22 - i * 1.9), "#B5834E") for i in range(15)])
    piece("Statue", block("Foot", (7, 3, 7), (0, 2, 8), GRAY, material="Marble"), block("You", (3, 8, 2), (0, 7.5, 8), YELLOW, material="Metal"), block("Head", (2.4, 2.4, 2.4), (0, 12.7, 8), YELLOW, material="Metal"))
    return [block("Ground", (340, 2, 300), (0, -1, 0), GREEN), folder("Plots", plots)], pieces


def horror():
    parts, rooms, hides, lockers = [block("Floor", (160, 2, 160), (0, -1, 0), "#4B4F57"), block("Roof", (160, 2, 160), (0, 15, 0), "#33363D")], [], [], []
    for i, (s, a) in enumerate((((160, 14, 2), (0, 7, 81)), ((2, 14, 160), (81, 7, 0)), ((2, 14, 160), (-81, 7, 0)), ((68, 14, 2), (-47, 7, -81)), ((68, 14, 2), (47, 7, -81)))):
        parts.append(block(f"Outer{i}", s, a, "#5D5A66"))
    n = 0
    for gx in range(3):
        for gz in range(3):  # nine rooms with a doorway in every inside wall
            x, z = -53 + gx * 53, -53 + gz * 53
            rooms.append(ghost(f"Room{gx}{gz}", (x, 1, z)))
            hides.append(ghost(f"Hide{gx}{gz}", (x + (14 if gz % 2 else -14), 1.5, z + (13 if gx % 2 else -13))))
            if gx < 2:
                for q in (-1, 1):
                    parts.append(block(f"WallX{n}", (1.5, 14, 20), (x + 26.5, 7, z + q * 16.5), "#6A6674"))
                    n += 1
            if gz < 2:
                for q in (-1, 1):
                    parts.append(block(f"WallZ{n}", (20, 14, 1.5), (x + q * 16.5, 7, z + 26.5), "#6A6674"))
                    n += 1
            if (gx + gz) % 2 == 0:
                lx, lz = x + 20, z + 20
                lockers.append(folder(f"Locker{gx}{gz}", [block("Back", (5, 9, .6), (lx, 4.5, lz + 4), "#4F6B7A"), block("Side1", (.6, 9, 4), (lx - 2.5, 4.5, lz + 2), "#4F6B7A"), block("Side2", (.6, 9, 4), (lx + 2.5, 4.5, lz + 2), "#4F6B7A"),
                                                            block("Door", (4.4, 8.6, .4), (lx, 4.5, lz), "#5F8090", solid=False)], "Model"))
            lamp = block(f"Lamp{gx}{gz}", (5, .4, 2), (x, 13.7, z), "#FFE2B0", material="Neon")
            lamp["Children"] = [{"Name": "Light", "ClassName": "PointLight", "Properties": {"Range": 26, "Brightness": .7, "Color": [1, .85, .65]}}]
            parts.append(lamp)
    lobby = folder("Lobby", [block("Floor", (60, 2, 60), (0, -1, 200), BLUE), folder("Spawns", spread(6, 36, 1, 200))])
    monster = block("Monster", (3, 7, 3), (53, 3.5, -53), "#1A1420", solid=False)
    return [folder("House", parts), lobby, folder("Starts", spread(6, 24, 1, 66)), folder("Rooms", rooms), folder("Hides", hides), folder("Lockers", lockers), folder("Live", []), ghost("MonsterStart", (53, 3.5, -53)), monster,
            block("Box", (5, 6, 3), (0, 3, 40), "#C8553D"), block("Exit", (26, 14, 2), (0, 7, -81), "#4C9A5B")], [block("Fuse", (1.2, 3, 1.2), (0, 0, 0), YELLOW, solid=False, material="Neon")]


def story():
    def spot(name, at, size, color, use=""):
        p = block(name, size, at, color)
        if use:
            p["Children"] = [prompt(use)]
        return p
    spots = folder("Spots", [spot("House", (0, .2, 18), (8, .4, 8), WARM), spot("Table", (0, 1.5, 0), (8, 3, 5), "#8A5A3C"), spot("Fusebox", (34, 4, -10), (3, 5, 1), DARK, "Fix it"), spot("Door", (0, 5, -19), (8, 10, 1), "#8A5A3C", "Hold it"),
                             spot("Car", (-60, 2.5, 30), (14, 5, 7), "#C8553D")])
    house = folder("House", [block("Ground", (240, 2, 200), (0, -2, 0), GREEN), block("Floor", (48, 1.4, 40), (0, -.6, 0), "#B5834E", material="WoodPlanks"), block("Left", (1, 14, 40), (-24, 7, 0), WARM), block("Right", (1, 14, 40), (24, 7, 0), WARM),
                             block("Back1", (20, 14, 1), (-14, 7, -20), WARM), block("Back2", (20, 14, 1), (14, 7, -20), WARM), block("Front1", (18, 14, 1), (-15, 7, 20), WARM), block("Front2", (18, 14, 1), (15, 7, 20), WARM), *tree(-40, -40, 2), *tree(60, 30, 2.4)])
    cams = folder("Cameras", [block("Cam1", (1, 1, 1), (-50, 18, 70), GRAY, solid=False, Transparency=1, rot=(-35, -12, 0)), block("Cam2", (1, 1, 1), (-8, 8, 46), GRAY, solid=False, Transparency=1, rot=(-10, -5, 0))])
    return [house, spots, cams, block("Lobby", (30, 1, 30), (0, 0, 70), BLUE)], []


def project(kind, name):
    tree_ = json.loads((HERE.parent / "default.project.json").read_text(encoding="utf-8"))
    tree_["name"] = name.replace(" ", "")
    t = tree_["tree"]
    t["Workspace"]["Map"] = {"$path": "Map.model.json"}
    store = t["ReplicatedStorage"]
    for gone in ("Critters", "Icons"):
        store.pop(gone, None)
    store["Shared"] = {"$path": "src/shared"}
    store["Pieces"] = {"$path": "Pieces.model.json"}
    store["Remotes"] = {"$className": "Folder", **{r: {"$className": "RemoteEvent"} for r in ("Act", "Show", "State", "Toast")}}
    t["ServerScriptService"]["Server"] = {"$path": "src/server"}
    t["StarterPlayer"]["StarterPlayerScripts"]["Client"] = {"$path": "src/client"}
    if kind == "horror":
        t["Lighting"]["$properties"].update({"Ambient": [.1, .1, .14], "OutdoorAmbient": [.1, .1, .16], "Brightness": .6, "ClockTime": 0})
    return tree_


def main():
    rojo = os.environ.get("ROJO") or shutil.which("rojo")
    for kind, name, about, good in KINDS:
        home = HERE / kind
        world, pieces = globals()[kind]()
        (home / "Map.model.json").write_text(json.dumps({"ClassName": "Folder", "Children": world}), encoding="utf-8")
        (home / "Pieces.model.json").write_text(json.dumps({"ClassName": "Folder", "Children": pieces}), encoding="utf-8")
        shutil.rmtree(home / "src", ignore_errors=True)
        for to, files in (("server", [(HERE / "shared/Main.server.luau", ""), (HERE.parent / "src/server/Data.luau", ""), (home / "Game.luau", "")]),
                          ("client", [(HERE / "shared/Main.client.luau", ""), (home / "Screen.luau", "")]), ("shared", [(HERE / "shared/Rules.luau", ""), (home / "Config.luau", "")])):
            (home / "src" / to).mkdir(parents=True)
            for file, _ in files:
                shutil.copyfile(file, home / "src" / to / file.name)
        (home / "default.project.json").write_text(json.dumps(project(kind, name), indent=1), encoding="utf-8")
        if rojo:
            subprocess.run([rojo, "build", str(home), "-o", str(home / f"{kind}.rbxlx")], check=True)
    (HERE / "kinds.json").write_text(json.dumps([{"id": k, "name": n, "about": a, "good": g, "place": f"base/kinds/{k}/{k}.rbxlx", "src": f"base/kinds/{k}/src", "bot": f"base/kinds/{k}/bot.luau"} for k, n, a, g in KINDS], indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
