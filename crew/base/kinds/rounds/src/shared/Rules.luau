--!strict
-- What a save looks like, and the small sums both sides need.
local Config = require(script.Parent.Config)
local Rules = {}

export type Profile = { [string]: any }

-- Every player starts with this. Config.Save adds what this game needs. Adding a field later never breaks an old save.
function Rules.newProfile(): Profile
	local profile: Profile = { cash = 0, wins = 0, played = 0, lastSeen = 0, receipts = {} }
	for key, value in Config.Save do
		profile[key] = if type(value) == "table" then table.clone(value) else value
	end
	return profile
end

local ENDS = { "", "K", "M", "B", "T", "Qa", "Qi" }
function Rules.short(value: number): string
	local step = 1
	while value >= 1000 and step < #ENDS do
		value /= 1000
		step += 1
	end
	if step == 1 then
		return tostring(math.floor(value))
	end
	return (string.gsub(string.format("%.1f", math.floor(value * 10) / 10), "%.0$", "")) .. ENDS[step]
end

function Rules.clock(seconds: number): string
	local left = math.max(math.ceil(seconds), 0)
	return string.format("%d:%02d", left // 60, left % 60)
end

return Rules
