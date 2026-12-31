---
description: Rebuild every menu so it looks like a front-page game
argument-hint: <the look you want, or empty>
---

Read `playbook/lead.md` and `playbook/method.md` first and follow them.

From the owner: $ARGUMENTS

1. Confirm which place is open. Read `playbook/look.md` and the page for this game's style in `playbook/styles/`. If there's no `style.json`, art-director writes one from what the game looks like now.
2. Ui-artist lists every screen, button and popup in the game now, with a phone and a desktop screenshot of each. Note what each one does, so nothing gets lost.
3. Pick the two hit games closest to this one from `data/shelf/rbxui/juegos/` and write down their layout.
4. Decide what leaves the screen. During play only money, the main buttons, the slots and what just happened stay.
5. Ui-artist draws the art with `blender/uikit.py kit --game <slug>`, icons from the game's own models, and the main screen with `uikit.py screen` in `games/<slug>/board/`. Critic scores it. Ask the owner with the header `Pictures`. Nothing changes in Studio before their yes.
6. Make one button perfect in the game. Critic scores it at 4 times size.
7. Rebuild screen by screen from that button: play screen first, then shop, bag, rewards, settings, popups, then the boards over things in the world. Keep the names and events the scripts use, and test each screen after it's done.
8. Wire up motion and sounds. Sound-designer checks they don't clash.
9. Test with long names, huge numbers, empty and full, at 390 by 844, a tablet and a big screen. Run `roblox/LookCheck.luau` on the client.
10. Show before and after for each screen. Save what worked with `python tools/brain.py add recipe`.
