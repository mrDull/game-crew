--!strict
-- Menus made from this game's own art. Style: [[STYLE]]
-- 1. Upload ui.png (and pattern.png if there is one) after the owner says yes. 2. Put the IDs here. 3. Put this in ReplicatedStorage.
-- Without an ID everything still works, with plain colors, so nobody has to wait to build.

local IMAGE = "" -- rbxassetid://...
local PATTERN = "" -- rbxassetid://..., only for studs and wood

local TweenService = game:GetService("TweenService")
local SoundService = game:GetService("SoundService")

local Theme = {}

Theme.Accent = --[[ACCENT]]Color3.new(1, 0.5, 0)
Theme.Ink = --[[INK]]Color3.new(1, 1, 1) -- words on a window
Theme.Font = Font.new("rbxasset://fonts/families/[[FAMILY]].json", Enum.FontWeight.[[WEIGHT]], Enum.FontStyle.[[ITALIC]])
Theme.Sounds = { press = "", open = "", close = "", good = "", bad = "" } -- the sound-designer fills these in
Theme.Rarity = {
	Common = Color3.fromRGB(190, 196, 208),
	Uncommon = Color3.fromRGB(94, 214, 104),
	Rare = Color3.fromRGB(70, 160, 255),
	Epic = Color3.fromRGB(176, 96, 255),
	Legendary = Color3.fromRGB(255, 178, 46),
	Mythic = Color3.fromRGB(255, 74, 108),
}

local LINE = --[[LINE]]0 -- how thick the outline of the letters is
local EDGE = --[[EDGE]]Color3.new(0, 0, 0)

-- where each piece is on the picture: x, y, wide, high, then the part that stretches
local PIECES: { [string]: { number } } = {
--[[PIECES]]
}
local PLAIN: { [string]: Color3 } = {
	button_green = Color3.fromRGB(62, 207, 74), button_blue = Color3.fromRGB(53, 164, 255), button_red = Color3.fromRGB(255, 75, 75),
	button_purple = Color3.fromRGB(163, 91, 255), button_orange = Color3.fromRGB(255, 157, 46), button_gray = Color3.fromRGB(141, 149, 166),
	button_accent = Theme.Accent, header = Theme.Accent, fill = Theme.Accent, slot_on = Theme.Accent, close = Color3.fromRGB(255, 75, 75), plus = Color3.fromRGB(62, 207, 74), badge = Color3.fromRGB(255, 75, 75),
}

local function play(name: string)
	local id = (Theme.Sounds :: { [string]: string })[name]
	if id and id ~= "" then
		local sound = Instance.new("Sound")
		sound.SoundId = id
		sound.Volume = 0.25
		SoundService:PlayLocalSound(sound)
		task.delay(3, function()
			sound:Destroy()
		end)
	end
end

local function tween(thing: Instance, time: number, goal: { [string]: any }, style: Enum.EasingStyle?, way: Enum.EasingDirection?)
	local t = TweenService:Create(thing, TweenInfo.new(time, style or Enum.EasingStyle.Quad, way or Enum.EasingDirection.Out), goal)
	t:Play()
	return t
end

-- Puts a piece of art on anything that shows a picture.
function Theme.Paint(thing: ImageLabel | ImageButton, piece: string)
	local p = PIECES[piece]
	thing.BorderSizePixel = 0
	if IMAGE == "" or not p then
		thing.BackgroundColor3 = PLAIN[piece] or Color3.fromRGB(38, 44, 66)
		thing.BackgroundTransparency = 0.05
		return
	end
	thing.BackgroundTransparency = 1
	thing.Image = IMAGE
	thing.ImageRectOffset = Vector2.new(p[1], p[2])
	thing.ImageRectSize = Vector2.new(p[3], p[4])
	if p[5] > 0 then
		thing.ScaleType = Enum.ScaleType.Slice
		thing.SliceCenter = Rect.new(p[5], p[6], p[7], p[8])
		thing.SliceScale = if p[4] >= 256 then 0.6 else 0.5
	else
		thing.ScaleType = Enum.ScaleType.Stretch
	end
	if "[[STYLE]]" == "low-poly" and p[5] > 0 and not thing:FindFirstChildOfClass("UIGradient") then
		local facet = Instance.new("UIGradient") -- three flat tones with a hard edge between them
		facet.Rotation = 35
		facet.Color = ColorSequence.new({
			ColorSequenceKeypoint.new(0, Color3.new(1, 1, 1)), ColorSequenceKeypoint.new(0.42, Color3.new(1, 1, 1)), ColorSequenceKeypoint.new(0.421, Color3.new(0.91, 0.91, 0.91)),
			ColorSequenceKeypoint.new(0.7, Color3.new(0.91, 0.91, 0.91)), ColorSequenceKeypoint.new(0.701, Color3.new(0.8, 0.8, 0.8)), ColorSequenceKeypoint.new(1, Color3.new(0.8, 0.8, 0.8)),
		})
		facet.Parent = thing
	end
	if PATTERN ~= "" and p[5] > 0 and p[4] >= 128 then
		local over = thing:FindFirstChild("Pattern") :: ImageLabel?
		if not over then
			local new = Instance.new("ImageLabel")
			new.Name = "Pattern"
			new.BackgroundTransparency = 1
			new.Position = UDim2.fromOffset(8, 7)
			new.Size = UDim2.new(1, -16, 1, -18)
			new.ScaleType = Enum.ScaleType.Tile
			new.TileSize = UDim2.fromOffset(76, 76)
			new.ZIndex = thing.ZIndex
			new.Active = false
			new.Parent = thing
			over = new
		end
		if over then
			over.Image = PATTERN
			over.ImageTransparency = if p[4] >= 256 then 0.55 else 0
		end
	end
end

-- Words, with the outline this game uses. high is in pixels on a screen 720 tall.
function Theme.Text(props: { Parent: Instance?, Text: string, High: number?, Color: Color3?, Position: UDim2?, Size: UDim2?, Anchor: Vector2?, Align: Enum.TextXAlignment?, ZIndex: number? }): TextLabel
	local label = Instance.new("TextLabel")
	label.BackgroundTransparency = 1
	label.FontFace = Theme.Font
	label.Text = props.Text
	label.TextColor3 = props.Color or Theme.Ink
	label.TextScaled = true
	label.TextXAlignment = props.Align or Enum.TextXAlignment.Center
	label.Size = props.Size or UDim2.new(1, 0, 0, props.High or 28)
	label.Position = props.Position or UDim2.new()
	label.AnchorPoint = props.Anchor or Vector2.zero
	label.ZIndex = props.ZIndex or 1
	local limit = Instance.new("UITextSizeConstraint")
	limit.MaxTextSize = props.High or 28
	limit.Parent = label
	if LINE > 0 then
		local stroke = Instance.new("UIStroke")
		stroke.Color = EDGE
		stroke.Thickness = math.max(LINE * (props.High or 28) / 34, 1.5)
		stroke.LineJoinMode = Enum.LineJoinMode.Round
		stroke.Parent = label
	end
	label.Parent = props.Parent
	return label
end

-- Color: green buys, blue goes somewhere, purple is Robux, red closes, orange is special, gray is off, accent is the game's own.
function Theme.Button(props: { Parent: Instance?, Text: string?, Color: string?, Size: UDim2?, Position: UDim2?, Anchor: Vector2?, Icon: string?, Badge: (number | string)?, ZIndex: number?, Breathe: boolean?, OnPress: (() -> ())? }): ImageButton
	local button = Instance.new("ImageButton")
	button.Name = props.Text or "Button"
	button.AutoButtonColor = false
	button.Size = props.Size or UDim2.fromOffset(150, 62)
	button.AnchorPoint = props.Anchor or Vector2.zero
	button.Position = props.Position or UDim2.new()
	button.ZIndex = props.ZIndex or 2
	Theme.Paint(button, "button_" .. (props.Color or "accent"))
	local scale = Instance.new("UIScale")
	scale.Parent = button
	local left = 0
	if props.Icon then
		local icon = Instance.new("ImageLabel")
		icon.Name = "Icon"
		icon.BackgroundTransparency = 1
		icon.Image = props.Icon
		icon.ScaleType = Enum.ScaleType.Fit
		icon.AnchorPoint = Vector2.new(0.5, 0.5)
		icon.SizeConstraint = Enum.SizeConstraint.RelativeYY
		icon.Size = if props.Text then UDim2.fromScale(1.15, 1.15) else UDim2.fromScale(0.9, 0.9)
		icon.Position = if props.Text then UDim2.new(0, button.Size.Y.Offset * 0.4, 0.45, 0) else UDim2.fromScale(0.5, 0.45)
		icon.Rotation = if LINE > 0 then -8 else 0
		icon.ZIndex = button.ZIndex + 1
		icon.Parent = button
		left = if props.Text then button.Size.Y.Offset * 0.75 else 0
	end
	if props.Text then
		Theme.Text({ Parent = button, Text = props.Text, High = math.floor(math.max(button.Size.Y.Offset, 40) * 0.42), Color = Color3.new(1, 1, 1), Size = UDim2.new(1, -left - 16, 0.7, 0), Position = UDim2.new(0, left + 8, 0.46, 0), Anchor = Vector2.new(0, 0.5), ZIndex = button.ZIndex + 1 })
	end
	if props.Badge ~= nil then
		Theme.Badge(button, props.Badge)
	end
	local home, down = button.Position, false
	local pulse = if props.Breathe then TweenService:Create(scale, TweenInfo.new(0.9, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, -1, true), { Scale = 1.05 }) else nil
	local function up()
		if not down then
			return
		end
		down = false
		button.Position = home
		tween(scale, 0.22, { Scale = 1 }, Enum.EasingStyle.Back).Completed:Once(function()
			if pulse and not down then
				pulse:Play()
			end
		end)
	end
	button.MouseButton1Down:Connect(function()
		if down then
			return
		end
		home, down = button.Position, true
		if pulse then
			pulse:Cancel()
		end
		tween(scale, 0.05, { Scale = 0.92 })
		button.Position = home + UDim2.fromOffset(0, 3)
		play("press")
	end)
	button.MouseButton1Up:Connect(up)
	button.MouseLeave:Connect(up)
	if props.OnPress then
		button.Activated:Connect(props.OnPress)
	end
	if pulse then
		pulse:Play()
	end
	button.Parent = props.Parent
	return button
end

function Theme.Badge(on: GuiObject, text: number | string): ImageLabel
	local badge = (on:FindFirstChild("Badge") :: ImageLabel?) or Instance.new("ImageLabel")
	badge.Name = "Badge"
	badge.AnchorPoint = Vector2.new(0.5, 0.5)
	badge.Position = UDim2.new(1, -5, 0, 5)
	badge.Size = UDim2.fromOffset(30, 30)
	badge.ZIndex = on.ZIndex + 3
	badge.Visible = text ~= 0
	Theme.Paint(badge, "badge")
	badge:ClearAllChildren()
	Theme.Text({ Parent = badge, Text = tostring(text), High = 17, Color = Color3.new(1, 1, 1), Size = UDim2.fromScale(0.8, 0.7), Position = UDim2.fromScale(0.5, 0.5), Anchor = Vector2.new(0.5, 0.5), ZIndex = badge.ZIndex + 1 })
	badge.Parent = on
	return badge
end

-- A window in the middle of the screen. Returns the window, the empty space inside it, and how to open and close it.
function Theme.Window(props: { Parent: Instance?, Title: string, Size: Vector2?, OnClose: (() -> ())? }): { Frame: ImageLabel, Inside: Frame, Open: () -> (), Close: () -> () }
	local size = props.Size or Vector2.new(620, 440)
	local frame = Instance.new("ImageLabel")
	frame.Name = props.Title
	frame.AnchorPoint = Vector2.new(0.5, 0.5)
	frame.Position = UDim2.fromScale(0.5, 0.52)
	frame.Size = UDim2.fromOffset(size.X, size.Y)
	frame.ZIndex = 10
	frame.Active = true
	frame.Visible = false
	Theme.Paint(frame, "panel")
	local scale = Instance.new("UIScale")
	scale.Parent = frame

	local head = Instance.new("ImageLabel")
	head.Name = "Header"
	head.Position = UDim2.fromOffset(20, -28)
	head.Size = UDim2.new(1, -40, 0, 84)
	head.ZIndex = 11
	Theme.Paint(head, "header")
	head.Parent = frame
	Theme.Text({ Parent = head, Text = props.Title, High = 38, Color = Color3.new(1, 1, 1), Size = UDim2.new(1, -120, 0.6, 0), Position = UDim2.fromScale(0.5, 0.47), Anchor = Vector2.new(0.5, 0.5), ZIndex = 12 })

	local inside = Instance.new("Frame")
	inside.Name = "Inside"
	inside.BackgroundTransparency = 1
	inside.Position = UDim2.fromOffset(28, 72)
	inside.Size = UDim2.new(1, -56, 1, -100)
	inside.ZIndex = 11
	inside.Parent = frame

	local window: any = { Frame = frame, Inside = inside }
	function window.Open()
		frame.Visible = true
		scale.Scale = 0.86
		tween(scale, 0.3, { Scale = 1 }, Enum.EasingStyle.Back)
		play("open")
	end
	function window.Close()
		play("close")
		tween(scale, 0.15, { Scale = 0.86 }, Enum.EasingStyle.Quad, Enum.EasingDirection.In).Completed:Once(function()
			frame.Visible = false
		end)
		if props.OnClose then
			props.OnClose()
		end
	end
	local close = Instance.new("ImageButton")
	close.Name = "Close"
	close.AnchorPoint = Vector2.new(0.5, 0.5)
	close.Position = UDim2.new(1, -8, 0, -4)
	close.Size = UDim2.fromOffset(60, 60)
	close.ZIndex = 14
	Theme.Paint(close, "close")
	if IMAGE == "" then
		Theme.Text({ Parent = close, Text = "X", High = 34, Color = Color3.new(1, 1, 1), Size = UDim2.fromScale(1, 1), ZIndex = 15 })
	end
	close.Activated:Connect(window.Close)
	close.Parent = frame
	frame.Parent = props.Parent
	return window
end

function Theme.Slot(props: { Parent: Instance?, Size: UDim2?, Icon: string?, Text: string?, Rarity: string?, On: boolean?, Order: number?, OnPress: (() -> ())? }): ImageButton
	local slot = Instance.new("ImageButton")
	slot.Name = props.Text or "Slot"
	slot.AutoButtonColor = false
	slot.Size = props.Size or UDim2.fromOffset(64, 64)
	slot.LayoutOrder = props.Order or 0
	slot.ZIndex = 12
	Theme.Paint(slot, if props.On then "slot_on" else "slot")
	if props.Icon then
		local icon = Instance.new("ImageLabel")
		icon.Name = "Icon"
		icon.BackgroundTransparency = 1
		icon.Image = props.Icon
		icon.ScaleType = Enum.ScaleType.Fit
		icon.AnchorPoint = Vector2.new(0.5, 0.5)
		icon.Position = UDim2.fromScale(0.5, if props.Text then 0.42 else 0.5)
		icon.Size = UDim2.fromScale(0.8, 0.8)
		icon.ZIndex = 13
		icon.Parent = slot
	end
	if props.Text then
		Theme.Text({ Parent = slot, Text = props.Text, High = 18, Color = if props.Rarity then (Theme.Rarity :: any)[props.Rarity] else Color3.new(1, 1, 1), Size = UDim2.new(1, -10, 0.24, 0), Position = UDim2.fromScale(0.5, 0.96), Anchor = Vector2.new(0.5, 1), ZIndex = 14 })
	end
	if props.OnPress then
		slot.Activated:Connect(function()
			play("press");
			(props.OnPress :: () -> ())()
		end)
	end
	slot.Parent = props.Parent
	return slot
end

-- A bar that fills. Call the second thing it returns with a number from 0 to 1.
function Theme.Bar(props: { Parent: Instance?, Size: UDim2?, Position: UDim2?, Anchor: Vector2? }): (ImageLabel, (number) -> ())
	local back = Instance.new("ImageLabel")
	back.Name = "Bar"
	back.Size = props.Size or UDim2.fromOffset(300, 34)
	back.Position = props.Position or UDim2.new()
	back.AnchorPoint = props.Anchor or Vector2.zero
	Theme.Paint(back, "bar")
	local clip = Instance.new("Frame")
	clip.BackgroundTransparency = 1
	clip.ClipsDescendants = true
	clip.Size = UDim2.fromScale(0, 1)
	clip.Parent = back
	local fill = Instance.new("ImageLabel")
	fill.Name = "Fill"
	fill.Size = UDim2.fromOffset(back.Size.X.Offset, back.Size.Y.Offset)
	Theme.Paint(fill, "fill")
	fill.Parent = clip
	back.Parent = props.Parent
	return back, function(share: number)
		fill.Size = UDim2.fromOffset(back.AbsoluteSize.X, back.AbsoluteSize.Y)
		tween(clip, 0.25, { Size = UDim2.fromScale(math.clamp(share, 0, 1), 1) })
	end
end

local STEPS = { "", "K", "M", "B", "T", "Qa", "Qi", "Sx", "Sp", "Oc", "No", "Dc" }
function Theme.Short(n: number): string
	local step = 1
	while math.abs(n) >= 1000 and step < #STEPS do
		n /= 1000
		step += 1
	end
	if step == 1 then
		return tostring(math.floor(n))
	end
	return (string.gsub(string.format("%.1f", math.floor(n * 10) / 10), "%.0$", "")) .. STEPS[step]
end

-- Counts up to a new number and pops, so money feels good.
function Theme.CountTo(label: TextLabel, from: number, to: number, before: string?)
	local value = Instance.new("NumberValue")
	value.Value = from
	local scale = label:FindFirstChildOfClass("UIScale") or Instance.new("UIScale")
	scale.Parent = label
	value.Changed:Connect(function(now)
		label.Text = (before or "") .. Theme.Short(now)
	end)
	tween(value, 0.4, { Value = to }).Completed:Once(function()
		label.Text = (before or "") .. Theme.Short(to)
		value:Destroy()
	end)
	scale.Scale = 1.15
	tween(scale, 0.3, { Scale = 1 }, Enum.EasingStyle.Back)
end

-- Says what just happened, then gets out of the way.
function Theme.Toast(gui: ScreenGui, text: string, color: Color3?)
	local holder = gui:FindFirstChild("Toasts") :: Frame?
	if not holder then
		local new = Instance.new("Frame")
		new.Name = "Toasts"
		new.BackgroundTransparency = 1
		new.AnchorPoint = Vector2.new(0.5, 0)
		new.Position = UDim2.fromScale(0.5, 0.18)
		new.Size = UDim2.fromOffset(460, 200)
		local list = Instance.new("UIListLayout")
		list.HorizontalAlignment = Enum.HorizontalAlignment.Center
		list.Padding = UDim.new(0, 4)
		list.Parent = new
		new.Parent = gui
		holder = new
	end
	local label = Theme.Text({ Parent = holder, Text = text, High = 30, Color = color or Color3.new(1, 1, 1) })
	local scale = Instance.new("UIScale")
	scale.Scale = 0.6
	scale.Parent = label
	tween(scale, 0.25, { Scale = 1 }, Enum.EasingStyle.Back)
	task.delay(1.3, function()
		tween(label, 0.2, { TextTransparency = 1 })
		local stroke = label:FindFirstChildOfClass("UIStroke")
		if stroke then
			tween(stroke, 0.2, { Transparency = 1 })
		end
		task.wait(0.22)
		label:Destroy()
	end)
end

-- One of these per screen. Everything is drawn for a screen 720 tall and grows or shrinks to fit the device.
function Theme.Screen(name: string, parent: Instance): ScreenGui
	local gui = Instance.new("ScreenGui")
	gui.Name = name
	gui.ResetOnSpawn = false
	gui.IgnoreGuiInset = true
	gui.ScreenInsets = Enum.ScreenInsets.DeviceSafeInsets
	gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
	local scale = Instance.new("UIScale")
	scale.Parent = gui
	local function fit()
		local camera = workspace.CurrentCamera
		if camera then
			local view = camera.ViewportSize
			scale.Scale = math.clamp(math.min(view.Y / 720, view.X / 1000), 0.55, 1.6)
		end
	end
	if workspace.CurrentCamera then
		workspace.CurrentCamera:GetPropertyChangedSignal("ViewportSize"):Connect(fit)
	end
	fit()
	gui.Parent = parent
	return gui
end

return Theme
