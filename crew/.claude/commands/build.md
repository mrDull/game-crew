---
description: Build an approved idea, one milestone at a time
argument-hint: <idea or game slug>
---

Read `playbook/lead.md` first and follow it.

Build: $ARGUMENTS

If `games/<slug>/brief.md` exists, the owner approved that idea: follow it, including the look they picked and their note. If `games/<slug>/progress.md` exists, read it and continue from there. Otherwise start at 1.

1. **Spec.** Designer writes `spec.md`, starting from what `base/` already does: what stays, what changes, and the twist in one sentence. Critic checks it and rejects a plain reskin.
2. **Style.** Write `style.md`. Modeler makes 3 anchor models. Show the owner screenshots and wait for approval.
3. **Core.** Copy `base/` to `games/<slug>/` and have the owner open the copy of `BaseGame.rbxlx`. Scripter replaces the action first, builder adjusts the space around it. Nothing else yet.
4. **Play.** Playtester runs it. Fix and replay until it's clean, then have the owner play it. If the core action isn't fun, change it now. Don't add content on top.
5. **Real version.** One at a time: modeler swaps the placeholder models, builder makes the real map, ui-artist changes `Ui.luau` to fit the world, scripter sets the numbers in `Config.luau`. Run `python base/tests/run.py pace` after changing numbers, if Luau is installed. Playtest after each.
6. **Ship check.** Reviewer audits, scripter fixes, playtester goes through the ship list in `playbook/quality.md`.

Stop for the owner after 2, 4 and 6. Never publish. Keep `progress.md` current so a new session can pick it up.
