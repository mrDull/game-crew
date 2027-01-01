--!strict
-- Everything that makes this YOUR team game. Change this first.
local Config = {}
Config.Name = "Team game"
Config.Save = { furthest = 0 }
Config.Stats = { { show = "Finished", key = "wins" }, { show = "Furthest", key = "furthest" } }
Config.Lives = 3 -- shared by the whole team
Config.Break = 5 -- seconds between two parts
-- One run, in order. Each part has a zone with the same name in Workspace.Map.Zones, and `goal` picks the code in Game.luau.
Config.Parts = {
	{ zone = "Gate", goal = "hold", name = "Stand on every plate at once", seconds = 60, hold = 2, pay = 25 },
	{ zone = "Yard", goal = "carry", name = "Bring the boxes to the truck", seconds = 90, each = 2, pay = 50 },
	{ zone = "Camp", goal = "defend", name = "Keep the fire alive", seconds = 45, health = 100, every = 3, pay = 100 },
}
Config.Enemy = { speed = 9, health = 30, hurts = 12 }
Config.Swing = { reach = 12, damage = 15, wait = 0.45 }
Config.Passes = { double = { id = 0, name = "2x coins", about = "Every finished part pays twice as much. Forever." } }
Config.Products = { lives = { id = 0, name = "One more chance", about = "Gives the whole team a life back." } }
return Config
