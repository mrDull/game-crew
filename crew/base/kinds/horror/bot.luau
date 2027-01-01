local Remotes = game:GetService("ReplicatedStorage"):WaitForChild("Remotes")
return {
	every = 0.3,
	prompts = false,
	walk = false,
	act = function(me)
		local box, exit = me.find("Workspace.Map.Box"), me.find("Workspace.Map.Exit")
		local goal = me.find("Players." .. me.player.Name .. ".PlayerGui.Game.Goal.Now")
		local says = goal and goal.Text or ""
		if string.find(says, "Get out") then
			me.walk(exit.Position, 12)
		elseif string.find(says, "in the box") then
			me.walk(box.Position, 15)
			Remotes.Act:FireServer("place")
		else
			local fuse = me.find("Workspace.Map.Live"):GetChildren()[1]
			if fuse then
				me.walk(fuse.Position, 15)
				Remotes.Act:FireServer("take")
			end
		end
	end,
	goals = {
		{ name = "First fuse in the box", by = 75, check = function(me)
			local cash = me.find("Players." .. me.player.Name .. ".PlayerGui.Game.Cash.Amount")
			return cash and cash.Text ~= "0"
		end },
		{ name = "Saw it wake up", by = 60, check = function(me)
			local m = me.find("Workspace.Map.Monster")
			return (m.Position - me.find("Workspace.Map.MonsterStart").Position).Magnitude > 6
		end },
	},
}
