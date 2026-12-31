---
description: Make players stay longer and come back tomorrow
argument-hint: <where they leave, if you know>
---

Read `playbook/lead.md` and `playbook/method.md` first and follow them.

From the owner: $ARGUMENTS

1. Confirm which place is open. Read `playbook/craft/live-ops.md`, `playbook/engagement.md` and the game's notes.
2. If there are live numbers, run `python tools/liveops.py` and find the biggest drop. If not, playtester plays a first session with a clock and writes every hole over 20 seconds.
3. Live-ops names the **earliest** broken step and its cause, in players' words.
4. Designer writes three fixes for that step, smallest first, each with the number it should move. One of them has to be a reason to come back tomorrow that isn't a daily gift.
5. Show the owner the three and wait for a pick.
6. Scripter builds it, ui-artist and sound-designer make it feel good, playtester plays the first ten minutes again.
7. Add tracking for that step, so next week shows whether it worked. `roblox/OnboardingFunnel.luau` is the starting point.
8. Save the guess in the brain with `python tools/brain.py add research`, so it can be checked later.

No fake timers, no punishing a missed day, no selling a way to fix a streak.
