--!strict
-- Shows where new players quit during their first session.
-- Results: Creator Dashboard > Analytics > Funnels. Roblox only records them in published games.
--
-- Put this ModuleScript in ServerScriptService, then from server scripts:
--   local Funnel = require(ServerScriptService.OnboardingFunnel)
--   Funnel.start(player)                 -- once their data loads, only if they're brand new
--   Funnel.reach(player, "FirstReward")  -- as often as you like, only the first one counts
--
-- Call it from the server when the thing really happens. Don't let the client report steps.

local AnalyticsService = game:GetService("AnalyticsService")
local Players = game:GetService("Players")

-- Edit these to match your game, in the order players should hit them.
-- Once the game is live, don't reorder them or old and new numbers won't line up.
local STEPS = {
	"Joined",
	"FirstAction",
	"FirstReward",
	"FirstLoopDone",
	"FirstUpgrade",
	"SecondLoopDone",
	"SawBigGoal",
}

local stepNumber: { [string]: number } = {}
for number, name in STEPS do
	stepNumber[name] = number
end

local furthest: { [Player]: number } = {}

local Funnel = {}

function Funnel.reach(player: Player, step: string)
	local number = stepNumber[step]
	if not number then
		warn(`OnboardingFunnel: "{step}" isn't in STEPS`)
		return
	end
	local current = furthest[player]
	-- Not a new player, or already past this step.
	if not current or number <= current then
		return
	end
	furthest[player] = number
	local ok, err = pcall(function()
		AnalyticsService:LogOnboardingFunnelStepEvent(player, number, step)
	end)
	if not ok then
		warn(`OnboardingFunnel: {err}`)
	end
end

function Funnel.start(player: Player)
	if furthest[player] or not player:IsDescendantOf(Players) then
		return
	end
	furthest[player] = 0
	Funnel.reach(player, STEPS[1])
end

Players.PlayerRemoving:Connect(function(player: Player)
	furthest[player] = nil
end)

return Funnel
