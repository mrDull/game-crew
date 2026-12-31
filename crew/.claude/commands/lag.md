---
description: Make the open game run on an old phone without looking different
argument-hint: <where it lags, or leave empty>
---

Read `playbook/lead.md` and `playbook/method.md` first and follow them.

From the owner: $ARGUMENTS

The place is open in Studio. This computer is faster than a phone, so judge by milliseconds and counts, never by frame rate.

1. **Measure.** Screenshot three fixed spots. In a playtest, stand in the busiest one and write down the time each every-frame script takes, how many things it touches a second, instance count and shadow triangles. Play a minute, use the main features, measure again. A number that keeps climbing is a leak.
2. **Look, four at once, reading only:** code that runs every frame; effects, sounds and connections that are never cleaned up; tiny parts casting shadows; things that update with nobody near. Each brings the script and line, the count and the fix.
3. **Fix the worst one at a time**, by **scripter**. Keep a copy of each changed script in `ServerStorage.LagBackup`. Run it less often, only near players, reuse things, or clean them up. Leave the camera and controls alone. Don't touch prices, speeds or saves, or remove anything players can see.
4. **Measure again** with the same shots. Undo whatever looks different or didn't help.

Finish with a table: problem, fix, before, after.

Don't publish. Finish with the before and after, the final values, how to undo it, and one thing for the owner to check.
