# Scripting craft

## Order of work for any system

1. The data: what's saved, its default, its version.
2. The rules in a plain module with no Roblox objects in it, so it can be tested alone.
3. The server: the only one that changes anything.
4. The remote: one name, checked types, a limit on how often.
5. The client: shows it at once, fixes itself when the server disagrees.
6. The hooks: events for art, sound and effects.
7. Try to break it with your own five lines.

## Patterns that save you

- **Pay once.** Take the money and give the thing in the same step with no wait in between. For Robux: save the receipt's ID with the player's data, and only say granted after that save worked.
- **Two people, one thing.** Mark it taken before you do anything that waits. Give it back if something fails.
- **Trades.** Lock both, check both again, swap in one step, save both, unlock. If one save fails, put both back.
- **Timers.** Save when it ends, not how long is left. Offline money uses the server's clock and has a limit.
- **Random.** One server roll, one table that both the screen and the roll read. Test it with 100,000 rolls.
- **Cooldowns.** Checked on the server, shown on the client.
- **Big numbers.** Plan for them on day one if anything multiplies.
- **Many moving things.** One loop on the client, only for what's near. The server keeps numbers, not positions, when nobody could cheat with them.
- **Joining late.** A new player gets the whole state once, then only changes.

## Things that go wrong most

| Bug | Real cause, most of the time |
|---|---|
| Data gone | Saved defaults after a failed load |
| Items doubled | A wait between check and change, or two servers with one player |
| Works in Studio, breaks live | Slow network, streaming, someone leaving in the middle |
| Slowly gets laggy | Connections or parts that are never cleaned up |
| Only on phones | Memory, a tap that also hits what's behind, screen size |
| Button does two things | Connected again each time the menu opens |
| nil at the start | Didn't wait for something that streams or copies in |

## Finding a bug

Make it happen every time first. Then split the path in half and check the value in the middle. Keep halving. Write the cause in one sentence, fix that, and undo everything you tried on the way. Then look for the same mistake elsewhere.

## Feels good

Answer in the same frame. Keep a press for 0.1 seconds if it came a bit early. Let them jump 0.1 after leaving an edge. Make boxes for good things a bit bigger and for bad things a bit smaller than they look.
