---
description: My game looks bare, find out why and fix it corner by corner
argument-hint: <what bothers you, or empty>
---

Read `playbook/lead.md` and `playbook/method.md` first and follow them.

From the owner: $ARGUMENTS

1. Confirm which place is open. Read `playbook/look.md`.
2. Builder takes four screenshots from fixed spots and runs `roblox/LookCheck.luau`. Save both to `games/<slug>/look/before/`.
3. Critic scores each picture next to two top games of the same kind and names the three things that hurt most.
4. Builder looks for a kit that fits with `python tools/assets.py kits` and makes a mockup of the new layout with `blender/mockup.py`. Show the owner that picture next to how it looks now, and wait for a yes.
5. Too much space is usually first. If the floor is mostly empty, plan a smaller layout and show the owner a simple top-down plan before moving anything they built. Keep a copy of what you replace.
6. Builder finishes **one** 30 by 30 corner completely: floor pattern, trim, panels, props in groups, light. Modeler makes the props the library doesn't have.
7. Critic scores the corner. Under 8.5 goes back, three rounds at most.
8. Show the owner before and after from the same spot and ask if the rest should look like that. After a yes, go zone by zone, the ones players see first come first.
9. Run LookCheck again and show both results. Save the settings that worked with `python tools/brain.py add recipe`.

Don't touch how the game plays. If a script needs a part you're replacing, keep its name and place.
