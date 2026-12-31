# How today's hits are built

Checked December 31, 2026. Numbers move weekly, so check them again before you build on one. The vault has full breakdowns: run `python tools/skill.py ask "teardown steal an egg"`. It covers Steal a Brainrot, Steal An Egg, Plants vs Brainrots, Escape Tsunami for Brainrots, +1 Speed Keyboard Escape, Tap Simulator REBORN, Fish It, Sol's RNG, Anime Vanguards, Bee Swarm, Blade Ball, Ink Game, Dandy's World and more.

## What nearly all of them share

- The title says the verb. Steal, escape, plant, open.
- Something you own earns money every second, and you can see it standing in your base.
- The first reward comes in under a minute, with no reading.
- One number everybody compares, and one thing everybody wants to be seen with.
- Money keeps coming while you're gone, so coming back feels good.
- A rare version of everything. Collecting has no end.
- A reset that makes you stronger. The first one is reachable on day one.
- Something happens at a set time that everyone shows up for.
- Small servers, 6 to 8 players, so you know who robbed you.

## Steal games

**Loop.** Get speed, run into a guarded zone, grab something, outrun the guard, put it in your base, it earns, spend on speed, go further.

| Part | What the hits do |
|---|---|
| The risk | A guard chases you, or other players rob you. Carrying slows you down and alerts the owner |
| Being fair | Locks that expire (Steal a Brainrot starts around 60 seconds), a way to steal it back, cover for new players |
| Zones | Steal an Anime Pack has 14 in a row, each with a recommended speed, from hundreds to trillions |
| Speed | Trained on a treadmill, multiplied by things you buy, boosted by helpers. The server owns the number |
| Coming back | Shops that restock every 10 minutes, events every 45, offline cash |

**Where copies fail.** Speed trusted from the client. Theft with no answer. A first zone that takes five minutes to reach. A guard that catches you by surprise instead of by your own mistake.

## Pack and card openers

**Loop.** Buy or grab a pack, it sits in your base and opens on a timer, reveal, place the best ones, they earn, buy a better pack.

| Part | What the hits do |
|---|---|
| The reveal | It's the whole game. Hold, silence, burst. It scales by rarity and never makes a common one slow. Always skippable |
| Layers of luck | Rarity, then a mutation (Steal an Anime Pack: 3x to 10x), then a grade you can re-roll. One item can always get better |
| Nothing is trash | Three of the same merge into one with a mutation. Two packs merge into a bigger one |
| The index | Silhouettes of what you don't have, with rewards for filling it |
| Display | Your best ones stand where others walk past |

**Where copies fail.** One reveal speed for everything. Odds shown in one place and rolled from another. Slots so few that a new pull never matters.

## Merge, grow and defend

Plant or place, wait, collect, merge up, survive a wave that takes what you don't protect. The wait has to be visible and the loss has to be your fault.

## Escape and plus-one-speed

One stat, one obstacle that grows, a door that opens every few minutes. Every second of play adds to the number. It lives or dies on how the movement feels.

## Building one that isn't a copy

1. Get the teardown and three live rivals. Write the loop as arrows with seconds on each arrow.
2. Keep the frame players already understand. Change **the verb, the risk or the thing you own**. New names on the same game isn't a change, and Home is full of those.
3. Make your own characters. Real anime, game and film characters get games taken down. Take the feeling (a calm swordsman who's secretly the strongest) and draw someone new.
4. Build the loop grey first. No art until strangers play it twice without a reward.
5. Then spend the art time in this order: what you hold, what you own, the reveal, the base, the first zone. Everything else can be simple.

## The rules on paid luck

If Robux, or money bought with Robux, touches a random result:

- Show every outcome with its real percent before they pay, adding up to exactly 100.
- Every outcome has to be worth something.
- Check `PolicyService` for each player, once for buying random items and once for trading them. They're separate checks.
- One table feeds the roll and the screen.

Read `data/shelf/lihfolk/skills/roblox-monetization-compliance/SKILL.md` and Roblox's own page before shipping one.
