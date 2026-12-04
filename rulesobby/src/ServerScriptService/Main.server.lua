-- Script "Main" in ServerScriptService. Builds the course from the Rules module,
-- handles checkpoints, saving, deaths, and the two paid items.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local DataStoreService = game:GetService("DataStoreService")
local HttpService = game:GetService("HttpService")
local AnalyticsService = game:GetService("AnalyticsService")
local MarketplaceService = game:GetService("MarketplaceService")
local TweenService = game:GetService("TweenService")
local RunService = game:GetService("RunService")

local Rules = require(ReplicatedStorage:WaitForChild("Rules"))
local ProgressStore = require(script.Parent:WaitForChild("ProgressStore"))
local ObbyAnalytics = require(script.Parent:WaitForChild("ObbyAnalytics"))
local STAGES = Rules.stages
local FINISH = #STAGES + 1
local Y = 50
local obbyAnalytics = ObbyAnalytics.new(AnalyticsService, function()
	return HttpService:GenerateGUID(false)
end, FINISH)

local progressStore do
	local ok, s = pcall(DataStoreService.GetDataStore, DataStoreService, "RulesObby_v1")
	if ok then progressStore = ProgressStore.new(s, os.time, task.wait) end
end
local sessions = {}
local shuttingDown = false
local loading = 0

local bestStore do
	local ok, s = pcall(DataStoreService.GetOrderedDataStore, DataStoreService, "RulesObby_BestTimes_v1")
	bestStore = ok and s or nil
end

local course = workspace:FindFirstChild("Course")
if course then course:Destroy() end
course = Instance.new("Folder")
course.Name = "Course"

local checkpoints = {}
local hazards, spinners = {}, {} -- moving kill parts; checked by overlap because Touched misses moving anchored parts
local forgetTiles = {}

local function part(props)
	local p = Instance.new("Part")
	p.Anchored = true
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.Material = Enum.Material.SmoothPlastic
	for k, v in props do p[k] = v end
	p.Parent = props.Parent or course
	return p
end

local function killOnTouch(p)
	p.Touched:Connect(function(hit)
		local hum = hit.Parent and hit.Parent:FindFirstChildOfClass("Humanoid")
		if hum and hum.Health > 0 then hum.Health = 0 end
	end)
end

local function label(p, text)
	local gui = Instance.new("SurfaceGui")
	gui.Face = Enum.NormalId.Top
	gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	gui.PixelsPerStud = 40
	gui.LightInfluence = 0
	local t = Instance.new("TextLabel")
	t.Size = UDim2.fromScale(1, 1)
	t.BackgroundTransparency = 1
	t.TextScaled = true
	t.Font = Enum.Font.FredokaOne
	t.TextColor3 = Color3.new(1, 1, 1)
	t.Text = text
	t.Parent = gui
	gui.Parent = p
	return t
end

-- Stage builders: each takes the x where the stage starts and returns the x where it ends.
local builders = {}

function builders.forget(x, n)
	for i = 1, n do
		local p = part({ Size = Vector3.new(6, 1, 6), Position = Vector3.new(x + 3, Y, 0), Color = Color3.fromRGB(230, 200, 160) })
		p.Name = "ForgetTile" .. i
		table.insert(forgetTiles, p)
		x += 10
	end
	return x
end

function builders.colors(x, n)
	for i = 1, n do
		local safeLeft = math.random() < 0.5
		for _, z in { -3.75, 3.75 } do
			local safe = (z < 0) == safeLeft
			local p = part({
				Name = ("ColorRow%d%s"):format(i, if safe then "Safe" else "Hazard"),
				Size = Vector3.new(8, 1, 6.5),
				CFrame = CFrame.new(x + 3, Y, z) * CFrame.Angles(0, math.pi, 0),
				Color = if safe then Color3.fromRGB(153, 53, 69) else Color3.fromRGB(27, 99, 75),
			})
			label(p, if safe then "SAFE" else "X")
			if not safe then killOnTouch(p) end
		end
		x += 10
	end
	return x
end

function builders.blink(x, n)
	local plates = {}
	for i = 1, n do
		local p = part({ Name = "BlinkTile" .. i, Size = Vector3.new(8, 1, 6),
			CFrame = CFrame.new(x + 3, Y, 0) * CFrame.Angles(0, math.pi, 0), Material = Enum.Material.Neon })
		local warning = label(p, "JUMP")
		warning.TextColor3 = Color3.fromRGB(30, 20, 15)
		warning.Visible = false
		plates[i] = { part = p, warning = warning }
		x += 10
	end
	task.spawn(function()
		local oddOn = true
		while true do
			for i, plate in plates do
				local p = plate.part
				local visible = (i % 2 == 1) == oddOn
				p.Color = Color3.fromRGB(120, 170, 255)
				p.Transparency, p.CanCollide = visible and 0 or 0.9, visible
				plate.warning.Visible = false
			end
			task.wait(1.13)
			for _, plate in plates do
				if plate.part.CanCollide then
					plate.part.Color = Color3.fromRGB(255, 197, 87)
					plate.warning.Visible = true
				else
					-- The incoming tiles appear before the old ones drop out.
					plate.part.Transparency, plate.part.CanCollide = 0, true
				end
			end
			task.wait(0.42)
			oddOn = not oddOn
		end
	end)
	return x
end

function builders.invisible(x, n)
	for i = 1, n do
		local tile = part({ Name = "GhostTile" .. i, Size = Vector3.new(8, 1, 6), Position = Vector3.new(x + 3, Y, 0),
			Transparency = 0.93, Color = Color3.new(1, 1, 1) })
		local marks = label(tile, "• •")
		marks.TextTransparency = 0.36
		marks.TextStrokeTransparency = 0.44
		local decoyZ = (i % 2 == 0) and 7 or -7
		part({ Name = "GhostDecoy" .. i, Size = Vector3.new(6, 1, 6), Position = Vector3.new(x + 3, Y, decoyZ),
			CanCollide = false, Color = Color3.fromRGB(255, 220, 120) })
		x += 10
	end
	return x
end

function builders.lowgrav(x, n)
	-- 11-stud gaps: too far at normal gravity, easy with the client's low gravity (see RuleUI).
	for i = 1, n do
		part({ Size = Vector3.new(6, 1, 6), Position = Vector3.new(x + 3, Y + i * 2, 0), Color = Color3.fromRGB(200, 170, 255) })
		x += 17
	end
	return x
end

function builders.sweep(x, n)
	local length = n * 12
	part({ Size = Vector3.new(length, 1, 10), Position = Vector3.new(x + length / 2, Y, 0), Color = Color3.fromRGB(90, 90, 100) })
	for i = 1, n do
		local bar = part({ Size = Vector3.new(2, 5, 4), Position = Vector3.new(x + i * 12 - 6, Y + 3, -8), Color = Color3.fromRGB(255, 80, 40),
			Material = Enum.Material.Neon })
		killOnTouch(bar)
		table.insert(hazards, bar)
		local info = TweenInfo.new(1.2 + (i % 3) * 0.3, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, -1, true, (i % 2) * 0.6)
		TweenService:Create(bar, info, { Position = bar.Position + Vector3.new(0, 0, 16) }):Play()
	end
	return x + length
end

function builders.shrink(x, n)
	for i = 1, n do
		local s = 6 - (i - 1) * (3.5 / math.max(n - 1, 1))
		part({ Size = Vector3.new(s, 1, s), Position = Vector3.new(x + s / 2, Y, 0), Color = Color3.fromRGB(255, 170, 120) })
		x += s + 4
	end
	return x
end

function builders.conveyor(x, n)
	local length = n * 10
	local belt = part({ Size = Vector3.new(length, 1, 8), Position = Vector3.new(x + length / 2, Y, 0), Color = Color3.fromRGB(70, 75, 90),
		Material = Enum.Material.DiamondPlate })
	belt.AssemblyLinearVelocity = Vector3.new(-11, 0, 0) -- pushes players back toward the start
	for i = 0, n - 1 do
		part({ Size = Vector3.new(2, 0.1, 4), Position = Vector3.new(x + i * 10 + 5, Y + 0.55, 0), Color = Color3.fromRGB(255, 200, 80),
			Material = Enum.Material.Neon, CanCollide = false, CanTouch = false, CanQuery = false })
	end
	return x + length
end

function builders.spin(x, n)
	for i = 1, n do
		local cx = x + 8
		part({ Name = "ClockFace" .. i, Shape = Enum.PartType.Cylinder, Size = Vector3.new(1, 18, 18),
			CFrame = CFrame.new(cx, Y, 0) * CFrame.Angles(0, 0, math.pi / 2),
			Color = Color3.fromRGB(235, 235, 220) })
		for _, side in { -1, 1 } do
			local marker = part({ Size = Vector3.new(1.6, 0.08, 3), CFrame = CFrame.new(cx + side * 7.8, Y + 0.54, 0) * CFrame.Angles(0, math.pi, 0),
				Color = Color3.fromRGB(51, 94, 84), CanCollide = false, CanTouch = false, CanQuery = false })
			label(marker, "RIM")
		end
		local bar = part({ Name = "ClockHand" .. i, Size = Vector3.new(11, 1.5, 1),
			Position = Vector3.new(cx, Y + 1.75, 0), Color = Color3.fromRGB(40, 40, 40),
			Material = Enum.Material.Metal, CanCollide = false })
		table.insert(hazards, bar)
		table.insert(spinners, { bar = bar, center = CFrame.new(cx, Y + 1.75, 0), speed = (i % 2 == 0 and -1 or 1) * (1.4 + i * 0.15) })
		x += 20
	end
	return x
end

function builders.climb(x, n)
	for i = 1, n do
		part({ Name = "ClimbStep" .. i, Size = Vector3.new(6, 1, 6), Position = Vector3.new(x + 3, Y + i * 3, (i % 2 == 0) and 3 or -3), Color = Color3.fromRGB(180, 140, 100),
			Material = Enum.Material.WoodPlanks })
		x += 8
	end
	return x + 2 -- players drop from the top step down onto the next checkpoint
end

function builders.fake(x, n)
	local col = 0
	for i = 1, n do
		col = math.clamp(col + math.random(-1, 1), -1, 1) -- real tile is never more than one column from the last
		for c = -1, 1 do
			local solid = c == col
			local p = part({ Name = ("FakeRow%dLane%d"):format(i, c + 2), Size = Vector3.new(8, 1, 6),
				Position = Vector3.new(x + 3, Y, c * 7), Color = Color3.fromRGB(150, 200, 230), CanCollide = solid })
			if solid then
				local seam = part({ Name = "TileSeam" .. i, Size = Vector3.new(5.5, 0.08, 0.24), Position = p.Position + Vector3.new(0, 0.54, 0),
					Color = Color3.fromRGB(33, 62, 84), CanCollide = false, CanTouch = false, CanQuery = false })
				seam.Parent = p
			end
		end
		x += 10
	end
	return x
end

function builders.beam(x, n)
	for i = 1, n do
		part({ Name = "FinishBeam" .. i, Size = Vector3.new(14, 1, 1), Position = Vector3.new(x + 7, Y, (i % 2 == 0) and 1.5 or -1.5), Color = Color3.fromRGB(255, 240, 200) })
		x += 17
	end
	return x
end

-- Build the course: checkpoint pad, then the stage, repeat; finish pad at the end.
local x = 0
for i, stage in STAGES do
	-- Turned 180 degrees so the label reads the right way up from where the player spawns.
	local pad = part({ Name = "Checkpoint" .. i, Size = Vector3.new(12, 1, 12), CFrame = CFrame.new(x + 6, Y, 0) * CFrame.Angles(0, math.pi, 0),
		Color = Color3.fromRGB(40, 40, 50), Material = Enum.Material.Slate })
	pad:SetAttribute("Stage", i)
	label(pad, "STAGE " .. i)
	checkpoints[i] = pad
	x = builders[stage.kind](x + 16, stage.count)
end
local finish = part({ Name = "Finish", Size = Vector3.new(16, 1, 16), CFrame = CFrame.new(x + 8, Y, 0) * CFrame.Angles(0, math.pi, 0),
	Color = Color3.fromRGB(255, 210, 60), Material = Enum.Material.Neon })
finish:SetAttribute("Stage", FINISH)
label(finish, "YOU MADE IT OUT")
checkpoints[FINISH] = finish

-- Speedrun: a run starts when you spawn on stage 1 and ends on the finish pad. Skipping cancels it.
local board = part({ Name = "BestTimes", Size = Vector3.new(12, 9, 0.5), Position = Vector3.new(6, Y + 6, 10),
	Color = Color3.fromRGB(25, 22, 28), CanCollide = false })
local boardGui = Instance.new("SurfaceGui")
boardGui.Face = Enum.NormalId.Front
boardGui.LightInfluence = 0
boardGui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
boardGui.PixelsPerStud = 40
local boardText = Instance.new("TextLabel")
boardText.Size = UDim2.fromScale(1, 1)
boardText.BackgroundTransparency = 1
boardText.TextColor3 = Color3.fromRGB(255, 225, 170)
boardText.Font = Enum.Font.FredokaOne
boardText.TextScaled = true
boardText.Text = "BEST ESCAPES"
boardText.Parent = boardGui
local boardPadding = Instance.new("UIPadding")
boardPadding.PaddingLeft, boardPadding.PaddingRight = UDim.new(0, 20), UDim.new(0, 20)
boardPadding.PaddingTop, boardPadding.PaddingBottom = UDim.new(0, 16), UDim.new(0, 16)
boardPadding.Parent = boardText
boardGui.Parent = board

local function fmt(t)
	return string.format("%d:%04.1f", t // 60, t % 60)
end

local nameCache = {}
local function nameOf(id)
	if not nameCache[id] then
		local ok, n = pcall(Players.GetNameFromUserIdAsync, Players, id)
		nameCache[id] = ok and n or ("Player " .. id)
	end
	return nameCache[id]
end

local function refreshBoard()
	if not bestStore then
		boardText.Text = "BEST ESCAPES\nTimes show up once the game is live."
		return
	end
	local ok, pages = pcall(bestStore.GetSortedAsync, bestStore, true, 10)
	if not ok then
		boardText.Text = "BEST ESCAPES\nTimes show up once the game is live."
		return
	end
	local lines = { "BEST ESCAPES" }
	for i, e in pages:GetCurrentPage() do
		table.insert(lines, ("%d. %s  %s"):format(i, nameOf(tonumber(e.key:sub(2))), fmt(e.value / 10)))
	end
	if #lines == 1 then table.insert(lines, "Nobody yet. Be the first.") end
	boardText.Text = table.concat(lines, "\n")
end
task.spawn(function()
	while true do
		refreshBoard()
		task.wait(60)
	end
end)

local function finishRun(player)
	local started = player:GetAttribute("RunStart")
	if not started then return end
	local t = workspace:GetServerTimeNow() - started
	player:SetAttribute("RunStart", nil)
	player:SetAttribute("LastTime", t)
	local best = player:GetAttribute("BestTime")
	if not best or t < best then player:SetAttribute("BestTime", t) end
	if bestStore and t >= 45 then -- anything faster than 45 s is a teleport exploit
		task.spawn(function()
			local v = math.floor(t * 10)
			pcall(bestStore.UpdateAsync, bestStore, "u" .. player.UserId, function(old)
				if old and old <= v then return nil end
				return v
			end)
		end)
	end
end

local void = part({ Name = "Void", Size = Vector3.new(x + 400, 1, 400), Position = Vector3.new(x / 2, Y - 25, 0),
	Transparency = 1, CanCollide = false })
killOnTouch(void)

course.Parent = workspace

local overlap = OverlapParams.new()
overlap.FilterType = Enum.RaycastFilterType.Exclude
overlap.FilterDescendantsInstances = { course, workspace:FindFirstChild("Town") }
local forgetRay = RaycastParams.new()
forgetRay.FilterType = Enum.RaycastFilterType.Include
forgetRay.FilterDescendantsInstances = forgetTiles
forgetRay.RespectCanCollide = true
local rest = setmetatable({}, { __mode = "k" })

local function tileUnderStillPlayer(player)
	local stats = player:FindFirstChild("leaderstats")
	if not stats or stats.Stage.Value ~= 1 then return nil end
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if not root or not humanoid or humanoid.Health <= 0 then return nil end
	local v = root.AssemblyLinearVelocity
	if v.X * v.X + v.Z * v.Z >= 1 or math.abs(v.Y) >= 2 then return nil end
	local height = root.Size.Y / 2 + humanoid.HipHeight + 0.6
	if humanoid.RigType == Enum.HumanoidRigType.R6 then
		local leg = character:FindFirstChild("Left Leg")
		if leg then height += leg.Size.Y end
	end
	local hit = workspace:Raycast(root.Position, Vector3.new(0, -height, 0), forgetRay)
	return hit and hit.Instance
end

local function updateForgetTiles(dt)
	for _, player in Players:GetPlayers() do
		local tile = tileUnderStillPlayer(player)
		local state = rest[player]
		if not tile then
			rest[player] = nil
		elseif not state or state.tile ~= tile then
			rest[player] = { tile = tile, time = 0 }
		else
			state.time += dt
			if state.time >= 1.25 then
				rest[player] = nil
				tile.Transparency, tile.CanCollide = 0.85, false
				task.delay(3, function()
					if tile.Parent then tile.Transparency, tile.CanCollide = 0, true end
				end)
			end
		end
	end
end

local sinceCheck = 0
RunService.Heartbeat:Connect(function(dt)
	local t = os.clock()
	for _, s in spinners do
		s.bar.CFrame = s.center * CFrame.Angles(0, t * s.speed, 0)
	end
	sinceCheck += dt
	if sinceCheck < 0.1 then return end
	updateForgetTiles(math.min(sinceCheck, 0.25))
	sinceCheck = 0
	for _, h in hazards do
		for _, hit in workspace:GetPartsInPart(h, overlap) do
			local hum = hit.Parent and hit.Parent:FindFirstChildOfClass("Humanoid")
			if hum and hum.Health > 0 then hum.Health = 0 end
		end
	end
end)

-- Players
local function stageOf(player)
	local ls = player:FindFirstChild("leaderstats")
	return ls and ls.Stage.Value or 1
end

local function setStage(player, n)
	local ls = player:FindFirstChild("leaderstats")
	if ls then ls.Stage.Value = math.clamp(n, 1, FINISH) end
end

local function logTrailEligibility(player)
	if Rules.TRAIL_GAMEPASS_ID ~= 0 and stageOf(player) == FINISH
		and player:GetAttribute("GhostTrailActive") == false then
		obbyAnalytics:trailEligible(player)
	end
end

for _, pad in checkpoints do
	pad.Touched:Connect(function(hit)
		local player = Players:GetPlayerFromCharacter(hit.Parent)
		if not player then return end
		local session = sessions[player]
		if session and session.redeeming then return end
		local s = pad:GetAttribute("Stage")
		if s == stageOf(player) + 1 then
			setStage(player, s)
			obbyAnalytics:checkpoint(player, s)
			if s == FINISH then
				player.leaderstats.Wins.Value += 1
				finishRun(player)
				logTrailEligibility(player)
			end
		end
	end)
end

local TRAIL_NAME = "RulesObbyGhostTrail"
local trailChecks = setmetatable({}, { __mode = "k" })

local function giveTrail(root)
	if root:FindFirstChild(TRAIL_NAME) then return end
	local a0, a1 = Instance.new("Attachment"), Instance.new("Attachment")
	a0.Name, a1.Name = TRAIL_NAME .. "Top", TRAIL_NAME .. "Bottom"
	a0.Position, a1.Position = Vector3.new(0, 1, 0), Vector3.new(0, -1, 0)
	a0.Parent, a1.Parent = root, root
	local trail = Instance.new("Trail")
	trail.Name = TRAIL_NAME
	trail.Attachment0, trail.Attachment1 = a0, a1
	trail.Color = ColorSequence.new(Color3.fromRGB(180, 220, 255), Color3.fromRGB(255, 255, 255))
	trail.Transparency = NumberSequence.new(0.2, 1)
	trail.Lifetime = 0.6
	trail.Parent = root
end

local function refreshTrail(player, character)
	local passId = Rules.TRAIL_GAMEPASS_ID
	if passId == 0 or not character or player.Character ~= character then return end
	local check = {}
	trailChecks[character] = check
	local root = character:WaitForChild("HumanoidRootPart", 5)
	if not root or trailChecks[character] ~= check or player.Character ~= character then return end
	local ok, owns = pcall(MarketplaceService.UserOwnsGamePassAsync, MarketplaceService, player.UserId, passId)
	if not ok or trailChecks[character] ~= check or player.Character ~= character or root.Parent ~= character then return end
	player:SetAttribute("GhostTrailActive", owns)
	if owns then
		giveTrail(root)
	else
		for _, name in { TRAIL_NAME, TRAIL_NAME .. "Top", TRAIL_NAME .. "Bottom" } do
			local item = root:FindFirstChild(name)
			if item then item:Destroy() end
		end
	end
	logTrailEligibility(player)
	return owns
end

Players.PlayerAdded:Connect(function(player)
	if shuttingDown then return end
	local ls = Instance.new("Folder")
	ls.Name = "leaderstats"
	local stage = Instance.new("IntValue")
	stage.Name = "Stage"
	stage.Value = 1
	stage.Parent = ls
	local wins = Instance.new("IntValue")
	wins.Name = "Wins"
	wins.Parent = ls

	loading += 1
	local session = progressStore and progressStore:open(player.UserId, HttpService:GenerateGUID(false))
	local left = player.Parent ~= Players or shuttingDown
	if left and session then progressStore:save(session, session.data, true) end
	loading -= 1
	if left then return end
	if session then
		sessions[player] = session
		local data = session.data
		session.skipCredits = data.skipCredits or 0
		if type(data.stage) == "number" and math.abs(data.stage) < math.huge then
			stage.Value = math.clamp(math.floor(data.stage), 1, FINISH)
		end
		if type(data.wins) == "number" and math.abs(data.wins) < math.huge then
			wins.Value = math.max(0, math.floor(data.wins))
		end
		if type(data.best) == "number" and data.best > 0 and data.best < math.huge then
			player:SetAttribute("BestTime", data.best)
		end
	end
	player:SetAttribute("SkipCredits", session and session.skipCredits or 0)
	player:SetAttribute("ProgressAvailable", session ~= nil)
	ls.Parent = player

	local lastCharacter
	local function onCharacterAdded(character)
		if lastCharacter == character or player.Character ~= character then return end
		lastCharacter = character
		local root = character:WaitForChild("HumanoidRootPart", 5)
		if player.Character ~= character then return end
		if root then
			task.wait()
			if player.Character ~= character then return end
			local pos = checkpoints[stageOf(player)].Position + Vector3.new(0, 4, 0)
			character:PivotTo(CFrame.lookAt(pos, pos + Vector3.xAxis)) -- face along the course
		end
		if stageOf(player) == 1 then
			if not player:GetAttribute("RunStart") then player:SetAttribute("RunStart", workspace:GetServerTimeNow()) end
			if root then obbyAnalytics:start(player) end
		end
		refreshTrail(player, character)
	end
	player.CharacterAdded:Connect(onCharacterAdded)
	if player.Character then task.spawn(onCharacterAdded, player.Character) end
end)

local function readProgress(player)
	local ls = player:FindFirstChild("leaderstats")
	if not ls then return nil end
	return { stage = ls.Stage.Value, wins = ls.Wins.Value, best = player:GetAttribute("BestTime") }
end

local function saveProgress(player, release)
	local session = sessions[player]
	if not session then return end
	if session.closing then
		if release then
			while sessions[player] == session do task.wait() end
		end
		return
	end
	if release then
		session.closing = true
		while session.saving do task.wait() end
		if sessions[player] ~= session then return end
	elseif session.saving then
		return
	end
	session.saving = true
	local ok, reason = progressStore:save(session, readProgress(player), release)
	session.saving = false
	if release or reason == "lost" then
		sessions[player] = nil
	end
	if not ok then
		warn("Obby progress save", player.UserId, reason)
		if reason == "lost" then player:SetAttribute("ProgressAvailable", false) end
	end
end
Players.PlayerRemoving:Connect(function(player)
	saveProgress(player, true)
end)
task.spawn(function()
	while not shuttingDown do
		task.wait(45)
		if not shuttingDown then
			for player in sessions do task.spawn(saveProgress, player, false) end
		end
	end
end)
game:BindToClose(function()
	shuttingDown = true
	local players = {}
	for player in sessions do table.insert(players, player) end
	local pending = #players
	for _, player in players do
		task.spawn(function()
			saveProgress(player, true)
			pending -= 1
		end)
	end
	while pending > 0 or loading > 0 do task.wait() end
end)

-- Finishing lets you run it again from stage 1 (more playtime = more Creator Rewards).
local old = ReplicatedStorage:FindFirstChild("Restart")
if old then old:Destroy() end
local restart = Instance.new("RemoteEvent")
restart.Name = "Restart"
restart.Parent = ReplicatedStorage
restart.OnServerEvent:Connect(function(player)
	if stageOf(player) == FINISH then
		setStage(player, 1)
		player:SetAttribute("RunStart", nil)
		obbyAnalytics:reset(player)
		player:LoadCharacter()
	end
end)

local function applySkipBalance(player, session, credits)
	session.skipCredits = credits or 0
	player:SetAttribute("SkipCredits", session.skipCredits)
end

local oldRedeem = ReplicatedStorage:FindFirstChild("RedeemSkip")
if oldRedeem then oldRedeem:Destroy() end
local redeemSkip = Instance.new("RemoteEvent")
redeemSkip.Name = "RedeemSkip"
redeemSkip.Parent = ReplicatedStorage
redeemSkip.OnServerEvent:Connect(function(player)
	local session = sessions[player]
	if not session or session.saving or session.redeeming or session.closing or session.skipCredits < 1 then return end
	local snapshot = readProgress(player)
	if not snapshot or snapshot.stage >= FINISH - 1 then return end
	session.saving, session.redeeming = true, true
	player:SetAttribute("SkipBusy", true)
	local data, reason = progressStore:spendSkipCredit(
		session, HttpService:GenerateGUID(false), snapshot, snapshot.stage + 1
	)
	if data then
		setStage(player, data.stage)
		player:SetAttribute("RunStart", nil)
		applySkipBalance(player, session, data.skipCredits)
		obbyAnalytics:skipUsed(player, snapshot.stage)
	elseif reason == "empty" then
		applySkipBalance(player, session, 0)
	else
		-- A timed-out write may already have advanced the saved stage. Release
		-- the lease without replacing the saved data with the old in-memory stage.
		if reason == "unavailable" then progressStore:save(session, nil, true) end
		sessions[player] = nil
		player:SetAttribute("ProgressAvailable", false)
	end
	session.saving = false
	if data and player.Parent == Players then
		local ok, message = pcall(player.LoadCharacter, player)
		if not ok then warn("Obby skip respawn", player.UserId, message) end
	end
	session.redeeming = false
	player:SetAttribute("SkipBusy", false)
end)

MarketplaceService.ProcessReceipt = function(receipt)
	if Rules.SKIP_PRODUCT_ID == 0 or receipt.ProductId ~= Rules.SKIP_PRODUCT_ID
		or type(receipt.PurchaseId) ~= "string" or receipt.PurchaseId == "" then
		return Enum.ProductPurchaseDecision.NotProcessedYet
	end
	local player = Players:GetPlayerByUserId(receipt.PlayerId)
	if not player then return Enum.ProductPurchaseDecision.NotProcessedYet end
	local deadline = os.clock() + 12
	local session = sessions[player]
	while player.Parent == Players and os.clock() < deadline
		and (player:GetAttribute("ProgressAvailable") == nil or (session and session.saving and not session.closing)) do
		task.wait()
		session = sessions[player]
	end
	if not session or session.saving or session.closing or player.Parent ~= Players then
		return Enum.ProductPurchaseDecision.NotProcessedYet
	end
	session.saving = true
	local data, reason = progressStore:grantSkipCredit(session, receipt.PurchaseId)
	if data then
		applySkipBalance(player, session, data.skipCredits)
	elseif reason == "lost" then
		sessions[player] = nil
		player:SetAttribute("ProgressAvailable", false)
	end
	session.saving = false
	if not data then return Enum.ProductPurchaseDecision.NotProcessedYet end
	return Enum.ProductPurchaseDecision.PurchaseGranted
end

MarketplaceService.PromptGamePassPurchaseFinished:Connect(function(player, passId, bought)
	if bought and passId == Rules.TRAIL_GAMEPASS_ID then
		if refreshTrail(player, player.Character) then obbyAnalytics:trailAccess(player) end
	end
end)
