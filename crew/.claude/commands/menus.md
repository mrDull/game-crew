---
description: Rebuild every menu so it looks like a front-page game
argument-hint: <the look you want, or empty>
---

Read `playbook/lead.md` and `playbook/method.md` first and follow them.

From the owner: $ARGUMENTS

1. Confirm which place is open. Read `playbook/look.md` and open the `studui` skill on the shelf with its screenshots.
2. Ui-artist lists every screen, button and popup in the game now, with a phone and a desktop screenshot of each. Note what each one does, so nothing gets lost.
3. Pick the two hit games closest to this one from `data/shelf/rbxui/juegos/` and write down their layout.
4. Decide what leaves the screen. During play only money, the main buttons, the slots and what just happened stay.
5. Make one button perfect. Critic scores it at 4 times size.
6. Rebuild screen by screen from that button: play screen first, then shop, bag, rewards, settings, popups, then the boards over things in the world. Keep the names and events the scripts use, and test each screen after it's done.
7. Wire up motion and sounds. Sound-designer checks they don't clash.
8. Test with long names, huge numbers, empty and full, at 390 by 844, a tablet and a big screen. Run `roblox/LookCheck.luau` on the client.
9. Show before and after for each screen. Save what worked with `python tools/brain.py add recipe`.
