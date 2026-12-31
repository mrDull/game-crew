# Fun, engagement and retention

Fun comes first. Retention systems only bring people back to something they already liked.

## Is it fun?

Build the core action alone, in grey boxes. No currency, no shop, no unlocks. Then give it to five people who aren't friends.

- Do they do it again without being told to?
- Do they laugh, lean in, or say something out loud?
- Do they ask to keep going when you stop them?
- Can they tell you what they'd try next time?

Two or more yes answers from most of them, keep going. If not, change the action. Adding rewards will hide the problem for about a day.

Agents can check that a game works and reads clearly. They can't tell you it's fun.

### If it's boring, turn one of these up

| Dial | Question |
|---|---|
| Risk | What can I lose in the next 20 seconds? |
| Choice | Did I pick between two good options? |
| Surprise | Could this round go differently from the last? |
| Skill | Am I better at it than 10 minutes ago? |
| People | Did another player change what happened to me? |
| Feel | Is the button satisfying with the sound on? |

## The first five minutes

| Time | The player should |
|---|---|
| 0:10 | Be moving and doing the core action |
| 0:30 | Get a reward they can see and hear |
| 1:00 | Finish one full loop |
| 2:00 | Buy or pick their first upgrade and feel the difference |
| 3:00 | See something amazing they can't have yet |
| 5:00 | Have a goal that needs a bit longer than they've got |

Teach by making them do it. One arrow beats one paragraph. No shop popups, group prompts or daily reward windows until they've finished a loop.

Drop `roblox/OnboardingFunnel.luau` in every game before the first public test. It shows which of these moments loses people.

## Four clocks

A game that lasts has something on every clock. If one row is empty, that's usually where players leave.

| Clock | Needs | Example |
|---|---|---|
| Seconds | A satisfying action | Slice, dodge, grab |
| Minutes | A loop with a clear end | Serve the rush, get paid |
| Days | Something waiting | Dough that rises overnight, tomorrow's order |
| Weeks | An identity to build | Restaurant rank, rare recipes, a regular crew |

## Reasons to come back

Strongest first. Pick two and do them well.

1. Something I started is finishing. Offline progress did a lot for Grow a Garden.
2. My friends are on. Friends give each other a reason nothing else can match.
3. Something changes. A new event, map or item on a day players can predict.
4. I'm close to a goal I picked myself.
5. A daily reward. Fine as an extra. If it's the only reason, they leave when they miss one.

## Friends

Roblox counts days spent playing with friends as a signal of its own.

- Two people together should do something one person can't, not just get a bonus number.
- Make the invite useful in the moment: "this order needs another cook".
- Let friends land in the same server easily.
- Playing alone still has to work. Most first sessions are solo.

## Updates

- Finish the first update before launch, so week one isn't a scramble.
- Our rule: something small every week while growing, something big every month. Roblox's own advice is slower, small updates every 2 to 4 weeks and big ones every 2 to 3 months, so weekly is for momentum.
- Same day each week, so players learn when to check.
- Each one gets a new thumbnail, a clip and one line that explains it.
- Change what players do, not only what they collect.

## Spending

Fix retention first. Then:

- Sell things players already want by the time they see the offer.
- Several fair, cheap things beat one expensive pass. Days with a purchase count as well as the amount.
- After buying, the game should feel better, not finally playable.
- Paid random items have to show every outcome with its real odds before purchase. That includes spins bought with a currency that's bought with Robux. Some players can't be offered them, so check `PolicyService`.

## Lines we don't cross

A lot of these players are kids. These work short term, then cost trust, refunds and reports.

- Fake countdowns, fake discounts, fake "someone just bought"
- Punishing people for taking a day off, like wiping a streak and selling it back
- Pressure in front of friends to spend
- Making the free game annoying on purpose
- Hiding what something costs or what the odds are

**Test:** would a parent watching over their shoulder be fine with this screen?
