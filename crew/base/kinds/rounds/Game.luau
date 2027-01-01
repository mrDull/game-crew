--!strict
-- Lobby, vote, round, results, again. Add a kind of round by adding a rule to RULES.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Players = game:GetService("Players")
local Workspace = game:GetService("Workspace")
local Config = require(ReplicatedStorage.Shared.Config)

local Game = { acts = {} :: any, products = {} :: any }
local api: any
local map = Workspace.Map
local now = { phase = "waiting", ends = 0, mode = nil :: any, choices = {} :: any, scores = {} :: any, alive = {} :: any, order = {} :: any }
local random = Random.new()

local function phase(name: string, seconds: number)
	now.phase, now.ends = name, Workspace:GetServerTimeNow() + seconds
	api.pushAll()
end

function Game.view(session: any): any
	local votes = {}
	for i, mode in now.choices do
		votes[i] = { name = mode.name, about = mode.about, votes = mode.votes }
	end
	local inside = 0
	for _ in now.alive do
		inside += 1
	end
	return { phase = now.phase, ends = now.ends, mode = now.mode and now.mode.name, about = now.mode and now.mode.about, votes = votes, voted = session.vote,
		score = now.scores[session.player], alive = now.alive[session.player] == true, inside = inside }
end

local function lobby(session: any)
	local spots = map.Lobby.Spawns:GetChildren()
	api.move(session, CFrame.new(spots[random:NextInteger(1, #spots)].Position + Vector3.new(0, 4, 0)))
end

local function out(session: any, why: string?)
	if not now.alive[session.player] then
		return
	end
	now.alive[session.player] = nil
	table.insert(now.order, 1, session) -- whoever goes last ends up first
	api.show(session, "out", why)
	lobby(session)
	api.pushAll()
end

-- One rule per kind of round: start, every step, clean up, and who won in order.
local RULES: { [string]: any } = {}
RULES.collect = {
	start = function(mode: any)
		local floor = map.Arena.Floor
		for i = 1, mode.things do
			local star = ReplicatedStorage.Pieces.Star:Clone()
			star.CFrame = CFrame.new(floor.Position + Vector3.new(random:NextNumber(-0.45, 0.45) * floor.Size.X, 4, random:NextNumber(-0.45, 0.45) * floor.Size.Z))
			star.Touched:Connect(function(hit: BasePart)
				local player = hit.Parent and Players:GetPlayerFromCharacter(hit.Parent :: Model)
				local session = player and api.sessions[player]
				if session and now.alive[player] and star.Parent and now.phase == "playing" then
					star.Parent = nil
					now.scores[player] = (now.scores[player] or 0) + 1
					api.show(session, "star", now.scores[player])
					api.push(session)
					task.delay(3, function() -- a new one somewhere else, so it never runs dry
						if now.phase == "playing" and now.mode == mode then
							star.CFrame = CFrame.new(floor.Position + Vector3.new(random:NextNumber(-0.45, 0.45) * floor.Size.X, 4, random:NextNumber(-0.45, 0.45) * floor.Size.Z))
							star.Parent = map.Live
						else
							star:Destroy()
						end
					end)
				end
			end)
			star.Parent = map.Live
		end
		map.Arena.Floor.Transparency, map.Arena.Floor.CanCollide = 0, true
	end,
	enough = function(inside: number): boolean
		return inside > 0
	end,
	places = function(): { any }
		local list = {}
		for player in now.alive do
			if (now.scores[player] or 0) > 0 then
				table.insert(list, api.sessions[player])
			end
		end
		table.sort(list, function(a, b)
			return now.scores[a.player] > now.scores[b.player]
		end)
		return list
	end,
}
RULES.survive = {
	start = function(mode: any)
		local floor = map.Arena.Floor
		floor.Transparency, floor.CanCollide = 1, false
		local across = 10
		local size = floor.Size.X / across
		for x = 1, across do
			for z = 1, across do
				local tile = ReplicatedStorage.Pieces.Tile:Clone()
				tile.Size = Vector3.new(size - 0.3, 2, size - 0.3)
				tile.CFrame = CFrame.new(floor.Position + Vector3.new((x - across / 2 - 0.5) * size, 0, (z - across / 2 - 0.5) * size))
				local stepped = false
				tile.Touched:Connect(function(hit: BasePart)
					local player = hit.Parent and Players:GetPlayerFromCharacter(hit.Parent :: Model)
					if stepped or not player or not now.alive[player] or now.phase ~= "playing" then
						return
					end
					stepped = true
					tile.Color = Color3.fromRGB(235, 120, 90)
					task.delay(mode.tile, function()
						if tile.Parent then
							tile:Destroy()
						end
					end)
				end)
				tile.Parent = map.Live
			end
		end
	end,
	enough = function(inside: number): boolean
		return inside > (if now.began > 1 then 1 else 0)
	end,
	places = function(): { any }
		local list = {}
		for player in now.alive do
			table.insert(list, api.sessions[player])
		end
		for _, session in now.order do
			if api.sessions[session.player] == session then
				table.insert(list, session)
			end
		end
		return list
	end,
}

function Game.acts.vote(session: any, which: unknown)
	if now.phase ~= "vote" or type(which) ~= "number" or not now.choices[which] then
		return
	end
	local weight = if session.pick then 5 else 1
	if session.vote then
		now.choices[session.vote].votes -= session.weight
	end
	session.vote, session.weight = which, weight
	now.choices[which].votes += weight
	api.pushAll()
end

function Game.products.pick(session: any)
	session.pick = true
	api.toast(nil, `{session.player.DisplayName}'s next vote counts for five!`, "good")
end

function Game.join(session: any)
	session.vote = nil
end
function Game.leave(session: any)
	if now.alive[session.player] then
		now.alive[session.player] = nil
	end
	now.scores[session.player] = nil
end
function Game.spawned(session: any)
	if now.alive[session.player] then
		out(session, "You fell") -- a new body in the middle of a round means they died
	else
		lobby(session)
	end
end

local function vote(): any
	now.choices = {}
	for _, mode in Config.Modes do
		table.insert(now.choices, setmetatable({ votes = 0 }, { __index = mode }))
	end
	for _, session in api.sessions do
		session.vote = nil
	end
	phase("vote", Config.Round.vote)
	task.wait(Config.Round.vote)
	local best = now.choices[random:NextInteger(1, #now.choices)]
	for _, mode in now.choices do
		if mode.votes > best.votes then
			best = mode
		end
	end
	for _, session in api.sessions do
		if session.pick and session.vote then
			session.pick = nil
		end
	end
	return best
end

local function play(mode: any)
	local rule = RULES[mode.rule]
	now.mode, now.scores, now.alive, now.order = mode, {}, {}, {}
	map.Live:ClearAllChildren()
	rule.start(mode)
	local spots, i = map.Arena.Spawns:GetChildren(), 0
	for player, session in api.sessions do
		if not session.leaving then
			i += 1
			now.alive[player] = true
			api.move(session, CFrame.new(spots[(i - 1) % #spots + 1].Position + Vector3.new(0, 5, 0)))
		end
	end
	now.began = i
	phase("ready", Config.Round.ready)
	task.wait(Config.Round.ready)
	phase("playing", mode.seconds)
	local ends = os.clock() + mode.seconds
	while os.clock() < ends do
		task.wait(0.2)
		local inside = 0
		for player in table.clone(now.alive) do
			local session = api.sessions[player]
			local at = session and api.at(session)
			if not session then
				now.alive[player] = nil
			elseif at and at.Y < Config.Low then
				out(session, "You fell")
			else
				inside += 1
			end
		end
		if not rule.enough(inside) then
			break
		end
	end
	local places = rule.places()
	now.phase = "results"
	local names = {}
	for place, session in places do
		names[place] = session.player.DisplayName
	end
	for player, session in api.sessions do
		local place = table.find(places, session)
		local was = place or table.find(now.order, session) or now.alive[player]
		if not was then
			continue -- joined in the middle
		end
		local profile = session.profile
		profile.played += 1
		if place == 1 then
			profile.wins += 1
			profile.streak += 1
			profile.best = math.max(profile.best, profile.streak)
		else
			profile.streak = 0
		end
		local bonus = 1 + math.min(math.max(profile.streak - 1, 0), 4) * Config.Pay.streak
		api.pay(session, (Config.Pay.play + (Config.Pay.place[place or 99] or 0)) * bonus, if place == 1 then "for winning" else "for playing")
	end
	now.alive = {}
	for _, session in api.sessions do
		lobby(session)
	end
	api.show(nil, "results", names)
	phase("results", Config.Round.results)
	task.wait(Config.Round.results)
	map.Live:ClearAllChildren()
	map.Arena.Floor.Transparency, map.Arena.Floor.CanCollide = 0, true
	now.mode = nil
end

function Game.start(with: any)
	api = with
	task.spawn(function()
		while true do
			if api.count() < Config.Round.players then
				if now.phase ~= "waiting" then
					phase("waiting", 0)
				end
				task.wait(1)
				continue
			end
			local mode = vote()
			if api.count() > 0 then
				play(mode)
			end
		end
	end)
end

return Game
