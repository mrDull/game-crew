-- The play bot's moves. Change them together with the game.
local Remotes = game:GetService("ReplicatedStorage"):WaitForChild("Remotes")
return {
	every = 1,
	prompts = false,
	act = function(me)
		Remotes.Act:FireServer("vote", math.random(1, 2))
		local live = me.find("Workspace.Map.Live")
		local stars = live and live:GetChildren() or {}
		if #stars > 0 then
			me.walk(stars[math.random(#stars)].Position, 5)
		end
	end,
	goals = {
		{ name = "First round started", by = 20, check = function(me)
			local live = me.find("Workspace.Map.Live")
			return live and #live:GetChildren() > 0
		end },
		{ name = "Paid for a round", by = 130, check = function(me)
			local cash = me.find("Players." .. me.player.Name .. ".PlayerGui.Game.Cash.Amount")
			return cash and cash.Text ~= "0"
		end },
	},
}
