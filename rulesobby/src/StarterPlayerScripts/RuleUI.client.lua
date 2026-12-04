-- LocalScript "RuleUI" in StarterPlayer.StarterPlayerScripts.
-- Shows the current rule, a Skip button, and turns on low gravity for the "lowgrav" stage.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local MarketplaceService = game:GetService("MarketplaceService")

local Rules = require(ReplicatedStorage:WaitForChild("Rules"))
local player = Players.LocalPlayer
local stageValue = player:WaitForChild("leaderstats"):WaitForChild("Stage")
local FINISH = #Rules.stages + 1
local NORMAL_GRAVITY = workspace.Gravity

local gui = Instance.new("ScreenGui")
gui.Name = "RuleUI"
gui.ResetOnSpawn = false

local banner = Instance.new("TextLabel")
banner.AnchorPoint = Vector2.new(0.5, 0)
banner.Position = UDim2.new(0.5, 0, 0, 12)
banner.Size = UDim2.new(0.8, 0, 0, 56)
banner.BackgroundColor3 = Color3.fromRGB(15, 15, 20)
banner.BackgroundTransparency = 0.25
banner.TextColor3 = Color3.new(1, 1, 1)
banner.Font = Enum.Font.FredokaOne
banner.TextScaled = true
banner.Parent = gui
Instance.new("UICorner", banner).CornerRadius = UDim.new(0, 12)

local button = Instance.new("TextButton")
button.AnchorPoint = Vector2.new(1, 1)
button.Position = UDim2.new(1, -16, 1, -16)
button.Size = UDim2.new(0, 160, 0, 48)
button.BackgroundColor3 = Color3.fromRGB(255, 200, 40)
button.Font = Enum.Font.FredokaOne
button.TextScaled = true
button.Parent = gui
Instance.new("UICorner", button).CornerRadius = UDim.new(0, 12)

local trailButton = button:Clone()
trailButton.Name = "GhostTrailOffer"
trailButton.AnchorPoint = Vector2.new(0.5, 0)
trailButton.Position = UDim2.new(0.5, 0, 0, 120)
trailButton.Size = UDim2.fromOffset(176, 48)
trailButton.BackgroundColor3 = Color3.fromRGB(205, 234, 255)
trailButton.TextColor3 = Color3.fromRGB(18, 33, 53)
trailButton.Text = "Get Ghost Trail"
trailButton.Visible = false
trailButton.Parent = gui
local trailPromptOpen = false
local skipPromptStatus

local timer = Instance.new("TextLabel")
timer.AnchorPoint = Vector2.new(0.5, 0)
timer.Position = UDim2.new(0.5, 0, 0, 74)
timer.Size = UDim2.new(0.6, 0, 0, 34)
timer.BackgroundTransparency = 1
timer.TextColor3 = Color3.fromRGB(255, 225, 170)
timer.TextStrokeTransparency = 0.4
timer.Font = Enum.Font.FredokaOne
timer.TextScaled = true
timer.Text = ""
timer.Parent = gui

local saveNotice = timer:Clone()
saveNotice.Position = UDim2.new(0.5, 0, 0, 180)
saveNotice.Size = UDim2.new(0.85, 0, 0, 24)
saveNotice.Text = "Checkpoint saves unavailable. Rejoin to retry."
saveNotice.Visible = false
saveNotice.Parent = gui

gui.Parent = player:WaitForChild("PlayerGui")

local function fmt(t)
	return string.format("%d:%04.1f", t // 60, t % 60)
end
game:GetService("RunService").RenderStepped:Connect(function()
	local start = player:GetAttribute("RunStart")
	local last = player:GetAttribute("LastTime")
	if start then
		timer.Text = "TIME " .. fmt(workspace:GetServerTimeNow() - start)
	elseif last and stageValue.Value == FINISH then
		local best = player:GetAttribute("BestTime")
		timer.Text = "Escaped in " .. fmt(last) .. (best and ("   best " .. fmt(best)) or "")
	else
		timer.Text = ""
	end
end)

local function refresh()
	local s = stageValue.Value
	local stage = Rules.stages[s]
	banner.Text = stage and stage.text or "You made it out. Nobody else in this town ever has."
	if s == FINISH then
		button.Text = "Play again"
		button.Visible = true
	else
		local credits = player:GetAttribute("SkipCredits") or 0
		if skipPromptStatus then
			button.Text = skipPromptStatus
		elseif player:GetAttribute("SkipBusy") then
			button.Text = "Using credit…"
		elseif credits > 0 then
			button.Text = ("Use skip (%d left)"):format(credits)
		else
			button.Text = "Buy skip credit"
		end
		button.Visible = s < FINISH - 1 and player:GetAttribute("ProgressAvailable") == true
			and (credits > 0 or Rules.SKIP_PRODUCT_ID ~= 0)
	end
	trailButton.Visible = s == FINISH and Rules.TRAIL_GAMEPASS_ID ~= 0
		and player:GetAttribute("GhostTrailActive") == false
	saveNotice.Visible = player:GetAttribute("ProgressAvailable") == false
	workspace.Gravity = (stage and stage.kind == "lowgrav") and 60 or NORMAL_GRAVITY
end

button.Activated:Connect(function()
	if stageValue.Value == FINISH then
		ReplicatedStorage:WaitForChild("Restart"):FireServer()
		return
	end
	if not button.Visible or skipPromptStatus or player:GetAttribute("SkipBusy") then return end
	if (player:GetAttribute("SkipCredits") or 0) > 0 then
		ReplicatedStorage:WaitForChild("RedeemSkip"):FireServer()
	elseif Rules.SKIP_PRODUCT_ID ~= 0 then
		skipPromptStatus = "Opening shop…"
		refresh()
		local ok = pcall(MarketplaceService.PromptProductPurchase, MarketplaceService, player, Rules.SKIP_PRODUCT_ID)
		if not ok then
			skipPromptStatus = nil
			refresh()
			button.Text = "Retry skip purchase"
		end
	end
end)

MarketplaceService.PromptProductPurchaseFinished:Connect(function(userId, productId, bought)
	if userId ~= player.UserId or productId ~= Rules.SKIP_PRODUCT_ID or not skipPromptStatus then return end
	if bought then
		skipPromptStatus = "Checking purchase…"
		refresh()
		task.wait(6)
	end
	skipPromptStatus = nil
	refresh()
end)

trailButton.Activated:Connect(function()
	if not trailButton.Visible or trailPromptOpen then return end
	trailPromptOpen = true
	trailButton.Text = "Opening shop…"
	local ok = pcall(MarketplaceService.PromptGamePassPurchase, MarketplaceService, player, Rules.TRAIL_GAMEPASS_ID)
	if not ok then
		trailPromptOpen = false
		trailButton.Text = "Retry Ghost Trail"
	end
end)

MarketplaceService.PromptGamePassPurchaseFinished:Connect(function(promptPlayer, passId, bought)
	if promptPlayer ~= player or passId ~= Rules.TRAIL_GAMEPASS_ID or not trailPromptOpen then return end
	if bought then
		trailButton.Text = "Checking purchase…"
		task.wait(4)
	end
	trailPromptOpen = false
	trailButton.Text = "Get Ghost Trail"
end)

player:GetAttributeChangedSignal("GhostTrailActive"):Connect(refresh)
player:GetAttributeChangedSignal("ProgressAvailable"):Connect(refresh)
player:GetAttributeChangedSignal("SkipCredits"):Connect(refresh)
player:GetAttributeChangedSignal("SkipBusy"):Connect(refresh)
stageValue.Changed:Connect(refresh)
refresh()
