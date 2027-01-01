--!strict
-- Saves players. One server owns a player's data at a time, so nobody can copy items by hopping servers.

local DataStoreService = game:GetService("DataStoreService")
local RunService = game:GetService("RunService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Rules = require(ReplicatedStorage.Shared.Rules)

local LOCK_SECONDS = 5 * 60 -- a crashed server lets go after this
local TRIES = 6

type Lock = { server: string, at: number }
type Saved = { data: Rules.Profile, lock: Lock? }

local serverId = if game.JobId == "" then "studio" else game.JobId
local saving: { [number]: boolean } = {}
local temporary: { [number]: boolean } = {}
local opened: DataStore? = nil

local Data = {}

local function open(): DataStore
	if not opened then
		opened = DataStoreService:GetDataStore("Players_v1")
	end
	return opened :: DataStore
end

-- Adds anything new to old saves, so adding a field never breaks a returning player.
local function fill(data: any): Rules.Profile
	local fresh: any = Rules.newProfile()
	for key, value in fresh do
		if typeof(data[key]) ~= typeof(value) then
			data[key] = value
		end
	end
	return data
end

-- Returns nil when the save can't be read. Never start that player from zero: it would erase them.
function Data.load(userId: number): Rules.Profile?
	for attempt = 1, TRIES do
		local busy = false
		local ok, result = pcall(function()
			return open():UpdateAsync(`{userId}`, function(old: Saved?)
				busy = false
				local lock = old and old.lock
				if lock and lock.server ~= serverId and os.time() - lock.at < LOCK_SECONDS then
					busy = true
					return nil
				end
				local data = if old then old.data else Rules.newProfile()
				return { data = data, lock = { server = serverId, at = os.time() } }
			end)
		end)
		if ok and not busy and result then
			return fill((result :: Saved).data)
		end
		if not ok and RunService:IsStudio() then
			warn("Saving is off in Studio. To test it: publish the place, then Game Settings > Security > Enable Studio Access to API Services.")
			temporary[userId] = true
			return Rules.newProfile()
		end
		if attempt < TRIES then
			task.wait(attempt * 1.5)
		end
	end
	return nil
end

-- `release` lets the next server load them. Returns true once it's really saved.
function Data.save(userId: number, profile: Rules.Profile, release: boolean): boolean
	if temporary[userId] then
		if release then
			temporary[userId] = nil
		end
		return true
	end
	while saving[userId] do
		task.wait(0.1)
	end
	saving[userId] = true
	profile.lastSeen = os.time()
	local done = false
	for attempt = 1, TRIES do
		local lost = false
		local ok, err = pcall(function()
			open():UpdateAsync(`{userId}`, function(old: Saved?)
				lost = false
				local lock = old and old.lock
				if lock and lock.server ~= serverId then
					lost = true
					return nil
				end
				return { data = profile, lock = if release then nil else { server = serverId, at = os.time() } }
			end)
		end)
		if lost then
			warn(`{userId} is owned by another server now, so this save was skipped`)
			break
		end
		if ok then
			done = true
			break
		end
		warn(`Save failed for {userId}, try {attempt}: {err}`)
		if attempt < TRIES then
			task.wait(attempt)
		end
	end
	saving[userId] = nil
	return done
end

return Data
