-- Test scene for the "In this world" Roblox look: porch set + two classic R6-style block characters.
local old = workspace:FindFirstChild("StoryScene")
if old then old:Destroy() end
local scene = Instance.new("Model")
scene.Name = "StoryScene"
scene.Parent = workspace

local function part(name, size, cf, color, material, parent)
	local p = Instance.new("Part")
	p.Name, p.Size, p.CFrame, p.Color = name, size, cf, color
	p.Anchored, p.TopSurface, p.BottomSurface = true, Enum.SurfaceType.Smooth, Enum.SurfaceType.Smooth
	p.Material = material or Enum.Material.SmoothPlastic
	p.Parent = parent or scene
	return p
end

-- set: porch, house wall, door, window, railing, grass
part("Grass", Vector3.new(600, 1, 600), CFrame.new(0, -0.4, 0), Color3.fromRGB(106, 176, 76), Enum.Material.Grass)
part("Porch", Vector3.new(24, 1, 12), CFrame.new(0, 0.5, 2), Color3.fromRGB(160, 110, 70), Enum.Material.WoodPlanks)
part("HouseWall", Vector3.new(24, 14, 1), CFrame.new(0, 8, 8), Color3.fromRGB(242, 227, 198), Enum.Material.Wood)
part("Door", Vector3.new(4, 7, 0.4), CFrame.new(5, 4.5, 7.4), Color3.fromRGB(110, 74, 46))
part("Window", Vector3.new(5, 4, 0.3), CFrame.new(-5, 6.5, 7.4), Color3.fromRGB(170, 215, 235), Enum.Material.Glass)
part("Bench", Vector3.new(6, 1.5, 2), CFrame.new(-1, 1.75, 6), Color3.fromRGB(122, 82, 50), Enum.Material.WoodPlanks)
for _, x in ipairs({-11.5, 11.5}) do
	part("Post", Vector3.new(0.6, 10, 0.6), CFrame.new(x, 6, 7.5), Color3.fromRGB(245, 245, 245))
end

-- classic R6-style character built from parts (Head mesh + face decal like default avatars)
local function character(name, pos, colors, faceTexture)
	local m = Instance.new("Model")
	m.Name = name
	m.Parent = scene
	local root = CFrame.new(pos)   -- parts face -Z = towards the camera
	local torso = part("Torso", Vector3.new(2, 2, 1), root * CFrame.new(0, 3, 0), colors.shirt, nil, m)
	part("Left Arm", Vector3.new(1, 2, 1), root * CFrame.new(-1.5, 3, 0), colors.skin, nil, m)
	part("Right Arm", Vector3.new(1, 2, 1), root * CFrame.new(1.5, 3, 0), colors.skin, nil, m)
	part("Left Leg", Vector3.new(1, 2, 1), root * CFrame.new(-0.5, 1, 0), colors.pants, nil, m)
	part("Right Leg", Vector3.new(1, 2, 1), root * CFrame.new(0.5, 1, 0), colors.pants, nil, m)
	local head = part("Head", Vector3.new(2, 1, 1), root * CFrame.new(0, 4.5, 0), colors.skin, nil, m)
	local mesh = Instance.new("SpecialMesh")
	mesh.MeshType, mesh.Scale = Enum.MeshType.Head, Vector3.new(1.25, 1.25, 1.25)
	mesh.Parent = head
	local face = Instance.new("Decal")
	face.Name, face.Face, face.Texture = "face", Enum.NormalId.Front, faceTexture
	face.Parent = head
	local hair = part("Hair", Vector3.new(2.1, 0.5, 1.3), root * CFrame.new(0, 5.2, 0.05), colors.hair, nil, m)
	m.PrimaryPart = torso
	return m
end

character("Hero", Vector3.new(-2, 1, 0), {
	skin = Color3.fromRGB(241, 201, 165), shirt = Color3.fromRGB(217, 72, 59),
	pants = Color3.fromRGB(47, 52, 64), hair = Color3.fromRGB(30, 30, 30)}, "rbxasset://textures/face.png")
character("Grandpa", Vector3.new(2.5, 1, 0.5), {
	skin = Color3.fromRGB(239, 200, 166), shirt = Color3.fromRGB(138, 143, 152),
	pants = Color3.fromRGB(69, 74, 85), hair = Color3.fromRGB(232, 232, 232)}, "rbxasset://textures/face.png")

for _, n in ipairs({"SpawnLocation"}) do local s = workspace:FindFirstChild(n); if s then s.CFrame = CFrame.new(0, -200, 0) end end
local L = game:GetService("Lighting")
L.ClockTime, L.Brightness, L.OutdoorAmbient = 9.5, 2.5, Color3.fromRGB(150, 150, 160)
return "scene built: " .. #scene:GetDescendants() .. " parts"
