-- Plays the running game by itself and measures it. Made ready for one game with: python tools/play.py ready <game>
-- It walks, uses prompts, runs the game's own moves, and writes down what happened and when. It never changes the place.
local RUN, MINUTES = "[[RUN]]", [[MINUTES]]
local Players = game:GetService("Players")
local Paths = game:GetService("PathfindingService")
local Http = game:GetService("HttpService")
local Log = game:GetService("LogService")
local RunService = game:GetService("RunService")
local Stats = game:GetService("Stats")

local player = Players.LocalPlayer
if not player then
	return "The play bot runs in the Client while the game is playing. Start the playtest first."
end
local began, random = os.clock(), Random.new()
local function now(): number
	return os.clock() - began
end

local moves = (function()
--[[MOVES]]
end)()
moves = if type(moves) == "table" then moves else {}

local out = { run = RUN, seconds = 0, news = {}, errors = {}, goals = {}, prompts = 0, acts = 0, walked = 0, stuck = 0, died = 0, fell = 0, tiny = {}, small = {}, cut = {} }
local function news(what: string)
	if #out.news < 200 then
		table.insert(out.news, { math.round(now() * 10) / 10, string.sub(what, 1, 60) })
	end
end
local function wrong(where: string, text: string)
	text = string.sub(text, 1, 220)
	for _, e in out.errors do
		if e.text == text then
			e.times += 1
			return
		end
	end
	if #out.errors < 25 then
		table.insert(out.errors, { where = where, text = text, times = 1, at = math.round(now()) })
	end
end
local listening = Log.MessageOut:Connect(function(text, kind)
	if kind == Enum.MessageType.MessageError then
		wrong("client", text)
	end
end)

-- numbers the player can see go up
local function number(text: string): number?
	local digits, tail = string.match((string.gsub(text, ",", "")), "^[^%d%-]*([%d%.]+)%s*([KMBTkmbt]?)")
	local value = digits and tonumber(digits)
	local times = { k = 1e3, m = 1e6, b = 1e9, t = 1e12 }
	return value and value * (times[string.lower(tail or "")] or 1)
end
local OURS = { Chat = true, BubbleChat = true, Freecam = true } -- Roblox's own screens
local function shown(thing: GuiObject): boolean
	local at: Instance? = thing
	while at and at:IsA("GuiObject") do
		if not at.Visible then
			return false
		end
		at = at.Parent
	end
	return at ~= nil and at:IsA("LayerCollector") and at.Enabled and not OURS[at.Name]
end
local high: { [string]: number } = {}
local function grew(key: string, value: number)
	local before = high[key]
	if before == nil or now() < 3 then -- the screen is still filling in
		high[key] = value
	elseif value > before then
		out.first = out.first or math.round(now() * 10) / 10
		if value >= math.max(before * 2, before + 1) then -- a real step up, not a trickle
			high[key] = value
			news(`{key} reached {math.floor(value)}`)
		end
	end
end
local screens: { [string]: boolean } = {}
local function look()
	local stats = player:FindFirstChild("leaderstats")
	for _, v in if stats then stats:GetChildren() else {} do
		if v:IsA("IntValue") or v:IsA("NumberValue") then
			grew(v.Name, v.Value)
		end
	end
	for name, value in player:GetAttributes() do
		if type(value) == "number" then
			grew(name, value)
		end
	end
	local gui = player:FindFirstChildOfClass("PlayerGui")
	for _, thing in if gui then gui:GetDescendants() else {} do
		if thing:IsA("TextLabel") and shown(thing) then
			local value = number(thing.Text)
			if value and #thing.Text < 24 then
				grew(thing:GetFullName():gsub("^Players%.[^%.]+%.PlayerGui%.", ""), value)
			end
		elseif thing:IsA("Frame") and thing.AbsoluteSize.X > 200 and thing.AbsoluteSize.Y > 120 and shown(thing) and not screens[thing.Name] then
			screens[thing.Name] = true
			news(`saw {thing.Name}`)
		end
	end
	for _, tool in player.Backpack:GetChildren() do
		if not screens["tool " .. tool.Name] then
			screens["tool " .. tool.Name] = true
			news(`got {tool.Name}`)
		end
	end
end

-- menus a thumb can use
local function measure()
	local gui = player:FindFirstChildOfClass("PlayerGui")
	local screen = workspace.CurrentCamera.ViewportSize
	local function add(list: { string }, text: string)
		if #list < 12 and not table.find(list, text) then
			table.insert(list, text)
		end
	end
	for _, thing in if gui then gui:GetDescendants() else {} do
		if not thing:IsA("GuiObject") or not shown(thing) then
			continue
		end
		local at, size = thing.AbsolutePosition, thing.AbsoluteSize
		if thing:IsA("GuiButton") and size.X > 1 then
			if math.min(size.X, size.Y) < 40 then
				add(out.tiny, `{thing.Name} {math.round(size.X)}x{math.round(size.Y)}`)
			end
			if at.X < -4 or at.Y < -64 or at.X + size.X > screen.X + 4 or at.Y + size.Y > screen.Y + 4 then
				if not thing:FindFirstAncestorOfClass("ScrollingFrame") then
					add(out.cut, thing.Name)
				end
			end
		elseif thing:IsA("TextLabel") and thing.Text ~= "" and thing.TextTransparency < 0.5 and thing.TextBounds.Y > 0 and thing.TextSize < 12 then
			add(out.small, `{thing.Name} {math.round(thing.TextSize)}`)
		end
	end
end

local frames, slow, timed = 0, 0, 0
local beat = RunService.RenderStepped:Connect(function(step)
	frames += 1
	timed += step
	slow += if step > 1 / 20 then 1 else 0
end)
local memory, things = Stats:GetTotalMemoryUsageMb(), #workspace:GetDescendants()

-- getting around
local function body(): (Humanoid?, BasePart?)
	local character = player.Character
	local human = character and character:FindFirstChildOfClass("Humanoid")
	local root = character and character:FindFirstChild("HumanoidRootPart")
	return human, root :: BasePart?
end
local function watchLife(character: Model)
	local human = character:WaitForChild("Humanoid", 10)
	if human and human:IsA("Humanoid") then
		human.Died:Connect(function()
			out.died += 1
			local _, root = body()
			if root and root.Position.Y < workspace.FallenPartsDestroyHeight + 60 then
				out.fell += 1
			end
		end)
	end
end
player.CharacterAdded:Connect(watchLife)
if player.Character then
	task.spawn(watchLife, player.Character)
end
local function walk(to: Vector3, most: number): boolean
	local human, root = body()
	if not human or not root then
		return false
	end
	local path = Paths:CreatePath({ AgentRadius = 2, AgentHeight = 5, AgentCanJump = true })
	local ok = pcall(path.ComputeAsync, path, root.Position, to)
	local points = if ok and path.Status == Enum.PathStatus.Success then path:GetWaypoints() else { { Position = to, Action = Enum.PathWaypointAction.Walk } }
	local ends = os.clock() + most
	for _, point in points do
		if point.Action == Enum.PathWaypointAction.Jump then
			human.Jump = true
		end
		human:MoveTo(point.Position)
		local last, still = root.Position, 0
		while root.Parent and ((root.Position - point.Position) * Vector3.new(1, 0, 1)).Magnitude > 3.5 do
			task.wait(0.1)
			still = if (root.Position - last).Magnitude < 0.15 then still + 1 else 0
			out.walked += (root.Position - last).Magnitude
			last = root.Position
			if still == 8 then
				human.Jump = true
			end
			if still > 22 or os.clock() > ends then
				return false
			end
		end
	end
	return true
end
local function floorNear(at: Vector3): Vector3?
	local rules = RaycastParams.new()
	rules.FilterDescendantsInstances = { player.Character :: Instance }
	local angle, far = random:NextNumber(0, math.pi * 2), random:NextNumber(20, 90)
	local hit = workspace:Raycast(at + Vector3.new(math.cos(angle) * far, 60, math.sin(angle) * far), Vector3.new(0, -200, 0), rules)
	return hit and hit.Normal.Y > 0.7 and hit.Position or nil
end

local context = { player = player, wait = task.wait, walk = walk, now = now, shown = shown, find = function(path: string): Instance?
	local at: Instance? = game
	for part in string.gmatch(path, "[^%.]+") do
		at = at and at:FindFirstChild(part)
	end
	return at
end }
local goals = if type(moves.goals) == "table" then moves.goals else {}
local function score()
	for i, goal in goals do
		if out.goals[i] == nil or not out.goals[i].at then
			local ok, yes = pcall(goal.check, context)
			out.goals[i] = { name = tostring(goal.name), by = tonumber(goal.by) or MINUTES * 60, at = if ok and yes then math.round(now() * 10) / 10 else nil, broke = if ok then nil else string.sub(tostring(yes), 1, 120) }
			if ok and yes then
				news(tostring(goal.name))
			end
		end
	end
end

-- the eyes, the hands and the feet, all at once
local playing = true
task.spawn(function()
	while playing do
		pcall(look)
		pcall(score)
		task.wait(0.5)
	end
end)
if type(moves.act) == "function" then
	task.spawn(function()
		while playing do
			local ok, err = pcall(moves.act, context)
			out.acts += 1
			if not ok then
				wrong("moves", tostring(err))
			end
			task.wait(math.max(tonumber(moves.every) or 2, 0.2))
		end
	end)
end
local tried: { [Instance]: number } = {}
local measured = 0
while now() < MINUTES * 60 do
	if now() - measured > 30 then
		measured = now()
		pcall(measure)
	end
	local _, root = body()
	if not root then
		task.wait(0.5)
		continue
	end
	local best: ProximityPrompt?, reach = nil, math.huge
	if moves.prompts ~= false then
		for _, prompt in workspace:GetDescendants() do
			if prompt:IsA("ProximityPrompt") and prompt.Enabled and (tried[prompt] or -99) < now() - 45 then
				local part = prompt:FindFirstAncestorWhichIsA("BasePart")
				local far = if part then (part.Position - root.Position).Magnitude else math.huge
				if far < reach then
					best, reach = prompt, far
				end
			end
		end
	end
	if moves.walk == false then
		task.wait(0.5)
	elseif best and reach < 400 then
		tried[best] = now()
		local part = best:FindFirstAncestorWhichIsA("BasePart") :: BasePart
		if walk(part.Position, 15) or (part.Position - root.Position).Magnitude <= best.MaxActivationDistance then
			best:InputHoldBegin()
			task.wait(best.HoldDuration + 0.15)
			best:InputHoldEnd()
			out.prompts += 1
		else
			out.stuck += 1
		end
		task.wait(0.4)
	else
		local spot = floorNear(root.Position)
		if spot and not walk(spot, 12) then
			out.stuck += 1
		end
		task.wait(random:NextNumber(0.2, 1))
	end
end
playing = false
pcall(look)
pcall(score)
pcall(measure)
listening:Disconnect()
beat:Disconnect()
local server = workspace:GetAttribute("PlayBotServer")
for _, line in if type(server) == "string" then string.split(server, "\n") else {} do
	if line ~= "" then
		wrong("server", line)
	end
end
out.watched = server ~= nil
out.seconds = math.round(now())
out.walked = math.round(out.walked)
out.fps = math.round(frames / math.max(timed, 0.1))
out.slow = math.round(slow / math.max(frames, 1) * 1000) / 10
out.memory = { math.round(memory), math.round(Stats:GetTotalMemoryUsageMb()) }
out.things = { things, #workspace:GetDescendants() }
return "PLAYBOT " .. Http:JSONEncode(out)
