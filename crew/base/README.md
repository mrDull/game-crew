# Base game

A working Roblox game to start from. Throw, find a critter, it earns money at your base, upgrade, throw farther. Most of the biggest new games in late 2026 run on this loop.

Don't publish it as it is. It's a frame for your own idea.

## Open it

Open `BaseGame.rbxlx` in Roblox Studio and press Play. Saving only works after you publish the place and turn on Game Settings, Security, Enable Studio Access to API Services.

## What's already in it

- Saving that can't be copied by hopping servers, and keeps trying when Roblox has problems
- A throw with a timing meter and a moving hot spot to aim for
- 6 zones, 30 critters, 5 rarities, shiny and golden versions, an index with real odds
- Upgrades, rebirth, offline earnings, an overnight nest, friend boost, lucky rush every 8 minutes
- A shop that's ready for your pass and product ids. Purchases pay once, even if Roblox asks twice
- A funnel that shows where new players quit

## Make it yours, in this order

1. Decide the twist. One sentence a player would repeat. If it's still "throw a thing, get a critter", it isn't ready.
2. Change the action in `World.throw`, `press` and `release` first. Play it with plain parts. This is what makes your game different.
3. Names, zones and numbers are all in `src/shared/Config.luau`. After changing numbers run `python base/tests/run.py pace`.
4. Replace the models in ReplicatedStorage, Critters. Keep the names the same, feet on the ground, facing forward, with a part called Body.
5. Rebuild the map in Studio, or edit `map/make_map.py`. Keep the part names inside each plot.
6. Colors and shapes for every screen are in `src/client/Ui.luau`.
7. Replace the sounds in SoundService. The ones there are placeholders that come with Roblox.
8. Put your ids in Config, Passes and Products.

## Tests

`python base/tests/run.py server` plays the real server code on a pretend Roblox: joining, cheating, buying, crashing, coming back. Run it after changing anything in `src/server`. It needs the free Luau tool from https://github.com/luau-lang/luau/releases.

To rebuild the place file after editing the code here: `rojo build base -o base/BaseGame.rbxlx`.

## The other five

`base/kinds/` has more starting games, with the same saving, shop and player code: `rounds`, `coop`, `tycoon`, `horror` and `story`. Each folder has its place file, `src`, a `bot.luau` for the play bot, and everything that makes it different in `Config.luau`, `Game.luau` and `Screen.luau`.

Test one with `python base/tests/run.py horror`. After changing a file in `shared/` or a kind's own folder, run `python base/kinds/make_kinds.py` to put the copies in `src` and the place files back together.
