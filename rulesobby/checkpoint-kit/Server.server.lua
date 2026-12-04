local Players = game:GetService("Players")
local DataStoreService = game:GetService("DataStoreService")

local kit = script.Parent
local markers = kit.Checkpoints:GetChildren()
local pads = {}
for _, marker in markers do
	local index = tonumber(marker.Name)
	assert(marker:IsA("SpawnLocation") and index and index % 1 == 0
		and index >= 1 and index <= #markers and not pads[index], "Use sequentially numbered SpawnLocations")
	assert(marker.Neutral and marker.Anchored and marker.CanTouch, "Checkpoints must be neutral, anchored and touchable")
	pads[index] = marker
end
assert(#pads >= 2, "Add a start and at least one checkpoint")

local storeName = kit.Settings.SaveKey.Value
local store = if storeName == "" then nil else DataStoreService:GetDataStore(storeName)
local minimum = math.max(0, kit.Settings.MinRunSeconds.Value)
local Race = require(script.Race)
local sessions = {}
local pending = 0

local function reflect(player, session)
	player:SetAttribute("RaceStage", session.stage)
	player:SetAttribute("RaceStartedAt", session.startedAt)
	player:SetAttribute("RaceBestMs", session.bestMs)
	player:SetAttribute("RaceResult", session.result)
	player.RespawnLocation = pads[session.stage]
end

local function moveToPad(player, pad)
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if not root then return end
	local position = pad.Position + Vector3.new(0, pad.Size.Y / 2 + 3.5, 0)
	character:PivotTo(CFrame.lookAt(position, position + pad.CFrame.LookVector))
	root.AssemblyLinearVelocity = Vector3.zero
	root.AssemblyAngularVelocity = Vector3.zero
end

local function save(player, session)
	if not store or not session.dirty then return end
	local snapshot = { furthest = session.furthest, bestMs = session.bestMs }
	pending += 1
	local ok = pcall(function()
		store:UpdateAsync(tostring(player.UserId), function(previous)
			return Race.merge(previous, snapshot, #pads)
		end)
	end)
	pending -= 1
	if ok and session.furthest == snapshot.furthest and session.bestMs == snapshot.bestMs then
		session.dirty = false
	end
end

local function join(player)
	if sessions[player] then return end
	local session = Race.new(nil, #pads)
	sessions[player] = session
	player.RespawnLocation = pads[1]
	local initialCharacter = player.Character
	if store then
		local ok, data = pcall(store.GetAsync, store, tostring(player.UserId))
		if sessions[player] ~= session then return end
		if ok then
			Race.load(session, data, #pads)
		else
			warn("Checkpoint Race: save data unavailable for " .. player.UserId)
		end
	end
	session.ready = true
	player:SetAttribute("RaceStages", #pads)
	reflect(player, session)
	if initialCharacter or session.stage > 1 then moveToPad(player, pads[session.stage]) end
	local gui = kit.RaceHud:Clone()
	local restartTarget = Instance.new("ObjectValue")
	restartTarget.Name = "RestartRemote"
	restartTarget.Value = kit.RestartRace
	restartTarget.Parent = gui
	gui.Parent = player:WaitForChild("PlayerGui")
end

local function identify(hit)
	local character = hit:FindFirstAncestorOfClass("Model")
	local player = character and Players:GetPlayerFromCharacter(character)
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local session = player and sessions[player]
	if player and session and session.ready and humanoid and humanoid.Health > 0 then
		return player, session
	end
end

for index, pad in pads do
	pad.Touched:Connect(function(hit)
		local player, session = identify(hit)
		if session and Race.touch(session, index, workspace:GetServerTimeNow()) then
			reflect(player, session)
		end
	end)
end

kit.Finish.Touched:Connect(function(hit)
	local player, session = identify(hit)
	if session and Race.finish(session, #pads, minimum, workspace:GetServerTimeNow()) then
		reflect(player, session)
	end
end)

kit.RestartRace.OnServerEvent:Connect(function(player)
	local session = sessions[player]
	if not session or not session.ready then return end
	local now = workspace:GetServerTimeNow()
	if now - session.restartedAt < 1 then return end
	session.restartedAt = now
	Race.restart(session)
	reflect(player, session)
	moveToPad(player, pads[1])
end)

Players.PlayerAdded:Connect(join)
Players.PlayerRemoving:Connect(function(player)
	local session = sessions[player]
	sessions[player] = nil
	if session then save(player, session) end
end)
for _, player in Players:GetPlayers() do task.spawn(join, player) end

if store then
	task.spawn(function()
		while task.wait(45) do
			for player, session in sessions do task.spawn(save, player, session) end
		end
	end)
	game:BindToClose(function()
		for player, session in sessions do task.spawn(save, player, session) end
		local deadline = os.clock() + 25
		while pending > 0 and os.clock() < deadline do task.wait() end
	end)
end
