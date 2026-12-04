local Players = game:GetService("Players")
local player = Players.LocalPlayer
local gui = script.Parent

local panel = Instance.new("Frame")
panel.Name = "RacePanel"
panel.AnchorPoint = Vector2.new(0.5, 0)
panel.Position = UDim2.new(0.5, 0, 0, 8)
panel.Size = UDim2.new(0.94, 0, 0, 90)
panel.BackgroundColor3 = Color3.fromRGB(20, 28, 40)
panel.BorderSizePixel = 0
panel.Parent = gui
local limits = Instance.new("UISizeConstraint")
limits.MaxSize = Vector2.new(460, 90)
limits.Parent = panel
local corner = Instance.new("UICorner")
corner.CornerRadius = UDim.new(0, 10)
corner.Parent = panel

local summary = Instance.new("TextLabel")
summary.Name = "Summary"
summary.BackgroundTransparency = 1
summary.Position = UDim2.fromOffset(12, 8)
summary.Size = UDim2.new(1, -122, 0, 42)
summary.Font = Enum.Font.GothamBold
summary.TextColor3 = Color3.fromRGB(240, 246, 255)
summary.TextSize = 15
summary.TextWrapped = true
summary.TextXAlignment = Enum.TextXAlignment.Left
summary.Parent = panel

local result = summary:Clone()
result.Name = "Result"
result.Position = UDim2.fromOffset(12, 51)
result.Size = UDim2.new(1, -24, 0, 32)
result.TextColor3 = Color3.fromRGB(158, 233, 221)
result.TextSize = 13
result.Parent = panel

local restart = Instance.new("TextButton")
restart.Name = "Restart"
restart.AnchorPoint = Vector2.new(1, 0)
restart.Position = UDim2.new(1, -8, 0, 8)
restart.Size = UDim2.fromOffset(96, 42)
restart.BackgroundColor3 = Color3.fromRGB(28, 82, 85)
restart.BorderSizePixel = 0
restart.Font = Enum.Font.GothamBold
restart.TextColor3 = Color3.fromRGB(248, 255, 255)
restart.TextSize = 14
restart.Text = "New run"
restart.Parent = panel
corner:Clone().Parent = restart

restart.Activated:Connect(function()
	local remote = gui.RestartRemote.Value
	if remote then remote:FireServer() end
end)

repeat
	local started = player:GetAttribute("RaceStartedAt") or 0
	local elapsed = if started > 0 then string.format("%.1f s", math.max(0, workspace:GetServerTimeNow() - started)) else "—"
	local stage = player:GetAttribute("RaceStage") or 1
	local stages = player:GetAttribute("RaceStages") or 1
	local best = player:GetAttribute("RaceBestMs") or 0
	local bestText = if best > 0 then string.format("%.2f s", best / 1000) else "—"
	summary.Text = string.format("Checkpoint %d/%d  ·  %s\nBest %s", stage, stages, elapsed, bestText)
	local message = player:GetAttribute("RaceResult") or ""
	if message == "" then
		message = if started > 0 then "Touch checkpoints in order, then reach the finish." else "Press New run to start from the first pad."
	end
	result.Text = message
until not task.wait(0.1) or not gui.Parent
