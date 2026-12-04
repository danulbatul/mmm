-- Scene library for the Roblox look. render_roblox.py prepends this to every shot's build call.
-- Builds workspace.StoryScene: a set, classic R6-style characters with drawn faces, lighting by time of day.
-- Characters face -Z (towards the camera side). 1 stud ~ 0.28 m; characters are ~5.5 studs tall.

local function rgb(h) return Color3.fromHex(h) end
local SMOOTH = Enum.Material.SmoothPlastic

local function part(name, size, cf, color, material, parent, props)
	local p = Instance.new("Part")
	p.Name, p.Size, p.CFrame, p.Color = name, size, cf, color
	p.Anchored, p.CanCollide, p.CastShadow = true, false, true
	p.TopSurface, p.BottomSurface = Enum.SurfaceType.Smooth, Enum.SurfaceType.Smooth
	p.Material = material or SMOOTH
	for k, v in pairs(props or {}) do p[k] = v end
	p.Parent = parent
	return p
end

-- ---------------------------------------------------------------- faces (pixel-style, drawn with Frames)
local SKIN = {}
local function face(head, skin, expr, extra)
	local plate = part("FacePlate", Vector3.new(1.7, 1.15, 0.05), head.CFrame * CFrame.new(0, 0, -0.64),
		skin, SMOOTH, head.Parent, {Transparency = 1, CastShadow = false})
	local g = Instance.new("SurfaceGui")
	g.Face, g.CanvasSize, g.LightInfluence, g.Parent = Enum.NormalId.Front, Vector2.new(170, 115), 0.6, plate
	local INK, BLUE = Color3.fromRGB(15, 15, 18), Color3.fromRGB(70, 150, 255)
	local function px(x, y, w, h, c, round)
		local f = Instance.new("Frame")
		f.Position, f.Size, f.BackgroundColor3, f.BorderSizePixel = UDim2.fromOffset(x, y), UDim2.fromOffset(w, h), c or INK, 0
		if round then local k = Instance.new("UICorner"); k.CornerRadius = UDim.new(1, 0); k.Parent = f end
		f.Parent = g
	end
	local ex, ey = {52, 104}, 30
	local big = (expr == "shocked" or expr == "scared")
	for _, x in ipairs(ex) do
		if expr == "laughing" then
			px(x - 9, ey + 8, 6, 6); px(x - 3, ey + 2, 6, 6); px(x + 3, ey + 8, 6, 6)      -- ^ eyes
		else
			px(x - (big and 9 or 7), ey - (big and 4 or 0), big and 18 or 14, big and 26 or 20, INK, true)
			px(x - 2, ey + 3, 5, 5, Color3.new(1, 1, 1), true)
		end
	end
	if expr == "sad" or expr == "crying" or expr == "scared" then             -- worried brows
		px(ex[1] - 14, ey - 14, 22, 4); px(ex[2] - 8, ey - 14, 22, 4)
	elseif expr == "angry" then
		px(ex[1] - 10, ey - 10, 22, 5); px(ex[2] - 12, ey - 10, 22, 5)
	end
	local mx, my = 80, 76
	if expr == "smile" then
		px(mx - 18, my, 6, 6); px(mx - 12, my + 6, 30, 6); px(mx + 18, my, 6, 6)
	elseif expr == "laughing" then
		px(mx - 16, my - 2, 38, 16, Color3.fromRGB(120, 20, 30)); px(mx - 16, my - 2, 38, 4)
	elseif expr == "sad" or expr == "crying" then
		px(mx - 12, my, 30, 6); px(mx - 18, my + 6, 6, 6); px(mx + 18, my + 6, 6, 6)
	elseif expr == "shocked" or expr == "scared" then
		px(mx - 6, my - 4, expr == "shocked" and 18 or 12, expr == "shocked" and 18 or 12, INK, true)
	else
		px(mx - 12, my + 2, 30, 5)
	end
	if expr == "crying" then
		for _, x in ipairs(ex) do px(x - 4, ey + 18, 8, 60, BLUE) end
	end
	if extra == "glasses" then
		for _, x in ipairs(ex) do
			local f = Instance.new("Frame"); f.Position = UDim2.fromOffset(x - 15, ey - 8); f.Size = UDim2.fromOffset(30, 30)
			f.BackgroundTransparency = 1; local s = Instance.new("UIStroke"); s.Thickness = 3; s.Parent = f
			local k = Instance.new("UICorner"); k.CornerRadius = UDim.new(1, 0); k.Parent = f; f.Parent = g
		end
		px(ex[1] + 15, ey + 5, ex[2] - ex[1] - 30, 3)
	end
end

-- ---------------------------------------------------------------- characters (classic R6 proportions)
local LOOKS = {   -- skin, hair, shirt, pants, scale, hair style, extra
	DAD = {"#f1c9a5", "#3b2a20", "#3f6fb5", "#2f3440", 1.1, "short", ""},
	MOM = {"#f3cfae", "#6b4226", "#a98bd6", "#3a3f4f", 1.05, "long", ""},
	GRANDPA = {"#efc8a6", "#e8e8e8", "#8a8f98", "#454a55", 1.05, "short", "glasses"},
	GRANDMA = {"#f2cdb0", "#ededed", "#9a6fc2", "#4a4458", 1.0, "bun", "glasses"},
	SIBLING_KID = {"#f4d2b3", "#e2c25a", "#d9483b", "#3d4d78", 0.75, "short", ""},
	STRANGER_KID = {"#e0b48f", "#2b2b2b", "#47a3d9", "#4a4a4a", 0.75, "cap", ""},
	TOWNSPERSON = {"#e7bf9c", "#5a3a26", "#5aa36e", "#3f3f46", 1.05, "short", ""},
	VILLAIN = {"#e6c09b", "#222222", "#2f2f3a", "#1f1f26", 1.1, "short", ""},
	CROWD = {"#e7bf9c", "#4a3020", "#c98d4a", "#3f3f46", 1.0, "short", ""},
}

local function character(scene, role, hero, x, z, expr, idx)
	local m = Instance.new("Model"); m.Name = role .. "_" .. idx; m.Parent = scene
	if role == "DOG" then
		local fur, dark = rgb("#9a6a3e"), rgb("#5a3a22")
		local base = CFrame.new(x, 0, z)
		part("Body", Vector3.new(1.2, 1.0, 2.0), base * CFrame.new(0, 1.2, 0), fur, nil, m)
		for _, o in ipairs({{-0.4, -0.7}, {0.4, -0.7}, {-0.4, 0.7}, {0.4, 0.7}}) do
			part("Leg", Vector3.new(0.35, 0.8, 0.35), base * CFrame.new(o[1], 0.4, o[2]), dark, nil, m)
		end
		local head = part("Head", Vector3.new(1.1, 1.0, 1.0), base * CFrame.new(0, 1.9, -1.0), fur, nil, m)
		face(head, fur, "neutral", "")
		m:SetAttribute("Height", 2.4); m:SetAttribute("Phase", idx)
		return m
	end
	local L = role:sub(1, 8) == "NARRATOR" and hero or (LOOKS[role] or LOOKS.TOWNSPERSON)
	local skin, hair, shirt, pants, sc, style, extra = rgb(L[1]), rgb(L[2]), rgb(L[3]), rgb(L[4]), L[5], L[6], L[7]
	local base = CFrame.new(x, 0, z)
	local s = sc
	part("Left Leg", Vector3.new(1, 2, 1) * s, base * CFrame.new(-0.5 * s, 1 * s, 0), pants, nil, m)
	part("Right Leg", Vector3.new(1, 2, 1) * s, base * CFrame.new(0.5 * s, 1 * s, 0), pants, nil, m)
	part("Torso", Vector3.new(2, 2, 1) * s, base * CFrame.new(0, 3 * s, 0), shirt, nil, m)
	part("Left Arm", Vector3.new(1, 2, 1) * s, base * CFrame.new(-1.5 * s, 3 * s, 0), skin, nil, m)
	part("Right Arm", Vector3.new(1, 2, 1) * s, base * CFrame.new(1.5 * s, 3 * s, 0), skin, nil, m)
	local head = part("Head", Vector3.new(2, 1, 1) * s, base * CFrame.new(0, 4.5 * s, 0), skin, nil, m)
	local mesh = Instance.new("SpecialMesh"); mesh.MeshType = Enum.MeshType.Head
	mesh.Scale = Vector3.new(1.25, 1.25, 1.25); mesh.Parent = head
	head.Size = Vector3.new(2, 1, 1) * s
	face(head, skin, expr, extra)
	local hcf = head.CFrame
	if style == "bun" then
		part("Hair", Vector3.new(2.1, 0.45, 1.3) * s, hcf * CFrame.new(0, 0.62 * s, 0.05), hair, nil, m)
		part("Bun", Vector3.new(0.8, 0.6, 0.8) * s, hcf * CFrame.new(0, 1.05 * s, 0.25 * s), hair, nil, m)
	elseif style == "cap" then
		part("Cap", Vector3.new(2.15, 0.5, 1.35) * s, hcf * CFrame.new(0, 0.65 * s, 0), shirt, nil, m)
		part("Brim", Vector3.new(1.6, 0.12, 0.7) * s, hcf * CFrame.new(0, 0.45 * s, -0.85 * s), shirt, nil, m)
	else
		part("Hair", Vector3.new(2.15, 0.5, 1.35) * s, hcf * CFrame.new(0, 0.62 * s, 0.06 * s), hair, nil, m)
		part("HairBack", Vector3.new(2.15, 1.0, 0.3) * s, hcf * CFrame.new(0, 0.2 * s, 0.6 * s), hair, nil, m)
		if style == "long" then
			part("HairL", Vector3.new(0.3, 1.6, 1.2) * s, hcf * CFrame.new(-1.05 * s, -0.1 * s, 0.1 * s), hair, nil, m)
			part("HairR", Vector3.new(0.3, 1.6, 1.2) * s, hcf * CFrame.new(1.05 * s, -0.1 * s, 0.1 * s), hair, nil, m)
		end
	end
	m:SetAttribute("Height", 5.3 * s); m:SetAttribute("Phase", idx)
	m:SetAttribute("Sad", expr == "sad" or expr == "crying")
	return m
end

-- ---------------------------------------------------------------- sets
local C = {floor = "#d9c7a7", wall = "#f4efe6", wall2 = "#cfe3ef", wood = "#b07a4a", darkwood = "#7a5232",
	grass = "#6fb85c", road = "#7d828b", walk = "#c9c9c9", water = "#4aa3d8", tile = "#e9f3f7", white = "#f7f7f7",
	red = "#d65a4a", blue = "#4f86c6", yellow = "#f2c94c", leaf = "#4f9e42", trunk = "#8a5a34", roof = "#c4553f",
	glass = "#bfe3f2", metal = "#a7adb5"}

local function tree(scene, x, z, s)
	s = s or 1
	part("Trunk", Vector3.new(0.9, 4, 0.9) * s, CFrame.new(x, 2 * s, z), rgb(C.trunk), Enum.Material.Wood, scene)
	part("Leaves", Vector3.new(4, 3.5, 4) * s, CFrame.new(x, 5.5 * s, z), rgb(C.leaf), Enum.Material.Grass, scene)
end

local function house(scene, x, z, col)
	part("House", Vector3.new(9, 7, 7), CFrame.new(x, 3.5, z), rgb(col), Enum.Material.Plastic, scene)
	part("Roof", Vector3.new(10, 2, 8), CFrame.new(x, 8, z), rgb(C.roof), Enum.Material.Slate, scene)
	part("Window", Vector3.new(2.2, 2.2, 0.2), CFrame.new(x - 2, 4, z - 3.55), rgb(C.glass), Enum.Material.Glass, scene)
	part("Door", Vector3.new(2, 3.8, 0.2), CFrame.new(x + 2, 1.9, z - 3.55), rgb(C.darkwood), Enum.Material.Wood, scene)
end

local function room(scene, wall, floor)
	part("Ground", Vector3.new(400, 1, 400), CFrame.new(0, -0.9, 100), rgb(C.grass), Enum.Material.Grass, scene)
	part("Floor", Vector3.new(34, 0.4, 26), CFrame.new(0, -0.2, 4), rgb(C[floor or "floor"]), Enum.Material.WoodPlanks, scene)
	part("BackWall", Vector3.new(34, 14, 0.4), CFrame.new(0, 7, 9), rgb(C[wall or "wall"]), SMOOTH, scene)
	part("SideWall", Vector3.new(0.4, 14, 26), CFrame.new(-11, 7, 4), rgb(C.wall2), SMOOTH, scene)
end

local function buildSet(scene, name)
	local P = function(k) return rgb(C[k]) end
	if name == "STREET" or name == "TOWN_SQUARE" then
		part("Grass", Vector3.new(400, 1, 400), CFrame.new(0, -0.6, 100), P("grass"), Enum.Material.Grass, scene)
		part("Walk", Vector3.new(400, 0.3, 6), CFrame.new(0, -0.05, 0), P("walk"), Enum.Material.Concrete, scene)
		part("Road", Vector3.new(400, 0.2, 12), CFrame.new(0, -0.1, -9), P("road"), Enum.Material.Asphalt, scene)
		for i, col in ipairs({"#f2d7a0", "#cde3f2", "#f2c2c2", "#d6efc8"}) do house(scene, -21 + (i - 1) * 13, 12, col) end
		tree(scene, -12, 5); tree(scene, 11, 6, 1.2)
	elseif name == "HOUSE_PORCH" then
		part("Grass", Vector3.new(400, 1, 400), CFrame.new(0, -1.6, 100), P("grass"), Enum.Material.Grass, scene)
		part("Porch", Vector3.new(26, 1.2, 13), CFrame.new(0, -0.6, 3), P("wood"), Enum.Material.WoodPlanks, scene)
		part("HouseWall", Vector3.new(26, 13, 0.6), CFrame.new(0, 6.5, 9), rgb("#f2e3c6"), Enum.Material.Wood, scene)
		part("Door", Vector3.new(4, 7.5, 0.3), CFrame.new(5, 3.75, 8.6), P("darkwood"), Enum.Material.Wood, scene)
		part("Window", Vector3.new(5, 3.6, 0.3), CFrame.new(-5, 5.5, 8.6), P("glass"), Enum.Material.Glass, scene)
		part("Bench", Vector3.new(6, 1.6, 2), CFrame.new(-1, 0.8, 7), P("darkwood"), Enum.Material.WoodPlanks, scene)
		for _, x in ipairs({-12.5, 12.5}) do part("Post", Vector3.new(0.6, 11, 0.6), CFrame.new(x, 5.5, 8.4), P("white"), SMOOTH, scene) end
	elseif name == "LAKE_DOCK" then
		part("Water", Vector3.new(400, 1, 400), CFrame.new(0, -2.2, 150), P("water"), Enum.Material.Glass, scene, {Transparency = 0.1})
		part("Dock", Vector3.new(9, 0.6, 40), CFrame.new(0, -0.3, 6), P("wood"), Enum.Material.WoodPlanks, scene)
		part("Shore", Vector3.new(400, 2, 40), CFrame.new(0, -2, -32), P("grass"), Enum.Material.Grass, scene)
		for _, x in ipairs({-30, -22, 24, 32}) do tree(scene, x, 40, 1.5) end
	elseif name == "FIELD_SUNSET" then
		part("Grass", Vector3.new(400, 1, 400), CFrame.new(0, -0.5, 100), P("grass"), Enum.Material.Grass, scene)
		for _, t in ipairs({{-12, 12}, {14, 16}, {24, 30}}) do tree(scene, t[1], t[2], 1.3) end
	elseif name == "SHOP" then
		room(scene, "wall2")
		part("Counter", Vector3.new(9, 3.6, 2.4), CFrame.new(3, 1.8, 5), P("wood"), Enum.Material.WoodPlanks, scene)
		for i, k in ipairs({"red", "blue", "yellow"}) do
			part("Shelf", Vector3.new(6, 0.3, 1.6), CFrame.new(-6, 1.8 + i * 2.2, 8), P("darkwood"), Enum.Material.Wood, scene)
			part("Goods", Vector3.new(5.4, 1.2, 1.2), CFrame.new(-6, 2.6 + i * 2.2, 8), P(k), SMOOTH, scene)
		end
		part("Sign", Vector3.new(6, 1.6, 0.2), CFrame.new(3, 11, 8.7), P("red"), SMOOTH, scene)
	elseif name == "HOUSE_KITCHEN" then
		room(scene)
		part("Counter", Vector3.new(12, 3.6, 2.4), CFrame.new(2, 1.8, 7.6), P("white"), SMOOTH, scene)
		part("Fridge", Vector3.new(3, 8, 2.6), CFrame.new(-7.5, 4, 7.4), P("metal"), Enum.Material.Metal, scene)
		part("Table", Vector3.new(5, 0.3, 3.4), CFrame.new(6, 2.8, 1.5), P("wood"), Enum.Material.WoodPlanks, scene)
		part("Window", Vector3.new(4, 3, 0.2), CFrame.new(2, 7, 8.7), P("glass"), Enum.Material.Glass, scene)
	elseif name == "HOUSE_BEDROOM" or name == "HOSPITAL_ROOM" then
		room(scene, name == "HOSPITAL_ROOM" and "wall2" or "wall", name == "HOSPITAL_ROOM" and "tile" or "floor")
		part("Bed", Vector3.new(5.5, 2, 8.5), CFrame.new(6, 1, 4.5), P("white"), Enum.Material.Fabric, scene)
		part("Blanket", Vector3.new(5.6, 0.3, 5.4), CFrame.new(6, 2.1, 3), P(name == "HOSPITAL_ROOM" and "white" or "blue"), Enum.Material.Fabric, scene)
		part("Window", Vector3.new(4.5, 3.6, 0.2), CFrame.new(-3, 6.5, 8.7), P("glass"), Enum.Material.Glass, scene)
	elseif name == "HOUSE_LIVING_ROOM" then
		room(scene)
		part("Sofa", Vector3.new(8, 2, 3), CFrame.new(6, 1, 6.5), P("blue"), Enum.Material.Fabric, scene)
		part("SofaBack", Vector3.new(8, 2, 0.8), CFrame.new(6, 2.6, 7.8), P("blue"), Enum.Material.Fabric, scene)
		part("Piano", Vector3.new(6, 4.6, 2.4), CFrame.new(-6, 2.3, 7.6), P("darkwood"), Enum.Material.Wood, scene)
		part("Keys", Vector3.new(5.4, 0.15, 1), CFrame.new(-6, 3.2, 6.1), P("white"), SMOOTH, scene)
		part("Rug", Vector3.new(10, 0.1, 7), CFrame.new(0, 0.05, 1.5), P("red"), Enum.Material.Fabric, scene)
	elseif name == "BATHROOM" then
		room(scene, "tile", "tile")
		part("Mirror", Vector3.new(4.6, 3.8, 0.2), CFrame.new(0, 6.6, 8.7), P("glass"), Enum.Material.Glass, scene, {Reflectance = 0.4})
		part("Sink", Vector3.new(4, 3.3, 2), CFrame.new(0, 1.65, 7.8), P("white"), SMOOTH, scene)
	elseif name == "SCHOOL_HALL" or name == "SCHOOL_CLASSROOM" then
		room(scene, "wall2")
		for i = 0, 5 do part("Locker", Vector3.new(2, 7, 1.6), CFrame.new(-8 + i * 2.2, 3.5, 8), P(i % 2 == 0 and "blue" or "metal"), Enum.Material.Metal, scene) end
	elseif name == "NIGHT_SKY" then
		part("Ground", Vector3.new(400, 1, 400), CFrame.new(0, -0.5, 100), rgb("#2d4a3a"), Enum.Material.Grass, scene)
		local rnd = Random.new(3)
		for _ = 1, 70 do
			part("Star", Vector3.new(0.3, 0.3, 0.3), CFrame.new(rnd:NextNumber(-40, 40), rnd:NextNumber(8, 45), 70),
				Color3.new(1, 1, 0.9), Enum.Material.Neon, scene, {CastShadow = false})
		end
	elseif name == "LIGHT_STAIRS" then
		for i = 0, 13 do part("Step", Vector3.new(9, 1, 2), CFrame.new(0, i, 4 + i * 2), Color3.new(1, 1, 1), Enum.Material.Neon, scene) end
	else
		room(scene)
	end
end

-- ---------------------------------------------------------------- lighting
local TIMES = {   -- clock time, ambient, brightness, atmosphere colour
	morning = {8.2, "#9aa7b8", 2.2, "#cfe6f5"}, day = {13, "#a0a8b5", 2.6, "#c9e6fb"},
	sunset = {17.6, "#b48a74", 2.0, "#f6b58a"}, night = {0.5, "#3a4766", 1.2, "#1b2747"},
	dawn = {6.4, "#b49aa8", 1.6, "#f3c9d6"},
}
local function lighting(t)
	local L = game:GetService("Lighting")
	local T = TIMES[t] or TIMES.day
	L.ClockTime, L.Ambient, L.OutdoorAmbient, L.Brightness = T[1], rgb(T[2]), rgb(T[2]), T[3]
	L.GlobalShadows, L.EnvironmentDiffuseScale, L.EnvironmentSpecularScale = true, 0.6, 0.3
	local a = L:FindFirstChildOfClass("Atmosphere") or Instance.new("Atmosphere", L)
	a.Density, a.Color, a.Decay, a.Glare, a.Haze = 0.28, rgb(T[4]), rgb(T[4]), 0, 1
	if t == "night" then
		local lamp = part("Lamp", Vector3.new(0.5, 0.5, 0.5), CFrame.new(6, 9, -6), rgb("#ffc27a"), Enum.Material.Neon,
			workspace.StoryScene, {Transparency = 1, CastShadow = false})
		local pl = Instance.new("PointLight"); pl.Color, pl.Range, pl.Brightness = rgb("#ffc27a"), 40, 2.5; pl.Parent = lamp
	end
end

-- ---------------------------------------------------------------- shot entry points
_G.StoryBuild = function(shot, hero)
	local old = workspace:FindFirstChild("StoryScene"); if old then old:Destroy() end
	local scene = Instance.new("Model"); scene.Name = "StoryScene"; scene.Parent = workspace
	for _, n in ipairs({"SpawnLocation", "Baseplate"}) do
		local s = workspace:FindFirstChild(n); if s then s.Transparency = 1; s.CanCollide = false
			for _, d in ipairs(s:GetDescendants()) do if d:IsA("Decal") then d.Transparency = 1 end end end
	end
	buildSet(scene, shot.set)
	lighting(shot.time)
	local chars = Instance.new("Folder"); chars.Name = "Chars"; chars.Parent = scene
	local roles, out = shot.characters or {}, {}
	local n = math.min(#roles, 4)
	for i = 1, n do
		local x = ((i - 1) - (n - 1) / 2) * 4.2
		local m = character(chars, roles[i], hero, x, 0, shot.expression or "neutral", i)
		m:SetAttribute("Rest", m:GetPivot())
		table.insert(out, {x = x, h = m:GetAttribute("Height")})
	end
	return game:GetService("HttpService"):JSONEncode(out)
end

-- idle motion for frame time t: bob + slight sway, heads drop when sad
_G.StoryPose = function(t)
	local scene = workspace:FindFirstChild("StoryScene"); if not scene then return 0 end
	for _, m in ipairs(scene.Chars:GetChildren()) do
		local ph = m:GetAttribute("Phase") or 0
		local rest = m:GetAttribute("Rest")
		local sway = math.rad(2.5 * math.sin(t * 1.1 + ph))
		m:PivotTo(rest * CFrame.new(0, 0.08 * math.sin(t * 2.6 + ph), 0) * CFrame.Angles(m:GetAttribute("Sad") and math.rad(4) or 0, sway, 0))
	end
	return 1
end

return "lib loaded"
