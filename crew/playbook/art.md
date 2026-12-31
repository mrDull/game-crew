# What makes a model look worth paying for

This is the **chunky cartoon** bar, for cartoon, studs and cozy games. Low poly has no bevels, realistic isn't chunky, anime stays calm. For those, the page in `playbook/styles/` wins, and only the parts here about shape, overlap and matching still count.

From looking at the packs on ClearlyDev and itch.io on December 31, 2026, cheap ones next to the ones people pay for. Match the **quality**, with your own designs. Never remake someone's model, copy a pack, or use a name or character that isn't ours.

## Cheap next to premium

| | Cheap | Premium |
|---|---|---|
| Surface | One flat color, or a noisy texture stretched over it | Light to dark on every face, a different shade on every board |
| Edges | Razor sharp, or so round it melts | One chunky bevel that's lighter than the face |
| Where parts meet | Two colors touch | It gets darker, so parts sit in each other |
| Building | A box with a roof on it | Shingles, planks, stones, beams, bands, bolts |
| Proportions | Real ones, thin and small | Fat trim, thick handles, big lock, small door |
| Straightness | Perfect grid | A degree or two off, a board a bit longer |
| Color | Every color, all at full strength | Two or three and one accent. Cool metal next to warm wood |
| The set | The same prop in six colors | Same bevel, light and palette, different shapes |
| Photo | Bright green floor, default sky, props tiny and far | Dark seamless backdrop, warm front light, cool back light, fills the frame |

Green floors, over-bright skies and rainbow recolors are the fastest way to look like a $3 pack.

## How to get there

`blender/rbx.py` does the first three rows by itself: `finish()` darkens where parts touch, bevels come out lighter, and every color runs from shade to highlight. The rest is up to you.

1. **Build it the way it's really made.** Ask what a carpenter or mason would do. Use `planks`, `shingles`, `stones`, `rivets`, `crystal`, `pebbles`. No big plain face larger than a player's body without something built on it.
2. **Overlap.** Beams stick out past walls, the roof hangs over, the lock covers a seam. Nothing sits flush.
3. **Give parts their own tone.** Those builders already do it. With `box` and `ball`, set `tone` between -0.15 and 0.15.
4. **One thing glows.** A window, a rune, a crystal. Make it a separate model with `rbx.glow` named `<Model>_Glow`, and set it to Neon in Studio.
5. **Ground it.** A few stones or tufts in uneven groups, a base wider than the body.
6. **Leave rest.** One calm area for every busy one, or nothing stands out.

`blender/example_props.py` shows all of it: a hut, chest, tree, lantern and crystals. `library/camp/camp_showcase.png` is the picture to beat.

## Triangles

Spend them where players look. From our set: crystals 390, tree 780, lantern 880, chest 2,400, hut 7,100. A packed pickup pack we measured against had a middle of about 5,300. Anything used more than twenty times in a map stays under 1,000.

## Individual styles

| Style | What makes it |
|---|---|
| Chunky toy | This file, as written |
| Studded | Square raised studs on flat faces, none on faces, eyes or trim. `roblox-studded-textures` |
| Blocky and voxel animals | Even steps, a clear head and one oversized feature. `blockforge`, `voxel-creatures` |
| Box pets | One cube body, huge face, tiny feet, ears and tail do the talking. The face is half the work |
| Pixel texture | Pixels all the same size across the whole set. `runehide`, `beastforge` |
| Nature sets | Three shapes of each, in three sizes, in one palette. Clump leaves into big masses, never confetti |

## Pictures that sell it

1. **Hero shot** with `rbx.studio`: the best five to nine props, biggest at the back, filling the frame, one light source glowing.
2. **Everything** on one sheet with `rbx.lineup`, in rows, same light, labeled.
3. **In a real game**, lit in Studio, next to a player for size.
4. **Close-up** of the best one.

## The check

Put your picture next to a premium pack's at the same size. Cover the names. If you can tell which one is ours because it's plainer, write down the three reasons and fix them. Then the critic scores it.
