# Making money

Checked December 2026. The point of this file is to spend the crew's time on things that can pay, and to stop early on things that don't.

## What the odds look like

Roblox paid creators about $1.7 billion in the year to June 2026. The median creator in the cash-out program got about $1,500 for the year. The top 1,000 averaged $1.4 million. Nearly all the money goes to a few games, and nobody can tell you ahead of time which ones.

So take cheap shots at a hit, and only put real time into a game that proves itself.

## Games

This is the main job.

Robux cash out at $0.0038 each. The minimum is 30,000 earned Robux, which is $114, once a month.

Roblox also pays 5 Robux a day for each regular spender who plays 10 minutes or more, if the game is one of the first three they open that day. New or returning players the game brings to Roblox can pay a share of what they spend. That's one more reason to build things people open first.

Work out what a game has to do before building it:

```
Robux a month = target dollars / 0.0038
Daily players needed = Robux a month / 30 / Robux per daily player
```

Get "Robux per daily player" from your own games in `tools/liveops.py`. For a game that isn't out yet, use a low guess and write down that it's a guess.

### What to sell in the game

Pick from what players already want by the time they see it:

| Kind | Why it works | Watch out |
|---|---|---|
| Small repeat buys, 25 to 100 Robux | Days with a purchase count for Home, and small prices are easy to say yes to | Don't make the game worse without them |
| One or two permanent passes | Fans buy them early | Selling power in a game against other players drives people off |
| Looks and showing off | Doesn't affect fairness | Other players have to be able to see it |
| Private servers | Friends play together, which also helps Home | The game has to be good with friends |
| Something new each update | Gives regulars a reason to spend again | No fake "last chance" |

Prices are starting guesses. Change one at a time and watch the numbers.

### How to take shots

1. Playable core in days, not weeks. One map, no shop.
2. Real strangers play it. Use the fun test in `engagement.md`.
3. Pass: spend a little to test, using the stages in `growth.md`. Fail: stop, save the parts, next idea.
4. Put real time only into games that beat the genre median.

Set the most you'll spend on an idea, in hours and dollars, before starting it.

## On the side

These can bring in money while a game is being built. They come second.

### Sell model packs and plugins

Roblox's Creator Store takes real dollars. Sellers keep everything after taxes and payment fees.

| | Price range | Upload limit when verified |
|---|---|---|
| Models | $2.99 to $49.99 | 200 every 30 days |
| Plugins | $4.99 to $249.99 | 10 every 30 days |

You need to be 18 or have a parent's sign-off, verified by age check or ID, with two-step verification on and a Stripe account. The seller has to be a person, not a group. Each sale is held 30 days, then paid out monthly.

This is the best fit for the kit, because packs get made in Make mode without tying up Studio. `/pack` does the whole job.

What makes a pack worth buying:

- It solves a whole scene, like "everything on a diner counter", with 15 to 30 pieces in one style
- Correct pivots, sensible names, simple collision, low triangle counts
- Nothing in the free results is as good. Look first, every time
- A thumbnail that shows the pieces in a finished scene
- A free sample piece, so people can check the quality

Flooding the store with weak packs kills the seller name. Five good ones beat fifty.

### Commissions

Owners of live games pay for scripting, UI, models and systems. It's the most reliable money here, and it's paid for work the owner already knows how to do. The marketer can draft a portfolio page and replies. The owner talks to clients and says how the work is made if they ask.

## Every week

- Record what came in and what went out on the Money page, by project.
- Drop the project that earns least per hour unless there's a reason written down.
- Ask of every job on the board: does this get something sold, shipped or tested? If not, take it off.

## Not worth it

Bot visits, fake reviews, copied games, free-Robux bait and reselling other people's assets. They get accounts banned, and an account with earned Robux on it is the thing you can't afford to lose.

## Sources

- https://create.roblox.com/docs/production/creator-store
- https://create.roblox.com/docs/production/monetization/developer-exchange
- https://create.roblox.com/docs/creator-rewards
- https://www.ibtimes.co.uk/roblox-top-creators-devex-payouts-2026-1819403
