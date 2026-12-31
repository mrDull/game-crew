# Every look, and how to build it

Two choices make a world. The **style** is how it's made. The **theme** is what the place is. A studded pirate town and a realistic pirate town share nothing but the ship.

Get both from the owner, the brief or the picture before you build. If nobody said, offer two that fit the game and let the owner pick. Write them at the top of `games/<slug>/style.md`. **Never fall back to the studded simulator look because it's familiar.** The rest of the playbook uses it as an example a lot. This file wins when the style is something else.

## Styles

| Style | Shapes and edges | Surfaces | Color | Light | Menus | Good for | Goes wrong when |
|---|---|---|---|---|---|---|---|
| **Chunky studs** | Blocks, thick trim, visible steps | Plastic with studs on every face | Bright, 5 to 8 per zone | Clear midday, soft shade | Studs, thick outlines, heavy letters | Simulator, steal, tycoon | Studs on some things and not others |
| **Cartoon** (the app calls it Cute and rounded) | Rounded and swollen, handles twice too thick, things lean 2 to 5 degrees | Smooth, light to dark painted on, almost no texture | Bright, one warm and one cool family | Sunny, shade tinted blue or purple | Round, bouncy, outlined | Pets, tycoon, obby, party | Real sizes, thin parts, plain SmoothPlastic with default light |
| **Low poly** | Big flat facets, no rounding, clear outlines | One color per face, each face a little different | 6 to 10 calm colors that belong together | Low sun from the side so facets show | Flat and simple, one accent | Adventure, survival, islands | Everything the same size, light from straight above |
| **Realistic** | True sizes, small edges, bent and worn | Full texture sets with color, bumps, roughness and metal. One texture size everywhere | Muted. Color comes from light and a few props | Realistic lighting style, real light sources, reflections on | Thin, small, quiet. Letters without thick outlines | Horror, shooters, showcase, roleplay | Texture stretched or repeating, no dirt or wear, blocky avatars that don't belong |
| **Painted fantasy** | Bold shapes with chips and dents, big stones and beams | Hand-painted look: brush marks, light edges, dark corners, big simple bumps | Rich, a bit warm, one magic accent | Golden sun or colored night, light shafts | Wood, metal or paper frames, decorated but readable | RPG, dungeon, tower defense | Photo textures next to painted ones |
| **Anime** | Clean simple buildings, sharp roofs, huge sky | Two or three flat tones, thin dark lines only on heroes | Clear sky blue, white clouds, strong accents | Bright and clean, pink or orange at dusk | Slanted panels, bold numbers, strong diagonals | Battlegrounds, defense, RPG | Busy ground that hides fights and effects |
| **Voxel** | Cubes on one grid, one cube size for the whole game | One color per cube with small shade changes | Limited palette, like an old console | Soft, contact shade in corners | Pixel letters and icons, square corners | Mining, building, collecting | Two cube sizes, anything rotated off the grid |
| **Cozy pastel** | Soft and pillowy, no sharp corners | Matte: felt, clay, paint, cloth | Milky colors, light wood, one stronger accent | Morning or late afternoon, warm lamps | Cream panels, rounded, lots of space | Cafe, farm, dress-up, hangout | Everything equally pale, so nothing stands out |
| **Old Roblox** | Bricks at whole studs, simple steps and wedges | Studs on top only, plain sides, built-in decals | Classic brick colors, red, yellow, blue, bright green | Flat and clear | Plain and square, on purpose | Obby, nostalgia, troll games | Mixing in smooth modern meshes |

### If it's realistic

It's the hardest one here, so be honest with the owner about cost: more time for each piece, and it loses the most on cheap phones.

- `EnvironmentDiffuseScale` and `EnvironmentSpecularScale` at 0 make metal look like plastic. Turn them up, around 0.5 to 1.
- Make a small library of great repeating surfaces, about 10 to 15, plus one strip of trims, and use them everywhere. A few hero props get their own.
- Break every big surface: dirt near the floor, stains under pipes, worn edges, a patch, leaves in corners. Clean is what makes it look fake.
- Ground is never one texture. Blend three, with stones, grass clumps and puddles on top.
- Use true sizes, then make doors and halls about a fifth bigger so the camera fits.
- Every light has a source you can see. One main one with shadows, the rest small.
- Test on low graphics. If it only looks good on a strong computer, simplify it.

### What a script can't do

Whether the light is Realistic or Soft, and what gets cut first on weak devices, can only be changed by hand. In Studio: Lighting, Properties, `LightingStyle` and `PrioritizeLightingQuality`. Tell the owner which to pick and why. Check it before judging the light.

## Themes

Starting points to push further. The signature is what makes it that place from one screenshot. Change at least two things so it's ours and not everyone's.

| Theme | Colors | Signature things | Light and air | Life and sound |
|---|---|---|---|---|
| **City** | Gray road, brick, glass, one sign color per street | Curbs, awnings, wires, vents, crossings, trash, parked cars, shops with lit insides | Low sun down the street, or wet night with signs | Traffic hum, lights changing, steam |
| **Suburb** | Warm white, lawn green, roof gray | Fences, mailboxes, driveways, trees at different ages, porch lights | Late afternoon | Sprinklers, birds, a dog |
| **Forest** | Three greens, brown, one flower color | Trees in three sizes and in clumps, fallen logs, a path that bends, roots, clearings | Shafts through leaves, light haze | Leaves falling, birds, wind |
| **Snow** | Blue shade, warm white, dark green, red accent | Snow piled on edges, footprints, icicles, warm windows | Low cold sun, blue shadows | Drifting snow, soft wind, muffled steps |
| **Desert** | Sand, burnt orange, teal accent | Arches, dunes, ruins half buried, cloth shade, cactus groups | Hard sun with long shadows, dusty distance | Dust, heat, flapping cloth |
| **Beach and pirate** | Turquoise, sand, sun-bleached wood, red cloth | Dock on posts, rope, barrels, a wreck, leaning palms, a ship you see from far | Bright, white sparkle, or orange dusk | Waves, gulls, creaking wood |
| **Underwater** | Deep teal to light blue upward, coral pink and orange | Kelp, coral shelves, a wreck, bubbles, light from above | Thick blue haze, moving light patterns, red taken out | Slow sway, bubbles, muffled sound |
| **Volcano** | Near black rock, orange glow, ash gray | Cracks that glow, steam, broken bridges, glass-like rock | Light from below, warm haze | Embers rising, deep rumble |
| **Medieval** | Stone gray, dark wood, plaster, one flag color | Beams that stick out, crooked roofs, a well, market stalls, a castle above it all | Golden morning, torches at night | Smoke, hammering, chickens |
| **Dungeon and cave** | Dark blue-gray, torch orange, one crystal color | Pillars, broken floor, chains, a lit door at the end | Pools of light with dark between them. Paths stay readable | Drips, echo, torch crackle |
| **Horror house** | Faded green or red, dark wood, dirty yellow | Long halls, a door slightly open, wallpaper, one thing that's wrong | Mostly dark with a few weak lamps, fog. Dark hides the threat, never the way out | Creaks behind you, silence, a clock |
| **Empty liminal** | Pale yellow, tile white, carpet beige | Repeating rooms, lamps in rows, no windows, too much space on purpose | Even flat ceiling light, faint green | Buzzing lights, far doors |
| **Hospital and lab** | White, mint, steel, warning yellow | Wall rails, floor lines, glass rooms, curtains, screens | Cool ceiling light, one flickering | Beeps, vents |
| **Space station** | White or gunmetal panels, one light-strip color | Panel lines, handles, pipes, round doors, a big window with a planet | Light strips and dark corners, hard sun from the window | Hum, hiss of doors |
| **Neon city** | Dark blue and purple, pink and cyan signs | Tall narrow streets, layers of signs, wires, wet floor, food stalls | Night, haze that catches color. Glow only on signs | Rain, music from doors |
| **Ruined world** | Rust, dust, faded paint, plant green | Plants taking over, cars in the road, boards on windows, hand-made signs | Hazy flat sun or an orange sky | Wind, loose metal, crows |
| **Japanese** | Dark wood, paper white, red gate, moss | Curved roofs, gates in a row, stone lanterns, steps, raked gravel | Soft morning mist or lantern night | Water, bells, falling petals |
| **Candy** | Pink, mint, cream, one dark chocolate | Everything is food: biscuit floor, cane posts, dripping icing, jelly you see through | Bright and soft | Bouncy sounds, sparkles |
| **Food place** | Warm wood, tile, one brand color | A lit counter, menu boards, stools, pans, booths, a street outside the window | Warm lamps over tables, bright kitchen | Sizzle, chatter, steam |
| **Factory** | Steel, concrete, orange warnings | Belts, pipes, big machine in the middle, catwalks, striped edges | High windows with light shafts | Moving belts, clanks, sparks |
| **Farm** | Green rows, red barn, hay yellow | Straight crop rows, crooked fence, windmill, hay, tools leaning | Early sun, long shadows | Windmill turns, chickens, bees |
| **Heaven and dream** | White, gold, pale blue or lilac | Floating islands, arches, clouds as floor, stairs to nowhere | Glow from the horizon | Slow drift, soft choir |

Not on the list? Collect ten pictures of it, write the same five things, and save it with `python tools/brain.py add recipe`.

## Fit everything to it

- **Menus** follow the style column. A scary game with fat green stud buttons stops being scary.
- **Models** share one bevel, one texture method and one level of detail. Store assets that don't match get rebuilt or left out.
- **Effects:** round and solid for cartoon, thin and quick for anime, sparks, dust and smoke for realistic, cubes for voxel.
- **Sound** too: toy pops for cartoon, real recordings for realistic.
- **Avatars** are in every picture. Check that a normal Roblox player looks like they belong, in light and dark clothes.

## Look it up

`python tools/skill.py ask "<style> <theme> map"`. The best starting files:

| For | Read |
|---|---|
| Picking a look that isn't everyone's, by genre | `data/shelf/guide/references/art-direction-and-quality-bar.md`, part 4 |
| Light values for 12 moods | `data/shelf/guide/references/lighting-and-atmosphere.md`, part 12 |
| Styles in depth | `data/shelf/lihfolk/LihFolk Vault V2/06 World Building and Art/Environment Art Styles.md` |
| Theme by theme | `data/shelf/lihfolk/LihFolk Vault V2/06 World Building and Art/Zone and Biome Art Direction.md` |
| Realistic or stylized surfaces | `data/shelf/lihfolk/LihFolk Vault V2/44 Materials and Surfaces/Stylised vs Realistic Material Pipelines.md` |
| Natural ground and water | `data/shelf/lihfolk/LihFolk Vault V2/06 World Building and Art/Terrain Deep Dive - Materials Water and Performance.md` |
| What hit games look like | `data/shelf/topgames/03 3D Assets and Models/Art Styles of Top Games.md` |
| Menus by style | `data/shelf/rbxui/estilos/` |
