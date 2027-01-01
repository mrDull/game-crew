--!strict
local Screen = { show = {} :: any }
local kit: any
local cards: { TextButton } = {}
local WORDS = { waiting = "Waiting for more players", vote = "Pick the next round", ready = "Get ready", results = "Next round soon" }
function Screen.start(with: any)
	kit = with
	for i = 1, 2 do
		cards[i] = kit.button(kit.gui, `Vote{i}`, "", UDim2.new(0.5, (i * 2 - 3) * 6, 1, -24), UDim2.new(0.42, 0, 0, 92), Vector2.new(if i == 1 then 1 else 0, 1), function()
			kit.act("vote", i)
		end)
		local most = Instance.new("UISizeConstraint")
		most.MaxSize = Vector2.new(280, 92)
		most.Parent = cards[i]
	end
end
function Screen.state(view: any)
	local playing = view.phase == "playing"
	kit.goal(if playing then `{view.about}{if view.score then `: {view.score}` else ""}{if view.alive then "" else " (watching)"}` else WORDS[view.phase] or "", if view.phase ~= "waiting" then view.ends else nil)
	for i, card in cards do
		local choice = view.votes[i]
		card.Visible = view.phase == "vote" and choice ~= nil
		if choice then
			card.Text = `{choice.name}\n{choice.about}\n{choice.votes} votes`
			card.TextSize = 16
			card.BackgroundColor3 = if view.voted == i then Color3.fromRGB(255, 210, 90) else Color3.fromRGB(120, 214, 140)
		end
	end
end
function Screen.show.out(why: string?)
	kit.toast(why or "You're out", "bad")
end
function Screen.show.star(many: number)
	kit.toast(`{many} stars`, "good")
end
function Screen.show.results(names: { string })
	kit.toast(if names[1] then `{names[1]} wins!` else "Nobody won that one", "info")
end
return Screen
