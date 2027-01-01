---
description: Build an approved idea, one milestone at a time
argument-hint: <idea or game slug>
---

Read `playbook/lead.md` first and follow it.

Build: $ARGUMENTS

If the game already has a plan (`python tools/plan.py show <slug>`), the app is building it step by step. Tell the owner to press Keep going on its page, and only do the one thing they asked for here.

If `games/<slug>/brief.md` exists, the owner approved that idea: follow it, including the look they picked and their note. If `games/<slug>/progress.md` exists, read it and continue from there. Otherwise start at 1.

1. **Spec.** Designer writes `spec.md`, starting from what `base/` already does: what stays, what changes, and the twist in one sentence. Critic checks it and rejects a plain reskin.
2. **Style.** Find two top games to match in quality and write down their sizes and colors. Pick the style and theme from `playbook/styles.md`, the owner's choice if they made one. Read its page in `playbook/styles/`. Art-director writes `style.json` with `tools/style.py`. Builder lays out the first room from a kit and sets with `blender/mockup.py`, modeler makes the 3 things players will remember, ui-artist makes the menu art with `blender/uikit.py` and draws the main screen over the room. All of it goes in `games/<slug>/board/`. Ask the owner with the header `Pictures`. Studio stays locked until their yes.
3. **Core.** Copy `base/` to `games/<slug>/` and have the owner open the copy of `BaseGame.rbxlx`. Scripter replaces the action first, builder adjusts the space around it. Nothing else yet.
4. **Play.** Playtester runs it. Fix and replay until it's clean, then have the owner play it. If the core action isn't fun, change it now. Don't add content on top.
5. **One finished corner.** 30 by 30 studs plus one menu, one effect and one sound, all final. Critic scores it with `playbook/look.md`. Below 8.5 it goes back. Show the owner.
6. **Real version.** Copy that corner's rules to the rest, one at a time: builder makes the real map, modeler fills it, ui-artist rebuilds every menu with the game's own `Theme.luau`, scripter sets the numbers in `Config.luau`. Run `python base/tests/run.py pace` after changing numbers, if Luau is installed. Playtest after each.
7. **Ship check.** `roblox/LookCheck.luau` comes back clean, reviewer audits, scripter fixes, playtester goes through the ship list in `playbook/quality.md`.

Stop for the owner after 2, 4, 5 and 7. Never publish. Keep `progress.md` current so a new session can pick it up.
