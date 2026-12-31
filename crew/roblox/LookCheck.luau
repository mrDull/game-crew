--!strict
-- Measures why a place looks bare. Run it with execute_luau in edit mode, or on the client in a playtest for the menus.
-- It only reads. Nothing in the game changes.
-- Set STYLE to the game's style first. A low poly game isn't wrong for having flat buttons.
-- studs, cartoon, low-poly, realistic, painted, anime, voxel, cozy, old-roblox
local STYLE = "studs"

local plainIsFine = STYLE == "low-poly" or STYLE == "anime" or STYLE == "old-roblox" -- calm big faces are part of the look
local flatMenus = plainIsFine or STYLE == "realistic" or STYLE == "cozy" or STYLE == "voxel"
local noOutline = flatMenus
local BIG = if plainIsFine then 24 else 12

local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")

local problems: { string } = {}
local function bad(text: string)
	table.insert(problems, text)
end
local function short(n: number): string
	return tostring(math.round(n * 10) / 10)
end

-- World ---------------------------------------------------------------------
local parts: { BasePart } = {}
for _, thing in workspace:GetDescendants() do
	if thing:IsA("BasePart") and not thing:IsA("Terrain") and thing.Transparency < 0.9 and not thing:FindFirstAncestorWhichIsA("Tool") then
		local model = thing:FindFirstAncestorWhichIsA("Model")
		if not (model and model:FindFirstChildWhichIsA("Humanoid")) then
			table.insert(parts, thing)
		end
	end
end

local function dressed(part: BasePart): boolean
	-- A mesh only counts when something is on it. A big gray cube from Blender is still a big gray cube.
	if part:IsA("MeshPart") and (part.TextureID ~= "" or part:FindFirstChildWhichIsA("SurfaceAppearance") ~= nil) then
		return true
	end
	if part.MaterialVariant ~= "" then
		return true
	end
	return part:IsA("UnionOperation") or part:FindFirstChildWhichIsA("Texture") ~= nil or part:FindFirstChildWhichIsA("Decal") ~= nil
		or part:FindFirstChildWhichIsA("SurfaceAppearance") ~= nil or part:FindFirstChildWhichIsA("SurfaceGui") ~= nil
end

local bare: { { part: BasePart, area: number } } = {}
local colors: { [string]: number } = {}
local kinds, default, glowing = 0, 0, 0
local lowX, highX, lowZ, highZ = math.huge, -math.huge, math.huge, -math.huge
for _, part in parts do
	local size, at = part.Size, part.Position
	local sides = { size.X, size.Y, size.Z }
	table.sort(sides)
	if sides[2] > BIG and sides[3] > BIG and not dressed(part) then
		table.insert(bare, { part = part, area = sides[2] * sides[3] })
	end
	local c = part.Color
	local key = `{math.round(c.R * 12)},{math.round(c.G * 12)},{math.round(c.B * 12)}`
	if colors[key] == nil then
		colors[key] = 0
		kinds += 1
	end
	colors[key] += 1
	if part.BrickColor.Name == "Medium stone grey" then
		default += 1
	end
	if part.Material == Enum.Material.Neon and sides[2] * sides[3] > 40 then
		glowing += 1
	end
	if sides[3] < 1000 then
		lowX, highX = math.min(lowX, at.X - size.X / 2), math.max(highX, at.X + size.X / 2)
		lowZ, highZ = math.min(lowZ, at.Z - size.Z / 2), math.max(highZ, at.Z + size.Z / 2)
	end
end
table.sort(bare, function(a, b)
	return a.area > b.area
end)

print(`LOOK world: {#parts} parts, {kinds} colors, {#bare} big plain faces, {default} still default gray, {glowing} big glowing parts`)
for i = 1, math.min(8, #bare) do
	local part = bare[i].part
	print(`LOOK plain: {part:GetFullName()} is {short(part.Size.X)} x {short(part.Size.Y)} x {short(part.Size.Z)} at {short(part.Position.X)}, {short(part.Position.Y)}, {short(part.Position.Z)}`)
end
if #bare > 0 then
	bad(`{#bare} faces bigger than {BIG} by {BIG} studs have nothing on them. Break them up the way {STYLE} does it.`)
end
if #parts > 20 and kinds < 5 then
	bad(`Only {kinds} colors in the whole map.`)
elseif kinds > 40 then
	bad(`{kinds} different colors. Pick 5 to 8 for each zone.`)
end
if #parts > 0 and default / #parts > 0.1 then
	bad(`{default} parts still have the default gray.`)
end
if glowing > 3 then
	bad(`{glowing} big Neon parts. Keep glow for small things that matter.`)
end

-- How much of the floor has nothing near it.
if #parts > 0 and highX > lowX and highZ > lowZ then
	local step = math.max(8, math.sqrt((highX - lowX) * (highZ - lowZ) / 500))
	local floor, empty = 0, 0
	local top = 0
	for _, part in parts do
		top = math.max(top, part.Position.Y + part.Size.Y / 2)
	end
	local holes: { Vector3 } = {}
	for x = lowX + step / 2, highX, step do
		for z = lowZ + step / 2, highZ, step do
			local from, hit = Vector3.new(x, math.min(top, 400) + 5, z), nil :: RaycastResult?
			local look = RaycastParams.new()
			look.FilterType = Enum.RaycastFilterType.Exclude
			local through: { Instance } = {}
			local above = math.huge
			for _ = 1, 5 do -- down through roofs to the lowest level someone can stand on
				look.FilterDescendantsInstances = through
				local found = workspace:Raycast(from, Vector3.new(0, -1000, 0), look)
				if not found then
					break
				end
				if above - found.Position.Y >= 6 then
					hit = found
				end
				above = found.Position.Y
				table.insert(through, found.Instance)
			end
			if hit and hit.Normal.Y > 0.9 then
				floor += 1
				local close = 0
				for _, near in workspace:GetPartBoundsInRadius(hit.Position + Vector3.new(0, 4, 0), 10) do
					local up = near.Position.Y - hit.Position.Y
					if near ~= hit.Instance and near.Transparency < 0.9 and near.Size.Magnitude > 1 and up + near.Size.Y / 2 > 1 and up - near.Size.Y / 2 < 9 then
						close += 1
					end
				end
				local on = hit.Instance.Size
				if close == 0 and math.max(on.X, on.Z) > 12 then -- standing on a prop isn't empty
					empty += 1
					table.insert(holes, hit.Position)
				end
			end
		end
	end
	if floor > 0 then
		local share = math.round(empty / floor * 100)
		-- The worst hole is the one with the most other empty spots around it.
		local worst, most: Vector3?, number = nil, -1
		for _, spot in holes do
			local around = 0
			for _, other in holes do
				if (other - spot).Magnitude < step * 3.2 then
					around += 1
				end
			end
			if around > most then
				worst, most = spot, around
			end
		end
		print(`LOOK floor: {share}% of it has nothing within 10 studs. The map is {short(highX - lowX)} by {short(highZ - lowZ)} studs`)
		if share > 35 and worst then
			bad(`{share}% of the floor is empty, like around {short(worst.X)}, {short(worst.Y)}, {short(worst.Z)}. Make the space smaller first, then dress what's left.`)
		end
	end
end

-- Flicker: two plain blocks with a face in the same spot, looking the same way.
do
	local blocks: { BasePart } = {}
	for _, part in parts do
		if part:IsA("Part") and part.Shape == Enum.PartType.Block and part.Transparency < 0.5 then
			table.insert(blocks, part)
		end
	end
	local seen, clash, where = {} :: { [BasePart]: boolean }, 0, {} :: { string }
	for i = 1, math.min(#blocks, 4000) do
		local a = blocks[i]
		seen[a] = true
		for _, b in workspace:GetPartBoundsInBox(a.CFrame, a.Size + Vector3.new(0.05, 0.05, 0.05)) do
			if seen[b :: BasePart] or not b:IsA("Part") or b.Shape ~= Enum.PartType.Block or b.Transparency >= 0.5 then
				continue
			end
			local turn = a.CFrame:ToObjectSpace(b.CFrame)
			local x, y, z = turn.RightVector, turn.UpVector, turn.LookVector
			local lined = math.max(math.abs(x.X), math.abs(x.Y), math.abs(x.Z)) > 0.9999 and math.max(math.abs(y.X), math.abs(y.Y), math.abs(y.Z)) > 0.9999
			if not lined then
				continue
			end
			local size, at = b.Size, turn.Position
			local half = Vector3.new(
				math.abs(x.X) * size.X + math.abs(y.X) * size.Y + math.abs(z.X) * size.Z,
				math.abs(x.Y) * size.X + math.abs(y.Y) * size.Y + math.abs(z.Y) * size.Z,
				math.abs(x.Z) * size.X + math.abs(y.Z) * size.Y + math.abs(z.Z) * size.Z
			) / 2
			local mine = { a.Size.X / 2, a.Size.Y / 2, a.Size.Z / 2 }
			local theirs, spot = { half.X, half.Y, half.Z }, { at.X, at.Y, at.Z }
			local over = {}
			for k = 1, 3 do
				over[k] = math.min(mine[k], spot[k] + theirs[k]) - math.max(-mine[k], spot[k] - theirs[k])
			end
			for k = 1, 3 do
				local m, n = k % 3 + 1, (k + 1) % 3 + 1
				local same = math.abs(mine[k] - (spot[k] + theirs[k])) < 0.004 or math.abs(-mine[k] - (spot[k] - theirs[k])) < 0.004
				if same and over[m] > 0.05 and over[n] > 0.05 and over[m] * over[n] > 0.3 and (a.Color ~= b.Color or a.Material ~= b.Material) then
					clash += 1
					if #where < 6 then
						table.insert(where, `{a:GetFullName()} and {b:GetFullName()}`)
					end
					break
				end
			end
		end
	end
	print(`LOOK flicker: {clash} pairs of parts share a face`)
	if clash > 0 then
		bad(`{clash} pairs of parts will flicker (z-fighting): {table.concat(where, "; ")}. Make one 0.05 bigger or smaller on that side.`)
	end
end

-- Light ---------------------------------------------------------------------
local has: { [string]: boolean } = {}
for _, thing in Lighting:GetChildren() do
	has[thing.ClassName] = true
end
print(`LOOK light: {short(Lighting.ClockTime)} o'clock, brightness {short(Lighting.Brightness)}, sky {has.Sky == true}, haze {has.Atmosphere == true}, color grade {has.ColorCorrectionEffect == true}`)
if not has.Atmosphere and STYLE ~= "old-roblox" then
	bad("No Atmosphere, so far things look cut out.")
end
if not has.ColorCorrectionEffect and STYLE ~= "old-roblox" then
	bad("No color grade. The light is Roblox's default.")
end
if Lighting.Ambient == Color3.fromRGB(70, 70, 70) and Lighting.OutdoorAmbient == Color3.fromRGB(70, 70, 70) then
	bad("Shade is the default gray. Tint it toward the sky.")
end

-- Menus ---------------------------------------------------------------------
local home: Instance = game:GetService("StarterGui")
local me = Players.LocalPlayer
if me then
	local mine = me:FindFirstChildOfClass("PlayerGui")
	if mine then
		home = mine
	end
end
local fonts: { [string]: boolean } = {}
local fontKinds, texts, thin, plainButtons, buttons, tiny, leftover, unsized = 0, 0, 0, 0, 0, 0, 0, 0
local names: { string } = {}
local unscaled: { string } = {}
for _, screen in home:GetChildren() do
	if screen:IsA("ScreenGui") and screen:FindFirstChildWhichIsA("GuiButton", true) and not screen:FindFirstChildWhichIsA("UIScale", true) and not screen:FindFirstChildWhichIsA("UIAspectRatioConstraint", true) then
		table.insert(unscaled, screen.Name)
	end
end
for _, thing in home:GetDescendants() do
	if thing:IsA("TextLabel") or thing:IsA("TextButton") or thing:IsA("TextBox") then
		if thing.Text ~= "" and thing.TextTransparency < 1 then
			texts += 1
			local family = thing.FontFace.Family
			if not fonts[family] then
				fonts[family] = true
				fontKinds += 1
			end
			local basic = string.find(family, "SourceSans") or string.find(family, "Arial") or string.find(family, "LegacyArial")
			if basic or not noOutline and (thing:FindFirstChildWhichIsA("UIStroke") == nil and thing.TextStrokeTransparency > 0.6) then
				thin += 1
			end
			if thing.Text == "Label" or thing.Text == "Button" or thing.Text == "TextLabel" then
				leftover += 1
			end
		end
	end
	if thing:IsA("GuiButton") then
		buttons += 1
		local made = thing:FindFirstChildWhichIsA("UIGradient", true) or thing:FindFirstChildWhichIsA("ImageLabel", true) or (thing:IsA("ImageButton") and thing.Image ~= "")
		if not made and not flatMenus then
			plainButtons += 1
			if #names < 5 then
				table.insert(names, thing:GetFullName())
			end
		end
		local size = thing.AbsoluteSize
		if size.X > 0 and math.min(size.X, size.Y) < 44 then
			tiny += 1
		elseif size.X <= 0 then
			unsized += 1
		end
	end
end
print(`LOOK menus: {texts} texts in {fontKinds} fonts, {buttons} buttons, {plainButtons} flat ones, {thin} thin or default texts, {tiny} too small to tap`)
if buttons == 0 and texts == 0 then
	bad("No menus here. If scripts make them, run this on the client in a playtest.")
end
if plainButtons > 0 then
	bad(`{plainButtons} buttons have no icon and no gradient: {table.concat(names, ", ")}`)
end
if texts > 0 and thin / texts > 0.3 then
	bad(`{thin} of {texts} texts are thin, have no outline or use a default font.`)
end
if fontKinds > 2 then
	bad(`{fontKinds} different fonts. Two at most.`)
end
if tiny > 0 then
	bad(`{tiny} buttons are under 44 pixels.`)
end
if leftover > 0 then
	bad(`{leftover} texts still say Label or Button.`)
end
if #unscaled > 0 then
	bad(`Nothing scales these menus, so they'll be wrong on a phone: {table.concat(unscaled, ", ")}`)
end
if unsized > 0 then
	print(`LOOK menus: {unsized} buttons couldn't be measured. Run this on the client in a playtest, with each menu open.`)
end

for i, text in problems do
	print(`LOOK fix {i}: {text}`)
end
print(if #problems == 0 then "LOOK done: nothing obvious. Now use your eyes." else `LOOK done: {#problems} things to fix.`)
