-- Plays the game with a pretend player and reports when each goal happens. Run by tests/run.py.
local Config, Rules = ...
local function play(skill: number, seed: number)
	local state = seed
	local function random()
		state = (state * 1103515245 + 12345) % 2147483648
		return state / 2147483648
	end
	local p, t, at, marks = Rules.newProfile(), 0, {}, {}
	local function mark(name)
		if not at[name] then
			at[name] = t
			table.insert(marks, { name, t })
		end
	end
	local boosts = { friends = 0, double = false, luck = 1 }
	local bought, last, gap = 0, 0, 0
	while t < 4 * 3600 do
		t += 2.6
		local meter = skill + (1 - skill) * random()
		local distance = Rules.distance(p, meter)
		local zone = Rules.zoneAt(distance)
		local luck = Rules.baseLuck(p) * (if random() < 0.25 then 3 else 1)
		local pet = Rules.roll(zone, luck, random)
		local slot = Rules.keep(p, pet)
		if not slot then
			p.cash += Rules.sellsFor(p, pet)
		end
		p.throws += 1
		p.best = math.max(p.best, distance)
		p.cash += Rules.income(p, boosts) * 2.6
		if zone > 1 then
			mark(`zone {zone} {Config.Zones[zone].name}`)
		end
		if Rules.critter(pet.id).tier == 5 then
			mark("first legendary")
		end
		-- Buys whatever it can afford, cheapest first.
		while true do
			local best, low = nil, math.huge
			for _, which in { "power", "luck", "slots" } do
				local cost = Rules.cost(p, which)
				if cost and cost < low then
					best, low = which, cost
				end
			end
			if not best or not Rules.buy(p, best) then
				break
			end
			bought += 1
			if p.rebirths == 0 then
				gap = math.max(gap, t - last)
			end
			last = t
			if bought == 1 then
				mark("first upgrade")
			end
		end
		if p.cash >= Rules.rebirthCost(p) * 0.999 or (Rules.cost(p, "power") or 1e99) > Rules.rebirthCost(p) then
			if Rules.rebirth(p) then
				mark(`rebirth {p.rebirths}`)
			end
		end
	end
	return marks, gap, p
end
for _, who in { { "careful", 0.7 }, { "careless", 0.2 } } do
	local marks, gap, p = play(who[2], 42)
	print(who[1] .. ` player. Longest wait for an upgrade before rebirth: {math.floor(gap)}s`)
	for _, m in marks do
		print(string.format("  %6.1f min  %s", m[2] / 60, m[1]))
	end
	print(`  after 4 hours: {p.rebirths} rebirths, {Rules.short(p.cash)} cash, {Rules.finishedSets(p)} full sets`)
end
