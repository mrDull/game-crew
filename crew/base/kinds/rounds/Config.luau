--!strict
-- Everything that makes this YOUR round game. Change this first.
local Config = {}
Config.Name = "Round game"
Config.Save = { best = 0, streak = 0 }
Config.Stats = { { show = "Wins", key = "wins" }, { show = "Streak", key = "streak" } }
Config.Round = { players = 1, vote = 10, ready = 3, results = 6 } -- players: how many it takes to start. Use 2 or more when it's live
Config.Pay = { play = 10, place = { 100, 60, 40 }, streak = 0.25 } -- each win in a row adds 25%, up to 4 in a row
-- Each kind of round. `rule` picks the code in Game.luau.
Config.Modes = {
	{ id = "stars", name = "Star rush", about = "Grab the most stars", rule = "collect", seconds = 75, things = 24 },
	{ id = "drop", name = "Falling floor", about = "Tiles drop after you step on them. Be the last one up", rule = "survive", seconds = 90, tile = 0.7 },
}
Config.Low = -20 -- below this you're out
Config.Passes = { double = { id = 0, name = "2x coins", about = "Every round pays twice as much. Forever." } }
Config.Products = { pick = { id = 0, name = "Pick the next round", about = "Your vote counts for five, once." } }
return Config
