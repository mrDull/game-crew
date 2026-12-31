# Effects craft

## Build order for a hit

| Layer | Starts | Lasts | Job |
|---|---|---|---|
| Flash | 0 | 0.05 to 0.08 | Says "now". One bright shape, full size at once |
| Main shape: slash, star, ring | 0 | 0.15 to 0.25 | Says what kind of hit |
| Glow behind | 0 | 0.2 | Soft, wide, in the main color |
| Dark partner | 0 | 0.25 | Same shape a little bigger, so it shows in daylight |
| Sparks | 0.02 | 0.2 to 0.45 | Fast, stretched along their path, 6 to 14 of them, drag 4 to 8 |
| Ground | 0.02 | 0.4, mark stays 3 | Dust ring, crack or scorch |
| Smoke | 0.05 | 0.6 to 1 | Few, big, slow, see-through |

Then a light for 0.1 seconds, a camera nudge under 0.15, and a short freeze of 0.04 to 0.08 for heavy hits.

## Size by how special it is

| Moment | Time | Screen it may cover |
|---|---|---|
| Coin | 0.3 | 2% |
| Normal hit | 0.4 | 10% |
| Level up | 1.2 | 25%, around the player |
| Rare pull | 2.5, with a build-up | Half |
| One in a million | 4 to 6 | All of it, and everyone on the server sees something |

A long reveal needs four beats: hint, tension with a rising sound, silence, burst.

## Auras

Three parts: something at the feet, something that rises along the body, something that turns around it. Keep the face clear. It gets calmer when standing and streams back when running. Ten players with auras in one spot must still run.

## By type

| | Shapes | Moves like |
|---|---|---|
| Fire | Tongues that taper, holes that open | Up, quick at the base, slower on top |
| Ice | Hard shards, thin mist | Appears at once, hangs, cracks |
| Lightning | Thin, branching, 2 to 3 frames | Jumps, never slides |
| Wind | Long thin curves | Wraps around and stretches |
| Dark | Solid dark shapes with a bright edge | Pulls in, then bursts |
| Holy | Vertical beams, slow motes | Comes down |
| Poison | Bubbles, drips | Lazy, pops |
| Water | Sheets, then drops | Arcs down, splashes |

## Fixing the usual problems

| Looks | Do |
|---|---|
| Weak | Push brightness, start at full size, delay nothing |
| White blob | Darker color, less `LightEmission`, fewer on top of each other |
| Like the default | Make your own shape, squash it, turn it, vary the size |
| Messy | Two shapes and two colors only, cut the smallest layer |
| Late | Move everything so frame 0 is contact |
| Laggy | Fewer and bigger, bursts instead of rates, off when far |
