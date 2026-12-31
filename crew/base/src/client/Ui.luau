--!strict
-- Pieces every screen is made from. Change the look here and the whole game follows.
-- Sizes are for a screen 1100 by 570. `Ui.fit` scales them, so phones get big buttons too.

local TweenService = game:GetService("TweenService")
local SoundService = game:GetService("SoundService")
local Workspace = game:GetService("Workspace")

local Ui = {}

Ui.Color = {
	ink = Color3.fromRGB(18, 20, 28),
	panel = Color3.fromRGB(38, 58, 72),
	card = Color3.fromRGB(24, 36, 47),
	white = Color3.fromRGB(255, 255, 255),
	soft = Color3.fromRGB(190, 208, 218),
	cash = Color3.fromRGB(116, 238, 66),
	warn = Color3.fromRGB(255, 96, 84),
	green = { Color3.fromRGB(178, 244, 64), Color3.fromRGB(56, 190, 44) },
	blue = { Color3.fromRGB(58, 214, 255), Color3.fromRGB(24, 118, 240) },
	orange = { Color3.fromRGB(255, 204, 58), Color3.fromRGB(255, 122, 28) },
	pink = { Color3.fromRGB(255, 122, 178), Color3.fromRGB(226, 44, 120) },
	red = { Color3.fromRGB(255, 98, 98), Color3.fromRGB(206, 28, 52) },
	grey = { Color3.fromRGB(150, 164, 176), Color3.fromRGB(96, 110, 124) },
}

local HEAVY = Font.new("rbxasset://fonts/families/Montserrat.json", Enum.FontWeight.ExtraBold)

type Look = { [string]: any }
local strokes: { [UIStroke]: number } = {}
local scale = 1

local function make(class: string, look: Look, parent: Instance?): any
	local item: any = Instance.new(class)
	for key, value in look do
		item[key] = value
	end
	item.Parent = parent
	return item
end
Ui.make = make

function Ui.stroke(parent: GuiObject, thick: number, color: Color3?): UIStroke
	local isText = parent:IsA("TextLabel")
	local stroke = make("UIStroke", {
		Thickness = thick * scale,
		Color = color or Ui.Color.ink,
		LineJoinMode = Enum.LineJoinMode.Round,
		ApplyStrokeMode = if isText then Enum.ApplyStrokeMode.Contextual else Enum.ApplyStrokeMode.Border,
	}, parent)
	strokes[stroke] = thick
	stroke.Destroying:Once(function()
		strokes[stroke] = nil
	end)
	return stroke
end

function Ui.frame(parent: Instance, x: number, y: number, w: number, h: number, color: Color3?): Frame
	return make("Frame", {
		Position = UDim2.fromOffset(x, y),
		Size = UDim2.fromOffset(w, h),
		BackgroundColor3 = color or Ui.Color.card,
		BackgroundTransparency = if color then 0 else 1,
		BorderSizePixel = 0,
	}, parent)
end

function Ui.text(parent: Instance, text: string, x: number, y: number, w: number, h: number, size: number, color: Color3?, align: Enum.TextXAlignment?): TextLabel
	local label = make("TextLabel", {
		Position = UDim2.fromOffset(x, y),
		Size = UDim2.fromOffset(w, h),
		BackgroundTransparency = 1,
		FontFace = HEAVY,
		Text = text,
		TextColor3 = color or Ui.Color.white,
		TextSize = size,
		TextWrapped = true,
		TextXAlignment = align or Enum.TextXAlignment.Center,
	}, parent)
	Ui.stroke(label, math.clamp(size / 9, 1.5, 4))
	return label
end

local function shine(parent: GuiObject, colors: { Color3 }): UIGradient
	parent.BackgroundColor3 = Color3.new(1, 1, 1)
	return make("UIGradient", { Color = ColorSequence.new(colors[1], colors[2]), Rotation = 90 }, parent)
end

-- The raised dots. Drawn with frames so it needs no uploaded picture.
function Ui.studs(parent: GuiObject, w: number, h: number, gap: number)
	local holder = make("Frame", { Name = "Studs", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, ZIndex = 0 }, parent)
	for row = 0, math.floor(h / gap) - 1 do
		for column = 0, math.floor(w / gap) - 1 do
			make("Frame", {
				Position = UDim2.fromOffset(column * gap + gap * 0.3, row * gap + gap * 0.3),
				Size = UDim2.fromOffset(gap * 0.4, gap * 0.4),
				BackgroundColor3 = Color3.new(1, 1, 1),
				BackgroundTransparency = 0.88,
				BorderSizePixel = 0,
				ZIndex = 0,
			}, holder)
		end
	end
end

function Ui.sound(name: string, pitch: number?)
	local source = SoundService:FindFirstChild(name) :: Sound?
	if not source then
		return
	end
	local sound = source:Clone()
	sound.PlaybackSpeed *= pitch or 1
	sound.PlayOnRemove = true
	sound.Parent = SoundService
	sound:Destroy()
end

function Ui.pop(item: GuiObject, from: number?)
	local grow = item:FindFirstChildOfClass("UIScale") or make("UIScale", {}, item)
	grow.Scale = from or 0.8
	TweenService:Create(grow, TweenInfo.new(0.32, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = 1 }):Play()
end

export type Button = { item: TextButton, label: TextLabel, set: (text: string, colors: { Color3 }) -> () }

function Ui.button(parent: Instance, text: string, x: number, y: number, w: number, h: number, colors: { Color3 }, press: () -> ()): Button
	local item: TextButton = make("TextButton", {
		-- From the middle, so it grows and shrinks in place.
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromOffset(x + w / 2, y + h / 2),
		Size = UDim2.fromOffset(w, h),
		AutoButtonColor = false,
		Text = "",
		BorderSizePixel = 0,
	}, parent)
	local gradient = shine(item, colors)
	Ui.stroke(item, 3)
	Ui.studs(item, w, h, 18)
	-- A darker lip along the bottom makes it look pressable.
	make("Frame", { Position = UDim2.new(0, 0, 1, -6), Size = UDim2.new(1, 0, 0, 6), BackgroundColor3 = Ui.Color.ink, BackgroundTransparency = 0.7, BorderSizePixel = 0 }, item)
	local label = Ui.text(item, text, 6, 0, w - 12, h - 5, math.min(h * 0.46, 34))
	local grow = make("UIScale", {}, item)
	local function to(size: number)
		TweenService:Create(grow, TweenInfo.new(0.1), { Scale = size }):Play()
	end
	item.MouseEnter:Connect(function()
		to(1.04)
	end)
	item.MouseLeave:Connect(function()
		to(1)
	end)
	item.MouseButton1Down:Connect(function()
		to(0.93)
	end)
	item.Activated:Connect(function()
		to(1)
		Ui.sound("Click")
		press()
	end)
	return {
		item = item,
		label = label,
		set = function(newText, newColors)
			label.Text = newText
			gradient.Color = ColorSequence.new(newColors[1], newColors[2])
		end,
	}
end

-- Shows a real 3D model in the interface. Swap the model and every picture of it updates.
function Ui.picture(parent: Instance, source: Model?, x: number, y: number, w: number, h: number, hidden: boolean?): ViewportFrame
	local view: ViewportFrame = make("ViewportFrame", {
		Position = UDim2.fromOffset(x, y),
		Size = UDim2.fromOffset(w, h),
		BackgroundTransparency = 1,
		Ambient = Color3.fromRGB(190, 195, 205),
		LightColor = Color3.new(1, 1, 1),
		LightDirection = Vector3.new(0.6, -1, 0.8),
		ImageColor3 = if hidden then Color3.new(0, 0, 0) else Color3.new(1, 1, 1),
	}, parent)
	if source then
		local model = source:Clone()
		model.Parent = view
		local box, size = model:GetBoundingBox()
		local camera = make("Camera", { FieldOfView = 30 }, view)
		local away = math.max(size.X, size.Y, size.Z) * 0.5 / math.tan(math.rad(15)) * 1.12 + size.Z / 2
		camera.CFrame = CFrame.lookAt(box.Position + Vector3.new(-0.32, 0.3, -1).Unit * away, box.Position)
		view.CurrentCamera = camera
	end
	return view
end

export type Panel = { item: Frame, body: Frame, open: () -> (), close: () -> (), isOpen: () -> boolean }

local current: Panel? = nil

function Ui.panel(root: Frame, title: string, colors: { Color3 }, w: number, h: number): Panel
	local item: Frame = make("Frame", {
		Name = title,
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.46),
		Size = UDim2.fromOffset(w, h),
		BackgroundColor3 = Ui.Color.panel,
		BorderSizePixel = 0,
		Visible = false,
		ZIndex = 5,
	}, root)
	Ui.stroke(item, 4)
	Ui.studs(item, w, h, 30)
	local head = Ui.frame(item, -4, -4, w + 8, 62, Ui.Color.white)
	shine(head, colors)
	Ui.stroke(head, 4)
	Ui.studs(head, w + 8, 62, 22)
	Ui.text(head, title, 22, 0, w - 120, 60, 34, nil, Enum.TextXAlignment.Left)
	local body = Ui.frame(item, 18, 72, w - 36, h - 88)
	local panel: Panel
	panel = {
		item = item,
		body = body,
		open = function()
			if current and current ~= panel then
				current.close()
			end
			current = panel
			item.Visible = true
			Ui.pop(item, 0.86)
		end,
		close = function()
			item.Visible = false
			if current == panel then
				current = nil
			end
		end,
		isOpen = function()
			return item.Visible
		end,
	}
	Ui.button(head, "X", w - 52, 7, 48, 48, Ui.Color.red, panel.close)
	return panel
end

function Ui.anyOpen(): boolean
	return current ~= nil
end

function Ui.bar(parent: Instance, x: number, y: number, w: number, h: number, colors: { Color3 }): (number, string) -> ()
	local back = Ui.frame(parent, x, y, w, h, Ui.Color.ink)
	Ui.stroke(back, 3)
	local fill = Ui.frame(back, 0, 0, 0, h, Ui.Color.white)
	shine(fill, colors)
	local label = Ui.text(back, "", 4, 0, w - 8, h, h * 0.56)
	return function(share, text)
		TweenService:Create(fill, TweenInfo.new(0.25), { Size = UDim2.new(math.clamp(share, 0, 1), 0, 1, 0) }):Play()
		label.Text = text
	end
end

-- Keeps everything the same share of the screen on a phone, a tablet or a monitor.
function Ui.fit(root: Frame)
	local grow = make("UIScale", {}, root)
	local function update()
		local camera = Workspace.CurrentCamera
		if not camera then
			return
		end
		local view = camera.ViewportSize
		scale = math.clamp(math.min(view.X / 1100, view.Y / 570), 0.45, 2.2)
		grow.Scale = scale
		root.Size = UDim2.fromScale(1 / scale, 1 / scale)
		for stroke, thick in strokes do
			stroke.Thickness = math.max(thick * scale, 1)
		end
	end
	update();
	(Workspace.CurrentCamera :: Camera):GetPropertyChangedSignal("ViewportSize"):Connect(update)
end

return Ui
