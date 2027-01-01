
-- A little more, for the games in base/kinds.
SIGNALS.Triggered = true
for _, name in { "Touched", "Triggered" } do SIGNALS[name] = true end
Random.new = function(seed)
	local r = seed or 7
	local function roll() r = (r * 1103515245 + 12345) % 2147483648 return r / 2147483648 end
	return { NextNumber = function(_, low, high) local n = roll() return if low then low + (high - low) * n else n end, NextInteger = function(_, low, high) return low + realMath.floor(roll() * (high - low + 1)) end }
end
Vector3.zero = Vector3.new()
function Vector3.Dot(a, b) return a.X * b.X + a.Y * b.Y + a.Z * b.Z end
Vector3.__eq = function(a, b) return a.X == b.X and a.Y == b.Y and a.Z == b.Z end
local plainTimes = Vector3.__mul
Vector3.__mul = function(a, b) if type(a) == "table" and type(b) == "table" then return Vector3.new(a.X * b.X, a.Y * b.Y, a.Z * b.Z) end return plainTimes(a, b) end
function CFrame.VectorToWorldSpace(_, v) return v end
CFrame.identity = CFrame.new(0, 0, 0)
local RaycastParams = { new = function() return {} end }
services.Workspace.data.Raycast = function() return nil end
service("PathfindingService", { CreatePath = function() error("no paths here") end })
local realPerson = person
person = function(id, name) local p = realPerson(id, name) p.data.Character.data.kids[1].data.Name = "HumanoidRootPart" return p end
