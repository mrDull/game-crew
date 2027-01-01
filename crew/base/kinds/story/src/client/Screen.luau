--!strict
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")
local Screen = { show = {} :: any }
local kit: any
local talk: Frame
local who: TextLabel
local says: TextLabel
local options: { TextButton } = {}
local last = ""
function Screen.start(with: any)
	kit = with
	talk = kit.box(kit.gui, "Talk", UDim2.new(0.5, 0, 1, -24), UDim2.new(0.8, 0, 0, 112), Vector2.new(0.5, 1))
	local most = Instance.new("UISizeConstraint")
	most.MaxSize = Vector2.new(640, 112)
	most.Parent = talk
	who = kit.text(talk, "Who", "", 20)
	who.Size, who.Position, who.TextXAlignment, who.TextColor3 = UDim2.new(1, -32, 0, 28), UDim2.fromOffset(16, 8), Enum.TextXAlignment.Left, Color3.fromRGB(255, 214, 140)
	says = kit.text(talk, "Says", "", 21)
	says.Size, says.Position, says.TextXAlignment, says.TextYAlignment = UDim2.new(1, -32, 1, -44), UDim2.fromOffset(16, 36), Enum.TextXAlignment.Left, Enum.TextYAlignment.Top
	local skip = kit.button(talk, "Skip", "Next", UDim2.new(1, -8, 0, 8), UDim2.fromOffset(72, 44), Vector2.new(1, 0), function()
		kit.act("skip")
	end)
	skip.TextSize = 16
	for i = 1, 3 do
		options[i] = kit.button(kit.gui, `Option{i}`, "", UDim2.new(0.5, 0, 1, -24 - (3 - i) * 62), UDim2.new(0.8, 0, 0, 54), Vector2.new(0.5, 1), function()
			kit.act("vote", i)
		end)
		local cap = Instance.new("UISizeConstraint")
		cap.MaxSize = Vector2.new(420, 54)
		cap.Parent = options[i]
	end
end
function Screen.state(view: any)
	talk.Visible = view.kind == "say"
	if view.kind == "say" and view.text ~= last then
		last, who.Text, says.Text = view.text, view.who or "", view.text
		says.MaxVisibleGraphemes = 0
		TweenService:Create(says, TweenInfo.new(#view.text * 0.03, Enum.EasingStyle.Linear), { MaxVisibleGraphemes = #view.text }):Play()
	end
	for i, button in options do
		local option = view.votes[i]
		button.Visible = option ~= nil
		if option then
			button.Text = `{option.text} ({option.votes})`
			button.BackgroundColor3 = if view.voted == i then Color3.fromRGB(255, 210, 90) else Color3.fromRGB(120, 214, 140)
		end
	end
	kit.goal(if view.phase == "lobby" then "The story starts soon" elseif view.kind == "go" or view.kind == "choose" then view.text elseif view.kind == "do" then `{view.text} ({view.done} of {view.times or 1})` else "", if view.ends > 0 then view.ends else nil)
end
function Screen.show.camera(from: string, to: string, seconds: number)
	local camera = Workspace.CurrentCamera
	local spots = Workspace.Map.Cameras
	camera.CameraType = Enum.CameraType.Scriptable
	camera.CFrame = spots[from].CFrame
	TweenService:Create(camera, TweenInfo.new(seconds, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut), { CFrame = spots[to].CFrame }):Play()
	task.delay(seconds, function()
		camera.CameraType = Enum.CameraType.Custom
	end)
end
function Screen.show.picked(text: string)
	kit.toast(text, "info")
end
function Screen.show.ending(text: string, name: string)
	kit.toast(`{text} Ending: {name}`, "good")
end
function Screen.show.hint(spot: string)
	local glow = Instance.new("Highlight")
	glow.Parent = Workspace.Map.Spots[spot]
	task.delay(8, function()
		glow:Destroy()
	end)
end
return Screen
