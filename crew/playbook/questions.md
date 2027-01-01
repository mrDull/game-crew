# Questions before a game gets planned

The owner answers these once, by tapping. After that nobody asks again until there are pictures. Good questions save a whole rebuild. Bad ones waste the one moment they're paying attention.

## What makes a good one

- **It's about this game.** Swap in another game's name. If the question still works, throw it out. "What art style do you want?" is a form. "When the cave falls in, do you lose the gold or just drop it?" is about this game.
- **The answer changes what gets built.** If both answers lead to the same map, code and menus, don't ask.
- **They can picture every answer.** Say what a player sees or does. No "session length", "core loop", "meta" or "retention".
- **The answers are really different games.** Not small, medium and large.
- **You couldn't find it out yourself.** Read the brief, their rules and what they said about other ideas first. Never ask what they already told you.

## Where to look

Go through these and ask only where this game has a real fork. Most games have 5 to 8.

1. The main thing you do: how hard is it, and what does messing up look like?
2. Losing: what do you lose, and who sees it?
3. Other players: help, ruin it for each other, or both?
4. The first place you see when you join.
5. What you're chasing after an hour.
6. The moment people record.
7. What players pay for, and what should never be for sale.
8. How it feels: funny, tense, cozy, mean.
9. Something in the idea that could be read two ways.

Put the one that changes the most first.

## Writing it down

`games/<slug>/questions.json`, a list:

```json
[{"ask": "A question in one short sentence?", "best": 0, "many": false,
  "pick": [{"say": "The answer in 2 to 5 words", "means": "What a player sees or does because of it"},
           {"say": "Another answer", "means": "What's different then"}]}]
```

- 2 to 4 answers each. The app adds a box for their own words, so never write "Other" or "You decide".
- `best` is the one you'd pick, counting from 0. It's used when they skip the question, so mean it.
- `many` is true only when picking two makes sense.
- Words a 12 year old knows.
