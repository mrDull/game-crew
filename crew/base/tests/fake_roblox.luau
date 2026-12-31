-- Just enough of Roblox to run the game's real scripts outside Studio. For tests only.
local clock, epoch = 0, 1800000000
local waiting = {}
local realMath = math

local os = { clock = function() return clock end, time = function() return epoch + realMath.floor(clock) end }

-- Values
local Color3 = {}
Color3.__index = Color3
Color3.new = function(r, g, b) return setmetatable({ R = r or 0, G = g or 0, B = b or 0 }, Color3) end
Color3.fromRGB = function(r, g, b) return Color3.new(r / 255, g / 255, b / 255) end

local Vector3 = {}
Vector3.new = function(x, y, z) return setmetatable({ X = x or 0, Y = y or 0, Z = z or 0 }, Vector3) end
Vector3.__index = function(v, key)
	if key == "Magnitude" then return realMath.sqrt(v.X ^ 2 + v.Y ^ 2 + v.Z ^ 2) end
	if key == "Unit" then return v / v.Magnitude end
	return Vector3[key]
end
Vector3.__add = function(a, b) return Vector3.new(a.X + b.X, a.Y + b.Y, a.Z + b.Z) end
Vector3.__sub = function(a, b) return Vector3.new(a.X - b.X, a.Y - b.Y, a.Z - b.Z) end
Vector3.__mul = function(a, b) if type(a) == "number" then a, b = b, a end return Vector3.new(a.X * b, a.Y * b, a.Z * b) end
Vector3.__div = function(a, b) return Vector3.new(a.X / b, a.Y / b, a.Z / b) end
function Vector3.Lerp(a, b, t) return a + (b - a) * t end
Vector3.one = Vector3.new(1, 1, 1)

local CFrame = {}
CFrame.__index = CFrame
CFrame.new = function(x, y, z)
	if type(x) == "table" then x, y, z = x.X, x.Y, x.Z end
	return setmetatable({ Position = Vector3.new(x, y, z), X = x, Y = y, Z = z }, CFrame)
end
CFrame.Angles = function() return CFrame.new(0, 0, 0) end
CFrame.lookAt = function(at) return CFrame.new(at) end
CFrame.__mul = function(a, b) return CFrame.new(a.Position + b.Position) end

local UDim = { new = function(s, o) return { Scale = s, Offset = o } end }
local UDim2 = {}
UDim2.new = function(xs, xo, ys, yo) return { X = UDim.new(xs, xo), Y = UDim.new(ys, yo) } end
UDim2.fromOffset = function(x, y) return UDim2.new(0, x, 0, y) end
UDim2.fromScale = function(x, y) return UDim2.new(x, 0, y, 0) end
local Vector2 = { new = function(x, y) return { X = x, Y = y } end }
local ColorSequenceKeypoint = { new = function(t, c) return { Time = t, Value = c } end }
local ColorSequence = { new = function(a, b)
	if a[1] then return { Keypoints = a } end
	return { Keypoints = { { Time = 0, Value = a }, { Time = 1, Value = b or a } } }
end }
local NumberSequence = { new = function(...) return { ... } end }
local NumberSequenceKeypoint = NumberSequence
local NumberRange = NumberSequence
local Font = { new = function(family, weight) return { Family = family, Weight = weight } end }
local TweenInfo = { new = function(...) return { ... } end }
local Enum = setmetatable({}, { __index = function(root, kind)
	local group = setmetatable({}, { __index = function(items, name)
		local item = kind .. "." .. name
		rawset(items, name, item)
		return item
	end })
	rawset(root, kind, group)
	return group
end })
local Random = { new = function(seed)
	local r = seed or 7
	return { NextNumber = function(_, low, high)
		r = (r * 1103515245 + 12345) % 2147483648
		local n = r / 2147483648
		return if low then low + (high - low) * n else n
	end }
end }
local realTypeof = typeof
local function typeof(value)
	local kind = realTypeof(value)
	if kind == "table" and value.ClassName then return "Instance" end
	return kind
end

-- Threads on a pretend clock
local problems = {}
local function resume(thread, ...)
	local ok, err = coroutine.resume(thread, ...)
	if not ok then
		table.insert(problems, tostring(err) .. "\n" .. debug.traceback(thread))
	end
end
local function run(item, ...)
	local thread = if type(item) == "thread" then item else coroutine.create(item)
	resume(thread, ...)
	return thread
end
local task = {
	spawn = run,
	defer = run,
	wait = function(seconds)
		local from = clock
		table.insert(waiting, { at = clock + realMath.max(seconds or 0.016, 0.016), thread = coroutine.running() })
		coroutine.yield()
		return clock - from
	end,
	delay = function(seconds, call, ...)
		table.insert(waiting, { at = clock + seconds, thread = coroutine.create(call), args = { ... } })
	end,
}

local Signal = {}
Signal.__index = Signal
function Signal.new() return setmetatable({ list = {} }, Signal) end
function Signal:Connect(call)
	table.insert(self.list, call)
	return { Disconnect = function() local at = table.find(self.list, call) if at then table.remove(self.list, at) end end }
end
Signal.Once = Signal.Connect
function Signal:Wait()
	local thread = coroutine.running()
	local link
	link = self:Connect(function(...) link.Disconnect() resume(thread, ...) end)
	return coroutine.yield()
end
function Signal:Fire(...)
	for _, call in table.clone(self.list) do run(call, ...) end
end

local Heartbeat, RenderStepped = Signal.new(), Signal.new()
local function advance(seconds)
	local stop = clock + seconds
	while clock < stop do
		clock += 1 / 30
		local due = {}
		for i = #waiting, 1, -1 do
			if waiting[i].at <= clock then table.insert(due, 1, table.remove(waiting, i)) end
		end
		table.sort(due, function(a, b) return a.at < b.at end)
		for _, item in due do resume(item.thread, table.unpack(item.args or {})) end
		Heartbeat:Fire(1 / 30)
		RenderStepped:Fire(1 / 30)
	end
end

-- Instances. Unknown properties are allowed here: the type checker is what catches those.
local GUI = { Frame = true, TextLabel = true, TextButton = true, ScrollingFrame = true, ViewportFrame = true }
local methods, SIGNALS = {}, {}
for _, name in { "ChildAdded", "Destroying", "MouseEnter", "MouseLeave", "MouseButton1Down", "Activated", "InputBegan", "Changed", "Touched", "Triggered", "CharacterAdded", "OnServerEvent", "OnClientEvent", "PlayerAdded", "PlayerRemoving" } do
	SIGNALS[name] = true
end
local Instance = {}
local meta = {}
meta.__index = function(self, key)
	if methods[key] then return methods[key] end
	local data = rawget(self, "data")
	if data[key] ~= nil then return data[key] end
	if SIGNALS[key] then
		data[key] = Signal.new()
		return data[key]
	end
	if key == "Position" and data.CFrame then return data.CFrame.Position end
	for _, child in data.kids do
		if child.data.Name == key then return child end
	end
	return nil
end
meta.__newindex = function(self, key, value)
	local data = rawget(self, "data")
	if key == "Parent" then
		local old = data.Parent
		if old then
			local at = table.find(old.data.kids, self)
			if at then table.remove(old.data.kids, at) end
		end
		data.Parent = value
		if value then
			table.insert(value.data.kids, self)
			value.ChildAdded:Fire(self)
		end
		return
	end
	data[key] = value
	if key == "Position" and data.CFrame then data.CFrame = CFrame.new(value) end
end
function Instance.new(class)
	return setmetatable({ ClassName = class, data = { Name = class, ClassName = class, kids = {}, attributes = {} } }, meta)
end
function methods:IsA(class) return self.ClassName == class or (class == "BasePart" and self.ClassName == "Part") or (class == "GuiObject" and GUI[self.ClassName] == true) end
function methods:FindFirstChild(name)
	for _, child in self.data.kids do if child.data.Name == name then return child end end
	return nil
end
function methods:FindFirstChildOfClass(class)
	for _, child in self.data.kids do if child.ClassName == class then return child end end
	return nil
end
function methods:WaitForChild(name)
	return self:FindFirstChild(name) or error(`waited forever for {name} in {self.data.Name}`)
end
function methods:GetChildren() return table.clone(self.data.kids) end
function methods:ClearAllChildren() for _, child in self:GetChildren() do child:Destroy() end end
function methods:Destroy()
	self.Destroying:Fire()
	self:ClearAllChildren()
	self.Parent = nil
end
function methods:Clone()
	local copy = Instance.new(self.ClassName)
	for key, value in self.data do
		if key ~= "kids" and key ~= "Parent" and key ~= "attributes" and not SIGNALS[key] then copy.data[key] = value end
	end
	copy.data.attributes = table.clone(self.data.attributes)
	for _, child in self.data.kids do child:Clone().Parent = copy end
	return copy
end
function methods:IsDescendantOf(other)
	local at = self.data.Parent
	while at do
		if at == other then return true end
		at = at.data.Parent
	end
	return false
end
function methods:GetAttribute(name) return self.data.attributes[name] end
function methods:SetAttribute(name, value)
	self.data.attributes[name] = value
	if self.data.watch and self.data.watch[name] then self.data.watch[name]:Fire() end
end
function methods:GetAttributeChangedSignal(name)
	self.data.watch = self.data.watch or {}
	self.data.watch[name] = self.data.watch[name] or Signal.new()
	return self.data.watch[name]
end
methods.GetPropertyChangedSignal = function() return Signal.new() end
function methods:PivotTo(at) self.data.pivot = at end
function methods:GetPivot() return self.data.pivot or CFrame.new(0, 0, 0) end
methods.GetBoundingBox = function() return CFrame.new(0, 2, 0), Vector3.new(5, 5, 5) end
methods.Emit = function() end
function methods:Kick(why) self.data.kicked = why end

-- Services
local services = {}
local function service(name, extra)
	local item = Instance.new(name)
	for key, value in extra or {} do item.data[key] = value end
	services[name] = item
	return item
end
local Players = service("Players")
local everyone = {}
Players.data.GetPlayers = function() return table.clone(everyone) end
Players.data.GetPlayerByUserId = function(_, id) for _, p in everyone do if p.UserId == id then return p end end return nil end
Players.data.GetPlayerFromCharacter = function(_, c) for _, p in everyone do if p.Character == c then return p end end return nil end
local Workspace = service("Workspace", { GetServerTimeNow = function() return epoch + clock end })
local camera = Instance.new("Camera")
camera.ViewportSize = Vector2.new(1280, 720)
Workspace.data.CurrentCamera = camera
service("ReplicatedStorage"); service("SoundService"); service("ServerScriptService")
service("RunService", { Heartbeat = Heartbeat, RenderStepped = RenderStepped, IsStudio = function() return true end })
service("Debris", { AddItem = function(_, item, seconds) task.delay(seconds, function() item:Destroy() end) end })
service("AnalyticsService", { LogOnboardingFunnelStepEvent = function() end })
service("MarketplaceService", { PromptGamePassPurchaseFinished = Signal.new(), UserOwnsGamePassAsync = function() return false end, GetProductInfoAsync = function() return { PriceInRobux = 99 } end })
service("PolicyService", { GetPolicyInfoForPlayerAsync = function() return { ArePaidRandomItemsRestricted = false } end })
service("ContextActionService", { BindAction = function(_, _, call) services.fling = call end })
service("TweenService", { Create = function(_, item, _, goals) return { Play = function() for key, value in goals do item[key] = value end end } end })

-- Saves, with switches the tests use to break them
local store, storeFails, saves = {}, 0, 0
local function deep(value)
	if type(value) ~= "table" then return value end
	local copy = {}
	for key, inner in value do copy[key] = deep(inner) end
	return copy
end
service("DataStoreService", { GetDataStore = function()
	return { UpdateAsync = function(_, key, change)
		task.wait(0.05)
		if storeFails > 0 then storeFails -= 1 error("pretend outage") end
		local new = change(deep(store[key]))
		if new == nil then return nil end
		store[key] = deep(new)
		saves += 1
		return deep(new)
	end }
end })
local closing
local game = { JobId = "server-a", GetService = function(_, name) return services[name] or error("no fake " .. name) end, BindToClose = function(_, call) closing = call end }

local function remote(name, parent)
	local item = Instance.new("RemoteEvent")
	item.Name = name
	item.data.sent = {}
	item.data.FireClient = function(_, player, ...) item.data.sent[player.UserId] = { ... } item.OnClientEvent:Fire(...) end
	item.data.FireAllClients = function(_, ...) item.OnClientEvent:Fire(...) end
	item.data.FireServer = function(_, ...) item.OnServerEvent:Fire(Players.data.LocalPlayer, ...) end
	item.Parent = parent
end
local function person(id, name)
	local player = Instance.new("Player")
	for key, value in { Name = name, DisplayName = name, UserId = id, IsFriendsWithAsync = function() return true end } do player.data[key] = value end
	Instance.new("Folder").Parent = player
	player.data.kids[1].Name = "PlayerGui"
	local character = Instance.new("Model")
	local rootPart = Instance.new("Part")
	rootPart.Name = "HumanoidRootPart"
	Instance.new("Attachment").Parent = rootPart
	rootPart.Parent = character
	character.Parent = Workspace
	player.data.Character = character
	player.Parent = Players
	table.insert(everyone, player)
	return player
end
local function gone(player)
	Players.PlayerRemoving:Fire(player)
	table.remove(everyone, table.find(everyone, player))
	player.Parent = nil
end
