# Never hand over a bare game

The owner's biggest complaint: "very bare bones, looks poor, the UI sucks." Read this before you build, model, light or draw a menu.

Then read your style and theme in `playbook/styles.md`: realistic, cartoon, low poly, anime, horror, city and the rest. The sizes, spacing and checks here fit every style. The colors, studs and button look below are for studded and cartoon games.

## What went wrong last time

A diner game the crew made. Every line here is now a reason to send work back.

| It had | It needed |
|---|---|
| One huge room, floor mostly empty | A room sized for the players in it, about 40 by 50 studs for six people, with something to look at every 8 to 12 studs |
| Walls and counters that were plain boxes | Trim at the floor and ceiling, a second color, frames around doors and windows, a face broken into panels |
| The same five shapes in the same colors | Three sizes of thing: one hero, a few mid pieces, small stuff in groups |
| Props dropped in random clumps | A path, a hero in view, work spots in a line people walk |
| Flat bright light, no shadows | One warm main light, cooler shade, glow only on what matters |
| Blank ceiling and no outside | Beams, lamps, signs, a street or sky you can see from the window |
| Thin default text and gray buttons | The menu look below |

## Picture first

Words don't make a room look good. Before anything goes into Studio there's a picture of it:

1. `python tools/assets.py kits` to see what finished models we have.
2. Lay out the room in `games/<slug>/board/<room>.json` and run `blender/mockup.py`. Look at all three pictures. Move things until you'd want to walk in.
3. Do the same for the main menu: a flat picture of the whole screen, made from real parts.
4. The owner sees them and says yes. From then on, Studio has to match the picture. Take the same view in Studio and put them side by side.

## Start with one finished corner

Don't spread half-done work over a whole map. Finish one 30 by 30 stud corner completely: floor, walls, trim, props, light, one menu, one sound, one effect. Screenshot it next to two pictures of top games. When the critic gives it 8.5, copy those rules to the rest. It's faster than fixing everything later.

## Numbers for the world

A player is 5 studs tall. They walk 16 studs a second, so think in seconds.

- **Spawn.** Facing the first thing to do, with a landmark behind it and something moving. First station within 15 seconds of walking, first reward within 30.
- **Rooms.** Ceilings 12 to 16 studs so the camera fits, doors 6 wide and 8 to 9 tall. Halls at least 10 wide.
- **Big faces.** No plain face bigger than 12 by 12 studs. Break it with trim, panels, posts, windows, a color band or a sign.
- **Depth.** Trim sticks out 0.25 to 0.5 studs. Roofs overhang 1 to 2. Never put two faces in the same plane, they flicker.
- **Heights.** At least three in every view. Flat ground with everything at one height is the first thing people notice.
- **Color.** 5 to 8 for a whole zone: about 60% main, 30% second, 10% accent. Neighbors differ in how light they are, not only in color.
- **Density.** Busy at the edges and corners, clear where people walk. Props in uneven groups of three to five that share a reason to be there.
- **Edges of the map.** Fence, cliff, water, buildings or fog with a skyline. Never a slab that just stops.

### Studded maps

What simulators and steal games use right now: Plastic parts with studs on every face, bright but not pure colors, almost no Neon. Ground in two close shades, dirt sides, a border around raised areas. Trees from one recipe with three sizes. Shops as stalls with striped awnings and a big floating sign. Bases as plots with a low fence, a lit sign and the owner's things in rows. `roclicks/studify` and `playbook/skills.md` have the exact steps.

## The menu look that wins

This is for simulators, steal games, tycoons and other bright games. For realistic, horror, anime or painted games keep the sizes and spots, and take the look from `playbook/styles.md`.

From games on the charts now. Sizes are for a screen 720 pixels tall, then one `UIScale` on the whole thing.

| Piece | How it's made |
|---|---|
| Letters | One heavy font, like Montserrat Heavy or Fredoka Bold. White, with a dark outline of 2 to 4 pixels tinted like the button, plus a copy 2 pixels lower |
| Buttons | Dark outline, darker lip 4 to 6 pixels at the bottom, a bright top-to-bottom gradient, a thin white line inside the edge, faint studs, a shine |
| Left side | Wide buttons about 130 by 55 for the shop, the pass and the event. The icon is bigger than the button and sticks out of it. Red counter or NEW tag on the corner |
| Right side | Square tiles about 60, icon big, word across the bottom edge |
| Money | Bottom left, about 42 tall, green, counts up. Under it the boosts and timers |
| Bottom middle | Slots about 63, dark see-through, picture, name, rarity word in its color, earnings |
| Center | Empty during play. Only popups that say what just happened, stacked and gone in 1.5 seconds |
| Windows | Dark glass, a colored header with a big tilted icon breaking the corner, red X, world blurred behind |
| Over things in the world | Name, rarity in color, price or earnings, on a board above it. It keeps the screen clean |

One color for one meaning everywhere: green buys and confirms, purple is Robux, red closes or is locked, blue goes somewhere, orange is special.

Top 58 pixels belong to Roblox. Bottom right belongs to the jump button and bottom left to the thumbstick on phones. Nothing you tap is under 44 pixels.

`blender/uikit.py kit <folder> --game <slug>` draws a full set of menu parts for this game and the module that uses them, in any of the nine styles. For studs, the `studui` skill on the shelf is another finished kit with exactly this look and a tested icon list, free to use. Start from it, then change colors, header art and icons to fit this game. Every icon needs the same outline and light. `data/shelf/studui/references/icon-catalog.md` has 1,022 with their IDs. Never use emoji or a made-up ID.

## Effects

Numbers measured from effects people pay for. First drafts are always too weak and too white.

- Pick a middle color, not a pastel, then push `Brightness` to 5 to 20 on the thin bright parts and 1 to 3 on the wide soft ones. `LightEmission` 1 only on the core. Put a dark partner behind it so it shows up in daylight.
- Contact is full size on its first frame. Then it opens fast and fades slow. A hit is over in 0.3 to 0.5 seconds, its smoke in 1.
- Hits use `:Emit()`. Only loops use `Rate`. Flipbooks play once.
- Draw your own textures. Never lift someone's texture ID.
- Test at noon outside, at night, and on low graphics.

## Measure it

Set `STYLE` at the top of `roblox/LookCheck.luau` to this game's style, then run it with `execute_luau`. It changes nothing. It counts parts that flicker, big bare faces, empty floor, colors, default light, default fonts and plain buttons, and names the worst ones. Fix those first, then use your eyes.

## Before anyone sees it

Take four screenshots: spawn, the main work spot, the farthest corner, and the main menu at phone size. For each one, answer honestly:

1. Would someone scroll past this next to the games on Home?
2. What's the first thing the eye goes to? Is it the right thing?
3. Which third of the picture is empty for no reason?
4. Name three choices that only this game would make.

Can't answer one? It isn't done.
