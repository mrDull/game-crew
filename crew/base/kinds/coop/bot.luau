local Remotes = game:GetService("ReplicatedStorage"):WaitForChild("Remotes")
local function zone(me, name) return me.find("Workspace.Map.Zones." .. name) end
return {
	every = 0.4,
	prompts = false,
	walk = false,
	act = function(me)
		local root = me.player.Character and me.player.Character:FindFirstChild("HumanoidRootPart")
		if not root then return end
		local function close(name) return (zone(me, name).Start.Position - root.Position).Magnitude < 70 end
		if close("Gate") then
			me.walk(zone(me, "Gate").Plates:GetChildren()[1].Position, 6)
		elseif close("Yard") then
			for _, box in zone(me, "Yard").Live:GetChildren() do
				if not box:GetAttribute("Held") then
					me.walk(box.Position, 8)
					Remotes.Act:FireServer("pick")
					me.wait(0.3)
					me.walk(zone(me, "Yard").Truck.Position, 10)
					return
				end
			end
		else
			for _, enemy in zone(me, "Camp").Live:GetChildren() do
				me.walk(enemy.Position, 2)
				Remotes.Act:FireServer("swing")
				return
			end
		end
	end,
	goals = {
		{ name = "First part done", by = 45, check = function(me) return me.player.leaderstats.Furthest.Value >= 1 end },
		{ name = "Second part done", by = 150, check = function(me) return me.player.leaderstats.Furthest.Value >= 2 end },
	},
}
