local Config, Rules = ...
local game_, script_ = game, nil
local remotes = services.ReplicatedStorage.Remotes
local function check(ok, what)
	print((if ok then "ok    " else "FAIL  ") .. what)
	if not ok then failed = true end
end
local function boot(jobId)
	game.JobId = jobId
	Players.PlayerAdded, Players.PlayerRemoving = Signal.new(), Signal.new()
	remotes.Throw.OnServerEvent, remotes.Act.OnServerEvent = Signal.new(), Signal.new()
	local Data = make_Data({}, function() return Rules end, game, task, os)
	local Funnel = make_Funnel({}, nil, game)
	local parts = { Config = Config, Rules = Rules, Data = Data, Funnel = Funnel }
	local fakeScript = { Parent = { Data = "Data", Funnel = "Funnel" } }
	run(function()
		make_Main(fakeScript, function(which) return parts[if type(which) == "string" then which else which.Name] end, game, task, os, Instance)
	end)
	return Data
end
local function state(player) return remotes.State.data.sent[player.UserId][1] end
local function stand(player, name)
	local plot = services.Workspace.Map.Plots:FindFirstChild(state(player).plot)
	player.Character:PivotTo(CFrame.new(plot:FindFirstChild(name).Position + Vector3.new(0, 4, 0)))
	return plot
end

local Data = boot("server-a")
local ann = person(1, "Ann")
Players.PlayerAdded:Fire(ann)
advance(2)
check(state(ann).cash == 0 and state(ann).plot == "Plot1", "new player gets a plot and an empty save")

stand(ann, "Pad")
remotes.Throw.OnServerEvent:Fire(ann, 1)
remotes.Throw.OnServerEvent:Fire(ann, 1)
advance(2)
check(state(ann).throws == 1, "two throws at once only count as one")
check(#state(ann).pets == 1 and Rules.critter(state(ann).pets[1].id).tier == 2, "first throw is never the worst critter")
for _, bad in { 1 / 0, -5, 0 / 0, "x", 99 } do
	remotes.Throw.OnServerEvent:Fire(ann, bad)
	advance(2.2)
end
check(state(ann).best <= Config.Throw.base, "cheated numbers can't throw past your power")
stand(ann, "Pad"); ann.Character:PivotTo(CFrame.new(900, 0, 900))
local before = state(ann).throws
remotes.Throw.OnServerEvent:Fire(ann, 1)
advance(2)
check(state(ann).throws == before, "can't throw from across the map")

local plot = stand(ann, "Collect")
local foot = Instance.new("Part"); foot.Parent = ann.Character
local due = state(ann).waiting
plot.Collect.Touched:Fire(foot)
advance(0.2)
check(due > 1 and state(ann).cash >= math.floor(due), "walking on the pad pays you")
remotes.Act.OnServerEvent:Fire(ann, "upgrade", "money"); remotes.Act.OnServerEvent:Fire(ann, "nonsense"); advance(0.2)
remotes.Act.OnServerEvent:Fire(ann, "rebirth"); advance(0.2)
check(state(ann).rebirths == 0, "can't rebirth without the cash")

-- Buying with Robux
Config.Products.hour.id = 55
local market = services.MarketplaceService
local bill = { PlayerId = 1, PurchaseId = "p1", ProductId = 55 }
local was, answers = state(ann).cash, {}
run(function() answers[1] = market.ProcessReceipt(bill) end)
advance(1)
local paid = state(ann).cash
run(function() answers[2] = market.ProcessReceipt(bill) end)
advance(1)
check(paid > was and answers[1] == Enum.ProductPurchaseDecision.PurchaseGranted, "a purchase pays out and is confirmed")
check(state(ann).cash == paid and answers[2] == answers[1], "the same purchase never pays twice")
storeFails = 99
run(function() answers[3] = market.ProcessReceipt({ PlayerId = 1, PurchaseId = "p2", ProductId = 55 }) end)
advance(0.01)
storeFails = 0
advance(8)

-- Upgrade, two players, leaving and coming back
local cash = state(ann).cash
remotes.Act.OnServerEvent:Fire(ann, "upgrade", "power"); advance(0.2)
check(state(ann).power == 1 and state(ann).cash == cash - 30, "upgrades cost what they say")
local bob = person(2, "Bob")
Players.PlayerAdded:Fire(bob)
advance(2)
check(state(bob).plot == "Plot2" and state(ann).friends == 1, "second player gets their own plot and friends count")
local left = state(ann)
gone(ann)
advance(2)
check(store["1"].lock == nil and math.abs(store["1"].data.cash - left.cash) < 1, "leaving saves and unlocks")
check(services.Workspace.Map.Plots.Plot1:GetAttribute("Owner") == nil and #services.Workspace.Map.Plots.Plot1.Pets:GetChildren() == 0, "their plot is cleared")
advance(3600)
local ann2 = person(1, "Ann")
Players.PlayerAdded:Fire(ann2)
advance(2)
check(#state(ann2).pets == #left.pets and state(ann2).power == 1, "coming back keeps everything")
local hour = Rules.income(left, { friends = 0, double = false, luck = 1 }) * 3600 * Config.Offline.share
check(math.abs(state(ann2).waiting / hour - 1) < 0.05, "an hour away pays half an hour")

-- The nest
stand(ann2, "Pad")
while state(ann2).nestAt == 0 do remotes.Throw.OnServerEvent:Fire(ann2, 1) advance(2.2) end
stand(ann2, "Nest")
local at = state(ann2).nestAt
remotes.Act.OnServerEvent:Fire(ann2, "nest"); advance(0.2)
check(state(ann2).nestAt == at, "the nest can't be opened early")
advance(at - os.time() + 1)
remotes.Act.OnServerEvent:Fire(ann2, "nest"); advance(0.2)
check(state(ann2).nestAt > at, "the nest opens on time and starts again")

-- Another server tries to load the same player
store["9"] = { data = Rules.newProfile(), lock = { server = "server-b", at = os.time() } }
store["9"].data.cash = 777
local eve = person(9, "Eve")
Players.PlayerAdded:Fire(eve)
advance(40)
check(eve.data.kicked ~= nil and store["9"].data.cash == 777, "a save open on another server isn't touched")
store["9"].lock.at = os.time() - 400
gone(eve)
local eve2 = person(9, "Eve")
Players.PlayerAdded:Fire(eve2)
advance(2)
check(state(eve2).cash == 777, "a crashed server lets go after 5 minutes")

saves = 0
run(closing)
advance(5)
check(store["1"].lock == nil and store["2"].lock == nil and store["9"].lock == nil, "shutting down saves everyone")
if #problems > 0 then
	print("FAIL  errors while running:")
	for i = 1, math.min(#problems, 5) do print(problems[i]) end
elseif not failed then
	print("ALL OK")
end
