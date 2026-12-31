# Menu craft

## A button, piece by piece

At 720 tall, a main button about 130 by 55, bright style:

1. Outer shape, very dark version of its own color, corner 12.
2. Lip: a darker tone, the full shape, face raised 5 pixels above it.
3. Face: gradient from lighter and warmer at the top to the main color at the bottom.
4. A white line 2 pixels inside the edge, half see-through, brighter on top.
5. Pattern at 6 to 10%: studs, stripes or dots.
6. Shine: one soft slanted band on the top third.
7. Icon 1.2 times the button's height, tilted 8 degrees, breaking the corner.
8. Word: heavy, white, outline 3 in the dark color, a copy 2 lower.
9. Badge on the corner, red, with a number, only when it's true.
10. Press: down 4 pixels, so the lip vanishes, 0.92 size, tick sound.

Other styles keep steps 1, 3, 8 and 10 and change the rest. See `playbook/styles/`.

## Screens people know how to use

| Screen | Works because |
|---|---|
| Shop | One big offer on top, then tabs, then cards 3 across with the picture biggest, price as the button |
| Bag | Grid, sorted by best, filter on top, picked one shown big on the side with its action |
| Rewards | A path of 7, today is bigger and glowing, day 7 is worth wanting |
| Codes | One box, one button, the answer in place |
| Offline money | One big number counting up, one green button |
| Quests | Three at most, with a bar and the reward picture |
| Trade | Two sides, value in the middle, both have to press twice, a warning when it's unfair |
| Settings | Five switches or fewer |

## Words and numbers

- Buttons are verbs: Buy, Equip, Steal back. Never OK if you can name it.
- 1,250 then 12.5K, 1.2M, 3.4B, 5.6T. One style everywhere.
- Say what they get: "2x cash forever", not "Double Money Gamepass".
- Rarity: word, color and shape, so color-blind players can tell.

## Motion

| Thing | How |
|---|---|
| Open a window | From 0.86 to 1 in 0.3, small overshoot, items follow 0.03 apart |
| Close | 0.15, no bounce |
| Number goes up | Counts for 0.4, pops to 1.15 |
| New item | Flies in, lands, glows once |
| Error | Shakes 6 pixels, 3 times in 0.25 |
| Wants attention | Breathes 1 to 1.04 over 1.2 seconds. One thing per screen |

## Fixing the usual problems

| Looks | Do |
|---|---|
| Like a website | Overlap things, break edges, tilt, bigger pictures, less text |
| Flat | Lip, inner line, shadow under the window |
| Messy | One font, one outline width, line everything up on 8 |
| Boring | One hero per screen twice as big as the rest |
| Too much | Take out half the words, then half again |
| Small on phones | Fewer things, not smaller things |
