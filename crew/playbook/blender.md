# Blender

## Find it before you make it

Code is good at walls and trim. It's bad at charm. So most of a room should come from finished models, and only what makes this game special gets made.

| What | Where it comes from, in this order |
|---|---|
| Walls, doors, counters, furniture, food, crates, barrels, fences | `python tools/assets.py find "..."`. 903 finished models that fit together, free for any game |
| Surfaces for floors, walls and ground | `blender/surface.py` |
| Trim, railings, tiles, signs, simple machines | `rbx.py` |
| Creatures, food and round shapes the library doesn't have | `rbx.py` from a concept picture: big soft shapes first, then cut in the details. Never Studio's built-in AI, it's turned off |
| The one or two things players will remember | `rbx.py`, with the most time spent on them |
| Still missing | Studio's `search_asset` in the Creator Store. Inserting asks the owner. Read every script inside, and drop anything that doesn't match |

The free kits are cartoon with flat colors. They fit cartoon, studs, low poly and cozy games. They don't fit realistic, painted or voxel, so there you make your own.

Everything in one view comes from one family. If you mix, change the colors and the edges so nobody can tell.

## Make a set

1. Use the palette in `games/<slug>/style.json`: 8 to 14 named hex colors. Every model in the game uses it.
2. Read `playbook/art.md`. Copy `blender/example_props.py` to `games/<slug>/models/<set>.py` and point its import at the `blender/` folder.
3. Build related props in the same script so they get compared side by side.
4. Run `python tools/blender.py games/<slug>/models/<set>.py games/<slug>/models/out`.
5. Open the check sheet image and look at all four sides. Fix it and run again. Expect a few rounds.

Keep the script. It's the real source, so any prop can be changed later by editing a number.

## What `blender/rbx.py` gives you

| Call | Use for |
|---|---|
| `box`, `cylinder`, `ball` | Most things. `taper` and `top` stop them looking like plain blocks |
| `prism` | Any flat outline: signs, wedges, flames, gears |
| `lathe` | Anything round and turned: domes, bottles, bowls, lamps |
| `tube` | Handles, cables, rails, frames |
| `finish(budget=...)` | Closes the model and stops on open edges or over 20,000 triangles |
| `check_sheet` | Four views in one image. Save it as `<Model>_check.png` so the app shows it |
| `planks`, `shingles`, `stones` | Walls, doors, floors, roofs and towers that look built, each piece a bit different |
| `rivets`, `crystal`, `pebbles` | Bolts on metal, gem shards, stones and tufts around a base |
| `glow` | Lamps, windows and runes, as their own model |
| `studio`, `lineup` | The dark showcase shot, and rows of models for a sheet |
| `render` | Plain lineups and thumbnail art |
| `flipbook` | Animated particle textures: smoke, fire, hits, magic |
| `export` | One FBX per model with its texture inside |

1 Blender unit is 1 stud. A Roblox character is about 5 studs tall. The front of a model faces -Y.

## Checking it

`finish()` moves flickering faces apart by itself, and stops on holes and on pieces that hang in the air. For any other file: `python tools/blender.py blender/inspect_model.py <file> --next-to <two or three it has to match>`. That also makes `<Model>_judge.png`, the picture the critic scores.

## What makes it look good

`playbook/art.md` is the standard. The short version:

- Exaggerate. Chunky trim, thick handles, oversized buttons. Real proportions look thin and weak on a phone.
- Three sizes. One big shape, a few medium ones, a handful of small details.
- Overhangs. A lip, base or roof edge that sticks out gives the model a shadow line.
- Two or three colors per prop, plus one small bright accent where the player should look.
- Bevel nearly everything. Hard edges are the fastest way to look cheap.
- Nothing scattered at random. Details follow the surface and sit in groups.
- Nothing floating or covering a readable part. Check the sheet for both.

## Surfaces for walls, floors and ground

`python tools/blender.py blender/surface.py library/surfaces brick planks concrete` writes repeating color, bump, roughness and metal pictures, plus a picture to check. 18 kinds. `--look painted` for fantasy, `--wear 0` to `1` for age, `brick=#7d3b2c` for a color, `--seed` for another version. `playbook/styles/realistic.md` says how to use them.

## Show it before you build it

`python tools/blender.py blender/mockup.py games/<slug>/board/<room>.json` puts finished models in a room and gives you three pictures: from the front, from above and from a player's eyes. It says what overlaps, what sticks through a wall and where the floor is empty. Fix it here, where moving a counter takes a second. When the owner says yes, run it again with `--export games/<slug>/models` and every piece comes out at the right size, plus `place.luau`, which puts the whole room in Studio exactly like the picture.

A full room in a few lines. `python tools/assets.py sets` lists the groups:

```json
{"name": "Diner", "kit": "restaurant-bits", "room": [48, 36, 12], "light": "warm", "player": [24, 13],
 "openings": [["left", 0, "door"], ["back", 3, "order"], ["right", 1, "window"]],
 "items": [{"set": "kitchen_line", "at": [15.4, 32.4]}, {"set": "diner_bar", "at": [17, 20]}, {"set": "diner_table", "at": [38, 8]}]}
```

Then change what makes it this game: your own hero model in the best spot, signs, colors, clutter that tells a story. A room made only of sets looks like everyone else's.

## Menus

`blender/uikit.py` draws them. `kit games/<slug>/ui --game <slug>` for the parts, `icon` for icons from your models, `screen` for the picture the owner says yes to. ui-artist's guide has the rest.

## Getting it into Studio

**Look first, upload later.** `mockup.py --export` also writes `preview_1.luau` and so on beside the models. They show every model in Studio with its real shape, size and colors, and nothing gets uploaded. Run each one, then the room:

- `execute_luau` with the code `--run games/<slug>/models/preview_1.luau`, then the next ones, then `--run games/<slug>/models/place.luau`. The app swaps in the file, so never paste a long script yourself.
- For models you made in Blender, end your script with `rbx.preview(objects, "games/<slug>/models")`.
- Previews are for looking. Pictures show as plain colors, and Studio forgets them when the place closes. When the critic and the owner are happy, upload the real ones into `ServerStorage.Kit` under the same names, delete the previews and run `place.luau` again.

Getting the real ones in:

- No key needed: Studio's `open_cloud_invoke` can upload the file itself. Call `get_roblox_skill` with `rbx-import-asset` first and follow it. The place has to be published once, and the owner has to share the folder in Studio's Assistant settings.
- By hand: File > Import, pick the FBX, keep Scale Unit on Stud.
- Automatic: `python tools/upload_model.py <file> --name "<name>"` shows the plan. After the owner says yes, run it with `--yes`, then use `insert_asset` with the ID it prints. Uploads are permanent and go through moderation.

After inserting, check the size in studs matches what Blender printed, check which way it faces, set `CollisionFidelity` to Box or Hull, anchor it, and screenshot it in the real lighting. The first import in a new game is a test, so do one model before doing twenty.

## Effects and thumbnails

- Flipbooks: save a square sheet with `flipbook`, upload it as an image, then set it on a `ParticleEmitter` with the matching `FlipbookLayout`. Keep the first frames bright and quick, and end on an empty frame.
- Thumbnails: pose the hero props, use `render` at 1920x1080 with a low camera, one focal point, and empty space for a title. Check it at 300 pixels wide. If it doesn't read there, simplify it.

## Characters and animation

The kit's helper is for solid objects. For rigged ones use `blockforge` or the `blender-rigging` skill, export one animation per file, and test on one character first. Simple R15 moves can be key poses written in Luau.
