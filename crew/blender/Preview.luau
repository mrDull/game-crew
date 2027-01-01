-- Shows models in Studio without uploading them. Run it with execute_luau in edit mode.
-- They're only for looking: Studio forgets them when the place closes. Upload the real ones after the owner says yes.
local Assets = game:GetService("AssetService")
local Encoding = game:GetService("EncodingService")
local Storage = game:GetService("ServerStorage")
local MODELS = {
--[[MODELS]]
}

local function build(text)
	local b = Encoding:Base64Decode(buffer.fromstring(text))
	local at = 0
	local function u16()
		at += 2
		return buffer.readu16(b, at - 2)
	end
	local function f32()
		at += 4
		return buffer.readf32(b, at - 4)
	end
	local spots, normals, colors, sides = u16(), u16(), u16(), u16()
	local low, size = Vector3.new(f32(), f32(), f32()), Vector3.new(f32(), f32(), f32())
	local mesh = Assets:CreateEditableMesh()
	local v, n, c = table.create(spots), table.create(normals), table.create(colors)
	for i = 1, spots do
		v[i] = mesh:AddVertex(low + Vector3.new(u16(), u16(), u16()) / 65535 * size)
	end
	for i = 1, normals do
		n[i] = mesh:AddNormal(Vector3.new(buffer.readi8(b, at), buffer.readi8(b, at + 1), buffer.readi8(b, at + 2)).Unit)
		at += 3
	end
	for i = 1, colors do
		c[i] = mesh:AddColor(Color3.fromRGB(buffer.readu8(b, at), buffer.readu8(b, at + 1), buffer.readu8(b, at + 2)), 1)
		at += 3
	end
	for i = 1, sides do
		local spot, normal, color = {}, {}, {}
		for k = 1, 3 do
			spot[k], normal[k], color[k] = v[u16() + 1], n[u16() + 1], c[u16() + 1]
		end
		if spot[1] ~= spot[2] and spot[2] ~= spot[3] and spot[1] ~= spot[3] then
			local face = mesh:AddTriangle(spot[1], spot[2], spot[3])
			mesh:SetFaceNormals(face, normal)
			mesh:SetFaceColors(face, color)
		end
		if i % 4000 == 0 then
			task.wait()
		end
	end
	local part = Assets:CreateMeshPartAsync(Content.fromObject(mesh))
	return part, sides
end

local kit = Storage:FindFirstChild("Kit")
if not kit then
	kit = Instance.new("Folder")
	kit.Name = "Kit"
	kit.Parent = Storage
end
local made, kept, failed = {}, {}, {}
for _, row in MODELS do
	local old = kit:FindFirstChild(row[1])
	if old and not old:GetAttribute("Preview") then
		table.insert(kept, row[1]) -- the real one is already here
		continue
	end
	local ok, part, sides = pcall(build, row[2])
	if not ok then
		table.insert(failed, row[1] .. ": " .. tostring(part))
		continue
	end
	if old then
		old:Destroy()
	end
	part.Name, part.Anchored, part.Color = row[1], true, Color3.new(1, 1, 1)
	part.Material = Enum.Material.SmoothPlastic
	part:SetAttribute("Preview", true)
	part.Parent = kit
	table.insert(made, string.format("%s %.1f x %.1f x %.1f studs, %d triangles", row[1], part.Size.X, part.Size.Y, part.Size.Z, sides))
	task.wait()
end
local report = `PREVIEW done: {#made} in ServerStorage.Kit\n` .. table.concat(made, "\n")
if #kept > 0 then
	report ..= "\nAlready had the real one: " .. table.concat(kept, ", ")
end
if #failed > 0 then
	report ..= "\nDidn't work: " .. table.concat(failed, "; ")
end
return report
