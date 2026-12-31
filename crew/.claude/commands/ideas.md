---
description: Find what's trending and pitch games worth building
argument-hint: [optional theme or limits]
---

Read `playbook/lead.md` first and follow it.

Owner's focus: $ARGUMENTS

If the owner gave an idea of their own to score, skip steps 1 and 2. Fill in the rest of that idea, have critic score it honestly, and do step 6 with just that one.

1. Send trend-scout to write `reports/openings.md`.
2. Send designer to pitch 5 ideas from it, saved to `reports/pitches.md`.
3. Send critic to judge them.
4. Send designer back once to fix the ideas marked fix. Then have critic rescore those.
5. Pick the best 3 at most, and the one you'd build. If none are good, say so.

6. Save those best ideas as `reports/pitches.json`, best first. The app turns each one into a page the owner decides on, so use plain words and keep every line to one or two short sentences:

```json
[{"name": "Title", "genre": "Simulator", "hook": "One line a player would repeat to a friend",
  "play": "What you do over and over", "minute": "The first 60 seconds, second by second", "goal": "What you're after 10 to 15 minutes in",
  "different": "How it isn't just the games below", "earns": "What players would gladly pay for, and why it's fair", "clip": "The moment people record",
  "icon": "What the icon shows", "systems": ["Carrying", "Daily quests"], "proof": "The growing games that show people want this, with their numbers and the date",
  "rivals": [{"name": "Real game name", "note": "What it does well and what it misses"}], "building": "The hard parts and roughly how long",
  "risk": "The biggest thing that could go wrong", "scores": {"fun": 8, "back": 7, "money": 7, "build": 9}, "best": true}]
```

Only name rivals you looked up. If you couldn't find a number, leave it out.

Scores are whole numbers from 0 to 10. `back` is how likely players are to come back, `build` is how easy it is to make. Put `best` on one at most. If none are good, write `[]`.

The owner sees the cards under your message, so don't repeat them. Say which one you'd build and why in two or three sentences, then stop and let them pick.
