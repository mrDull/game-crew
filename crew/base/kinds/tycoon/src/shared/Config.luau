--!strict
-- Everything that makes this YOUR tycoon. Change this first.
local Config = {}
Config.Name = "Tycoon"
Config.Save = { owned = {}, waiting = 0, rebirths = 0 }
Config.Stats = { { show = "Rebirths", key = "rebirths" } }
Config.Free = 12 -- cash a new player starts with, enough for the first button
-- What you build, in order. `needs` has to be there first. `earn` is cash a second, `times` multiplies everything.
-- Each one needs a model with the same name as its id in ReplicatedStorage.Pieces, built around the middle of the plot.
Config.Items = {
	{ id = "Maker1", name = "First machine", cost = 0, earn = 2 },
	{ id = "Maker2", name = "Second machine", cost = 40, earn = 4, needs = "Maker1" },
	{ id = "Walls", name = "Walls", cost = 120, needs = "Maker2" },
	{ id = "Maker3", name = "Big machine", cost = 350, earn = 14, needs = "Walls" },
	{ id = "Helper", name = "A helper", cost = 900, times = 1.5, needs = "Maker3" },
	{ id = "Upstairs", name = "Second floor", cost = 2500, needs = "Maker3" },
	{ id = "Maker4", name = "Golden machine", cost = 7000, earn = 90, needs = "Upstairs" },
	{ id = "Statue", name = "A statue of you", cost = 20000, times = 1.5, needs = "Maker4" },
} :: { any }
Config.Rebirth = { cost = 60000, growth = 4, bonus = 0.5 } -- starts over with everything earning 50% more, each time
Config.Offline = { hours = 8, share = 0.5 }
Config.Passes = { double = { id = 0, name = "2x cash", about = "Everything you collect counts twice. Forever." } }
Config.Products = { hour = { id = 0, name = "One hour of cash", about = "What your place makes in an hour, right now." } }
return Config
