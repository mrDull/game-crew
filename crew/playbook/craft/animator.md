# Animation craft

## Timing you can start from

At 60 frames a second:

| Move | Wind up | Strike | Hold | Settle |
|---|---|---|---|---|
| Quick punch | 6 | 3 | 3 | 12 |
| Third hit in a combo | 10 | 3 | 5 | 18 |
| Heavy hammer | 20 to 26 | 4 | 7 | 24 |
| Pick something up | 5 | 5 | 2 | 10 |
| Throw | 12 | 3 | 2 | 16 |
| Jump | 5, squash | off the ground | the top hangs | landing squash 4, back in 8 |
| Chest opens | rattle 20, stop 6 | 5 | overshoot 6 | 14 |
| Button in the world | 2 | 2 | 1 | 8 |

The stillness right before the strike sells the power, not the strike.

## Weight

| | Light | Heavy |
|---|---|---|
| Starts | At once | Slowly, body goes first |
| Stops | Bounces | Sinks, then a small settle |
| Steps | On toes, 8 to 10 a frame cycle | Whole foot, body drops 0.2 to 0.4 studs |
| Arms | Lead | Drag behind |

## Walks that show who they are

Proud: chest up, slow arms. Sneaky: low, long steps, head still. Silly: huge knees, head late. Tired: head down, feet drag. Pet: bouncing, ears late by 3 frames, looks at its owner every few seconds.

## Idles

Breathing alone isn't an idle. Give weight on one leg, a slow shift every 3 to 5 seconds, and two or three little habits played at random every 8 to 20 seconds: scratch, look up, yawn, poke the thing it's holding.

## In code

Turning machines, floating loot, swinging signs and doors don't need animation files. Use sines with different speeds so nothing syncs up, springs for things that get hit, and run them on the client only when they're near.

## Cutscenes

Three to six shots. First where, then who, then what's at stake. Cut on movement. Hold faces longer than you think. Every camera move ends slower than it starts. Mute it: is the story still clear?

## Fixing the usual problems

| Looks | Do |
|---|---|
| Floaty | Fewer frames falling, faster near the ground, add a landing squash |
| Stiff | Offset parts by 2 to 4 frames, bend the spine |
| Weak hit | More wind up, hold on contact, camera nudge |
| Robotic | Break symmetry, change the time between repeats |
| Sliding feet | Plant the foot, move the body over it |
