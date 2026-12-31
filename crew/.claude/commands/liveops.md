---
description: Check a live game's numbers and decide what to fix first
argument-hint: <universe id>
---

Read `playbook/lead.md` first and follow it.

1. Run `python tools/liveops.py $ARGUMENTS` and read the report.
2. Find the weakest stage: seeing it (impressions), clicking it (ClickCVR), staying (session length), coming back (D1, D7), or paying (PayingUsersCVR). Fix the earliest broken stage first.
3. If there are too few players for the numbers to mean anything, say so and stop.
4. Give the owner at most 3 fixes. For each: the number behind it, your best guess at the cause, the change, the agent who'd do it, and which number should move.
5. Save what past changes actually did with `python tools/brain.py add research`, good or bad.
