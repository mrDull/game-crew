# Splitting a game into steps

One worker does one step, then forgets everything. The next one only gets the facts nobody may forget, a short list of what's done, and their own step. So a step has to make sense to someone who knows nothing else.

## A good step

- One person can finish and check it in one sitting: one screen, one zone, one system, a set of 6 to 10 props.
- It names the part of `spec.md` it comes from and repeats the numbers that matter.
- `done` is a list of things someone can see, count or run. "Looks good" isn't one. "Opens in 0.2 seconds, every price fits at 390 wide, closing works with the X and by clicking outside" is.
- `files` are what it leaves behind in the game's folder.
- `after` has only the steps it really needs. Everything else can run at the same time.

Too big: "Build the map", "Make all the menus". Too small: "Change the door color".

## What a full game has

| Stage | What goes in | About how many |
|---|---|---|
| `core` | The main action in gray blocks, its feedback, one reward, `bot.luau`. Last one has `"play": true` | 3 to 6 |
| `corner` | 30 by 30 studs, one menu, one effect and one sound, all final. It sets the bar for the rest | 3 to 5 |
| `world` | Land and paths first, then each zone on its own, then props, then light | 6 to 20 |
| `systems` | Saving, each system in the spec, the shop, what brings people back | 8 to 20 |
| `menus` | Every screen on its own, then phone size | 5 to 12 |
| `feel` | Sounds, effects and animation for every main moment | 4 to 10 |
| `polish` | First minute, slow spots, speed on phones, the second look at the weakest parts | 4 to 8 |

35 to 80 steps is normal. The app adds the last checks by itself, and a look back every 8 steps to see that nothing got lost.

Put `"must": true` on a step when the rest is worthless without it. If it fails three times the build stops and asks the owner. Everything else gets marked as weak and the work goes on.

Put `"play": true` where the game should be played again by the bot: the end of `core`, after the shop and upgrades, after the map opens up, and after polish. At least four.

Mode `build` changes Studio, and only one of those runs at a time. Models, pictures, sounds and research are `make` or `plan`, so they can run beside it. Put those first in line for whatever needs them.

## The file

`games/<slug>/steps.json`:

```json
[{"id": "core-dig", "title": "Digging, in gray blocks", "stage": "core", "mode": "build", "who": "scripter", "must": true,
  "job": "From 'The dig' in spec.md. Hold to dig, let go before the roof shakes 3 times. A full dig takes 4.5 seconds and is worth 12 dust. ...",
  "done": ["Holding for 4.5 seconds gives exactly 12 dust", "The third shake drops the roof and costs half the dust", "The server decides the amount"],
  "files": ["src/server/Dig.luau", "bot.luau"], "after": []}]
```

Then `python tools/plan.py set <slug>`.

Before you save it, go through `spec.md` once more with a finger on each line. Name the step that builds it. No step means it won't exist.
