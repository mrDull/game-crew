# Low poly, done right

Its beauty is in the facets and the light. It fails when it looks unfinished: the plain 2019 asset pack look.

**Shapes.** Every triangle is a choice. Outline first, then a few big facets that turn at interesting angles. No rounding, no bevels, flat shading. Rocks: 20 to 60 triangles, one big flat side, a wider base. Trees: a bent trunk with 5 or 6 sides and two or three leaf masses that each have a different tilt. Pull random points 5 to 10% so no two facets match. In `rbx.py`: `bevel=0`, `detail=1`, few `sides`, `finish(sharp=1)`, `wonk=2`.

**Surfaces.** One color per face, no texture. Facets facing up are lighter and warmer, side ones cooler. Shift each face 3 to 6% so big shapes don't go flat.

**Color.** 6 to 10 for the scene, picked together from one good photo or painting. Neighbors differ in how light they are. One accent, used on what you can touch.

**Light does half the work.** Sun low and from the side: 7:30 to 9 or 16:30 to 18. Colored shade. Haze in the sky's color, so layers of hills get lighter the farther they are. That's what makes low poly look expensive.

**World.** Think in layers: dark close things frame the view, the place in the middle, pale shapes far away. Big empty areas are fine here if the ground itself has facets, slopes and a path.

**Menus.** Flat, no gradients, small corners or none, one accent, thin simple icons.

**Effects.** Little triangles and shards. Smoke as growing faceted lumps that shrink away.

**Looks cheap when:** every tree is the same tree, light comes from straight above, everything is the same saturation, smooth-shaded balls sit next to facets, or terrain is one flat plane.
