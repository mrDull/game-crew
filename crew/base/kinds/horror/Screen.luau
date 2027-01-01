--!strict
local Lighting = game:GetService("Lighting")
local Screen = { show = {} :: any }
local kit: any
local view: any = {}
local breath: Frame
local buttons: { [string]: TextButton } = {}
local red: ColorCorrectionEffect
function Screen.start(with: any)
	kit = with
	local function use()
		kit.act(if view.holding then "place" else "take")
	end
	buttons.use = kit.button(kit.gui, "Use", "Grab", UDim2.new(1, -24, 1, -110), UDim2.fromOffset(92, 64), Vector2.new(1, 1), use)
	buttons.hide = kit.button(kit.gui, "Hide", "Hide", UDim2.new(1, -126, 1, -110), UDim2.fromOffset(92, 64), Vector2.new(1, 1), function()
		kit.act("hide")
	end)
	buttons.run = kit.button(kit.gui, "Run", "Run", UDim2.new(1, -24, 1, -184), UDim2.fromOffset(92, 64), Vector2.new(1, 1), function() end)
	buttons.run.MouseButton1Down:Connect(function()
		kit.act("run", true)
	end)
	buttons.run.MouseButton1Up:Connect(function()
		kit.act("run", false)
	end)
	kit.key(Enum.KeyCode.E, function(down)
		if down then
			use()
		end
	end)
	kit.key(Enum.KeyCode.Q, function(down)
		if down then
			kit.act("hide")
		end
	end)
	kit.key(Enum.KeyCode.LeftShift, function(down)
		kit.act("run", down)
	end)
	local bar = kit.box(kit.gui, "Breath", UDim2.new(0.5, 0, 1, -20), UDim2.fromOffset(200, 12), Vector2.new(0.5, 1))
	breath = kit.box(bar, "Left", UDim2.new(), UDim2.fromScale(1, 1), Vector2.zero, Color3.fromRGB(210, 220, 235), 0)
	red = Instance.new("ColorCorrectionEffect")
	red.Name, red.Parent = "Hunted", Lighting
end
function Screen.state(now: any)
	view = now
	local playing = now.alive and (now.phase == "night" or now.phase == "open")
	for _, button in buttons do
		button.Visible = playing
	end
	buttons.use.Text, buttons.hide.Text = if now.holding then "Put in" else "Grab", if now.hiding then "Get out" else "Hide"
	breath.Parent.Visible = playing
	breath.Size = UDim2.fromScale(now.breath, 1)
	red.TintColor = if now.hunted then Color3.fromRGB(255, 190, 185) else Color3.new(1, 1, 1)
	kit.goal(if now.phase == "lobby" then "It starts soon" elseif now.phase == "results" then "The night is over" elseif not now.alive then "You're watching" elseif now.phase == "open" then "The door is open. Get out!" elseif now.holding then "Put the fuse in the box" else `Find the fuses ({now.placed} of {now.need})`, now.ends)
end
function Screen.show.awake()
	kit.toast("Something woke up", "bad")
end
function Screen.show.spotted(id: number)
	kit.toast(if id == game:GetService("Players").LocalPlayer.UserId then "It sees you. RUN" else "It found someone", "bad")
end
function Screen.show.caught()
	kit.toast("It got you", "bad")
end
function Screen.show.took()
	kit.toast("Bring it to the box", "info")
end
function Screen.show.placed(many: number)
	kit.toast(`{many} in the box`, "good")
end
function Screen.show.open()
	kit.toast("The door is open!", "good")
end
function Screen.show.escaped()
	kit.toast("You got out!", "good")
end
function Screen.show.over(many: number)
	kit.toast(if many > 0 then `{many} got out` else "Nobody got out", "info")
end
return Screen
