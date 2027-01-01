--!strict
-- Claim a plot, step on buttons, it earns, collect, build more, start over stronger.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Players = game:GetService("Players")
local Workspace = game:GetService("Workspace")
local Config = require(ReplicatedStorage.Shared.Config)
local Rules = require(ReplicatedStorage.Shared.Rules)

local Game = { acts = {} :: any, products = {} :: any }
local api: any
local plots = Workspace.Map.Plots
local taken: { [Instance]: any } = {}
local items: { [string]: any } = {}
for _, item in Config.Items do
	items[item.id] = item
end

local function earns(profile: any): number
	local each, times = 0, 1 + profile.rebirths * Config.Rebirth.bonus
	for _, item in Config.Items do
		if profile.owned[item.id] then
			each += item.earn or 0
			times *= item.times or 1
		end
	end
	return each * times
end
Game.earns = earns

local function rebirthCost(profile: any): number
	return Config.Rebirth.cost * Config.Rebirth.growth ^ profile.rebirths
end

-- The next things this player can buy, cheapest first. Three at most, so the floor never fills up with buttons.
local function open(profile: any): { any }
	local list = {}
	for _, item in Config.Items do
		if not profile.owned[item.id] and (not item.needs or profile.owned[item.needs]) then
			table.insert(list, item)
		end
	end
	table.sort(list, function(a, b)
		return a.cost < b.cost
	end)
	return { list[1], list[2], list[3] }
end

function Game.view(session: any): any
	local profile = session.profile
	local nextUp = open(profile)[1]
	return { waiting = profile.waiting, earns = earns(profile), next = nextUp and { name = nextUp.name, cost = nextUp.cost }, rebirth = rebirthCost(profile), rebirths = profile.rebirths, done = nextUp == nil }
end

local function build(session: any, id: string, loud: boolean)
	local source = ReplicatedStorage.Pieces:FindFirstChild(id)
	if not source then
		warn(`There's no model called {id} in ReplicatedStorage.Pieces`)
		return
	end
	local copy = source:Clone()
	copy:PivotTo(session.plot.Base.CFrame)
	copy.Parent = session.plot.Built
	if loud then
		api.show(nil, "built", session.plot.Name, id)
	end
end

local buy: (any, any) -> ()
local function buttons(session: any)
	session.plot.Buttons:ClearAllChildren()
	for i, item in open(session.profile) do
		local button = ReplicatedStorage.Pieces.Button:Clone()
		button.Name = item.id
		button.CFrame = CFrame.new(session.plot.Base.CFrame.Position + Vector3.new((i - 2) * 9, 1, 20))
		button:SetAttribute("Label", `{item.name}\n{if item.cost == 0 then "Free" else Rules.short(item.cost)}`)
		button.Touched:Connect(function(hit: BasePart)
			local player = hit.Parent and Players:GetPlayerFromCharacter(hit.Parent :: Model)
			if player == session.player and button.Parent then
				buy(session, item)
			end
		end)
		button.Parent = session.plot.Buttons
	end
end

function buy(session: any, item: any)
	local profile = session.profile
	if profile.owned[item.id] or (item.needs and not profile.owned[item.needs]) then
		return
	end
	if profile.cash < item.cost then
		if os.clock() > (session.nextNo or 0) then
			session.nextNo = os.clock() + 2
			api.toast(session, `{Rules.short(item.cost - profile.cash)} more to go`, "bad")
		end
		return
	end
	profile.cash -= item.cost
	profile.owned[item.id] = true
	build(session, item.id, true)
	buttons(session)
	api.push(session)
end

local function collect(session: any)
	local amount = math.floor(session.profile.waiting)
	if amount > 0 then
		session.profile.waiting -= amount
		api.pay(session, amount)
	end
end

function Game.acts.rebirth(session: any)
	local profile = session.profile
	local cost = rebirthCost(profile)
	if profile.cash < cost or open(profile)[1] then
		return
	end
	profile.rebirths += 1
	profile.cash, profile.waiting, profile.owned = Config.Free, 0, {}
	session.plot.Built:ClearAllChildren()
	buttons(session)
	api.show(session, "rebirth", profile.rebirths)
	api.push(session)
end

function Game.products.hour(session: any)
	session.profile.cash += math.max(math.floor(earns(session.profile) * 3600), 500)
end

function Game.join(session: any): boolean?
	local plot
	for _, one in plots:GetChildren() do
		if not taken[one] then
			plot = one
			break
		end
	end
	if not plot then
		return false
	end
	taken[plot], session.plot = session, plot
	plot:SetAttribute("Owner", session.player.DisplayName)
	local profile = session.profile
	if not next(profile.owned) and profile.cash == 0 and profile.rebirths == 0 then
		profile.cash = Config.Free
	elseif profile.lastSeen > 0 then
		local away = math.clamp(os.time() - profile.lastSeen, 0, Config.Offline.hours * 3600)
		local made = math.floor(earns(profile) * away * Config.Offline.share)
		profile.waiting += made
		if made > 0 then
			task.delay(1, function()
				api.show(session, "away", made)
			end)
		end
	end
	for id in profile.owned do
		if items[id] then
			build(session, id, false)
		end
	end
	buttons(session)
	return true
end

function Game.leave(session: any)
	session.plot.Built:ClearAllChildren()
	session.plot.Buttons:ClearAllChildren()
	session.plot:SetAttribute("Owner", nil)
	taken[session.plot] = nil
end

function Game.spawned(session: any)
	api.move(session, CFrame.new(session.plot.Base.CFrame.Position + Vector3.new(0, 5, 32)))
end

function Game.start(with: any)
	api = with
	for _, plot in plots:GetChildren() do
		plot.Collect.Touched:Connect(function(hit: BasePart)
			local player = hit.Parent and Players:GetPlayerFromCharacter(hit.Parent :: Model)
			local session = taken[plot]
			if session and player == session.player and os.clock() > (session.nextCollect or 0) then
				session.nextCollect = os.clock() + 0.5
				collect(session)
			end
		end)
	end
	task.spawn(function()
		while true do
			local passed = task.wait(1)
			for _, session in api.sessions do
				if not session.leaving then
					session.profile.waiting += earns(session.profile) * passed
					api.push(session)
				end
			end
		end
	end)
end

return Game
