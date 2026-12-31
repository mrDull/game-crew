---
description: Give every button a sound that tells you what it did
argument-hint: <leave empty>
---

Read `playbook/lead.md` and `playbook/method.md` first and follow them.

From the owner: $ARGUMENTS

**Sound-designer** plans it, **scripter** wires it. The goal: with your eyes closed you know what every button did.

1. List every button, menu and popup, and the sound it makes now.
2. One `UISounds` module in ReplicatedStorage plays every menu sound. Keep good sounds the game has and fill the gaps with free ones made by Roblox: hover 17208339919, press 17208396156, open 17208408337, close 17208186900, success 17208380755, fail 17208353912. Check each one loads.
3. Rules: hover is quietest and success loudest, none louder than gameplay. No hover on phones. One sound per action. The same sound can't repeat within 0.08 seconds. Play through the effects SoundGroup. Success waits for the server's yes, and so does any "you got it" message. Buttons added later get sounds by themselves.
4. Playtest every button, one purchase that works and one that fails. Log which sound really played.

Finish with a table: button, before, now, tested or not.

Don't publish. Finish with the before and after, the final values, how to undo it, and one thing for the owner to check.
