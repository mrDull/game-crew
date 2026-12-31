---
description: Make walls, floors and ground that look real or painted
argument-hint: <what for, like an old hospital>
---

Read `playbook/lead.md` and `playbook/method.md` first and follow them.

From the owner: $ARGUMENTS

1. Read the page for this game's style in `playbook/styles/`. Realistic if there isn't a game yet and the owner didn't say.
2. Modeler lists the 8 to 12 surfaces this place needs, with a color and how worn each one is. Same light and dirt across the set.
3. Make them: `python tools/blender.py blender/surface.py library/surfaces/<set> <kinds> --wear <0 to 1>`, with `--look painted` for fantasy. Run it again with another `--seed` or color until each is right.
4. Open every `_check.png`. Send back anything where you can spot the same mark repeating, the size is wrong next to the player, or it doesn't belong with the rest.
5. Critic scores the set together in one picture. Under 8.5 goes back.
6. Write `library/surfaces/<set>/README.md`: for each one the Roblox material, `StudsPerTile`, pattern, and where to use it.
7. Don't upload. Tell the owner which pictures would be uploaded and wait for a yes.
