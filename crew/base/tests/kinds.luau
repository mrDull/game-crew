-- Plays each starting game on a pretend server, with two friends and a cheater.
local KIND, Config, Rules, makeData, makeGame, makeMain = ...
local remotes = services.ReplicatedStorage.Remotes
local function check(ok, what)
	print((if ok then "ok    " else "FAIL  ") .. KIND .. ": " .. what)
	if not ok then failed = true end
end
local Map = services.Workspace.Map
local Game
local function boot(jobId)
	game.JobId = jobId
	Players.PlayerAdded, Players.PlayerRemoving, remotes.Act.OnServerEvent = Signal.new(), Signal.new(), Signal.new()
	local Data = makeData({}, function() return Rules end, game, task, os)
	Game = makeGame({}, function(which) return if which.Name == "Rules" then Rules else Config end, game, task, os, Instance)
	local parts = { Config = Config, Rules = Rules, Data = Data, Game = Game }
	run(function()
		makeMain({ Parent = { Data = "Data", Game = "Game" } }, function(which) return parts[if type(which) == "string" then which else which.Name] end, game, task, os, Instance)
	end)
end
local function state(p) return remotes.State.data.sent[p.UserId][1] end
local function put(p, at) p.Character:PivotTo(CFrame.new(at + Vector3.new(0, 1, 0))) end
local function act(p, ...) remotes.Act.OnServerEvent:Fire(p, ...) advance(0.15) end
local function touch(thing, p) if not thing then for _, t in problems do print(t) end end thing.Touched:Fire(p.Character:FindFirstChild("HumanoidRootPart")) end
local function join(id, name) local p = person(id, name) Players.PlayerAdded:Fire(p) advance(0.3) return p end
local function junk(p)
	for _, bad in { 1 / 0, -1, 0 / 0, "x", {}, 99, true } do
		for name in Game.acts do act(p, name, bad) end
		act(p, bad, bad)
	end
end

local PLAYS = {}
function PLAYS.rounds(ann, bob)
	advance(1); check(state(ann).phase == "vote", "a vote starts by itself")
	act(ann, "vote", 1); act(bob, "vote", 1); act(ann, "vote", 2); act(ann, "vote", 1)
	check(state(ann).votes[1].votes == 2 and state(ann).votes[2].votes == 0, "changing your vote doesn't count twice")
	junk(bob); act(bob, "vote", 1)
	advance(13); check(state(ann).phase == "playing" and state(ann).mode == Config.Modes[1].name and #Map.Live:GetChildren() == Config.Modes[1].things, "the round they voted for starts")
	local star = Map.Live:GetChildren()[1]
	touch(star, ann); touch(star, ann); advance(0.3); check(state(ann).score == 1, "one star counts once")
	advance(3.2); check(#Map.Live:GetChildren() == Config.Modes[1].things, "stars come back")
	advance(Config.Modes[1].seconds); check(state(ann).cash == Config.Pay.play + Config.Pay.place[1] and state(bob).cash == Config.Pay.play, "winner and loser get paid")
	local late = join(3, "Cy"); check(state(late).cash == 0, "someone who joins late isn't paid")
	while state(ann).phase ~= "vote" do advance(1) end
	act(ann, "vote", 2); act(bob, "vote", 2); advance(14); check(state(ann).mode == Config.Modes[2].name, "the other kind of round works")
	local tiles = #Map.Live:GetChildren(); touch(Map.Live:GetChildren()[5], ann); advance(1.2); check(#Map.Live:GetChildren() == tiles - 1, "tiles drop")
	put(bob, Vector3.new(0, -60, 160)); advance(0.5); check(not state(bob).alive and state(ann).alive, "falling takes you out")
	put(late, Vector3.new(0, -60, 160)); advance(0.5); check(state(ann).phase == "results" and ann.leaderstats.Wins.Value == 2 and ann.leaderstats.Streak.Value == 2, "last one up wins and the streak grows")
	while state(ann).phase ~= "playing" do advance(1) end
	gone(ann); gone(bob); gone(late); advance(20); check(true, "everybody leaving doesn't break it")
end
function PLAYS.tycoon(ann, bob)
	local plot = Map.Plots:GetChildren()[1]; advance(0.2)
	check(plot:GetAttribute("Owner") == "Ann" and #plot.Buttons:GetChildren() == 1, "you get a plot with one button")
	local b = plot.Buttons:GetChildren()[1]; touch(b, bob); check(#plot.Built:GetChildren() == 0, "other people can't press your buttons"); touch(b, ann); touch(b, ann)
	check(#plot.Built:GetChildren() == 1 and state(ann).cash == Config.Free, "the first one is free and only comes once")
	touch(plot.Buttons:GetChildren()[1], ann); check(#plot.Built:GetChildren() == 1, "can't buy without the money")
	advance(20); touch(plot.Collect, bob); check(state(ann).cash == Config.Free, "other people can't take your cash"); touch(plot.Collect, ann); advance(0.1); check(state(ann).cash >= Config.Free + 36, "collecting pays what it made")
	junk(ann); act(ann, "rebirth"); check(state(ann).rebirths == 0, "can't start over before it's built")
	local began = clock
	while not state(ann).done and clock - began < 3600 do touch(plot.Collect, ann); advance(1); local n = plot.Buttons:GetChildren()[1] if n then touch(n, ann) end end
	check(state(ann).done and #plot.Built:GetChildren() == #Config.Items, "everything can be built"); print(string.format("      all built after %d minutes of collecting", (clock - began) // 60))
	while state(ann).cash < state(ann).rebirth do advance(5); touch(plot.Collect, ann) end
	act(ann, "rebirth"); check(state(ann).rebirths == 1 and #plot.Built:GetChildren() == 0 and ann.leaderstats.Rebirths.Value == 1, "starting over works")
	touch(plot.Buttons:GetChildren()[1], ann); advance(5); gone(ann); advance(1); check(plot:GetAttribute("Owner") == nil and #plot.Built:GetChildren() == 0, "the plot is free again")
	advance(600); ann = join(1, "Ann"); advance(2); check(state(ann).rebirths == 1 and state(ann).waiting > 500, "it saved, and earned while you were away")
	for i = 3, 7 do join(i, "P" .. i) end
	check(everyone[#everyone].data.kicked ~= nil, "a seventh player isn't left without a plot")
end
function PLAYS.coop(ann, bob)
	advance(1); local zones = Map.Zones; check(state(ann).part == 1 and state(ann).need == 2, "two players need two plates")
	local plates = zones.Gate.Plates:GetChildren(); put(ann, plates[1].Position); advance(3); check(state(ann).part == 1, "one person can't do it alone")
	put(bob, plates[2].Position); advance(2.6); check(state(ann).cash == Config.Parts[1].pay and state(bob).cash == state(ann).cash, "together it opens and pays both")
	advance(6); check(state(ann).part == 2 and #zones.Yard.Live:GetChildren() == 4, "boxes for two people"); junk(bob)
	for i = 1, 4 do
		local who = if i % 2 == 0 then ann else bob
		local box for _, b2 in zones.Yard.Live:GetChildren() do if not b2:GetAttribute("Held") then box = b2 end end
		act(who, "pick"); check(not state(who).carrying, "can't grab from far away")
		put(who, box.Position); act(who, "pick"); check(state(who).carrying, "picked up"); act(who, "drop"); act(who, "pick"); put(who, zones.Yard.Truck.Position); advance(0.6); put(who, zones.Yard.Start.Position)
	end
	check(ann.leaderstats.Furthest.Value == 2, "all boxes delivered"); advance(6); check(state(ann).part == 3, "the fire")
	put(ann, Vector3.new(500, 0, 0)); put(bob, Vector3.new(500, 0, 0)); advance(44); check(state(ann).lives == Config.Lives - 1, "nobody defending costs a chance"); advance(6)
	local began = clock
	while state(ann).part == 3 and clock - began < 60 and ann.leaderstats.Finished.Value == 0 do
		for _, e in zones.Camp.Live:GetChildren() do put(ann, e.Position); act(ann, "swing"); break end
		for i, e in zones.Camp.Live:GetChildren() do if i == 2 then put(bob, e.Position); act(bob, "swing") end end
		advance(0.25)
	end
	check(ann.leaderstats.Finished.Value == 1 and bob.leaderstats.Finished.Value == 1, "defending it finishes the run"); advance(12); check(state(ann).part == 1, "and a new run starts")
	gone(bob); advance(1); gone(ann); advance(10); check(true, "leaving doesn't break it")
end
function PLAYS.horror(ann, bob)
	advance(Config.Night.ready + 1); check(state(ann).phase == "night" and #Map.Live:GetChildren() == Config.Night.find + 1, "the night starts with fuses out")
	put(ann, Vector3.new(0, 1, 200)); act(ann, "take"); check(not state(ann).holding, "can't take one from far away"); junk(bob)
	local function fetch(p) put(p, Map.Live:GetChildren()[1].Position); act(p, "take"); put(p, Map.Box.Position); act(p, "place") end
	act(ann, "place"); check(state(ann).placed == 0, "can't place nothing"); fetch(ann); check(state(ann).placed == 1 and state(ann).cash == Config.Pay.fuse, "a fuse in the box counts and pays")
	put(ann, Vector3.new(-70, 1, 70)); put(bob, Vector3.new(-70, 1, 60)); advance(22); check(Game.it.mood ~= "sleep", "it wakes up")
	Game.it.mood = "wander"; act(ann, "run", true); Map.Monster.CFrame = CFrame.new(-40, 3.5, 70); Game.it.facing = Vector3.new(1, 0, 0); advance(0.3); check(Game.it.mood == "listen" and state(ann).breath < 1, "it hears you run"); act(ann, "run", false)
	Map.Monster.CFrame = CFrame.new(40, 3.5, 70); Game.it.mood, Game.it.goal = "wander", nil; Game.it.facing = Vector3.new(1, 0, 0); put(ann, Vector3.new(0, 1, 70)); advance(0.2); check(Game.it.mood ~= "chase", "it can't see behind itself")
	Game.it.facing, Game.it.mood = Vector3.new(-1, 0, 0), "listen"; Game.it.goal = Vector3.new(-50, 3, 70); Game.it.nextPath = 0; advance(0.3); check(Game.it.mood == "chase", "it chases who it sees")
	local locker = Map.Lockers:GetChildren()[1].Door; put(bob, locker.Position); act(bob, "hide"); check(state(bob).hiding, "you can hide"); Game.it.facing = Vector3.new(-1, 0, 0)
	advance(6); check(not state(ann).alive, "it catches someone who stands still")
	Map.Monster.CFrame = CFrame.new(locker.Position + Vector3.new(0, 0, -4)); advance(1); check(state(bob).alive, "it walks past a hidden player"); act(bob, "hide")
	for _ = 1, 3 do Game.it.mood = "sleep"; fetch(bob) end
	check(state(bob).phase == "open" and not Map.Exit.CanCollide, "the door opens"); Game.it.mood = "sleep"; put(bob, Map.Exit.Position); advance(0.5); check(bob.leaderstats.Escapes.Value == 1 and ann.leaderstats.Escapes.Value == 0, "getting out counts for who got out")
	check(state(ann).phase == "results", "the night ends"); advance(20); check(state(ann).phase == "night" and state(ann).alive, "and the next one starts"); fetch(ann); gone(ann); gone(bob); advance(10); check(true, "leaving doesn't break it")
end
function PLAYS.story(ann, bob)
	local function until_(kind, most) local from = clock while state(ann).kind ~= kind and clock - from < (most or 60) do act(ann, "skip"); act(bob, "skip") advance(0.2) end return state(ann).kind == kind end
	local S = Map.Spots
	check(until_("go"), "it starts and gets to the first thing to do"); put(ann, S.Table.Position); advance(1); check(state(ann).kind == "go", "waits for everybody"); put(bob, S.Table.Position); advance(0.5); check(state(ann).kind == "say", "then goes on")
	check(until_("do"), "the fuse box"); local pr = S.Fusebox:FindFirstChildOfClass("ProximityPrompt"); check(pr.Enabled, "its prompt is on"); pr.Triggered:Fire(ann); advance(0.3); check(state(ann).kind == "do", "far away doesn't count"); put(ann, S.Fusebox.Position); pr.Triggered:Fire(ann); advance(0.3); check(not pr.Enabled, "and off after")
	check(until_("choose"), "a choice"); junk(bob); act(ann, "vote", 1); act(bob, "vote", 1); advance(0.5); check(until_("do"), "the choice changes the story"); put(ann, S.Door.Position); for _ = 1, 3 do S.Door:FindFirstChildOfClass("ProximityPrompt").Triggered:Fire(ann) end
	advance(1); check(ann.leaderstats.Endings.Value == 1 and state(ann).cash == Config.Pay.new, "the first ending pays"); advance(9); check(state(ann).phase == "lobby", "back to the start")
	check(until_("go"), "again"); gone(bob); advance(125); check(until_("do"), "someone who wanders off gets pulled along"); pr.Triggered:Fire(ann); put(ann, S.Fusebox.Position); pr.Triggered:Fire(ann); advance(0.3); check(until_("choose"), "choice"); act(ann, "vote", 2); advance(0.5); check(state(ann).kind == "go", "jumps to the other way"); put(ann, S.Car.Position); advance(1); check(ann.leaderstats.Endings.Value == 2, "both endings collected")
	gone(ann); advance(20); ann = join(1, "Ann"); advance(1); check(ann.leaderstats.Endings.Value == 2, "endings are saved")
end

boot("server-a")
local ann, bob = join(1, "Ann"), join(2, "Bob")
PLAYS[KIND](ann, bob)
-- saving, for every kind
local zed = join(50, "Zed"); gone(zed); advance(1); check(store["50"] and store["50"].lock == nil, "leaving saves and lets go")
for _, text in problems do print("PROBLEM " .. text) failed = true end
if failed then error("something failed") end
print("ALL OK " .. KIND)
