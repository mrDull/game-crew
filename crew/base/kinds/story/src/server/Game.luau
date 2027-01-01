--!strict
-- Plays the story in Config from top to bottom, for everyone together.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")
local Config = require(ReplicatedStorage.Shared.Config)

local Game = { acts = {} :: any, products = {} :: any }
local api: any
local spots = Workspace.Map.Spots
local now = { phase = "lobby", ends = 0, beat = 0, flags = {} :: any, spot = nil :: any, done = 0, votes = {} :: any }
local random = Random.new()

local function team(): { any }
	local list = {}
	for _, session in api.sessions do
		if not session.leaving then
			table.insert(list, session)
		end
	end
	return list
end

function Game.view(session: any): any
	local beat = Config.Story[now.beat]
	local votes = {}
	if beat and beat.kind == "choose" then
		for i, option in beat.options do
			votes[i] = { text = option.text, votes = 0 }
		end
		for _, which in now.votes do
			votes[which].votes += 1
		end
	end
	return { phase = now.phase, ends = now.ends, kind = beat and beat.kind, text = beat and beat.text, who = beat and beat.who, spot = beat and beat.spot, times = beat and beat.times, done = now.done,
		votes = votes, voted = now.votes[session.player], endings = session.profile.endings }
end

local function put(session: any)
	local part = if now.phase == "story" and now.spot then spots[now.spot] else Workspace.Map.Lobby
	api.move(session, CFrame.new(part.Position + Vector3.new(random:NextNumber(-3, 3), 4, random:NextNumber(-3, 3))))
end

local function waitFor(seconds: number, enough: () -> boolean): boolean
	local ends = os.clock() + seconds
	while os.clock() < ends do
		if #team() == 0 or enough() then
			return true
		end
		task.wait(0.2)
	end
	return false
end

local BEATS: { [string]: (any) -> string? } = {}
function BEATS.say(beat: any)
	local seconds = beat.seconds or math.clamp(#beat.text * 0.055 + 1.2, 2.5, 9)
	local skips: { [any]: boolean } = {}
	now.skips = skips
	waitFor(seconds, function()
		local all = true
		for _, session in team() do
			all = all and skips[session.player] == true
		end
		return all
	end)
	now.skips = nil
	return nil
end
function BEATS.look(beat: any)
	api.show(nil, "camera", beat.from, beat.to, beat.seconds)
	waitFor(beat.seconds, function()
		return false
	end)
	return nil
end
function BEATS.save(beat: any)
	now.spot = beat.spot
	return nil
end
function BEATS.go(beat: any)
	local part = spots[beat.spot]
	waitFor(beat.seconds or 120, function()
		for _, session in team() do
			if not api.near(session, part.Position, beat.studs or 14) then
				return false
			end
		end
		return true
	end)
	for _, session in team() do -- whoever wandered off gets pulled along, so nobody can hold up the story
		if not api.near(session, part.Position, beat.studs or 14) then
			api.move(session, CFrame.new(part.Position + Vector3.new(0, 4, 0)))
		end
	end
	return nil
end
BEATS["do"] = function(beat: any)
	local prompt = spots[beat.spot]:FindFirstChildOfClass("ProximityPrompt")
	now.done = 0
	prompt.Enabled = true
	local link = prompt.Triggered:Connect(function(player: Player)
		local session = api.sessions[player]
		if session and api.near(session, spots[beat.spot].Position, 20) then
			now.done += 1
			api.pushAll()
		end
	end)
	waitFor(beat.seconds or 180, function()
		return now.done >= (beat.times or 1)
	end)
	link:Disconnect()
	prompt.Enabled = false
	return nil
end
function BEATS.choose(beat: any): string?
	now.votes = {}
	now.ends = Workspace:GetServerTimeNow() + (beat.seconds or 15)
	api.pushAll()
	waitFor(beat.seconds or 15, function()
		for _, session in team() do
			if not now.votes[session.player] then
				return false
			end
		end
		return true
	end)
	local counts, best = {}, 1
	for _, which in now.votes do
		counts[which] = (counts[which] or 0) + 1
	end
	for i in beat.options do
		if (counts[i] or 0) > (counts[best] or 0) then
			best = i
		end
	end
	local picked = beat.options[best]
	now.votes, now.ends = {}, 0
	if picked.sets then
		now.flags[picked.sets] = true
	end
	api.show(nil, "picked", picked.text)
	return picked.to
end
function BEATS.finish(beat: any): string?
	for _, session in team() do
		local profile = session.profile
		local new = not profile.endings[beat.ending]
		profile.endings[beat.ending] = true
		profile.wins += 1
		profile.found = 0
		for _ in profile.endings do
			profile.found += 1
		end
		api.pay(session, if new then Config.Pay.new else Config.Pay.finish, if new then "for a new ending" else "for finishing")
	end
	api.show(nil, "ending", beat.text, Config.Endings[beat.ending])
	waitFor(8, function()
		return false
	end)
	return "END"
end

function Game.acts.vote(session: any, which: unknown)
	local beat = Config.Story[now.beat]
	if beat and beat.kind == "choose" and type(which) == "number" and beat.options[which] then
		now.votes[session.player] = which
		api.pushAll()
	end
end
function Game.acts.skip(session: any)
	if now.skips then
		now.skips[session.player] = true
	end
end
function Game.products.hint()
	local beat = Config.Story[now.beat]
	if beat and beat.spot then
		api.show(nil, "hint", beat.spot)
	end
end
function Game.join(session: any)
	session.profile.found = 0
	for _ in session.profile.endings do
		session.profile.found += 1
	end
end
function Game.leave(session: any)
	now.votes[session.player] = nil
end
Game.spawned = put

local function tell()
	now.flags, now.spot, now.beat = {}, nil, 1
	now.phase = "story"
	while now.beat <= #Config.Story and #team() > 0 do
		local beat = Config.Story[now.beat]
		local skip = (beat.only and not now.flags[beat.only]) or (beat.unless and now.flags[beat.unless])
		local to
		if not skip then
			now.ends, now.done = 0, 0
			api.pushAll()
			to = BEATS[beat.kind](beat)
			if beat.kind == "save" and now.beat == 1 then
				for _, session in team() do
					put(session)
				end
			end
		end
		if to == "END" then
			break
		end
		local nextBeat = now.beat + 1
		if to then
			for i, other in Config.Story do
				if other.id == to then
					nextBeat = i
				end
			end
		end
		now.beat = nextBeat
	end
	now.beat = 0
end

function Game.start(with: any)
	api = with
	for _, spot in spots:GetChildren() do
		local prompt = spot:FindFirstChildOfClass("ProximityPrompt")
		if prompt then
			prompt.Enabled = false
		end
	end
	task.spawn(function()
		while true do
			if api.count() == 0 then
				task.wait(1)
				continue
			end
			now.phase, now.ends, now.beat = "lobby", Workspace:GetServerTimeNow() + Config.Ready, 0
			for _, session in team() do
				put(session)
			end
			api.pushAll()
			task.wait(Config.Ready)
			if #team() > 0 then
				tell()
			end
		end
	end)
end

return Game
