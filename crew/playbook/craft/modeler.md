# Modeling craft

## Planning a model in two minutes

Write these before any code: **what it is**, **the one thing to exaggerate**, **size in studs next to a player**, **big, medium and small shapes**, **two colors and the accent**, **where the eye lands**.

Example, a cash register: "Counter-size, 2.2 wide. Exaggerate the crank and the keys. Big: a fat body leaning back. Medium: drawer, screen, crank. Small: 9 round keys, 2 bolts, a sticker. Cream and red, gold accent. Eye goes to the screen."

## Recipes

| Thing | Parts that make it look real |
|---|---|
| Crate | 4 corner posts, 5 boards a side with gaps, a crossed brace, nails, one board broken or lighter |
| Chest | Curved lid from boards, metal bands that wrap over, huge lock, feet, glow at the gap |
| Sword | Blade with a raised middle, thick guard, wrapped grip, heavy pommel. Blade a third wider than real |
| Tree | Trunk that splits, roots that spread, 3 to 5 leaf masses with gaps, darker below |
| Food | Swollen shapes, a shine spot, drips, a cut that shows the inside |
| House | Stone base, posts that stick out, planks, deep windows, roof hanging over 1 to 2 studs, a chimney off to one side |
| Machine | A clear in and out, one moving part, pipe, dial, warning stripes, feet, a dent |
| Pet | Head half the body, eyes low and wide apart, one big feature, tiny feet, belly in a lighter color |
| Rock | One flat side, two sizes together, wider at the bottom, moss on one side only |
| Car | Wheels a quarter too big, body pinched in the middle, lights like eyes |

## Rarity by shape

Common: simple. Uncommon: one extra part. Rare: a new outline. Epic: parts that float or turn. Legendary: bigger, a different stance, and its own light. A player should tell the tier with the colors removed.

## By style

Bevel, texture and light change with the look. Read your page in `playbook/styles/`. For realistic and painted, big faces use surfaces from `blender/surface.py` on their own mesh, and `rbx.py` makes the shape.

## Fixing the usual problems

| Looks | Because | Do |
|---|---|---|
| Like boxes | All sides straight | Taper, lean, curve, break the outline |
| Flat | One size of detail | Add two medium shapes, remove ten tiny ones |
| Messy | Detail everywhere | Clear one side completely |
| Weak | Thin | Scale thickness 1.5 times, keep the length |
| Dirty gray | Shade mixed with black | Shade toward blue or red |
| From another game | Bevel or stud size differs | Measure an anchor, copy its numbers |

Read `playbook/art.md` for the bar and `playbook/blender.md` for the calls.
