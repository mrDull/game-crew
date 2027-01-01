--!strict
-- The screen: money, what to do now, a clock, messages and buttons. Plain on purpose. Rebuild it in your game's own style.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local Rules = require(ReplicatedStorage.Shared.Rules)
local Screen = require(script.Parent.Screen) :: any
local remotes = ReplicatedStorage.Remotes
local player = Players.LocalPlayer

local gui = Instance.new("ScreenGui")
gui.Name, gui.ResetOnSpawn, gui.ScreenInsets = "Game", false, Enum.ScreenInsets.DeviceSafeInsets
gui.Parent = player:WaitForChild("PlayerGui")

local kit = { gui = gui, remotes = remotes, Rules = Rules }

local function rounded(item: GuiObject, by: number)
	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(0, by)
	corner.Parent = item
end

function kit.box(parent: Instance, name: string, at: UDim2, size: UDim2, anchor: Vector2, color: Color3?, clear: number?): Frame
	local item = Instance.new("Frame")
	item.Name, item.Position, item.Size, item.AnchorPoint = name, at, size, anchor
	item.BackgroundColor3, item.BackgroundTransparency, item.BorderSizePixel = color or Color3.fromRGB(24, 26, 34), clear or 0.15, 0
	rounded(item, 12)
	item.Parent = parent
	return item
end

function kit.text(parent: Instance, name: string, text: string, size: number): TextLabel
	local item = Instance.new("TextLabel")
	item.Name, item.Text, item.TextSize = name, text, size
	item.Size, item.BackgroundTransparency = UDim2.fromScale(1, 1), 1
	item.TextColor3, item.FontFace, item.TextWrapped = Color3.new(1, 1, 1), Font.fromEnum(Enum.Font.BuilderSansBold), true
	item.Parent = parent
	return item
end

function kit.button(parent: Instance, name: string, text: string, at: UDim2, size: UDim2, anchor: Vector2, press: () -> ()): TextButton
	local item = Instance.new("TextButton")
	item.Name, item.Text, item.Position, item.Size, item.AnchorPoint = name, text, at, size, anchor
	item.TextSize, item.FontFace, item.TextColor3, item.TextWrapped = 20, Font.fromEnum(Enum.Font.BuilderSansBold), Color3.fromRGB(20, 24, 30), true
	item.BackgroundColor3, item.BorderSizePixel = Color3.fromRGB(120, 214, 140), 0
	rounded(item, 12)
	local scale = Instance.new("UIScale")
	scale.Parent = item
	item.Activated:Connect(function()
		scale.Scale = 0.92
		TweenService:Create(scale, TweenInfo.new(0.18, Enum.EasingStyle.Back), { Scale = 1 }):Play()
		press()
	end)
	item.Parent = parent
	return item
end

function kit.act(name: string, argument: any?)
	remotes.Act:FireServer(name, argument)
end

function kit.key(code: Enum.KeyCode, press: (down: boolean) -> ())
	UserInputService.InputBegan:Connect(function(input, busy)
		if input.KeyCode == code and not busy then
			press(true)
		end
	end)
	UserInputService.InputEnded:Connect(function(input)
		if input.KeyCode == code then
			press(false)
		end
	end)
end

local cash = kit.box(gui, "Cash", UDim2.new(0, 12, 0.5, 0), UDim2.fromOffset(150, 46), Vector2.new(0, 0.5))
local cashText = kit.text(cash, "Amount", "0", 26)
local goal = kit.box(gui, "Goal", UDim2.new(0.5, 0, 0, 10), UDim2.new(0.5, 0, 0, 58), Vector2.new(0.5, 0))
local limit = Instance.new("UISizeConstraint")
limit.MaxSize, limit.MinSize = Vector2.new(460, 58), Vector2.new(220, 58)
limit.Parent = goal
local goalText = kit.text(goal, "Now", "", 20)
local toastBox = kit.box(gui, "Toast", UDim2.new(0.5, 0, 0, 78), UDim2.fromOffset(300, 44), Vector2.new(0.5, 0))
toastBox.Visible = false
local toastText = kit.text(toastBox, "Words", "", 18)

local showing = 0
local COLORS = { good = Color3.fromRGB(46, 125, 76), bad = Color3.fromRGB(150, 52, 52), info = Color3.fromRGB(24, 26, 34) }
function kit.toast(text: string, kind: string?)
	showing += 1
	local mine = showing
	toastText.Text, toastBox.BackgroundColor3, toastBox.Visible = text, COLORS[kind or "info"] or COLORS.info, true
	task.delay(2.6, function()
		if showing == mine then
			toastBox.Visible = false
		end
	end)
end
function kit.goal(text: string, ends: number?)
	goalText:SetAttribute("Ends", ends)
	goalText:SetAttribute("Words", text)
	goal.Visible = text ~= ""
end
task.spawn(function()
	while true do
		local ends, words = goalText:GetAttribute("Ends"), goalText:GetAttribute("Words") or ""
		goalText.Text = if ends then `{words}\n{Rules.clock((ends :: number) - workspace:GetServerTimeNow())}` else words
		task.wait(0.2)
	end
end)

Screen.start(kit)
local shown = 0
remotes.State.OnClientEvent:Connect(function(view: any)
	if view.cash ~= shown then
		shown = view.cash
		cashText.Text = Rules.short(shown)
	end
	Screen.state(view)
end)
remotes.Show.OnClientEvent:Connect(function(what: string, ...: any)
	if what == "pay" then
		local amount, why = ...
		kit.toast(`+{Rules.short(amount)}{if why then " " .. why else ""}`, "good")
	elseif Screen.show[what] then
		Screen.show[what](...)
	end
end)
remotes.Toast.OnClientEvent:Connect(kit.toast)
