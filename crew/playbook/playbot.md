# The play bot

A script that plays the running game by itself and measures it. It finds errors, dead minutes, places you get stuck and buttons too small for a thumb. The app reads its numbers straight from Studio, and a step that needs the bot doesn't count until a run comes back clean.

It can't tell if something is fun. It can tell that nothing happened for two minutes.

## Run it

1. `python tools/play.py ready <game> --minutes 5` puts the game's own moves in and prints the three calls to make.
2. Start the playtest. Run `--run roblox/PlayBotServer.luau` in **Server**, then `--run games/<game>/bot_run.luau` in **Client** with the timeout it says.
3. Stop the playtest. `python tools/play.py last <game>` shows what has to be fixed.

Each `ready` is good for one run. Get a new one after every fix. Three minutes is the shortest that counts. Use 10 or more for the last checks.

## Teach it the game

`games/<game>/bot.luau` is the game's own moves. Scripter writes it together with the core action and keeps it up to date. Without it, the bot only walks around and the step fails.

```lua
local Remotes = game:GetService("ReplicatedStorage"):WaitForChild("Remotes")
return {
	every = 2, -- seconds between two moves
	act = function(me)
		-- one round of what a normal player does, good enough but not perfect
		Remotes.Throw:FireServer(0.5 + math.random() * 0.4)
		if math.random() < 0.3 then
			Remotes.Act:FireServer("upgrade", "power") -- buys when it can
		end
	end,
	goals = { -- from the first 15 minutes in the spec, with the second it has to happen by
		{ name = "First reward", by = 30, check = function(me) return me.player.leaderstats.Cash.Value > 0 end },
		{ name = "First upgrade", by = 120, check = function(me) return (me.player:GetAttribute("Power") or 1) > 1 end },
	},
	walk = true, -- false when walking isn't part of the game
	prompts = true, -- false to leave ProximityPrompts alone
}
```

`me` has `player`, `walk(position, seconds)`, `wait`, `now()`, `shown(guiObject)` and `find("Workspace.Map.Shop")`.

- The bot sends the same things to the server a real client would, so the real server code runs. `require` gives it its own copy of a module, so never use that to change the game.
- Goals check what the **player** has, not that a function ran.
- Never make a goal easier so it passes. If the time is wrong, the designer changes it in the spec first.
- Buttons and keys: after the bot, playtester presses every one by hand with `user_mouse_input` and `user_keyboard_input`.

## Reading it

| It says | Look at |
|---|---|
| Nothing new for 2 minutes | The cost curve there, or a zone that opens too late. Give that stretch its own surprise |
| The first number went up late | What a player sees in the first 10 seconds. Usually they don't know what to press |
| Stuck while walking | Gaps, invisible walls, stairs over 2 studs high |
| The world keeps growing | Effects, drops and sounds nobody destroys. `Debris` or `:Destroy()` |
| A goal never happened | Do it by hand first. If you can, the bot's move is wrong. If you can't, the game is |
