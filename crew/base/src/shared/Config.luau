--!strict
-- Everything that makes this YOUR game lives here. Change this file first.
-- Run tests/pace.luau after changing numbers. It plays the game and tells you how long each goal takes.

export type Critter = { id: string, name: string, zone: number, tier: number }
export type Zone = { name: string, from: number, earn: number }
export type Tier = { name: string, weight: number, times: number, color: Color3 }
export type Variant = { name: string, chance: number, times: number, color: Color3 }

local Config = {}

Config.Words = {
	throw = "FLING",
	unit = "m",
	thing = "critter",
	things = "critters",
}

-- `from` is the distance where the zone starts. `earn` is cash a second for its most common critter.
Config.Zones = {
	{ name = "Meadow", from = 0, earn = 1 },
	{ name = "Beach", from = 90, earn = 5 },
	{ name = "Canyon", from = 450, earn = 26 },
	{ name = "Glowwood", from = 2200, earn = 140 },
	{ name = "Snowfield", from = 11000, earn = 800 },
	{ name = "Moon", from = 60000, earn = 4800 },
} :: { Zone }

Config.Tiers = {
	{ name = "Common", weight = 60, times = 1, color = Color3.fromRGB(214, 222, 216) },
	{ name = "Uncommon", weight = 27, times = 2, color = Color3.fromRGB(126, 211, 91) },
	{ name = "Rare", weight = 10, times = 5, color = Color3.fromRGB(64, 169, 240) },
	{ name = "Epic", weight = 2.7, times = 14, color = Color3.fromRGB(240, 96, 146) },
	{ name = "Legendary", weight = 0.3, times = 60, color = Color3.fromRGB(255, 190, 40) },
} :: { Tier }

Config.Variants = {
	{ name = "", chance = 0, times = 1, color = Color3.new(1, 1, 1) },
	{ name = "Shiny", chance = 0.05, times = 2, color = Color3.fromRGB(190, 240, 255) },
	{ name = "Golden", chance = 0.01, times = 5, color = Color3.fromRGB(255, 200, 50) },
} :: { Variant }

local function zone(number: number, names: { string }): { Critter }
	local list: { Critter } = {}
	for tier, name in names do
		table.insert(list, { id = (string.gsub(name, " ", "")), name = name, zone = number, tier = tier })
	end
	return list
end

-- One name per tier, common to legendary. Each needs a model with the same id in ReplicatedStorage.Critters.
Config.Critters = {} :: { Critter }
for number, names in
	{
		{ "Clod", "Mossbun", "Buzzle", "Honeymutt", "Clover King" },
		{ "Pebbit", "Snapper", "Coconug", "Drifter", "Tidelord" },
		{ "Dustpup", "Prickle", "Rattlebun", "Emberox", "Sunhorn" },
		{ "Capling", "Glimmer", "Wispurr", "Nightcap", "Moonstag" },
		{ "Flurry", "Icepup", "Mittens", "Frostback", "Old Yeti" },
		{ "Dusty", "Beeper", "Craterling", "Starpup", "Big Orbit" },
	}
do
	for _, critter in zone(number, names) do
		table.insert(Config.Critters, critter)
	end
end

Config.Throw = {
	base = 60, -- farthest throw with no upgrades
	growth = 1.2, -- each Power level multiplies it by this
	swing = 1.1, -- seconds for the meter to go up once
	low = 0.25, -- weakest throw, as a share of your farthest
	perfect = 0.95, -- meter value that counts as perfect
	flight = 1.3, -- seconds in the air
	wait = 1.9, -- shortest time between throws
	hotSize = 0.07, -- half the size of the hot spot, as a share of the meter
	hotLuck = 3, -- luck in the hot spot
	perfectLuck = 1.5,
}

Config.Upgrades = {
	power = { name = "Power", about = "Fling farther", cost = 30, growth = 1.7, max = 60 },
	luck = { name = "Luck", about = "Better odds of rare critters", cost = 200, growth = 2.8, max = 25 },
	slots = { name = "Space", about = "Room for one more", cost = 40, growth = 5.5, max = 8 },
}
Config.StartSlots = 4
Config.SellSeconds = 4 -- a critter with no room pays this many seconds of its earnings
Config.LuckPerLevel = 0.12

Config.Rebirth = { cost = 400000, growth = 12, bonus = 0.5 }

-- Things that bring people back.
Config.Offline = { hours = 8, share = 0.5 }
Config.Nest = { first = 5 * 60, again = 8 * 3600, luck = 6, afterThrows = 6 }
Config.SetBonus = 0.1 -- extra earnings for finding every critter in a zone
Config.FriendBonus = 0.1 -- each friend in the server, up to 3
Config.Rush = { every = 8 * 60, lasts = 60, luck = 2 }

-- Put your ids here after making them on the Creator Dashboard. 0 keeps the item hidden.
Config.Passes = {
	double = { id = 0, name = "2x earnings", about = "Your critters earn twice as much. Forever." },
	collect = { id = 0, name = "Auto collect", about = "Cash goes straight to you." },
}
Config.Products = {
	hour = { id = 0, name = "One hour of earnings", about = "What your critters make in an hour, right now.", random = false },
	luck = { id = 0, name = "Lucky server", about = "2x luck for everyone here for 15 minutes.", random = true },
}
Config.ServerLuck = { lasts = 15 * 60, luck = 2 }

return Config
