--!strict
local Screen = { show = {} :: any }
local kit: any
local main: TextButton
local carrying, part = false, 0
local USE = { "", "pick", "swing" }
function Screen.start(with: any)
	kit = with
	local function use()
		kit.act(if carrying then "drop" elseif part == 3 then "swing" else "pick")
	end
	main = kit.button(kit.gui, "Use", "Pick up", UDim2.new(1, -24, 1, -110), UDim2.fromOffset(96, 72), Vector2.new(1, 1), use)
	kit.key(Enum.KeyCode.E, function(down)
		if down then
			use()
		end
	end)
end
function Screen.state(view: any)
	carrying, part = view.carrying, view.part
	main.Visible = view.going and (USE[view.part] or "") ~= ""
	main.Text = if carrying then "Put down" elseif part == 3 then "Swing" else "Pick up"
	kit.goal(if view.going then `{view.name} ({math.floor(view.progress)} of {view.need}). {view.lives} chances left` else "Get ready for the next part", if view.going then view.ends else nil)
end
function Screen.show.delivered(who: string)
	kit.toast(`{who} brought one in`, "good")
end
function Screen.show.hurt()
	kit.toast("The fire got hit!", "bad")
end
function Screen.show.hit(at: Vector3, gone: boolean) end -- put the hit effect here
function Screen.show.lost(left: number)
	kit.toast(if left > 0 then `So close! {left} chances left` else "That was the last chance", "bad")
end
function Screen.show.finished()
	kit.toast("You made it! Everyone wins", "good")
end
function Screen.show.over(at: number)
	kit.toast(`You got to part {at}`, "info")
end
return Screen
