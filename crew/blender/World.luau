-- Builds the land. Made by blender/world.py. Run it with execute_luau in edit mode.
local NX, NZ, CELL, WATER, SEA = [[NX]], [[NZ]], [[CELL]], [[WATER]], [[SEA]]
local MATS = { [[MATS]] }
local COLORS = { [[COLORS]] }
local Encoding = game:GetService("EncodingService")
local History = game:GetService("ChangeHistoryService")
local terrain = workspace.Terrain
local data = Encoding:Base64Decode(buffer.fromstring("[[DATA]]"))
local recording = History:TryBeginRecording("Land for [[NAME]]")
for name, color in COLORS do
	terrain:SetMaterialColor((Enum.Material :: any)[name], Color3.fromHex(color))
end
local function high(i, j)
	return buffer.readi16(data, (i * NZ + j) * 2) / 50
end
local low, top = math.huge, -math.huge
for i = 0, NX - 1 do
	for j = 0, NZ - 1 do
		local h = high(i, j)
		low, top = math.min(low, h), math.max(top, h)
	end
end
local floor = math.floor((low - 14) / 4) * 4
local ceiling = math.ceil((math.max(top, WATER or -math.huge) + 6) / 4) * 4
local tall = (ceiling - floor) / 4
local water = WATER and WATER + 1.2
local x0, z0 = -(NX - 1) * CELL / 2, -(NZ - 1) * CELL / 2
-- Clear only the box this land fills
terrain:FillBlock(CFrame.new(0, (floor + ceiling) / 2, 0), Vector3.new((NX - 1) * CELL, ceiling - floor, (NZ - 1) * CELL), Enum.Material.Air)
local wide = 32
for i0 = 0, NX - 2, wide do
	local ni = math.min(wide, NX - 1 - i0)
	local mats, fill = table.create(ni), table.create(ni)
	for i = 1, ni do
		mats[i], fill[i] = table.create(tall), table.create(tall)
		for y = 1, tall do
			mats[i][y], fill[i][y] = table.create(NZ - 1), table.create(NZ - 1)
		end
		for j = 1, NZ - 1 do
			local a, b = i0 + i - 1, j - 1
			local h = (high(a, b) + high(a + 1, b) + high(a, b + 1) + high(a + 1, b + 1)) / 4
			local kind = Enum.Material[MATS[buffer.readu8(data, NX * NZ * 2 + a * NZ + b) + 1]]
			for y = 1, tall do
				local bottom = floor + (y - 1) * 4
				local part = math.clamp((h - 2 - bottom) / 4, 0, 1) -- Roblox draws the ground 2 studs above what you fill in. Measured
				local wet = water and (SEA or buffer.readu8(data, NX * NZ * 3 + a * NZ + b) == 1 or h < WATER) and bottom < water
				if part > 0 then
					mats[i][y][j], fill[i][y][j] = if h - bottom > 12 and kind ~= Enum.Material.Rock then Enum.Material.Ground else kind, part
				elseif wet then
					mats[i][y][j], fill[i][y][j] = Enum.Material.Water, math.clamp((water - bottom) / 4, 0, 1)
				else
					mats[i][y][j], fill[i][y][j] = Enum.Material.Air, 0
				end
			end
		end
	end
	local from = Vector3.new(x0 + i0 * CELL, floor, z0)
	terrain:WriteVoxels(Region3.new(from, from + Vector3.new(ni * 4, tall * 4, (NZ - 1) * 4)):ExpandToGrid(4), 4, mats, fill)
	task.wait()
end
terrain.WaterColor, terrain.WaterTransparency, terrain.WaterReflectance, terrain.WaterWaveSize = Color3.fromRGB(38, 92, 104), 0.35, 0.4, 0.08
if recording then
	History:FinishRecording(recording, Enum.FinishRecordingOperation.Commit)
end
return `LAND done: {(NX - 1) * CELL} by {(NZ - 1) * CELL} studs, {tall * 4} high`
--[[CUT]]
-- Makes every different piece once, in ServerStorage.WorldPieces. Made by blender/world.py.
local COLORS = { [[COLORS]] }
local MATS = { [[MATS]] }
local PIECES = {
--[[ROWS]]
}
local Encoding = game:GetService("EncodingService")
local Storage = game:GetService("ServerStorage")
local home = Storage:FindFirstChild("WorldPieces") or Instance.new("Folder")
home.Name = "WorldPieces"
home.Parent = Storage
local made, total = 0, 0
for _, row in PIECES do
	local old = home:FindFirstChild(row[1])
	if old then
		old:Destroy()
	end
	local b, at = Encoding:Base64Decode(buffer.fromstring(row[3])), 0
	local model = Instance.new("Model")
	model.Name = row[1]
	local small = not (string.find(row[1], "_house") or string.find(row[1], "_shop") or string.find(row[1], "_hall") or string.find(row[1], "_tower") or string.find(row[1], "_keep") or string.find(row[1], "_shrine") or string.find(row[1], "bridge"))
	local ground = string.find(row[1], "^grass") or string.find(row[1], "^leaves") or string.find(row[1], "^flowers")
	for _ = 1, row[2] do
		local shape = buffer.readu8(b, at)
		local part = if shape == 1 then Instance.new("WedgePart") else Instance.new("Part")
		if shape == 2 then
			(part :: Part).Shape = Enum.PartType.Cylinder
		end
		part.Name = "Part"
		part.Color = Color3.fromHex(COLORS[buffer.readu16(b, at + 1) + 1])
		part.Material = Enum.Material[MATS[buffer.readu8(b, at + 3) + 1]]
		local size = Vector3.new(buffer.readu16(b, at + 4), buffer.readu16(b, at + 6), buffer.readu16(b, at + 8)) / 200
		part.Size = size
		part.CFrame = CFrame.new(buffer.readi16(b, at + 10) / 200, buffer.readi16(b, at + 12) / 200, buffer.readi16(b, at + 14) / 200,
			buffer.readi16(b, at + 16) / 32000, buffer.readi16(b, at + 18) / 32000, buffer.readi16(b, at + 20) / 32000, buffer.readi16(b, at + 22) / 32000)
		part.Anchored, part.TopSurface, part.BottomSurface = true, Enum.SurfaceType.Smooth, Enum.SurfaceType.Smooth
		if shape == 3 then
			local mesh = Instance.new("SpecialMesh")
			mesh.MeshType = Enum.MeshType.Sphere
			mesh.Parent = part
		end
		-- Leaves, tiles and trim are only there to look at. Fewer things to bump into and fewer shadows keep phones fast.
		local thin = math.min(size.X, size.Y, size.Z) < 0.5 or size.X * size.Y * size.Z < 1.5
		if ground or shape == 3 or thin then
			part.CanCollide, part.CanQuery, part.CanTouch = false, false, false
		end
		if ground or thin and size.Magnitude < 9 then
			part.CastShadow = false
		end
		if part.Material == Enum.Material.Glass then
			part.Transparency, part.Reflectance = 0.35, 0.15
		end
		part.Parent = model
		at += 24
	end
	model.WorldPivot = CFrame.identity
	if small then
		model.LevelOfDetail = Enum.ModelLevelOfDetail.Disabled
	end
	model.Parent = home
	made += 1
	total += row[2]
	if made % 6 == 0 then
		task.wait()
	end
end
return `PIECES done: {made} different ones, {total} parts`
--[[CUT]]
-- Puts copies of the pieces in their places. Made by blender/world.py.
local ROWS = {
--[[ROWS]]
}
local FIRST = [[FIRST]]
local pieces = game:GetService("ServerStorage"):FindFirstChild("WorldPieces")
if not pieces then
	return "Run the pieces scripts first."
end
local History = game:GetService("ChangeHistoryService")
local recording = History:TryBeginRecording("Place [[NAME]]")
local home = workspace:FindFirstChild("[[NAME]]")
if home and FIRST then
	home:Destroy()
	home = nil
end
if not home then
	home = Instance.new("Folder")
	home.Name = "[[NAME]]"
	home.Parent = workspace
end
local missing = {}
for i, row in ROWS do
	local source = pieces:FindFirstChild(row[1])
	if not source then
		missing[row[1]] = true
		continue
	end
	local folder = home:FindFirstChild(row[7]) or Instance.new("Folder")
	folder.Name = row[7]
	folder.Parent = home
	local copy = source:Clone()
	if row[6] ~= 1 then
		copy:ScaleTo(row[6])
	end
	copy:PivotTo(CFrame.new(row[2], row[3], row[4]) * CFrame.Angles(0, math.rad(row[5]), 0))
	if row[8] ~= "" then
		copy.Name = row[8]
	end
	if string.find(row[1], "^lantern") then
		for _, part in copy:GetChildren() do
			if part:IsA("BasePart") and part.Material == Enum.Material.Neon then
				local light = Instance.new("PointLight")
				light.Color, light.Range, light.Brightness = part.Color, 16, 1.1
				light.Parent = part
			end
		end
	end
	copy.Parent = folder
	if i % 25 == 0 then
		task.wait()
	end
end
if recording then
	History:FinishRecording(recording, Enum.FinishRecordingOperation.Commit)
end
local gone = {}
for name in missing do
	table.insert(gone, name)
end
return `PLACE done: {#ROWS} things in workspace.[[NAME]]` .. if #gone > 0 then `. Missing pieces: {table.concat(gone, ", ")}` else ""
--[[CUT]]
-- Light, spawn and the cameras the pictures were taken from. Made by blender/world.py.
local Lighting = game:GetService("Lighting")
local function make(kind, parent)
	local thing = parent:FindFirstChildOfClass(kind) or Instance.new(kind)
	thing.Parent = parent
	return thing
end
Lighting.ClockTime, Lighting.Brightness = [[CLOCK]], [[BRIGHT]]
Lighting.Ambient, Lighting.OutdoorAmbient = Color3.fromHex("[[AMBIENT]]"), Color3.fromHex("[[OUT]]")
Lighting.EnvironmentDiffuseScale, Lighting.EnvironmentSpecularScale, Lighting.ShadowSoftness = 0.6, 0.5, 0.2
local air = make("Atmosphere", Lighting)
air.Density, air.Offset, air.Haze, air.Glare = [[DENSE]], 0.15, [[HAZE]], 0.2
air.Color, air.Decay = Color3.fromHex("[[AIR]]"), Color3.fromHex("[[DECAY]]")
local tint = make("ColorCorrectionEffect", Lighting)
tint.TintColor, tint.Saturation, tint.Contrast = Color3.fromHex("[[TINT]]"), [[SAT]], 0.08
local bloom = make("BloomEffect", Lighting)
bloom.Intensity, bloom.Size, bloom.Threshold = 0.45, 26, 1.6
local rays = make("SunRaysEffect", Lighting)
rays.Intensity, rays.Spread = 0.06, 0.7
local home = workspace:FindFirstChild("[[NAME]]")
if home then
	local spawn = home:FindFirstChildOfClass("SpawnLocation") or Instance.new("SpawnLocation")
	spawn.Size, spawn.Anchored, spawn.Transparency, spawn.CanCollide = Vector3.new(10, 1, 10), true, 1, false
	local at, look = Vector3.new([[SPAWN]]), Vector2.new([[LOOK]])
	spawn.CFrame = CFrame.lookAt(at, Vector3.new(look.X, at.Y, look.Y))
	for _, child in spawn:GetChildren() do
		child:Destroy()
	end
	spawn.Parent = home
end
local VIEWS = {
--[[VIEWS]]
}
local folder = game:GetService("ServerStorage"):FindFirstChild("WorldCameras") or Instance.new("Folder")
folder.Name = "WorldCameras"
folder:ClearAllChildren()
folder.Parent = game:GetService("ServerStorage")
for _, view in VIEWS do
	local value = Instance.new("CFrameValue")
	value.Name, value.Value = view[1], CFrame.lookAt(view[2], view[3])
	value.Parent = folder
end
return `LIGHT done: {#VIEWS} cameras in ServerStorage.WorldCameras`
