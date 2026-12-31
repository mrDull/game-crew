# Growth playbook

How a game gets from zero to Roblox's Home page. Checked against Roblox's docs in December 2026. They change this often, so recheck the links at the bottom before a launch.

Lines marked **our rule** are judgment calls. Change them when your own numbers disagree.

## 1. The kids gate comes first

A new game doesn't reach players under 16 when it publishes. It only shows to age-checked users 16 and up until it gets **100 unique plays from highly engaged, age-checked players within 60 days**.

What the owner needs:

- Account in good standing, age or ID verified, two-factor on
- Content questionnaire result of Minimal, Mild or Moderate
- Two straight months of Roblox Plus or Premium, or the refundable publishing fee

What that means for us:

- The first players are 16+. If only little kids would enjoy the first session, the game can stall here. **Our rule:** the core action has to be fun for a 16-year-old too.
- Ads Manager has a campaign goal made for this, called Roblox Kids and Select. It costs more per play.
- Track progress in Creator Hub > the game > Publish Settings > Manage Audience.
- Don't spend the big launch push before the gate is cleared.

## 2. How Home picks games

Recommended for You works in two steps. **Retrieval** decides if a game is considered for a player at all. **Ranking** decides where it lands. It's personal, so there's no single front page to land on. It shows a game to a small group, and widens if they stay and spend.

| Signal | Weight | What moves it |
|---|---|---|
| Play-through rate | Most important | Thumbnail, icon, title |
| First-play bounce, under 60s and 61 to 180s | Most important, negative | Load time, first 3 minutes, honest thumbnail |
| Play days per user | Most important | Reasons to come back |
| Playtime per user, capped at 60 min a day | Most important | Depth of the loop |
| Days played with friends | Important | Co-op, invites, private servers |
| Real sessions per user | Important | Short loops worth reopening |
| Spend days and Robux per user | Important | Fair things worth buying often |

They're averages per player, not totals, so a small game with great numbers can beat a big one. They're measured over day 1, days 2 to 7 and days 8 to 28. Since late August 2026, games strong in both retention and spending can get wider reach than games strong in one.

**Only players who came from Recommended for You count in ranking.** Players from ads, friends, search and social don't. They can still help a game get considered.

### Things that cut reach

- No custom thumbnail. A default one makes the game ineligible.
- Thumbnail or title that doesn't match the game
- Titles that lead with money or free rewards
- Looking nearly identical to another game

## 3. Before spending anything

Run this with 20 to 50 real players who don't know you. All of these are **our rules**.

- [ ] A stranger can say what the game is from the thumbnail in 3 seconds
- [ ] Playing within 10 seconds of loading in
- [ ] At least 7 in 10 finish the first loop without help
- [ ] Fewer than 3 in 10 leave in the first 3 minutes
- [ ] Some of them open it again without being asked
- [ ] No errors, and it holds up on a cheap phone
- [ ] Three weeks of updates are planned, and the first one is done

If the first loop fails, fix it. Ads can't.

## 4. Launch in stages

| Stage | Goal | Move on when |
|---|---|---|
| Quiet test | Find what's broken | Section 3 passes |
| Gate | 100 engaged 16+ plays | All-ages access opens |
| Small paid test | Enough new players to trust the numbers | D1 and session time are at or above the genre median |
| Push | Creators, clips, ads and an update in the same few days | Home impressions keep growing after ads stop |
| Hold | Weekly updates | Daily players rise or hold without ads |

Go into the push on a Friday or Saturday. Home traffic peaks on Saturday.

**Ads buy information, not ranking.** Use them to get a sample, then stop. If players vanish when ads stop, the game isn't ready. Set a total budget before starting, and never raise it to rescue bad retention.

### How many players make a number real

For a D1 near 10%, the margin of error is about:

| New players | Margin |
|---|---|
| 100 | plus or minus 6 points |
| 400 | plus or minus 3 points |
| 1,000 | plus or minus 2 points |

Under 400 new players, watch recordings and talk to people instead of reading percentages.

## 5. What good looks like

From GameAnalytics' 2026 report on 500+ Roblox games with at least 1 million monthly players. These are already big games, so the middle column is a real achievement for a new one.

| | Lower quarter | Median | Top 1% |
|---|---|---|---|
| D1 retention | 8.4% | 10.3% | 22.2% |
| D7 retention | 1.0% | 1.6% | 9.1% |
| D30 retention | 0.3% | 0.5% | 4.7% |
| Session, minutes | 7.3 | 9.8 | 21.1 |

A lot of guides say 30 to 40% D1 is the target. This data doesn't back that up. Roblox's own comparison with similar games is better than either, and `python tools/liveops.py` pulls it.

## 6. What to fix first

Work down the list and stop at the first bad one. Fixing something lower won't help until it's right.

| Bad number | Likely cause | Try |
|---|---|---|
| No Home impressions | Default thumbnail, reduced exposure, gate not cleared | Check the dashboard for a banner |
| Low play-through | Thumbnail doesn't sell the fantasy | 3 to 5 very different thumbnails with personalization on |
| Bounce under 60s | Slow load, confusing spawn, misleading thumbnail | Watch 10 new players' first minute |
| Leave at 1 to 3 min | First reward too late or dull | Funnel data, move the best moment earlier |
| Short sessions | Loop runs dry or has no next goal | Always show the next unlock |
| Low D1 | Nothing left unfinished | Offline progress, tomorrow's unlock |
| Low D7 | Progression ends, no friends | Longer goals, co-op, trading |
| Low spend, good retention | Nothing worth buying | Offers at natural moments |

One change at a time, or use Roblox's Experiments. Home signals cover 28 days, so give a change time before judging it.

## 7. Thumbnails

- Turn on thumbnail personalization with several active at once. Roblox saw about 8.5% more qualified plays on average in its tests.
- Test ideas, not tweaks. Different moment, emotion or promise, not a different background color.
- One subject, one emotion, one readable action. Check it at phone size.
- Show something that really happens in the first few minutes.
- Test new ones with each major update, then leave them alone until the next.

## 8. Getting talked about

Build moments people want to record. A game needs at least one it creates by itself:

- Close calls: almost robbed, almost escaped
- Showing off: rare thing, huge build, big number
- Betrayal or rescue by another player
- Something absurd that's funny with no context

Then post 10 or more short clips before launch. If none get a reaction, that's a cheap warning about the idea. Contact small creators whose audience already plays the genre. Paid posts have to be labeled.

## The honest part

Nobody can guarantee Home. This raises the odds and makes failure cheap. Most hits come after several tries, so protect the ability to try again: small builds, fast tests, and quit rules set before launch.

**Our quit rule:** after three real fixes, if D1 is still under the genre's median with 400+ new players each time, stop. Keep the systems and start the next idea.

## Sources

- https://create.roblox.com/docs/discovery
- https://create.roblox.com/docs/discovery-faq
- https://create.roblox.com/docs/production/publishing/kids-and-select
- https://create.roblox.com/docs/production/promotion/ads-manager
- https://create.roblox.com/docs/production/publishing/thumbnails
- https://www.gameanalytics.com/reports/2026-roblox-report
