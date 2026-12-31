--!strict
-- The player's screen. Shows what the server says and asks for things. It never decides anything.

local ContextActionService = game:GetService("ContextActionService")
local MarketplaceService = game:GetService("MarketplaceService")
local Players = game:GetService("Players")
local PolicyService = game:GetService("PolicyService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"))
local Rules = require(ReplicatedStorage.Shared.Rules)
local Ui = require(script.Parent:WaitForChild("Ui"))
local World = require(script.Parent:WaitForChild("World"))

local me = Players.LocalPlayer
local remotes = ReplicatedStorage:WaitForChild("Remotes")
local critters = ReplicatedStorage:WaitForChild("Critters")
local icons = ReplicatedStorage:WaitForChild("Icons")
local plots = Workspace:WaitForChild("Map"):WaitForChild("Plots")
local Color = Ui.Color
local LEFT = Enum.TextXAlignment.Left

local gui = Ui.make("ScreenGui", { Name = "Game", ResetOnSpawn = false, IgnoreGuiInset = true, ZIndexBehavior = Enum.ZIndexBehavior.Sibling }, me:WaitForChild("PlayerGui"))
local root: Frame = Ui.make("Frame", { Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1 }, gui)

local function icon(name: string): Model?
	return icons:FindFirstChild(name) :: Model?
end

-- A spot stuck to an edge of the screen.
local function dock(ax: number, ay: number, x: number, y: number, w: number, h: number): Frame
	return Ui.make("Frame", { AnchorPoint = Vector2.new(ax, ay), Position = UDim2.new(ax, x, ay, y), Size = UDim2.fromOffset(w, h), BackgroundTransparency = 1 }, root)
end

local state: any = nil
local shownCash = 0

-- Money, bottom left
local money = dock(0, 1, 18, -16, 380, 112)
local cashText = Ui.text(money, "$0", 0, 0, 380, 56, 50, Color.cash, LEFT)
local incomeText = Ui.text(money, "", 0, 54, 380, 28, 22, nil, LEFT)
local friendText = Ui.text(money, "", 0, 82, 380, 26, 19, Color.soft, LEFT)

-- Next goal, top middle
local goal = dock(0.5, 0, 0, 16, 440, 60)
local goalText = Ui.text(goal, "", 0, 0, 440, 26, 20)
local setGoal = Ui.bar(goal, 0, 30, 440, 28, Color.blue)
local luckText = Ui.text(root, "", 0, 0, 440, 34, 26, Color3.fromRGB(255, 214, 60))
luckText.AnchorPoint = Vector2.new(0.5, 0)
luckText.Position = UDim2.new(0.5, 0, 0, 86)

-- Messages
local toastBox = dock(0.5, 0, 0, 132, 620, 44)
local toastText = Ui.text(toastBox, "", 0, 0, 620, 44, 26)
local toastCount = 0
local function toast(text: string, kind: string?)
	toastCount += 1
	local mine = toastCount
	toastText.Text = text
	toastText.TextColor3 = if kind == "good" then Color.cash elseif kind == "bad" then Color.warn else Color.white
	Ui.pop(toastBox)
	task.delay(3.5, function()
		if toastCount == mine then
			toastText.Text = ""
		end
	end)
end

local function act(name: string, argument: any?)
	remotes.Act:FireServer(name, argument)
end

-- Upgrades
local upgrades = Ui.panel(root, "Upgrades", Color.green, 620, 420)
local rows: { [string]: () -> () } = {}
for index, which in { "power", "luck", "slots" } do
	local info = (Config.Upgrades :: any)[which]
	local card = Ui.frame(upgrades.body, 0, (index - 1) * 110, 584, 100, Color.card)
	Ui.stroke(card, 3)
	Ui.picture(card, icon(which), 8, 8, 84, 84)
	local name = Ui.text(card, "", 104, 10, 270, 32, 26, nil, LEFT)
	Ui.text(card, info.about, 104, 40, 270, 22, 16, Color.soft, LEFT)
	local change = Ui.text(card, "", 104, 62, 270, 28, 21, Color.cash, LEFT)
	local buy = Ui.button(card, "", 388, 20, 180, 60, Color.green, function()
		local cost = state and Rules.cost(state, which)
		if cost and state.cash < cost then
			toast(`You need ${Rules.short(cost - state.cash)} more`, "bad")
			Ui.sound("Nope")
			return
		end
		act("upgrade", which)
	end)
	rows[which] = function()
		local level = Rules.level(state, which)
		name.Text = `{info.name} {level + 1}`
		local after = table.clone(state)
		after[which] += 1
		if which == "power" then
			change.Text = `{Rules.short(Rules.farthest(state))} {Config.Words.unit} > {Rules.short(Rules.farthest(after))} {Config.Words.unit}`
		elseif which == "luck" then
			change.Text = string.format("%.2fx > %.2fx", Rules.baseLuck(state), Rules.baseLuck(after))
		else
			change.Text = `{Rules.space(state)} > {Rules.space(after)}`
		end
		local cost = Rules.cost(state, which)
		if cost then
			buy.set(`${Rules.short(cost)}`, if state.cash >= cost then Color.green else Color.grey)
		else
			change.Text = ""
			buy.set("Max", Color.grey)
		end
	end
end

-- Rebirth
local rebirth = Ui.panel(root, "Rebirth", Color.blue, 620, 430)
local sides = {}
for side, x in { 40, 384 } do
	local title = Ui.text(rebirth.body, "", x, 0, 160, 30, 23)
	local card = Ui.frame(rebirth.body, x, 34, 160, 150, Color.card)
	Ui.stroke(card, 3)
	Ui.picture(card, icon("cash"), 30, 6, 100, 100)
	sides[side] = { title = title, times = Ui.text(card, "", 0, 108, 160, 34, 24, Color.cash) }
end
Ui.picture(rebirth.body, icon("arrow"), 232, 52, 120, 110)
Ui.text(rebirth.body, "Your cash, Power and Luck start over. You keep every critter.", 0, 194, 584, 26, 18, Color3.fromRGB(255, 176, 92))
local setRebirth = Ui.bar(rebirth.body, 0, 228, 584, 36, Color.green)
local rebirthButton = Ui.button(rebirth.body, "Rebirth", 172, 278, 240, 62, Color.grey, function()
	if state and state.cash >= Rules.rebirthCost(state) then
		act("rebirth")
	else
		Ui.sound("Nope")
		toast("Not enough cash yet", "bad")
	end
end)

-- Index
local index = Ui.panel(root, "Index", Color.pink, 760, 490)
local indexText = Ui.text(index.body, "", 0, 0, 724, 26, 19, Color.soft, LEFT)
local list: ScrollingFrame = Ui.make("ScrollingFrame", {
	Position = UDim2.fromOffset(0, 32),
	Size = UDim2.fromOffset(724, 366),
	CanvasSize = UDim2.fromOffset(0, #Config.Zones * 172),
	BackgroundTransparency = 1,
	BorderSizePixel = 0,
	ScrollBarThickness = 10,
	ScrollBarImageColor3 = Color.soft,
}, index.body)
local drawnSeen = ""
local function drawIndex()
	local count, key = 0, ""
	for _, critter in Config.Critters do
		if state.seen[critter.id] then
			count += 1
			key ..= critter.id
		end
	end
	indexText.Text = `{count} of {#Config.Critters} found. Finish a zone for +{math.floor(Config.SetBonus * 100)}% earnings, forever.`
	if key == drawnSeen and #list:GetChildren() > 0 then
		return
	end
	drawnSeen = key
	list:ClearAllChildren()
	local odds = Rules.odds(1)
	for number, zone in Config.Zones do
		local y = (number - 1) * 172
		Ui.text(list, zone.name, 4, y, 300, 28, 22, nil, LEFT)
		for _, critter in Rules.zoneCritters(number) do
			local found = state.seen[critter.id] == true
			local tier = Config.Tiers[critter.tier]
			local card = Ui.frame(list, (critter.tier - 1) * 140 + 4, y + 32, 130, 128, Color.card)
			Ui.stroke(card, 3, if found then tier.color else Color.ink)
			Ui.picture(card, critters:FindFirstChild(critter.id) :: Model?, 20, 2, 90, 84, not found)
			Ui.text(card, if found then critter.name else "?", 2, 84, 126, 22, 15)
			-- Real chances, before any luck. Players should always be able to see these.
			Ui.text(card, `{tier.name} {string.format("%.1f", odds[critter.tier] * 100)}%`, 2, 104, 126, 20, 12, tier.color)
		end
	end
end

-- Shop
local shop = Ui.panel(root, "Shop", Color.orange, 620, 420)
local shopNote = Ui.text(shop.body, "", 20, 120, 544, 90, 22, Color.soft)
local shopDrawn = false
local function drawShop()
	if shopDrawn then
		return
	end
	shopDrawn = true
	shopNote.Text = "Loading"
	-- Some players aren't allowed to buy anything that changes random results.
	local ok, policy = pcall(function()
		return PolicyService:GetPolicyInfoForPlayerAsync(me)
	end)
	local noRandom = not ok or policy.ArePaidRandomItemsRestricted == true
	local items: { { info: any, kind: Enum.InfoType, icon: string } } = {}
	for _, pass in { Config.Passes.double, Config.Passes.collect } do
		if pass.id ~= 0 then
			table.insert(items, { info = pass, kind = Enum.InfoType.GamePass, icon = "cash" })
		end
	end
	for _, product in { Config.Products.hour, Config.Products.luck } do
		if product.id ~= 0 and not (product.random and noRandom) then
			table.insert(items, { info = product, kind = Enum.InfoType.Product, icon = if product.random then "luck" else "cash" })
		end
	end
	local y = 0
	for _, item in items do
		local found, details = pcall(function()
			return MarketplaceService:GetProductInfoAsync(item.info.id, item.kind)
		end)
		if not found or not details.PriceInRobux then
			continue
		end
		local card = Ui.frame(shop.body, 0, y, 584, 76, Color.card)
		Ui.stroke(card, 3)
		Ui.picture(card, icon(item.icon), 6, 4, 68, 68)
		Ui.text(card, item.info.name, 84, 8, 320, 30, 23, nil, LEFT)
		Ui.text(card, item.info.about, 84, 36, 320, 36, 14, Color.soft, LEFT)
		Ui.button(card, `{details.PriceInRobux} Robux`, 418, 12, 150, 50, Color.green, function()
			if item.kind == Enum.InfoType.GamePass then
				MarketplaceService:PromptGamePassPurchase(me, item.info.id)
			else
				MarketplaceService:PromptProductPurchase(me, item.info.id)
			end
		end)
		y += 84
	end
	shopNote.Text = if y > 0 then "" elseif RunService:IsStudio() then "Nothing for sale yet. Make passes on the Creator Dashboard and put their ids in Config." else "Nothing for sale right now."
end

-- Buttons, left side
local side = dock(0, 0.5, 18, -40, 208, 208)
local dots: { [string]: Frame } = {}
for number, item in
	{
		{ name = "Upgrades", icon = "power", colors = Color.green, open = upgrades },
		{ name = "Index", icon = "index", colors = Color.pink, open = index },
		{ name = "Shop", icon = "shop", colors = Color.orange, open = shop },
		{ name = "Rebirth", icon = "arrow", colors = Color.blue, open = rebirth },
	}
do
	local x, y = (number - 1) % 2 * 106, (number - 1) // 2 * 106
	local button = Ui.button(side, item.name, x, y, 98, 98, item.colors, function()
		if item.open.isOpen() then
			item.open.close()
			return
		end
		item.open.open()
		if item.name == "Shop" then
			drawShop()
		elseif item.name == "Index" and state then
			drawIndex()
		end
	end)
	button.label.Position = UDim2.fromOffset(0, 66)
	button.label.Size = UDim2.fromOffset(98, 26)
	button.label.TextSize = 17
	button.label.ZIndex = 3
	Ui.picture(button.item, icon(item.icon), 14, 2, 70, 68)
	local dot = Ui.frame(button.item, 76, -10, 30, 30, Color.red[1])
	Ui.stroke(dot, 3)
	Ui.text(dot, "!", 0, 0, 30, 30, 22)
	dot.Visible = false
	dots[item.name] = dot
end

-- The meter and the big button
local controls = dock(0.5, 1, 0, -20, 460, 150)
local meterBack = Ui.frame(controls, 0, 20, 460, 38, Color.white)
Ui.make("UIGradient", { Color = ColorSequence.new({
	ColorSequenceKeypoint.new(0, Color3.fromRGB(236, 74, 66)),
	ColorSequenceKeypoint.new(0.55, Color3.fromRGB(255, 176, 56)),
	ColorSequenceKeypoint.new(1, Color3.fromRGB(92, 206, 70)),
}) }, meterBack)
Ui.stroke(meterBack, 4)
local hotMark = Ui.frame(meterBack, 0, 0, 60, 38, Color3.fromRGB(255, 240, 120))
Ui.stroke(hotMark, 3)
Ui.text(hotMark, `{Config.Throw.hotLuck}x`, -10, 0, 80, 38, 20)
local needle = Ui.frame(meterBack, -5, -10, 10, 58, Color.white)
Ui.stroke(needle, 3)
needle.ZIndex = 4
local distanceText = Ui.text(controls, "", 0, -16, 460, 30, 24)

local function toMeter(value: number): number
	return (value - Config.Throw.low) / (1 - Config.Throw.low)
end

local holding: number? = nil
local waitUntil = 0
local throwing = false

local function myPlot(): Instance?
	return state and plots:FindFirstChild(state.plot)
end

local function showHot(hot: number)
	local half = Config.Throw.hotSize / (1 - Config.Throw.low)
	hotMark.Position = UDim2.fromScale(toMeter(hot) - half, 0)
	hotMark.Size = UDim2.new(half * 2, 0, 1, 0)
	local plot = myPlot()
	if plot then
		World.showHot(plot, Rules.distance(state, hot))
	end
end

local fling: Ui.Button
local function press()
	if not state or holding or throwing or os.clock() < waitUntil then
		return
	end
	local plot, character = myPlot(), me.Character
	local pad = plot and plot:FindFirstChild("Pad") :: BasePart?
	if not pad or not character or (character:GetPivot().Position - pad.Position).Magnitude > 45 then
		toast("Go back to your spot to throw")
		return
	end
	holding = os.clock()
	Ui.sound("Charge")
end

local function release()
	local started = holding
	if not started then
		return
	end
	holding = nil
	local meter = Rules.meter(os.clock() - started)
	waitUntil = os.clock() + Config.Throw.wait
	throwing = true
	task.delay(Config.Throw.wait, function()
		throwing = false
	end)
	remotes.Throw:FireServer(meter)
	Ui.sound("Fling", 0.8 + meter * 0.4)
	World.punch(if Rules.isPerfect(meter) then 12 else 6)
end

fling = Ui.button(controls, Config.Words.throw, 110, 70, 240, 76, Color.orange, function() end)
fling.label.TextSize = 40
fling.item.InputBegan:Connect(function(input)
	if input.UserInputType == Enum.UserInputType.MouseButton1 or input.UserInputType == Enum.UserInputType.Touch then
		press()
		-- Letting go anywhere counts, so a thumb that slides off still throws.
		local connection: RBXScriptConnection
		connection = input.Changed:Connect(function()
			if input.UserInputState == Enum.UserInputState.End then
				connection:Disconnect()
				release()
			end
		end)
	end
end)
ContextActionService:BindAction("Fling", function(_, inputState)
	if inputState == Enum.UserInputState.Begin then
		press()
	elseif inputState == Enum.UserInputState.End or inputState == Enum.UserInputState.Cancel then
		release()
	end
	return Enum.ContextActionResult.Sink
end, false, Enum.KeyCode.F, Enum.KeyCode.ButtonR2)

-- What you caught
local catch = dock(0.5, 1, 0, -186, 380, 104)
catch.Visible = false
local catchCount = 0
local function showCatch(pet: Rules.Pet, title: string)
	local critter = Rules.critter(pet.id)
	if not critter then
		return
	end
	catchCount += 1
	local mine = catchCount
	local tier = Config.Tiers[critter.tier]
	catch:ClearAllChildren()
	local card = Ui.frame(catch, 0, 0, 380, 104, Color.card)
	Ui.stroke(card, 4, tier.color)
	Ui.picture(card, critters:FindFirstChild(critter.id) :: Model?, 6, 4, 96, 96)
	Ui.text(card, title, 112, 8, 260, 24, 17, Color.soft, LEFT)
	Ui.text(card, `{Config.Variants[pet.variant].name} {critter.name}`, 112, 30, 260, 36, 28, nil, LEFT)
	Ui.text(card, tier.name, 112, 68, 120, 26, 19, tier.color, LEFT)
	Ui.text(card, `${Rules.short(Rules.petEarns(pet) * (if state then Rules.rebirthTimes(state) else 1))}/s`, 232, 68, 136, 26, 21, Color.cash, LEFT)
	catch.Visible = true
	Ui.pop(catch, 0.6)
	Ui.sound(if critter.tier >= 3 then "Rare" else "Catch", 1 + critter.tier * 0.06)
	if critter.tier >= 4 then
		World.punch(18)
	end
	task.delay(2.4, function()
		if catchCount == mine then
			catch.Visible = false
		end
	end)
end

local shows: { [string]: (any) -> () } = {}

function shows.throw(data)
	local mine = data.userId == me.UserId
	World.throw(data, function()
		local critter = Rules.critter(data.pet.id)
		if mine then
			distanceText.Text = `{Rules.short(data.distance)} {Config.Words.unit}`
			showCatch(data.pet, if data.hot then `Hot spot! {Config.Throw.hotLuck}x luck` elseif data.perfect then "Perfect!" elseif data.record then "New record!" else "You found")
			showHot(data.nextHot)
		elseif critter and critter.tier >= 4 then
			local who = Players:GetPlayerByUserId(data.userId)
			toast(`{if who then who.DisplayName else "Someone"} found {critter.name}!`)
		end
	end)
end

function shows.new(id)
	local critter = Rules.critter(id)
	if critter then
		toast(`New! {critter.name}`, "good")
	end
end

function shows.collect(amount)
	Ui.sound("Cash")
	Ui.pop(money, 1.12)
	toast(`+${Rules.short(amount)}`, "good")
	local character = me.Character
	if character then
		World.burst(character:GetPivot().Position, Color.cash, 24)
	end
end

function shows.bought()
	Ui.sound("Rare")
end

function shows.rebirth(count)
	rebirth.close()
	World.punch(26)
	Ui.sound("Rare", 0.8)
	toast(`Rebirth {count}! Everything earns {1 + count * Config.Rebirth.bonus}x now`, "good")
end

function shows.nest(pet)
	showCatch(pet, "From your nest")
end

function shows.away(amount)
	toast(`Your {Config.Words.things} made ${Rules.short(amount)} while you were gone`, "good")
end

remotes.Show.OnClientEvent:Connect(function(name: string, data: any)
	local show = shows[name]
	if show then
		show(data)
	end
end)
remotes.Toast.OnClientEvent:Connect(toast)

local wasPlot = false
remotes.State.OnClientEvent:Connect(function(new: any)
	state = new
	if not wasPlot then
		wasPlot = true
		local plot = myPlot()
		if plot then
			World.setHome(plot, function()
				act("nest")
			end)
		end
		showHot(state.hot)
	end

	incomeText.Text = `${Rules.short(state.income)} a second`
	friendText.Text = `Friend boost +{math.floor(math.min(state.friends, 3) * Config.FriendBonus * 100)}%`

	local zone = Rules.zoneAt(state.best)
	local next = Config.Zones[zone + 1]
	if next then
		goalText.Text = `Next: {next.name}`
		setGoal(state.best / next.from, `{Rules.short(state.best)} / {Rules.short(next.from)} {Config.Words.unit}`)
	else
		goalText.Text = "Best fling"
		setGoal(1, `{Rules.short(state.best)} {Config.Words.unit}`)
	end

	local canBuy = false
	for which, draw in rows do
		draw()
		local cost = Rules.cost(state, which)
		canBuy = canBuy or (cost ~= nil and state.cash >= cost)
	end
	dots.Upgrades.Visible = canBuy
	local cost = Rules.rebirthCost(state)
	dots.Rebirth.Visible = state.cash >= cost
	sides[1].title.Text = `Rebirth {state.rebirths}`
	sides[2].title.Text = `Rebirth {state.rebirths + 1}`
	sides[1].times.Text = `{1 + state.rebirths * Config.Rebirth.bonus}x cash`
	sides[2].times.Text = `{1 + (state.rebirths + 1) * Config.Rebirth.bonus}x cash`
	setRebirth(state.cash / cost, `${Rules.short(state.cash)} / ${Rules.short(cost)}`)
	rebirthButton.set("Rebirth", if state.cash >= cost then Color.green else Color.grey)
	if index.isOpen() then
		drawIndex()
	end

	-- One hint at a time, and only until they've done it once.
	if state.throws == 0 then
		distanceText.Text = "Hold, then let go on the yellow"
	elseif state.power == 0 and state.rebirths == 0 then
		World.point(state.cash < (Rules.cost(state, "power") or 0) and state.waiting >= 5)
		if canBuy then
			distanceText.Text = "You can buy an upgrade!"
		end
	else
		World.point(false)
	end
end)

RunService.RenderStepped:Connect(function(passed)
	local value = if holding then Rules.meter(os.clock() - holding) else Config.Throw.low
	needle.Position = UDim2.new(toMeter(value), -5, 0, -10)
	controls.Visible = not Ui.anyOpen()
	if not state then
		return
	end
	-- The number rolls up to the real one instead of jumping.
	shownCash += (state.cash - shownCash) * math.min(passed * 10, 1)
	if math.abs(state.cash - shownCash) < 1 then
		shownCash = state.cash
	end
	cashText.Text = `${Rules.short(shownCash)}`
	World.home(state.waiting, state.nestAt)

	local left = 0
	for _, name in { "RushEnds", "ServerLuckEnds" } do
		local ends = Workspace:GetAttribute(name)
		if typeof(ends) == "number" then
			left = math.max(left, ends - Workspace:GetServerTimeNow())
		end
	end
	luckText.Text = if left > 0 then string.format("Lucky server %d:%02d", left // 60, left % 60) else ""
end)

-- A slow pulse until they've thrown once.
task.spawn(function()
	while not state or state.throws == 0 do
		TweenService:Create(fling.item, TweenInfo.new(0.5, Enum.EasingStyle.Sine), { Rotation = 2 }):Play()
		task.wait(0.5)
		TweenService:Create(fling.item, TweenInfo.new(0.5, Enum.EasingStyle.Sine), { Rotation = -2 }):Play()
		task.wait(0.5)
	end
	fling.item.Rotation = 0
end)

Ui.fit(root)
