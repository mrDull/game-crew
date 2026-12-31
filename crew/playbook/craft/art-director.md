# Art director: recipes

## A palette that works

| Share of what you see | Job | How strong |
|---|---|---|
| 60% | Walls, floor, ground | Quiet. Close to each other, never pure white or black |
| 25% | Furniture, trees, counters | Medium. A step darker or warmer than the 60% |
| 10% | Things players use | The accent. Nowhere else, so eyes go there |
| 5% | Rare things, money, danger | The one color nobody else may use |

Squint at the picture. If what players use isn't the first thing you see, the walls are too loud.

Shadows aren't black. Move them toward blue or purple. Light parts go a little warm. That one step is most of the difference between "default Roblox" and "somebody chose this".

## Things that make one game out of many parts

- **One edge.** Rounded by 0.05 to 0.15 studs, or sharp, everywhere. Rounded chairs on sharp floors look bought from two stores.
- **One size of detail.** The smallest thing on any model is about the same: 0.15 studs on a prop, 0.4 on a wall.
- **One trim.** The same dark strip at the bottom of every wall, counter and platform.
- **The accent crosses over.** The color on the main button is on the thing you press it for.
- **Menus come from the world.** A diner's shop looks like a menu board, a dungeon's like a chest lid. Same wood, same metal, same letters as the signs.
- **Icons are the real models.** `blender/uikit.py icon` takes the picture of the thing that's in the game.

## Mixing kits

Free kits don't match by default. To make two belong together: put both on this palette, give both the same trim, and never stand them next to each other at different scales. If one has painted shading and the other is flat, pick one and leave the other out.

## Painting with ChatGPT

Use `draw` for how it should feel, never for sizes. Always hand it the mockup, and say what has to stay:

> Paint over this exact room. Keep every wall, counter and table where it is, at the same size. Style: chunky studded plastic, thick shapes, soft edges. Light: warm lamps, blue evening through the windows. Colors: #d9552b #f2efe6 #1f9f7a. No people, no writing, nothing added.

Then write down three things it did better with light or color, and give those to builder as numbers. That's what it was for.

## When it stops matching

| What you see | Usual reason | Fix |
|---|---|---|
| A prop looks pasted in | Brighter than the walls, or no dark strip at its foot | Lower its lightness by 10 to 15%, add the trim |
| The map looks muddy | All colors equally bright | Lighten the floor or darken the walls until they're 25% apart |
| It looks like a toy box | Five colors shout | Turn all but two down by half |
| The menu looks like another game | Its own colors and font | Remake it with `uikit.py kit --game <slug>` |
| The realistic part looks like plastic | One flat color, no roughness | A surface from `blender/surface.py`, one strong light, darker corners |
