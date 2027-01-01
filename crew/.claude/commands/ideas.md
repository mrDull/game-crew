---
description: Find what's trending and pitch games worth building
argument-hint: [optional theme or limits]
---

Read `playbook/lead.md` first and follow it.

Owner's focus: $ARGUMENTS

If the owner gave an idea of their own to score, skip steps 1 to 4. Fill in the rest of that idea, have critic score it honestly, and do step 6 with just that one.

Everyone who works on this reads `playbook/ideas.md` first. Run `python tools/ideas.py past` and put what it says in every job you hand out.

1. Send trend-scout to write `reports/openings.md`.
2. Send designer three times, at the same time, as three separate jobs. Each gets one way in from `playbook/ideas.md` and doesn't hear about the others:
   - **A. What players are missing**, from `reports/openings.md`. Saves `reports/raw-a.md`.
   - **B. Cards**, from `python tools/ideas.py spark 12`. Doesn't read the openings. Saves `reports/raw-b.md`.
   - **C. Outside games.** Doesn't read the openings. Saves `reports/raw-c.md`.

   Each writes 15 one-liners, crosses out the weak ones the way the guide says, and hands in the best 5.
3. Send critic all 15. They drop repeats, worn out ones and themes pretending to be ideas, look up the closest real game for the rest, and keep 5. At least 2 of those come from B or C, and no two share a main action or a genre, unless the owner asked for one genre.
4. Send designer to work those 5 out fully, saved to `reports/pitches.md`. Critic scores them, `fresh` too. Anything under 6 on `fresh` or `fun` is fixed once or dropped.
5. Pick the best 3 at most, and the one you'd build. One of them should be the brave one: the idea you're least sure of and most curious about. Say so in its `risk`. If none are good, say so.

What the owner asked for always counts: their genres, their limits, their taste. Fresh means fresh inside that.

6. Save those best ideas as `reports/pitches.json`, best first. The app turns each one into a page the owner decides on, so use plain words and keep every line to one or two short sentences:

```json
[{"name": "Title", "genre": "Simulator", "hook": "One line a player would repeat to a friend",
  "play": "What you do over and over", "minute": "The first 60 seconds, second by second", "goal": "What you're after 10 to 15 minutes in",
  "different": "How it isn't just the games below", "earns": "What players would gladly pay for, and why it's fair", "clip": "The moment people record",
  "icon": "What the icon shows", "systems": ["The main action", "Daily quests"], "proof": "What shows people want this, with numbers and dates where you have them. Say it plainly if nothing proves it yet",
  "rivals": [{"name": "Real game name", "note": "What it does well and what it misses"}], "building": "The hard parts and roughly how long",
  "risk": "The biggest thing that could go wrong", "backed": ["Exact name of a charting game that shows people want this"], "scores": {"fun": 8, "fresh": 8, "back": 7, "money": 7, "build": 9}, "best": true}]
```

`backed` is up to 4 games from `reports/trends.md`, spelled the same way. The app checks them against the saved charts and tells the owner if the idea is growing, early, fading or a hunch, so never claim more than that in `proof`. Leave it empty if nothing fits. If the owner asked for proven ideas only, drop every idea that comes out as a hunch or fading, even if that leaves none. Say what the charts were missing, don't fill the list with weak ones.

Only name rivals you looked up. If you couldn't find a number, leave it out.

Scores are whole numbers from 0 to 10. `fresh` is how new the main action is, with the table in `playbook/ideas.md`, `back` is how likely players are to come back, `build` is how easy it is to make. Put `best` on one at most. If none are good, write `[]`.

Then run `python tools/ideas.py check`. Anything it calls a repeat gets replaced, not renamed. A name that's taken gets a new name, and a second look at whether it's the same game. The app hides repeats from the owner.

The owner sees the cards under your message, so don't repeat them. Say which one you'd build and why in two or three sentences, then stop and let them pick.
