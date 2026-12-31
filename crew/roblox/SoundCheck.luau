--!strict
-- Measures how every Sound in the game really sounds: loudness, peak and which pitches it's made of.
-- Run it on the client in a playtest. It prints lines that tools/soundsheet.py turns into pictures.
-- It makes its own players and removes them after. Nothing in the game changes.

local SECONDS, STEP, BANDS, MOST = 4, 0.05, 24, 200

local seen: { [string]: boolean } = {}
local list: { { name: string, id: string } } = {}
for _, thing in game:GetDescendants() do
	if thing:IsA("Sound") and thing.SoundId ~= "" and not seen[thing.SoundId] and #list < MOST then
		seen[thing.SoundId] = true
		table.insert(list, { name = thing:GetFullName(), id = thing.SoundId })
	end
end

local folder = Instance.new("Folder")
folder.Name = "SoundCheck"
folder.Parent = game:GetService("SoundService")

for number, sound in list do
	local player = Instance.new("AudioPlayer")
	local meter = Instance.new("AudioAnalyzer")
	local wire = Instance.new("Wire")
	player.Asset = sound.id
	wire.SourceInstance, wire.TargetInstance = player, meter
	player.Parent, meter.Parent, wire.Parent = folder, folder, folder

	local give = os.clock() + 8
	while not player.IsReady and os.clock() < give do
		task.wait(0.1)
	end
	if player.IsReady then
		player:Play()
		local began = os.clock()
		while os.clock() - began < math.min(SECONDS, player.TimeLength + 0.2) do
			task.wait(STEP)
			local bins = meter:GetSpectrum()
			local out = table.create(BANDS, 0)
			for i, value in bins do
				-- Wider bands higher up, the way ears hear it.
				local band = math.clamp(math.ceil(BANDS * math.log(i + 1) / math.log(#bins + 1)), 1, BANDS)
				out[band] = math.max(out[band], value)
			end
			for i, value in out do
				out[i] = math.round(value * 1e5) / 1e5
			end
			print(string.format("SOUNDCHECK|%d|%s|%s|%.2f|%.5f|%.5f|%s", number, (sound.name:gsub("|", "/")), sound.id, os.clock() - began, meter.RmsLevel, meter.PeakLevel, table.concat(out, ",")))
		end
	else
		print(string.format("SOUNDCHECK|%d|%s|%s|missing", number, (sound.name:gsub("|", "/")), sound.id))
	end
	wire:Destroy()
	player:Destroy()
	meter:Destroy()
end
folder:Destroy()
print("SOUNDCHECK|done|" .. #list)
