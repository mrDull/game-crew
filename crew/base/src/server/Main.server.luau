--!strict
-- Runs the game. The client asks, this decides.

local MarketplaceService = game:GetService("MarketplaceService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config)
local Rules = require(ReplicatedStorage.Shared.Rules)
local Data = require(script.Parent.Data)
local Funnel = require(script.Parent.Funnel)

local remotes = ReplicatedStorage.Remotes
local critterModels = ReplicatedStorage.Critters
local plotFolder = Workspace.Map.Plots

type Session = {
	player: Player,
	profile: Rules.Profile,
	plot: Model,
	boosts: Rules.Boosts,
	collect: boolean,
	hot: number,
	nextThrow: number,
	nextAct: number,
	nextCollect: number,
	models: { [number]: Model },
	nest: Model?,
	leaving: boolean,
}

local sessions: { [Player]: Session } = {}
local takenPlots: { [Model]: Player } = {}
local random = Random.new()

local function roll(): number
	return random:NextNumber()
end

local function toast(player: Player, text: string, kind: string?)
	remotes.Toast:FireClient(player, text, kind or "info")
end

local function part(session: Session, name: string): BasePart
	return session.plot:FindFirstChild(name) :: BasePart
end

local function folder(session: Session, name: string): Instance
	return session.plot:FindFirstChild(name) :: Instance
end

local function active(attribute: string): boolean
	local ends = Workspace:GetAttribute(attribute)
	return typeof(ends) == "number" and ends > Workspace:GetServerTimeNow()
end

local function luckNow(session: Session): number
	local luck = Rules.baseLuck(session.profile)
	if active("RushEnds") then
		luck *= Config.Rush.luck
	end
	if active("ServerLuckEnds") then
		luck *= Config.ServerLuck.luck
	end
	return luck
end

-- What the client is allowed to know. Receipts stay here.
local function push(session: Session)
	local profile = session.profile
	local stats = session.player:FindFirstChild("leaderstats")
	if stats then
		(stats:FindFirstChild("Best throw") :: IntValue).Value = math.floor(profile.best);
		(stats:FindFirstChild("Rebirths") :: IntValue).Value = profile.rebirths
	end
	remotes.State:FireClient(session.player, {
		cash = profile.cash,
		waiting = profile.waiting,
		income = Rules.income(profile, session.boosts),
		throws = profile.throws,
		best = profile.best,
		power = profile.power,
		luck = profile.luck,
		slots = profile.slots,
		rebirths = profile.rebirths,
		pets = profile.pets,
		seen = profile.seen,
		nestAt = profile.nestAt,
		friends = session.boosts.friends,
		hot = session.hot,
		plot = session.plot.Name,
	})
end

local function showPet(session: Session, slot: number)
	local old = session.models[slot]
	if old then
		old:Destroy()
		session.models[slot] = nil
	end
	local pet = session.profile.pets[slot]
	local spot = folder(session, "Slots"):FindFirstChild(`Slot{slot}`) :: BasePart?
	if not pet or not spot then
		return
	end
	spot.Transparency = 0
	local critter = Rules.critter(pet.id)
	local source = critterModels:FindFirstChild(pet.id) :: Model?
	if not critter or not source then
		warn(`No model called {pet.id} in ReplicatedStorage.Critters`)
		return
	end
	local model = source:Clone()
	model:PivotTo(spot.CFrame * CFrame.new(0, spot.Size.Y / 2, 0))
	model:SetAttribute("Variant", pet.variant)
	model:SetAttribute("Earns", Rules.petEarns(pet) * Rules.rebirthTimes(session.profile))
	model.Parent = folder(session, "Pets")
	session.models[slot] = model
end

local function showPlot(session: Session)
	for slot = 1, Config.StartSlots + Config.Upgrades.slots.max do
		local spot = folder(session, "Slots"):FindFirstChild(`Slot{slot}`) :: BasePart?
		if spot then
			spot.Transparency = if slot <= Rules.space(session.profile) then 0 else 0.75
		end
		showPet(session, slot)
	end
end

local function newHot(session: Session)
	session.hot = random:NextNumber(0.45, 0.9)
end

local function near(session: Session, name: string, studs: number): boolean
	local character = session.player.Character
	if not character then
		return false
	end
	return (character:GetPivot().Position - part(session, name).Position).Magnitude <= studs
end

local function receive(session: Session, pet: Rules.Pet): boolean
	local profile = session.profile
	local isNew = not profile.seen[pet.id]
	local slot = Rules.keep(profile, pet)
	if slot then
		showPet(session, slot)
	else
		profile.waiting += Rules.sellsFor(profile, pet)
	end
	return isNew
end

local function collect(session: Session)
	local amount = math.floor(session.profile.waiting)
	if amount < 1 then
		return
	end
	session.profile.waiting -= amount
	session.profile.cash += amount
	Funnel.reach(session.player, "FirstCollect")
	remotes.Show:FireClient(session.player, "collect", amount)
	push(session)
end

-- The meter runs on the player's screen, so a cheater can always hit perfect. That's worth about 1.5x luck.
-- They can't throw farther than their power, faster than the wait, or choose what they get.
remotes.Throw.OnServerEvent:Connect(function(player: Player, meter: unknown)
	local session = sessions[player]
	if not session or typeof(meter) ~= "number" or meter ~= meter then
		return
	end
	local now = os.clock()
	if now < session.nextThrow or not near(session, "Pad", 45) then
		return
	end
	session.nextThrow = now + Config.Throw.wait - 0.15

	local profile = session.profile
	local power = math.clamp(meter, Config.Throw.low, 1)
	local distance = Rules.distance(profile, power)
	local zone = Rules.zoneAt(distance)
	local hot, perfect = Rules.isHot(power, session.hot), Rules.isPerfect(power)
	local luck = luckNow(session)
		* (if hot then Config.Throw.hotLuck else 1)
		* (if perfect then Config.Throw.perfectLuck else 1)
	local pet = Rules.roll(zone, luck, roll)
	-- The very first throw always feels good.
	if profile.throws == 0 then
		pet = { id = Rules.zoneCritters(1)[2].id, variant = 1 }
	end

	newHot(session)
	remotes.Show:FireAllClients("throw", {
		userId = player.UserId,
		plot = session.plot.Name,
		distance = distance,
		pet = pet,
		hot = hot,
		perfect = perfect,
		record = distance > profile.best and profile.throws > 0,
		nextHot = session.hot,
	})

	task.delay(Config.Throw.flight, function()
		if sessions[player] ~= session or session.leaving then
			return
		end
		profile.throws += 1
		profile.best = math.max(profile.best, distance)
		local isNew = receive(session, pet)
		if isNew then
			remotes.Show:FireClient(player, "new", pet.id)
		end
		if profile.throws == Config.Nest.afterThrows and profile.nestAt == 0 then
			profile.nestAt = os.time() + Config.Nest.first
			toast(player, "Something's in your nest. Check back in 5 minutes.", "good")
		end
		Funnel.reach(player, "FirstThrow")
		if profile.throws >= 10 then
			Funnel.reach(player, "TenThrows")
		end
		if zone >= 2 then
			Funnel.reach(player, "SecondZone")
		end
		push(session)
	end)
end)

local acts: { [string]: (Session, unknown) -> () } = {}

function acts.upgrade(session: Session, which: unknown)
	if typeof(which) ~= "string" then
		return
	end
	if Rules.buy(session.profile, which) then
		Funnel.reach(session.player, "FirstUpgrade")
		remotes.Show:FireClient(session.player, "bought", which)
		if which == "slots" then
			showPlot(session)
		end
		push(session)
	end
end

function acts.rebirth(session: Session)
	if Rules.rebirth(session.profile) then
		Funnel.reach(session.player, "FirstRebirth")
		remotes.Show:FireClient(session.player, "rebirth", session.profile.rebirths)
		showPlot(session)
		push(session)
	end
end

function acts.nest(session: Session)
	local profile = session.profile
	if profile.nestAt == 0 or os.time() < profile.nestAt or not near(session, "Nest", 25) then
		return
	end
	profile.nestAt = os.time() + Config.Nest.again
	local pet = Rules.roll(Rules.zoneAt(profile.best), luckNow(session) * Config.Nest.luck, roll)
	receive(session, pet)
	Funnel.reach(session.player, "FirstNest")
	remotes.Show:FireClient(session.player, "nest", pet)
	push(session)
end

remotes.Act.OnServerEvent:Connect(function(player: Player, name: unknown, argument: unknown)
	local session = sessions[player]
	if not session or typeof(name) ~= "string" or os.clock() < session.nextAct then
		return
	end
	session.nextAct = os.clock() + 0.08
	local act = acts[name]
	if act then
		act(session, argument)
	end
end)

-- Shop

local function owns(player: Player, pass: { id: number }): boolean
	if pass.id == 0 then
		return false
	end
	local ok, result = pcall(function()
		return MarketplaceService:UserOwnsGamePassAsync(player.UserId, pass.id)
	end)
	return ok and result
end

MarketplaceService.PromptGamePassPurchaseFinished:Connect(function(player: Player, passId: number, bought: boolean)
	local session = sessions[player]
	if not session or not bought then
		return
	end
	if passId == Config.Passes.double.id then
		session.boosts.double = true
	elseif passId == Config.Passes.collect.id then
		session.collect = true
	end
	toast(player, "Thanks! It's on.", "good")
	push(session)
end)

local pendingReceipts: { [string]: boolean } = {}

MarketplaceService.ProcessReceipt = function(receipt)
	local notYet = Enum.ProductPurchaseDecision.NotProcessedYet
	local player = Players:GetPlayerByUserId(receipt.PlayerId)
	local session = player and sessions[player]
	-- Roblox asks again later when we say not yet, so nobody loses a purchase.
	if not session or session.leaving or pendingReceipts[receipt.PurchaseId] then
		return notYet
	end
	local profile = session.profile
	if not table.find(profile.receipts, receipt.PurchaseId) then
		if receipt.ProductId == Config.Products.hour.id then
			profile.cash += math.max(math.floor(Rules.income(profile, session.boosts) * 3600), 100)
		elseif receipt.ProductId == Config.Products.luck.id then
			local ends = Workspace:GetAttribute("ServerLuckEnds")
			local from = math.max(if typeof(ends) == "number" then ends else 0, Workspace:GetServerTimeNow())
			Workspace:SetAttribute("ServerLuckEnds", from + Config.ServerLuck.lasts)
			remotes.Toast:FireAllClients(`{session.player.DisplayName} made this server lucky!`, "good")
		else
			warn(`Nobody told the game what product {receipt.ProductId} does`)
			return notYet
		end
		table.insert(profile.receipts, receipt.PurchaseId)
		if #profile.receipts > 100 then
			table.remove(profile.receipts, 1)
		end
		push(session)
	end
	pendingReceipts[receipt.PurchaseId] = true
	local saved = Data.save(session.player.UserId, profile, false)
	pendingReceipts[receipt.PurchaseId] = nil
	return if saved then Enum.ProductPurchaseDecision.PurchaseGranted else notYet
end

-- Players

local function countFriends()
	for player, session in sessions do
		local friends = 0
		for other in sessions do
			if other ~= player then
				local ok, yes = pcall(function()
					return player:IsFriendsWithAsync(other.UserId)
				end)
				if ok and yes then
					friends += 1
				end
			end
		end
		session.boosts.friends = friends
	end
end

local function standOnPlot(session: Session, character: Model)
	local home = part(session, "Home")
	task.wait() -- lets Roblox finish placing them first
	character:PivotTo(home.CFrame * CFrame.new(0, 4, 0))
end

local function claimPlot(player: Player): Model?
	for number = 1, #plotFolder:GetChildren() do
		local plot = plotFolder:FindFirstChild(`Plot{number}`) :: Model?
		if plot and not takenPlots[plot] then
			takenPlots[plot] = player
			return plot
		end
	end
	return nil
end

local function join(player: Player)
	if sessions[player] then
		return
	end
	local plot = claimPlot(player)
	if not plot then
		player:Kick("This server is full. Join again to get a spot.")
		return
	end
	local profile = Data.load(player.UserId)
	if not profile then
		takenPlots[plot] = nil
		player:Kick("Your save didn't load, so we stopped to keep it safe. Try again in a few minutes.")
		return
	end
	if not player:IsDescendantOf(Players) then
		takenPlots[plot] = nil
		Data.save(player.UserId, profile, true)
		return
	end

	local stats = Instance.new("Folder")
	stats.Name = "leaderstats"
	for _, name in { "Best throw", "Rebirths" } do
		local value = Instance.new("IntValue")
		value.Name = name
		value.Parent = stats
	end
	stats.Parent = player

	local session: Session = {
		player = player,
		profile = profile,
		plot = plot,
		boosts = { friends = 0, double = owns(player, Config.Passes.double), luck = 1 },
		collect = owns(player, Config.Passes.collect),
		hot = 0.7,
		nextThrow = 0,
		nextAct = 0,
		nextCollect = 0,
		models = {},
		nest = nil,
		leaving = false,
	}
	sessions[player] = session
	plot:SetAttribute("Owner", player.DisplayName)
	plot:SetAttribute("OwnerId", player.UserId)

	if profile.throws == 0 then
		Funnel.start(player)
	end
	local earned = Rules.whileAway(profile, os.time())
	profile.waiting += earned
	showPlot(session)

	player.CharacterAdded:Connect(function(character)
		standOnPlot(session, character)
	end)
	if player.Character then
		standOnPlot(session, player.Character)
	end
	push(session)
	if earned > 0 then
		remotes.Show:FireClient(player, "away", earned)
	end
	countFriends()
end

local function leave(player: Player)
	local session = sessions[player]
	if not session or session.leaving then
		return
	end
	session.leaving = true
	Data.save(player.UserId, session.profile, true)
	for _, model in session.models do
		model:Destroy()
	end
	session.plot:SetAttribute("Owner", nil)
	session.plot:SetAttribute("OwnerId", nil)
	takenPlots[session.plot] = nil
	sessions[player] = nil
	countFriends()
end

for _, plot in plotFolder:GetChildren() do
	(plot:FindFirstChild("Collect") :: BasePart).Touched:Connect(function(hit: BasePart)
		local player = hit.Parent and Players:GetPlayerFromCharacter(hit.Parent :: Model)
		local session = player and sessions[player]
		if session and session.plot == plot and os.clock() >= session.nextCollect then
			session.nextCollect = os.clock() + 0.5
			collect(session)
		end
	end)
end

Players.PlayerAdded:Connect(join)
Players.PlayerRemoving:Connect(leave)
for _, player in Players:GetPlayers() do
	task.spawn(join, player)
end

game:BindToClose(function()
	local left = 0
	for player in sessions do
		left += 1
		task.spawn(function()
			leave(player)
			left -= 1
		end)
	end
	local started = os.clock()
	while left > 0 and os.clock() - started < 25 do
		task.wait(0.1)
	end
end)

-- Earnings
task.spawn(function()
	while true do
		local passed = task.wait(1)
		for _, session in sessions do
			if session.leaving then
				continue
			end
			session.profile.waiting += Rules.income(session.profile, session.boosts) * passed
			if session.collect then
				local amount = math.floor(session.profile.waiting)
				session.profile.waiting -= amount
				session.profile.cash += amount
			end
			push(session)
		end
	end
end)

-- Autosave
task.spawn(function()
	while true do
		task.wait(90)
		for player, session in table.clone(sessions) do
			if not session.leaving and sessions[player] == session then
				Data.save(player.UserId, session.profile, false)
			end
		end
	end
end)

-- Rush: everyone gets lucky at the same time
task.spawn(function()
	while true do
		task.wait(Config.Rush.every)
		Workspace:SetAttribute("RushEnds", Workspace:GetServerTimeNow() + Config.Rush.lasts)
		remotes.Toast:FireAllClients(`Lucky rush! {Config.Rush.luck}x luck for {Config.Rush.lasts} seconds`, "good")
	end
end)
