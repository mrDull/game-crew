--!strict
-- Players, saving and the shop. What makes this game itself is in Game.luau.
local MarketplaceService = game:GetService("MarketplaceService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local Data = require(script.Parent.Data)
local Game = require(script.Parent.Game) :: any
local remotes = ReplicatedStorage.Remotes

local sessions: { [Player]: any } = {}
local api = { sessions = sessions }

function api.push(session: any)
	local stats = session.player:FindFirstChild("leaderstats")
	for _, name in Config.Stats do
		local value = stats and stats:FindFirstChild(name.show)
		if value then
			value.Value = math.floor(session.profile[name.key] or 0)
		end
	end
	local view = if Game.view then Game.view(session) else {}
	view.cash = session.profile.cash
	remotes.State:FireClient(session.player, view)
end

function api.pushAll()
	for _, session in sessions do
		api.push(session)
	end
end

function api.toast(session: any?, text: string, kind: string?)
	if session then
		remotes.Toast:FireClient(session.player, text, kind or "info")
	else
		remotes.Toast:FireAllClients(text, kind or "info")
	end
end

function api.show(session: any?, what: string, ...: any)
	if session then
		remotes.Show:FireClient(session.player, what, ...)
	else
		remotes.Show:FireAllClients(what, ...)
	end
end

function api.pay(session: any, amount: number, why: string?)
	amount = math.floor(amount * (if session.double then 2 else 1))
	if amount > 0 then
		session.profile.cash += amount
		api.show(session, "pay", amount, why)
	end
	api.push(session)
end

function api.at(session: any): Vector3?
	local character = session.player.Character
	return character and character:GetPivot().Position
end

function api.near(session: any, spot: Vector3, studs: number): boolean
	local at = api.at(session)
	return at ~= nil and (at - spot).Magnitude <= studs
end

function api.move(session: any, to: CFrame)
	local character = session.player.Character
	if character then
		character:PivotTo(to)
	end
end

function api.count(): number
	local many = 0
	for _ in sessions do
		many += 1
	end
	return many
end

-- What the client may ask for. It only asks: every act checks for itself.
remotes.Act.OnServerEvent:Connect(function(player: Player, name: unknown, argument: unknown)
	local session = sessions[player]
	if not session or session.leaving or type(name) ~= "string" or os.clock() < session.nextAct then
		return
	end
	session.nextAct = os.clock() + 0.08
	local act = Game.acts[name]
	if act then
		act(session, argument)
	end
end)

-- Shop
local function owns(player: Player, id: number): boolean
	if id == 0 then
		return false
	end
	local ok, yes = pcall(function()
		return MarketplaceService:UserOwnsGamePassAsync(player.UserId, id)
	end)
	return ok and yes
end

MarketplaceService.PromptGamePassPurchaseFinished:Connect(function(player: Player, pass: number, bought: boolean)
	local session = sessions[player]
	if session and bought and pass == Config.Passes.double.id then
		session.double = true
		api.toast(session, "Thanks! It's on.", "good")
		api.push(session)
	end
end)

local busy: { [string]: boolean } = {}
MarketplaceService.ProcessReceipt = function(receipt)
	local notYet = Enum.ProductPurchaseDecision.NotProcessedYet
	local player = Players:GetPlayerByUserId(receipt.PlayerId)
	local session = player and sessions[player]
	if not session or session.leaving or busy[receipt.PurchaseId] then
		return notYet -- Roblox asks again later, so nobody loses a purchase
	end
	local profile = session.profile
	if not table.find(profile.receipts, receipt.PurchaseId) then
		local given = false
		for key, product in Config.Products do
			if product.id ~= 0 and product.id == receipt.ProductId and Game.products[key] then
				Game.products[key](session)
				given = true
			end
		end
		if not given then
			warn(`Nobody told the game what product {receipt.ProductId} does`)
			return notYet
		end
		table.insert(profile.receipts, receipt.PurchaseId)
		if #profile.receipts > 100 then
			table.remove(profile.receipts, 1)
		end
		api.push(session)
	end
	busy[receipt.PurchaseId] = true
	local saved = Data.save(session.player.UserId, profile, false)
	busy[receipt.PurchaseId] = nil
	return if saved then Enum.ProductPurchaseDecision.PurchaseGranted else notYet
end

-- Coming and going
local function join(player: Player)
	if sessions[player] then
		return
	end
	local profile = Data.load(player.UserId)
	if not profile then
		player:Kick("Your save didn't load, so we stopped to keep it safe. Try again in a few minutes.")
		return
	end
	if not player:IsDescendantOf(Players) then
		Data.save(player.UserId, profile, true)
		return
	end
	local stats = Instance.new("Folder")
	stats.Name = "leaderstats"
	for _, name in Config.Stats do
		local value = Instance.new("IntValue")
		value.Name = name.show
		value.Parent = stats
	end
	stats.Parent = player
	local session = { player = player, profile = profile, double = owns(player, Config.Passes.double.id), nextAct = 0, leaving = false }
	sessions[player] = session
	if Game.join(session) == false then
		sessions[player] = nil
		Data.save(player.UserId, profile, true)
		player:Kick("This server is full. Join again to get a spot.")
		return
	end
	player.CharacterAdded:Connect(function(character: Model)
		task.wait() -- lets Roblox finish placing them first
		if sessions[player] == session and Game.spawned then
			Game.spawned(session, character)
		end
	end)
	if player.Character and Game.spawned then
		Game.spawned(session, player.Character)
	end
	api.push(session)
end

local function leave(player: Player)
	local session = sessions[player]
	if not session or session.leaving then
		return
	end
	session.leaving = true
	Game.leave(session)
	Data.save(player.UserId, session.profile, true)
	sessions[player] = nil
end

Game.start(api)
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
	local began = os.clock()
	while left > 0 and os.clock() - began < 25 do
		task.wait(0.1)
	end
end)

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
