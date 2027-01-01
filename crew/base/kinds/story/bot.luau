local Remotes = game:GetService("ReplicatedStorage"):WaitForChild("Remotes")
return {
	every = 0.5,
	walk = false,
	prompts = false,
	act = function(me)
		Remotes.Act:FireServer("skip")
		Remotes.Act:FireServer("vote", 2)
		local goal = me.find("Players." .. me.player.Name .. ".PlayerGui.Game.Goal.Now")
		local says = goal and goal.Text or ""
		for words, spot in { ["Sit down"] = "Table", ["fuse box"] = "Fusebox", ["the door"] = "Door", ["to the car"] = "Car" } do
			if string.find(says, words) then
				local part = me.find("Workspace.Map.Spots." .. spot)
				me.walk(part.Position, 15)
				local prompt = part:FindFirstChildOfClass("ProximityPrompt")
				if prompt and prompt.Enabled then
					prompt:InputHoldBegin()
					me.wait(prompt.HoldDuration + 0.2)
					prompt:InputHoldEnd()
				end
			end
		end
	end,
	goals = {
		{ name = "Sat down", by = 60, check = function(me)
			local root = me.player.Character and me.player.Character:FindFirstChild("HumanoidRootPart")
			return root and (root.Position - me.find("Workspace.Map.Spots.Table").Position).Magnitude < 15
		end },
		{ name = "First ending", by = 170, check = function(me) return me.player.leaderstats.Endings.Value >= 1 end },
	},
}
