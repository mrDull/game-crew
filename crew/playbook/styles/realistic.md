# Realistic, done right

**Start with real materials.** `python tools/stock.py find surface "worn concrete wall"`, look at the picture, then `get` the 8 to 12 this game needs. They come with color, bumps and shine at 1K. In a mockup use them as `"floor": "library/surfaces/Bricks074"`. In Studio make one `MaterialVariant` each, 8 to 12 studs per tile, with the owner's yes for the uploads.

The hardest look here. It fails in one of three ways: stretched or repeating texture, everything clean and new, or flat light. Fix those three and it holds up.

## 1. Surfaces

You have a surface maker. It writes color, bumps, roughness and metal, checks that they repeat, and renders a picture to look at.

`python tools/blender.py blender/surface.py library/surfaces brick planks concrete --wear 0.5`

It knows brick, planks, concrete, tile, plaster, cobble, rock, rust, painted_metal, panel, ground, grass, sand, asphalt, shingles, wallpaper, carpet and snow. Give any of them a color: `wallpaper=#5a6b4e`. For odd ones like leather or marble, `python tools/stock.py find surface leather` has photo-real ones.

- Pick **8 to 12 for the whole game** and write them in `style.md`. Every wall, floor and prop uses those.
- Upload the pictures after the owner's yes, then make one `MaterialVariant` for each in `MaterialService`. The tool prints the base material, `StudsPerTile` and pattern. A part needs both `Material` and `MaterialVariant` set or nothing shows. If Studio won't let a script set the maps, the owner does it once in the Material Manager: tell them which picture goes where.
- Mesh parts with no texture of their own take these too. That's how most of the map gets done.
- Only heroes get their own maps, 1024 at most. Small props share one sheet.
- Roughness does more than color. Dry wall 0.85, wood floor 0.5, wet ground 0.2, worn metal 0.4 with rough rust.
- Stop repeats: two versions of any big surface, `Organic` pattern on natural ones, and break it with trim, posts, stains and props every 10 to 15 studs. Big damage is a decal in one place, never part of the repeating picture.

## 2. Wear tells the story

Clean is what makes it look fake. For each spot ask what water, hands, feet and sun did to it.

| Where | Add |
|---|---|
| Bottom of walls | Darker dirt band, 1 to 2 studs, uneven |
| Under pipes, windows, vents | Streaks going down |
| Edges and corners people touch | Chipped or shiny |
| Floors | A worn path where people walk, dirt at the edges |
| Outside ground | Two or three surfaces blended, stones, clumps, puddles |
| Anything on a wall | A shadow line behind it, screws, a slightly crooked one |

## 3. Shapes

Real sizes first, then doors and halls a fifth bigger for the camera. Small bevels, 0.03 to 0.08 studs, on every edge you can get close to. Walls have thickness. Doors have frames, handles, hinges and a gap below. Lamps have a cable. If a real builder would need a part to hold it up, build that part.

## 4. Light, most of the result

Ask the owner to set `LightingStyle` to Realistic and turn `PrioritizeLightingQuality` on, by hand. Then set these, change one at a time, and look:

| | Day outside | Inside | Night outside |
|---|---|---|---|
| ClockTime | 8 to 10 or 15 to 17, never 12 | Any | 0 with a moon, or 18.5 |
| Brightness | 2 to 3 | 0.5 to 1.5 | 0.4 to 1 |
| Ambient | Dark, a bit blue | Very dark, a bit warm | Dark blue |
| EnvironmentDiffuse and Specular | 0.6 to 1 | 0.3 to 0.6 | 0.3 to 0.6 |
| Atmosphere density | 0.25 to 0.35 | 0.1 to 0.3 | 0.35 to 0.45 |
| Color | Contrast 0.05 to 0.12, saturation -0.05 to -0.15 | Same | Saturation -0.1 to -0.25 |

- Walls between inside and outside at least 1 stud thick, or light leaks.
- Every lamp is a thing you can see, with a light inside: warm around 255, 200, 150 or cool around 210, 230, 255. Two or three with shadows per room, the rest without.
- Bright spots lead: the brightest thing in view is where to go.
- Exposure fixes the whole picture. Don't raise Ambient to see better, it kills the shadows.

## 5. The rest has to match

- **Players.** Blocky avatars look like toys here. Tell the owner early. Limit scales, or choose muted lighting that forgives it.
- **Menus.** Small, thin, one font, white at 85% with one accent. No outlines, no gradients, no studs. In horror and shooters, show it in the world: a watch, a page, a light on a door.
- **Effects.** Dust in light, small sparks, smoke that drifts, a decal left behind. Nothing with an outline.
- **Sound.** Real recordings, steps for each floor, a room hum.

## 6. Check it

1. Same shot with the light at gray: does the shape still read?
2. Lowest graphics on a phone. If the room falls apart without shadows, paint the dark into the floor edges and corners.
3. Put it next to a photo of the real place. Write the five things the photo has that ours doesn't. Add those.
4. Count the repeats. If you can spot the same stain twice in one view, move something.

Memory adds up fast: 10 surfaces with four 1024 pictures is already a lot for a phone. Use 512 for anything never seen up close.
