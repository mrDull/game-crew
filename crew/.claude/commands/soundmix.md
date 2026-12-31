---
description: Measure every sound in the open game and fix the ones that stick out
argument-hint: <what bothers you, or leave empty>
---

Read `playbook/lead.md` and `playbook/method.md` first and follow them.

From the owner: $ARGUMENTS

**Sound-designer.** The place is open in Studio.

1. List every Sound: where it plays, volume, speed, range, group.
2. Measure them with `roblox/SoundCheck.luau` in a playtest. Save what it prints to `reports/sound/<game>.txt` and run `python tools/soundsheet.py reports/sound/<game>.txt`. Look at the pictures it makes.
3. Name the ones that are too loud, too harsh (lots of energy up high), muddy, or from a different world than the rest.
4. Keep the old values in a table. Change volume, pitch and EQ, one group at a time. Replace a sound only if tuning can't save it, and ask first.
5. Measure again and put both pictures side by side.

Don't publish. Finish with the before and after, the final values, how to undo it, and one thing for the owner to check.
