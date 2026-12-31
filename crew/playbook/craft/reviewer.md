# Review craft

## Read in this order

What costs players the most comes first: purchases, saves, trades, anything that gives items or money, then remotes, then random rolls, then what runs every frame, then the rest.

## Smells

| In the code | Ask |
|---|---|
| A remote takes a number | Negative? Huge? Not a number? Half? |
| A remote takes a thing in the world | Is it theirs? Near? Right kind? Still there? |
| Check, then a wait, then change | What if it runs twice? |
| `SetAsync` for player data | What if another server saved in between? |
| `pcall` with nothing after it fails | Who finds out? What does the player lose? |
| Data loads, or a default is used | Does the default ever get saved over the real one? |
| Granted before saved | What if the server dies here? |
| Price or odds on the client | Does the server look them up itself? |
| Client says "I hit", "I won", "I'm here" | Could the server check it cheaply? |
| `while true` or a frame loop | Does it stop? What does it cost with 20 players? |
| A connection inside something that's called often | Who disconnects it? |
| `require` with a number, or hidden text code | Who wrote it? Treat as a back door |
| Text from a player | Filtered for the person who reads it? |

## Write it like this

**Critical. `Shop.server.luau` line 48.** `BuyItem` takes `price` from the client. Sending 0 gives any item free. Fix: look the price up in `Config.Items[id]` and ignore the argument. Checked: nothing above it changes the value.

If you can't write the "sending this gives that" line, it's a question, not a finding.

## Before release

Every purchase tried with a double press and a leave. Every save tried with a rejoin. Real odds add to 100 and are shown before paying. Paid random items hidden where the policy check says so. No test commands or free money left in. Every third-party model opened and its scripts read.
