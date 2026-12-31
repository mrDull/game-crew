--!strict
-- The game's math. No Roblox services in here, so it can be tested outside Studio.

local Config = require(script.Parent.Config)

export type Pet = { id: string, variant: number }
export type Profile = {
	version: number,
	cash: number,
	waiting: number,
	throws: number,
	best: number,
	power: number,
	luck: number,
	slots: number,
	rebirths: number,
	pets: { Pet },
	seen: { [string]: boolean },
	nestAt: number,
	lastSeen: number,
	receipts: { string },
}
export type Boosts = { friends: number, double: boolean, luck: number }

local Rules = {}

local byId: { [string]: Config.Critter } = {}
local byZone: { { Config.Critter } } = {}
for _, critter in Config.Critters do
	byId[critter.id] = critter
	byZone[critter.zone] = byZone[critter.zone] or {}
	byZone[critter.zone][critter.tier] = critter
end

function Rules.newProfile(): Profile
	return {
		version = 1,
		cash = 0,
		waiting = 0,
		throws = 0,
		best = 0,
		power = 0,
		luck = 0,
		slots = 0,
		rebirths = 0,
		pets = {},
		seen = {},
		nestAt = 0,
		lastSeen = 0,
		receipts = {},
	}
end

function Rules.critter(id: string): Config.Critter?
	return byId[id]
end

function Rules.zoneCritters(zone: number): { Config.Critter }
	return byZone[zone]
end

function Rules.zoneAt(distance: number): number
	local found = 1
	for number, zone in Config.Zones do
		if distance >= zone.from then
			found = number
		end
	end
	return found
end

-- 0 at the start of the first zone, 1 at the end of it, 2 at the end of the second...
-- Distances grow a lot, so this squeezes each zone into the same length of track.
function Rules.track(distance: number): number
	local number = Rules.zoneAt(distance)
	local from = Config.Zones[number].from
	local next = Config.Zones[number + 1]
	local to = if next then next.from else from * 6
	if number == 1 then
		return math.clamp(distance / to, 0, 0.98)
	end
	return number - 1 + math.clamp(math.log(distance / from) / math.log(to / from), 0, 0.98)
end

function Rules.rebirthTimes(profile: Profile): number
	return 1 + profile.rebirths * Config.Rebirth.bonus
end

function Rules.farthest(profile: Profile): number
	return Config.Throw.base * Config.Throw.growth ^ profile.power
end

function Rules.distance(profile: Profile, meter: number): number
	return Rules.farthest(profile) * math.clamp(meter, Config.Throw.low, 1)
end

-- The meter goes low to full and back. `held` is how long the button has been down.
function Rules.meter(held: number): number
	local phase = (held / Config.Throw.swing) % 2
	local up = if phase > 1 then 2 - phase else phase
	return Config.Throw.low + (1 - Config.Throw.low) * up
end

function Rules.isPerfect(meter: number): boolean
	return meter >= Config.Throw.perfect
end

function Rules.isHot(meter: number, hot: number): boolean
	return math.abs(meter - hot) <= Config.Throw.hotSize
end

function Rules.baseLuck(profile: Profile): number
	return 1 + profile.luck * Config.LuckPerLevel
end

function Rules.odds(luck: number): { number }
	local weights, total = {}, 0
	for number, tier in Config.Tiers do
		local weight = tier.weight * math.max(luck, 1) ^ ((number - 1) * 0.6)
		weights[number] = weight
		total += weight
	end
	for number, weight in weights do
		weights[number] = weight / total
	end
	return weights
end

-- `random` returns 0 to 1.
function Rules.roll(zone: number, luck: number, random: () -> number): Pet
	local pick, tier = random(), 1
	for number, odds in Rules.odds(luck) do
		tier = number
		pick -= odds
		if pick < 0 then
			break
		end
	end
	local roll, variant = random(), 1
	for number = #Config.Variants, 2, -1 do
		if roll < Config.Variants[number].chance then
			variant = number
			break
		end
		roll -= Config.Variants[number].chance
	end
	return { id = byZone[zone][tier].id, variant = variant }
end

function Rules.petEarns(pet: Pet): number
	local critter = byId[pet.id]
	if not critter then
		return 0
	end
	local variant = Config.Variants[pet.variant] or Config.Variants[1]
	return Config.Zones[critter.zone].earn * Config.Tiers[critter.tier].times * variant.times
end

function Rules.finishedSets(profile: Profile): number
	local sets = 0
	for _, critters in byZone do
		local all = true
		for _, critter in critters do
			all = all and profile.seen[critter.id] == true
		end
		if all then
			sets += 1
		end
	end
	return sets
end

function Rules.income(profile: Profile, boosts: Boosts): number
	local total = 0
	for _, pet in profile.pets do
		total += Rules.petEarns(pet)
	end
	return total
		* Rules.rebirthTimes(profile)
		* (1 + Rules.finishedSets(profile) * Config.SetBonus)
		* (1 + math.min(boosts.friends, 3) * Config.FriendBonus)
		* (if boosts.double then 2 else 1)
end

function Rules.space(profile: Profile): number
	return Config.StartSlots + profile.slots
end

-- Keeps the best ones. Returns the slot it went in (nil if it wasn't good enough) and the one that left.
function Rules.keep(profile: Profile, pet: Pet): (number?, Pet?)
	profile.seen[pet.id] = true
	if #profile.pets < Rules.space(profile) then
		table.insert(profile.pets, pet)
		return #profile.pets, nil
	end
	local worst, least = 1, math.huge
	for slot, kept in profile.pets do
		local earns = Rules.petEarns(kept)
		if earns < least then
			worst, least = slot, earns
		end
	end
	if Rules.petEarns(pet) <= least then
		return nil, pet
	end
	local left = profile.pets[worst]
	profile.pets[worst] = pet
	return worst, left
end

-- A critter with no room still pays, so no throw is ever worth nothing.
function Rules.sellsFor(profile: Profile, pet: Pet): number
	return math.ceil(Rules.petEarns(pet) * Config.SellSeconds * Rules.rebirthTimes(profile))
end

function Rules.level(profile: Profile, upgrade: string): number
	if upgrade == "power" then
		return profile.power
	elseif upgrade == "luck" then
		return profile.luck
	end
	return profile.slots
end

function Rules.cost(profile: Profile, upgrade: string): number?
	local info = (Config.Upgrades :: any)[upgrade]
	if not info then
		return nil
	end
	local level = Rules.level(profile, upgrade)
	if level >= info.max then
		return nil
	end
	return math.floor(info.cost * info.growth ^ level)
end

function Rules.buy(profile: Profile, upgrade: string): boolean
	local cost = Rules.cost(profile, upgrade)
	if not cost or profile.cash < cost then
		return false
	end
	profile.cash -= cost
	if upgrade == "power" then
		profile.power += 1
	elseif upgrade == "luck" then
		profile.luck += 1
	else
		profile.slots += 1
	end
	return true
end

function Rules.rebirthCost(profile: Profile): number
	return Config.Rebirth.cost * Config.Rebirth.growth ^ profile.rebirths
end

-- Critters, space and the index stay, so it never feels like starting over.
function Rules.rebirth(profile: Profile): boolean
	if profile.cash < Rules.rebirthCost(profile) then
		return false
	end
	profile.cash = 0
	profile.power = 0
	profile.luck = 0
	profile.rebirths += 1
	return true
end

function Rules.whileAway(profile: Profile, now: number): number
	if profile.lastSeen <= 0 then
		return 0
	end
	local away = math.clamp(now - profile.lastSeen, 0, Config.Offline.hours * 3600)
	return math.floor(Rules.income(profile, { friends = 0, double = false, luck = 1 }) * away * Config.Offline.share)
end

local SHORT = { "", "K", "M", "B", "T", "Qa", "Qi", "Sx", "Sp", "Oc" }
function Rules.short(value: number): string
	if value < 1000 then
		return tostring(math.floor(value))
	end
	local step = math.min(math.floor(math.log10(value) / 3), #SHORT - 1)
	local small = value / 1000 ^ step
	if small >= 999.5 and step < #SHORT - 1 then
		small, step = small / 1000, step + 1
	end
	local places = if small < 10 then 2 elseif small < 100 then 1 else 0
	return string.format(`%.{places}f`, small) .. SHORT[step + 1]
end

return Rules
