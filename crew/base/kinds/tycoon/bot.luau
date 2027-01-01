local plot
return {
	every = 1,
	prompts = false,
	walk = false,
	act = function(me)
		if not plot then
			for _, one in me.find("Workspace.Map.Plots"):GetChildren() do
				if one:GetAttribute("Owner") == me.player.DisplayName then
					plot = one
				end
			end
			return
		end
		me.walk(plot.Collect.Position, 6)
		local button = plot.Buttons:GetChildren()[1]
		if button then
			me.walk(button.Position, 6)
		end
	end,
	goals = {
		{ name = "First machine", by = 25, check = function() return plot and #plot.Built:GetChildren() >= 1 end },
		{ name = "Three things built", by = 130, check = function() return plot and #plot.Built:GetChildren() >= 3 end },
	},
}
