--!strict
-- One team, one run: parts in order, shared lives, harder with more people. Add a kind of part by adding a goal to GOALS.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")
local Config = require(ReplicatedStorage.Shared.Config)

local Game = { acts = {} :: any, products = {} :: any }
local api: any
local zones = Workspace.Map.Zones
local run = { part = 0, lives = Config.Lives, ends = 0, progress = 0, need = 1, going = false, enemies = {} :: any }

function Game.view(session: any): any
	local part = Config.Parts[run.part]
	return { part = run.part, parts = #Config.Parts, name = part and part.name, lives = run.lives, ends = run.ends, progress = run.progress, need = run.need, going = run.going, carrying = session.carrying ~= nil }
end

local function team(): { any }
	local list = {}
	for _, session in api.sessions do
		if not session.leaving then
			table.insert(list, session)
		end
	end
	return list
end

local function zone(): any
	return zones:FindFirstChild(Config.Parts[run.part].zone)
end

local function gather(session: any)
	local spot = zone().Start.Position
	local i = table.find(team(), session) or 1
	api.move(session, CFrame.new(spot + Vector3.new((i % 4 - 1.5) * 4, 4, (i // 4) * 4)))
end

-- Each goal sets up, then gets asked every 0.2 seconds. It says "won", "lost" or nothing yet.
local GOALS: { [string]: any } = {}

GOALS.hold = {
	start = function(part: any, people: number)
		local plates = zone().Plates:GetChildren()
		run.need = math.clamp(people, 1, #plates) -- alone you need one, with friends everybody has a job
		run.held = 0
	end,
	step = function(part: any, passed: number): string?
		local pressed = 0
		for _, plate in zone().Plates:GetChildren() do
			local on = false
			for _, session in team() do
				if api.near(session, plate.Position, 6) then
					on = true
				end
			end
			plate.Color = if on then Color3.fromRGB(120, 214, 140) else Color3.fromRGB(210, 90, 80)
			pressed += if on then 1 else 0
		end
		run.progress = math.min(pressed, run.need)
		run.held = if pressed >= run.need then run.held + passed else 0
		return if run.held >= part.hold then "won" else nil
	end,
}

GOALS.carry = {
	start = function(part: any, people: number)
		run.need = math.min(part.each * people, #zone().Spots:GetChildren())
		for i = 1, run.need do
			local box = ReplicatedStorage.Pieces.Box:Clone()
			box.CFrame = CFrame.new(zone().Spots:GetChildren()[i].Position + Vector3.new(0, 1.5, 0))
			box.Parent = zone().Live
		end
	end,
	step = function(): string?
		for _, session in team() do
			local box = session.carrying
			if box and api.near(session, zone().Truck.Position, 12) then
				session.carrying = nil
				box:Destroy()
				run.progress += 1
				api.show(nil, "delivered", session.player.DisplayName)
			elseif box then
				local at = api.at(session)
				if at then
					box.CFrame = CFrame.new(at + Vector3.new(0, 4, 0))
				end
			end
		end
		return if run.progress >= run.need then "won" else nil
	end,
}

GOALS.defend = {
	start = function(part: any)
		run.fire, run.nextEnemy, run.need = part.health, 0, part.health
		run.progress = part.health
	end,
	step = function(part: any, passed: number, left: number): string?
		run.nextEnemy -= passed
		if run.nextEnemy <= 0 and left > 4 then
			run.nextEnemy = part.every / math.max(#team(), 1) ^ 0.7
			local from = zone().From:GetChildren()
			local enemy = ReplicatedStorage.Pieces.Enemy:Clone()
			enemy.CFrame = CFrame.new(from[#run.enemies % #from + 1].Position + Vector3.new(0, 2, 0))
			enemy:SetAttribute("Health", Config.Enemy.health)
			enemy.Parent = zone().Live
			table.insert(run.enemies, enemy)
		end
		local goal = zone().Fire.Position
		for i = #run.enemies, 1, -1 do
			local enemy = run.enemies[i]
			local way = (goal - enemy.Position) * Vector3.new(1, 0, 1)
			if not enemy.Parent then
				table.remove(run.enemies, i)
			elseif way.Magnitude < 5 then
				run.fire -= Config.Enemy.hurts
				table.remove(run.enemies, i)
				enemy:Destroy()
				api.show(nil, "hurt")
			else
				enemy.CFrame = CFrame.new(enemy.Position + way.Unit * Config.Enemy.speed * passed)
			end
		end
		run.progress = math.max(run.fire, 0)
		if run.fire <= 0 then
			return "lost"
		end
		return if left <= 0 then "won" else nil
	end,
}

function Game.acts.pick(session: any)
	local part = Config.Parts[run.part]
	if not run.going or not part or part.goal ~= "carry" or session.carrying then
		return
	end
	for _, box in zone().Live:GetChildren() do
		if not box:GetAttribute("Held") and api.near(session, box.Position, 10) then
			box:SetAttribute("Held", true)
			session.carrying = box
			api.push(session)
			return
		end
	end
end

local function putDown(session: any)
	local box = session.carrying
	if box then
		session.carrying = nil
		if box.Parent then
			box:SetAttribute("Held", nil)
			box.CFrame = CFrame.new(Vector3.new(box.Position.X, zone().Start.Position.Y + 1.5, box.Position.Z))
		end
	end
end
Game.acts.drop = function(session: any)
	putDown(session)
	api.push(session)
end

function Game.acts.swing(session: any)
	local now = os.clock()
	if now < (session.nextSwing or 0) then
		return
	end
	session.nextSwing = now + Config.Swing.wait
	for _, enemy in table.clone(run.enemies) do
		if enemy.Parent and api.near(session, enemy.Position, Config.Swing.reach) then
			local left = (enemy:GetAttribute("Health") or 0) - Config.Swing.damage
			enemy:SetAttribute("Health", left)
			api.show(nil, "hit", enemy.Position, left <= 0)
			if left <= 0 then
				enemy:Destroy()
			end
		end
	end
end

function Game.products.lives(session: any)
	run.lives += 1
	api.toast(nil, `{session.player.DisplayName} gave everyone another chance!`, "good")
	api.pushAll()
end

local function clean()
	for _, session in api.sessions do
		session.carrying = nil
	end
	for _, enemy in run.enemies do
		enemy:Destroy()
	end
	run.enemies = {}
	if run.part > 0 then
		local live = zone():FindFirstChild("Live")
		if live then
			live:ClearAllChildren()
		end
	end
end

local function playPart(): string
	local part = Config.Parts[run.part]
	local goal = GOALS[part.goal]
	run.progress, run.need, run.going = 0, 1, true
	for _, session in team() do
		gather(session)
	end
	goal.start(part, math.max(#team(), 1))
	run.ends = Workspace:GetServerTimeNow() + part.seconds
	api.pushAll()
	local ends, told = os.clock() + part.seconds, 0
	local result
	while not result do
		local passed = task.wait(0.2)
		if #team() == 0 then
			result = "empty"
		else
			result = goal.step(part, passed, ends - os.clock())
			if not result and os.clock() >= ends then
				result = "lost"
			end
		end
		if os.clock() > told then
			told = os.clock() + 0.5
			api.pushAll()
		end
	end
	run.going = false
	clean()
	return result
end

function Game.join(session: any) end
function Game.leave(session: any)
	putDown(session)
end
function Game.spawned(session: any)
	putDown(session)
	if run.part > 0 then
		gather(session)
	end
end

function Game.start(with: any)
	api = with
	task.spawn(function()
		while true do
			if api.count() == 0 then
				task.wait(1)
				continue
			end
			run.part, run.lives = 1, Config.Lives
			while run.part <= #Config.Parts and run.lives > 0 and api.count() > 0 do
				local result = playPart()
				local part = Config.Parts[run.part]
				if result == "won" then
					for _, session in team() do
						session.profile.furthest = math.max(session.profile.furthest, run.part)
						api.pay(session, part.pay, `for {string.lower(part.name)}`)
					end
					if run.part == #Config.Parts then
						for _, session in team() do
							session.profile.wins += 1
							api.push(session)
						end
						api.show(nil, "finished")
						run.part += 1
						break
					end
					run.part += 1
				elseif result == "lost" then
					run.lives -= 1
					api.show(nil, "lost", run.lives)
				end
				task.wait(Config.Break)
			end
			if run.lives <= 0 then
				api.show(nil, "over", run.part)
			end
			for _, session in team() do
				session.profile.played += 1
			end
			run.part = math.min(run.part, #Config.Parts)
			task.wait(Config.Break)
		end
	end)
end

return Game
