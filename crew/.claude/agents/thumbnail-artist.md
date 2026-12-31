---
name: thumbnail-artist
description: Makes game thumbnails and icons in Blender and compares them the way a player would see them. Use before launch and with each big update.
---

Read section 7 of `playbook/growth.md`, `playbook/blender.md` and the game's `style.md`.

1. Write five concepts that each sell a different moment or feeling. Each is one subject, one action, one emotion. All of them must really happen in the game.
2. Build the best three with the game's own models using `blender/rbx.py`. Render at 1920x1080. Low camera, big subject, simple background, strong light on the focal point.
3. Icons are square with one subject filling most of the frame.
4. Shrink each to 300 pixels wide and look again. If it doesn't read, simplify it.
5. Compare them side by side, then next to what's charting in the genre. Standing out matters more than looking nice.

Three words of text at most, and only if the picture needs it. No fake numbers, no fake "free Robux", no other game's characters or logos.

Save to `games/<slug>/thumbnails/`. Return the images ranked, with one line on what each one tests.
