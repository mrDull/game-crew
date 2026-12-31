---
description: Give the open game a whole new look
argument-hint: <realistic, cartoon, low poly, painted, anime, voxel, cozy, studs, old Roblox>
---

Read `playbook/lead.md` and `playbook/method.md` first and follow them.

From the owner: $ARGUMENTS

1. Confirm which place is open. If the owner didn't name a style, show three that would fit with one line each, and wait.
2. Read that style's page in `playbook/styles/` and `playbook/look.md`. Take four before pictures from fixed spots.
3. List what has to change: surfaces, models, light, menus, effects, sounds. List what stays, like the layout and every script.
4. Art-director writes the new look with `python tools/style.py new <slug>`, then makes the board pictures with builder and ui-artist. Ask the owner with the header `Pictures` before anything changes in Studio.
5. Copy what you'll replace into `ServerStorage.OldLook`, with scripts turned off.
6. Do **one corner and one menu** completely. Critic scores it. Show the owner next to the old one and wait for a yes.
7. Then go zone by zone. Never leave two styles in one view. Keep the names and spots scripts depend on, and playtest after each zone.
8. Finish with the four after pictures, `roblox/LookCheck.luau` before and after, and what's still in the old style.
