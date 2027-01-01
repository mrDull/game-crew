--!strict
-- One night: find the fuses, put them in the box, get out. Something in there listens.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local PathfindingService = game:GetService("PathfindingService")
local Workspace = game:GetService("Workspace")
local Config = require(ReplicatedStorage.Shared.Config)

local Game = { acts = {} :: any, products = {} :: any }
local api: any
local map = Workspace.Map
local random = Random.new()
local night = { phase = "lobby", ends = 0, placed = 0, alive = {} :: any, out = {} :: any }
local it = { mood = "sleep", target = nil :: any, goal = nil :: Vector3?, seen = nil :: Vector3?, lost = 0, path = {} :: { Vector3 }, nextPath = 0, looks = 0 }
Game.night, Game.it = night, it

function Game.view(session: any): any
	return { phase = night.phase, ends = night.ends, placed = night.placed, need = Config.Night.find, holding = session.fuse == true, hiding = session.locker ~= nil, breath = session.breath or 1,
		alive = night.alive[session.player] == true, hunted = it.mood == "chase" and it.target == session }
end

local function put(session: any, spots: Instance)
	local list = spots:GetChildren()
	api.move(session, CFrame.new((list[random:NextInteger(1, #list)] :: BasePart).Position + Vector3.new(0, 4, 0)))
end

-- Every sound goes through here. Closer and louder is easier to hear.
local function noise(at: Vector3, far: number)
	if night.phase ~= "night" and night.phase ~= "open" or it.mood == "sleep" or it.mood == "chase" then
		return
	end
	if (map.Monster.Position - at).Magnitude <= far then
		it.mood, it.goal, it.looks = "listen", at, 0
	end
end

local function clear(from: Vector3, to: Vector3, session: any): boolean
	local rules = RaycastParams.new()
	rules.FilterDescendantsInstances = { map.Monster, session.player.Character }
	rules.FilterType = Enum.RaycastFilterType.Exclude
	return Workspace:Raycast(from, to - from, rules) == nil
end

local function sees(session: any): boolean
	local at = api.at(session)
	if not at or session.locker or not night.alive[session.player] then
		return false
	end
	local way = at - map.Monster.Position
	if way.Magnitude > Config.Monster.sees then
		return false
	end
	local facing = it.facing or Vector3.new(0, 0, -1)
	return (way.Magnitude < 9 or way.Unit:Dot(facing) > Config.Monster.wide) and clear(map.Monster.Position, at, session)
end

local function walk(to: Vector3, speed: number, passed: number): boolean
	local from = map.Monster.Position
	if os.clock() >= it.nextPath then
		it.nextPath, it.path = os.clock() + 0.5, { to }
		local ok, path = pcall(function()
			local p = PathfindingService:CreatePath({ AgentRadius = 2, AgentHeight = 6, AgentCanJump = false })
			p:ComputeAsync(from, to)
			return p
		end)
		if ok and path.Status == Enum.PathStatus.Success then
			it.path = {}
			for i, point in path:GetWaypoints() do
				if i > 1 then
					table.insert(it.path, point.Position)
				end
			end
		end
	end
	local left = speed * passed
	while left > 0 and it.path[1] do
		local way = (it.path[1] - from) * Vector3.new(1, 0, 1)
		if way.Magnitude <= left + 0.5 then
			left -= way.Magnitude
			from += way
			table.remove(it.path, 1)
		else
			it.facing = way.Unit
			from += way.Unit * left
			left = 0
		end
	end
	map.Monster.CFrame = CFrame.lookAt(from, from + (it.facing or Vector3.new(0, 0, -1)))
	return ((to - from) * Vector3.new(1, 0, 1)).Magnitude < 4
end

local function caught(session: any)
	night.alive[session.player], night.out[session.player] = nil, true
	if session.fuse then -- what they carried goes back to where someone can find it
		session.fuse = nil
		Game.fuse(api.at(session))
	end
	session.locker = nil
	api.show(session, "caught")
	api.toast(nil, `{session.player.DisplayName} got caught`, "bad")
	put(session, map.Lobby.Spawns)
	it.mood, it.target, it.goal, it.looks = "listen", nil, map.Monster.Position, 0
	api.pushAll()
end

-- What goes on in its head, ten times a second.
function Game.think(passed: number)
	if it.mood == "sleep" then
		return
	end
	local best, far = nil, math.huge
	for player in night.alive do
		local session = api.sessions[player]
		if session and sees(session) then
			local d = (api.at(session) - map.Monster.Position).Magnitude
			if d < far then
				best, far = session, d
			end
		end
	end
	if best then
		if it.mood ~= "chase" then
			api.show(nil, "spotted", best.player.UserId)
		end
		it.mood, it.target, it.seen, it.lost = "chase", best, api.at(best), 0
	end
	if it.mood == "chase" then
		local target = it.target
		if not target or not night.alive[target.player] then
			it.mood, it.goal, it.looks = "listen", it.seen, 0
			return
		end
		if not best then
			it.lost += passed
			if target.locker and target.watched then
				it.seen, it.lost = target.locker.Position, 0 -- it saw you go in
			elseif it.lost > Config.Monster.forgets then
				it.mood, it.goal, it.looks = "listen", it.seen, 0
				return
			end
		end
		walk(it.seen :: Vector3, Config.Monster.chase, passed)
		local at = api.at(target)
		if at and (at - map.Monster.Position).Magnitude <= Config.Monster.catch and (not target.locker or target.watched) then
			caught(target)
		end
	elseif it.mood == "listen" then
		if walk(it.goal :: Vector3, Config.Monster.walk * 1.35, passed) then
			it.looks += passed -- stands there and looks around
			local turn = CFrame.Angles(0, math.sin(it.looks * 1.6) * 1.2, 0)
			it.facing = turn:VectorToWorldSpace(it.facing or Vector3.new(0, 0, -1))
			if it.looks > 4 then
				it.mood, it.goal = "wander", nil
			end
		end
	else
		if not it.goal or walk(it.goal, Config.Monster.walk, passed) then
			local spots = map.Rooms:GetChildren()
			it.goal = (spots[random:NextInteger(1, #spots)] :: BasePart).Position
		end
	end
end

function Game.fuse(at: Vector3?)
	local fuse = ReplicatedStorage.Pieces.Fuse:Clone()
	fuse.CFrame = CFrame.new(at or Vector3.new(0, 3, 0))
	fuse.Parent = map.Live
end

function Game.acts.take(session: any)
	if not night.alive[session.player] or session.fuse or session.locker then
		return
	end
	for _, fuse in map.Live:GetChildren() do
		if api.near(session, fuse.Position, 9) then
			fuse:Destroy()
			session.fuse = true
			noise(api.at(session), Config.Noise.fuse)
			api.show(session, "took")
			return api.push(session)
		end
	end
end

function Game.acts.place(session: any)
	if not session.fuse or not night.alive[session.player] or not api.near(session, map.Box.Position, 12) then
		return
	end
	session.fuse = nil
	night.placed += 1
	api.pay(session, Config.Pay.fuse, "for a fuse")
	noise(map.Box.Position, Config.Noise.box)
	api.show(nil, "placed", night.placed)
	api.pushAll()
end

function Game.acts.hide(session: any)
	if not night.alive[session.player] then
		return
	end
	if session.locker then
		local at = session.locker.Position
		session.locker.Parent:SetAttribute("Full", nil)
		session.locker, session.watched = nil, nil
		api.move(session, CFrame.new(at + Vector3.new(0, 0, -6)))
		return api.push(session)
	end
	for _, locker in map.Lockers:GetChildren() do
		if not locker:GetAttribute("Full") and api.near(session, locker.Door.Position, 9) then
			session.watched = it.mood == "chase" and sees(session)
			locker:SetAttribute("Full", true)
			session.locker = locker.Door
			api.move(session, CFrame.new(locker.Door.Position + Vector3.new(0, 0, 3)))
			return api.push(session)
		end
	end
end

function Game.acts.run(session: any, on: unknown)
	session.running = on == true
end

function Game.products.back(session: any)
	if (night.phase == "night" or night.phase == "open") and night.out[session.player] then
		night.out[session.player], night.alive[session.player] = nil, true
		put(session, map.Starts)
	else
		session.saved = true -- used the next time they get caught, so nobody pays for nothing
	end
end

function Game.join(session: any)
	session.breath = 1
end
function Game.leave(session: any)
	if session.locker then
		session.locker.Parent:SetAttribute("Full", nil)
	end
	if session.fuse then
		Game.fuse(api.at(session))
	end
	night.alive[session.player], night.out[session.player] = nil, nil
	if it.target == session then
		it.mood, it.target, it.goal, it.looks = "listen", nil, it.seen, 0
	end
end
function Game.spawned(session: any)
	if night.alive[session.player] then
		caught(session)
	else
		put(session, map.Lobby.Spawns)
	end
end

local function phase(name: string, seconds: number)
	night.phase, night.ends = name, Workspace:GetServerTimeNow() + seconds
	api.pushAll()
end

local function oneNight()
	map.Live:ClearAllChildren()
	night.placed, night.alive, night.out = 0, {}, {}
	local spots = map.Hides:GetChildren()
	for i = 1, math.min(Config.Night.find + 1, #spots) do -- one spare, so a lost one doesn't end the night
		Game.fuse((table.remove(spots, random:NextInteger(1, #spots)) :: BasePart).Position)
	end
	map.Exit.CanCollide, map.Exit.Transparency = true, 0
	map.Monster.CFrame = CFrame.new(map.MonsterStart.Position)
	it.mood, it.target, it.goal, it.nextPath = "sleep", nil, nil, 0
	for player, session in api.sessions do
		session.fuse, session.locker, session.breath = nil, nil, 1
		night.alive[player] = true
		put(session, map.Starts)
	end
	phase("night", Config.Night.seconds)
	local began, last = os.clock(), os.clock()
	local escaped = 0
	local ends = os.clock() + Config.Night.seconds
	while os.clock() < ends do
		task.wait(0.1)
		local passed = os.clock() - last
		last = os.clock()
		if it.mood == "sleep" and os.clock() - began > Config.Monster.wakes then
			it.mood = "wander"
			api.show(nil, "awake")
		end
		for player in table.clone(night.alive) do
			local session = api.sessions[player]
			if not session then
				night.alive[player] = nil
				continue
			end
			local moving = session.running and session.breath > 0 and not session.locker
			session.breath = math.clamp(session.breath + (if moving then -passed / Config.Player.breath else passed / Config.Player.rest), 0, 1)
			if session.breath <= 0 then
				session.running = false
			end
			if session.breath ~= session.told and os.clock() >= (session.nextTell or 0) then -- the bar on their screen
				session.told, session.nextTell = session.breath, os.clock() + 0.2
				api.push(session)
			end
			local human = session.player.Character and session.player.Character:FindFirstChildOfClass("Humanoid")
			if human then
				human.WalkSpeed = if session.locker then 0 elseif moving then Config.Player.run else Config.Player.walk
			end
			if moving then
				noise(api.at(session), Config.Noise.run)
			end
		end
		Game.think(passed)
		if night.phase == "night" and night.placed >= Config.Night.find then
			map.Exit.CanCollide, map.Exit.Transparency = false, 0.8
			ends = os.clock() + Config.Night.door
			phase("open", Config.Night.door)
			api.show(nil, "open")
			noise(map.Exit.Position, 999)
		end
		local inside = 0
		for player in table.clone(night.alive) do
			local session = api.sessions[player]
			if night.phase == "open" and api.near(session, map.Exit.Position, 9) then
				night.alive[player] = nil
				escaped += 1
				session.profile.wins += 1
				api.pay(session, Config.Pay.escape, "for getting out")
				api.show(session, "escaped")
				put(session, map.Lobby.Spawns)
			else
				inside += 1
			end
		end
		for player in night.out do
			local session = api.sessions[player]
			if session and session.saved then
				session.saved = nil
				Game.products.back(session)
				inside += 1
			end
		end
		if inside == 0 then
			break
		end
	end
	it.mood = "sleep"
	for _, session in api.sessions do
		session.profile.nights += 1
		session.profile.played += 1
		session.fuse = nil
		if session.locker then
			session.locker.Parent:SetAttribute("Full", nil)
			session.locker = nil
		end
		api.pay(session, Config.Pay.try, "for trying")
		put(session, map.Lobby.Spawns)
	end
	night.alive = {}
	api.show(nil, "over", escaped)
	phase("results", Config.Night.results)
	task.wait(Config.Night.results)
end

function Game.start(with: any)
	api = with
	task.spawn(function()
		while true do
			if api.count() == 0 then
				task.wait(1)
				continue
			end
			phase("lobby", Config.Night.ready)
			task.wait(Config.Night.ready)
			if api.count() > 0 then
				oneNight()
			end
		end
	end)
end

return Game
