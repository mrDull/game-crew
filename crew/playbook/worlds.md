# Building a whole world

`blender/world.py` makes outdoor maps from a plan: land, water, paths, streets of buildings you can walk into, trees, props, light and spawn. You get pictures from fixed cameras first, then the exact same thing in Studio out of plain parts and terrain. Nothing to upload.

Rooms are `blender/mockup.py`. Everything under the sky is this.

## In this order

1. **Say what the place is for.** List every spot from `spec.md` and what players do there. A spot with nothing to do gets cut.
2. **One landmark.** The tallest thing, on raised land, that spawn looks straight at. The main path leads to it.
3. **The main path.** Curve it a little so each bend shows something new. Side paths branch off and come back. No dead ends without a reward.
4. **Something every 60 to 100 studs,** about 4 to 6 seconds of walking. Under a minute from one end to the other.
5. **Streets, not scattered houses.** `rows` puts buildings along a path, facing it, close together. Gaps of 6 to 9 studs feel like a town, 20 feels abandoned.
6. **Water and height.** A river the path has to cross makes a bridge, a view and a border between two areas. One hill people walk up is worth ten flat zones.
7. **Edges.** `mountains`, `cliffs` or `sea`, so nobody sees where the world stops.
8. **Nature last.** Trees in groups with open grass between. `ground` fills in around them.

Write it as `games/<slug>/board/world.json`. The top of `blender/world.py` has every setting with an example.

## Look, fix, look

`--quick` shows it from above and from spawn. Change the plan until those two are good: you can see the landmark, where to go, and at least three things you want to walk to. Then run it without `--quick` for every camera and a `_judge.png` sheet for the critic.

It prints what to fix: land hiding the landmark, a path too steep, stretches with nothing beside them, buildings without a path, too many parts. Fix all of them.

The names of the cameras stay the same, so put before and after side by side. In Studio the same cameras are in `ServerStorage.WorldCameras`. Take the same pictures there and compare. What's different is a bug.

## Into Studio

After the owner's yes, run it again with `--export games/<slug>/world` and make the calls it prints, one at a time, in order. Land, pieces, places, light. Running one again replaces what it made.

Then it's a real map, so finish it by hand:

- The 3 to 5 spots players stop at get real models, from the library or the modeler. The plain buildings are the street around them, not the star.
- Rooms people go into get a proper inside with `blender/mockup.py`.
- Sound for every area: water, wind, the market.
- Turn on `StreamingEnabled` for anything over 500 studs, and keep what has to work from far away in code out of streaming's way.
- Walk every path with the play bot and on a phone sized screen.

## Parts

Under 15,000 is good, over 22,000 is heavy for phones. Grass, leaves and trees are the easiest to cut. Buildings with the same kind, size and floors share one piece, so a few kinds repeated cost less than all different ones. Change the `turn` and what stands next to them, and nobody notices.

## It still looks generated when

- Every building is the same height. Mix 1 and 2 floors, and one tower.
- Everything stands on flat land. Raise the far end by 20 to 40 studs.
- Props are spread evenly. Put them in groups where somebody would use them: crates by the shop, benches by the water.
- There's one light mood everywhere. One warm spot in a cool place pulls people in.
- You could drop it into any game. Add the one strange thing this game is about, as big as a house.

Deserts: `"season": "desert"` gives sand and dry bushes, and `"cactus"` is a tree. Islands: `"edge": "sea"` with `"palm"` trees.
