--!strict
-- The whole story lives here, one beat after another. Change this first.
--   say     someone talks. `who` is a name, `seconds` is how long it stays (or it works it out)
--   choose  everyone votes. Each option can set a flag and jump to a beat with that `id`
--   go      everybody walks to a part in Workspace.Map.Spots
--   do      someone uses the ProximityPrompt on that spot, `times` times
--   look    the camera flies between parts in Workspace.Map.Cameras
--   save    from here on, falling or joining late puts you at this spot
--   finish  the story ends. Every ending is collected
-- Any beat can have `only = "flag"` or `unless = "flag"`.
local Config = {}
Config.Name = "Story game"
Config.Save = { endings = {} }
Config.Stats = { { show = "Endings", key = "found" } }
Config.Ready = 10
Config.Pay = { finish = 50, new = 150 }
Config.Endings = { stay = "The one where you stayed", leave = "The one where you left" }
Config.Story = {
	{ kind = "save", spot = "House" },
	{ kind = "look", from = "Cam1", to = "Cam2", seconds = 4 },
	{ kind = "say", who = "Mara", text = "You made it. I wasn't sure anyone would come." },
	{ kind = "go", spot = "Table", text = "Sit down with Mara" },
	{ kind = "say", who = "Mara", text = "The power went out an hour ago. Can you check the box outside?" },
	{ kind = "do", spot = "Fusebox", times = 1, text = "Fix the fuse box" },
	{ kind = "save", spot = "Fusebox" },
	{ kind = "say", who = "Mara", text = "Did you hear that? We should go. Or we lock the door and wait." },
	{ kind = "choose", text = "What do you do?", seconds = 15, options = { { text = "Lock the door", sets = "stayed", to = "locked" }, { text = "Run to the car", to = "car" } } },
	{ kind = "say", id = "locked", only = "stayed", who = "Mara", text = "Okay. Help me with this." },
	{ kind = "do", only = "stayed", spot = "Door", times = 3, text = "Hold the door shut" },
	{ kind = "finish", only = "stayed", ending = "stay", text = "The knocking stopped at dawn." },
	{ kind = "go", id = "car", spot = "Car", text = "Get to the car" },
	{ kind = "finish", ending = "leave", text = "Nobody looked back." },
} :: { any }
Config.Passes = { double = { id = 0, name = "2x coins", about = "Every ending pays twice as much. Forever." } }
Config.Products = { hint = { id = 0, name = "A hint", about = "Shows everyone what they missed." } }
return Config
