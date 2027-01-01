--!strict
local Screen = { show = {} :: any }
local kit: any
local again: TextButton
function Screen.start(with: any)
	kit = with
	again = kit.button(kit.gui, "Rebirth", "", UDim2.new(1, -12, 0.5, 0), UDim2.fromOffset(150, 64), Vector2.new(1, 0.5), function()
		kit.act("rebirth")
	end)
	local function label(button: Instance)
		if button.Name == "Words" or not button:IsA("BasePart") then
			return
		end
		local board = Instance.new("BillboardGui")
		board.Name, board.Size, board.StudsOffset, board.MaxDistance = "Words", UDim2.fromScale(8, 3), Vector3.new(0, 4, 0), 90
		kit.text(board, "Label", button:GetAttribute("Label") or "", 24).TextScaled = true
		board.Parent = button
	end
	for _, plot in workspace:WaitForChild("Map"):WaitForChild("Plots"):GetChildren() do
		plot.Buttons.ChildAdded:Connect(label)
		for _, button in plot.Buttons:GetChildren() do
			label(button)
		end
	end
end
function Screen.state(view: any)
	local short = kit.Rules.short
	again.Visible = view.done
	again.Text = `Start over\n{short(view.rebirth)}`
	kit.goal(if view.done then `All built! {short(view.rebirth)} to start over stronger` elseif view.waiting >= 1 and view.cash < view.next.cost then `Collect {short(view.waiting)} at the yellow pad` else `Next: {view.next.name} for {short(view.next.cost)}`)
end
function Screen.show.built(plot: string, id: string) end -- put the building effect here
function Screen.show.rebirth(times: number)
	kit.toast(`Everything earns {times * 50}% more now`, "good")
end
function Screen.show.away(amount: number)
	kit.toast(`{kit.Rules.short(amount)} is waiting for you`, "good")
end
return Screen
