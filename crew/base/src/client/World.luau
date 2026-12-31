--!strict
-- Everything you see out in the world: flings, critters coming home, signs, sparkles.

local Debris = game:GetService("Debris")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config)
local Rules = require(ReplicatedStorage.Shared.Rules)
local Ui = require(script.Parent.Ui)

local ZONE_DEEP = 60
local critterModels = ReplicatedStorage.Critters
local plotFolder = Workspace:WaitForChild("Map"):WaitForChild("Plots")
local me = Players.LocalPlayer

local World = {}

local function plotPart(plot: Instance, name: string): BasePart
	return plot:WaitForChild(name) :: BasePart
end

function World.landing(plot: Instance, distance: number): Vector3
	local pad = plotPart(plot, "Pad").Position
	return Vector3.new(pad.X, 0.6, -Rules.track(distance) * ZONE_DEEP)
end

local function billboard(parent: Instance, up: number, w: number, h: number, far: number): BillboardGui
	return Ui.make("BillboardGui", {
		Size = UDim2.fromScale(w, h),
		StudsOffsetWorldSpace = Vector3.new(0, up, 0),
		MaxDistance = far,
		LightInfluence = 0,
	}, parent)
end

local function sign(parent: Instance, text: string, y: number, h: number, color: Color3?): TextLabel
	local label = Ui.make("TextLabel", {
		Position = UDim2.fromScale(0, y),
		Size = UDim2.fromScale(1, h),
		BackgroundTransparency = 1,
		FontFace = Font.new("rbxasset://fonts/families/Montserrat.json", Enum.FontWeight.ExtraBold),
		Text = text,
		TextScaled = true,
		TextColor3 = color or Ui.Color.white,
	}, parent)
	Ui.make("UIStroke", { Thickness = 2, Color = Ui.Color.ink }, label)
	return label
end

local function burst(at: Vector3, color: Color3, amount: number)
	local spot = Ui.make("Part", { Anchored = true, CanCollide = false, CanQuery = false, Transparency = 1, Size = Vector3.one, Position = at }, Workspace)
	local dots = Ui.make("ParticleEmitter", {
		Color = ColorSequence.new(color),
		Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.9), NumberSequenceKeypoint.new(1, 0) }),
		Lifetime = NumberRange.new(0.4, 0.9),
		Speed = NumberRange.new(12, 24),
		SpreadAngle = Vector2.new(70, 70),
		Acceleration = Vector3.new(0, -40, 0),
		LightEmission = 0.4,
		Enabled = false,
	}, spot)
	dots:Emit(amount)
	Debris:AddItem(spot, 1.2)
end
World.burst = burst

-- Runs `step` with 0 to 1 over some seconds.
local function animate(seconds: number, step: (number) -> ())
	local passed = 0
	while passed < seconds do
		passed += RunService.Heartbeat:Wait()
		step(math.min(passed / seconds, 1))
	end
end

export type Throw = {
	userId: number,
	plot: string,
	distance: number,
	pet: Rules.Pet,
	hot: boolean,
	perfect: boolean,
	record: boolean,
	nextHot: number,
}

function World.throw(data: Throw, landed: () -> ())
	local plot = plotFolder:FindFirstChild(data.plot)
	local critter = Rules.critter(data.pet.id)
	if not plot or not critter then
		return
	end
	local tier = Config.Tiers[critter.tier]
	local from = plotPart(plot, "Pad").Position + Vector3.new(0, 5, 0)
	local to = World.landing(plot, data.distance)
	local high = 14 + (from - to).Magnitude * 0.16

	local ball = Ui.make("Part", {
		Shape = Enum.PartType.Ball,
		Size = Vector3.one * 2.2,
		Color = if data.hot then Color3.fromRGB(255, 214, 60) else Color3.fromRGB(255, 255, 255),
		Material = Enum.Material.SmoothPlastic,
		Anchored = true,
		CanCollide = false,
		CanQuery = false,
		Position = from,
	}, Workspace)
	local top = Ui.make("Attachment", { Position = Vector3.new(0, 0.9, 0) }, ball)
	local bottom = Ui.make("Attachment", { Position = Vector3.new(0, -0.9, 0) }, ball)
	Ui.make("Trail", {
		Attachment0 = top,
		Attachment1 = bottom,
		Lifetime = 0.35,
		Color = ColorSequence.new(ball.Color :: Color3),
		Transparency = NumberSequence.new(0.2, 1),
		LightEmission = 0.3,
	}, ball)

	animate(Config.Throw.flight * 0.6, function(t)
		ball.Position = from:Lerp(to, t) + Vector3.new(0, math.sin(t * math.pi) * high, 0)
	end)
	ball:Destroy()
	burst(to, tier.color, 14 + critter.tier * 12)
	landed()

	-- The critter hops home.
	local source = critterModels:FindFirstChild(critter.id) :: Model?
	if source then
		local model = source:Clone()
		model.Parent = Workspace
		local home = plotPart(plot, "Home").Position
		animate(Config.Throw.flight * 0.4, function(t)
			local at = to:Lerp(home, t) + Vector3.new(0, math.abs(math.sin(t * math.pi * 2)) * 9, 0)
			model:PivotTo(CFrame.new(at) * CFrame.Angles(0, math.pi, 0))
		end)
		model:Destroy()
		if data.userId == me.UserId then
			burst(home, tier.color, 10)
		end
	end
end

-- Marks the good landing spot on the lane, matching the yellow part of the meter.
local ring = Ui.make("Part", {
	Name = "HotSpot",
	Shape = Enum.PartType.Cylinder,
	Size = Vector3.new(0.4, 9, 9),
	Color = Color3.fromRGB(255, 214, 60),
	Material = Enum.Material.Neon,
	Transparency = 0.25,
	Anchored = true,
	CanCollide = false,
	CanQuery = false,
	Parent = nil,
}, nil)

function World.showHot(plot: Instance, distance: number)
	local at = World.landing(plot, distance)
	ring.CFrame = CFrame.new(at.X, 0.35, at.Z) * CFrame.Angles(0, 0, math.pi / 2)
	ring.Parent = Workspace
end

local function dressPet(model: Instance)
	if not model:IsA("Model") then
		return
	end
	local critter = Rules.critter(model.Name)
	if not critter then
		return
	end
	local tier = Config.Tiers[critter.tier]
	local number = model:GetAttribute("Variant")
	local variant = Config.Variants[if typeof(number) == "number" then number else 1]
	local earns = model:GetAttribute("Earns")
	local body = model:WaitForChild("Body", 5) :: BasePart?
	if not body then
		return
	end
	local board = billboard(body, body.Size.Y / 2 + 3.2, 8, 3, 90)
	sign(board, `{variant.name} {critter.name}`, 0, 0.5, tier.color)
	sign(board, `${Rules.short(if typeof(earns) == "number" then earns else 0)}/s`, 0.5, 0.5, Ui.Color.cash)
	if variant.name ~= "" then
		Ui.make("Highlight", { FillColor = variant.color, FillTransparency = 0.55, OutlineColor = variant.color }, model)
		Ui.make("ParticleEmitter", {
			Color = ColorSequence.new(variant.color),
			Size = NumberSequence.new(0.35, 0),
			Rate = 6,
			Lifetime = NumberRange.new(0.8, 1.4),
			Speed = NumberRange.new(1, 3),
			LightEmission = 1,
		}, body)
	end

	-- A little hop so the pen feels alive.
	local start = model:GetPivot()
	local offset = math.random() * 6
	task.spawn(function()
		while model:IsDescendantOf(Workspace) do
			local t = os.clock() * 3 + offset
			local hop = math.max(math.sin(t), 0)
			model:PivotTo(start * CFrame.new(0, hop * 0.5, 0) * CFrame.Angles(0, math.sin(t * 0.35) * 0.25, 0))
			RunService.Heartbeat:Wait()
		end
	end)
end

for _, plot in plotFolder:GetChildren() do
	local board = Ui.make("SurfaceGui", { Face = Enum.NormalId.Front, SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud, PixelsPerStud = 30, LightInfluence = 0 }, plotPart(plot, "Sign"))
	local name = sign(board, "", 0.15, 0.7)
	local function owner()
		local who = plot:GetAttribute("Owner")
		name.Text = if typeof(who) == "string" then who else "Empty spot"
	end
	owner()
	plot:GetAttributeChangedSignal("Owner"):Connect(owner)
	local pets = plot:WaitForChild("Pets")
	pets.ChildAdded:Connect(dressPet)
	for _, model in pets:GetChildren() do
		task.spawn(dressPet, model)
	end
end

local collectText: TextLabel? = nil
local nestText: TextLabel? = nil
local nestPrompt: ProximityPrompt? = nil
local arrow: Beam? = nil

function World.setHome(plot: Instance, wakeNest: () -> ())
	if collectText then
		return
	end
	local pad = plotPart(plot, "Collect")
	collectText = sign(billboard(pad, 5, 9, 3.2, 120), "", 0, 1, Ui.Color.cash)
	local nest = plotPart(plot, "Nest")
	nestText = sign(billboard(nest, 5.5, 10, 3.2, 120), "", 0, 1)
	local prompt: ProximityPrompt = Ui.make("ProximityPrompt", { ActionText = "Open", ObjectText = "Nest", HoldDuration = 0.4, RequiresLineOfSight = false, Enabled = false, MaxActivationDistance = 14 }, nest)
	prompt.Triggered:Connect(function()
		wakeNest()
	end)
	nestPrompt = prompt
	local goal = Ui.make("Attachment", { Position = Vector3.new(0, 1, 0) }, pad)
	arrow = Ui.make("Beam", { Attachment1 = goal, Width0 = 1.6, Width1 = 1.6, FaceCamera = true, LightEmission = 0.6, Color = ColorSequence.new(Color3.fromRGB(255, 214, 60)), Transparency = NumberSequence.new(0.2), Enabled = false }, pad)
end

function World.home(waiting: number, nestAt: number)
	if collectText then
		collectText.Text = if waiting >= 1 then `${Rules.short(waiting)}` else "Collect"
	end
	if nestText and nestPrompt then
		local left = nestAt - os.time()
		local ready = nestAt > 0 and left <= 0
		nestPrompt.Enabled = ready
		nestText.TextColor3 = if ready then Color3.fromRGB(255, 214, 60) else Ui.Color.white
		if nestAt == 0 then
			nestText.Text = "Nest"
		elseif ready then
			nestText.Text = "Ready!"
		elseif left >= 3600 then
			nestText.Text = `{left // 3600}h {left % 3600 // 60}m`
		else
			nestText.Text = string.format("%d:%02d", left // 60, left % 60)
		end
	end
end

-- Points a new player at the collect pad.
function World.point(on: boolean)
	local character = me.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if arrow and root then
		arrow.Attachment0 = root:FindFirstChildOfClass("Attachment")
		arrow.Enabled = on
	end
end

function World.punch(amount: number)
	local camera = Workspace.CurrentCamera
	if camera then
		camera.FieldOfView = 70 + amount
		TweenService:Create(camera, TweenInfo.new(0.35, Enum.EasingStyle.Quad), { FieldOfView = 70 }):Play()
	end
end

return World
