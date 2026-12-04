"""Run the production Ghost Trail code with Luau and simulated Roblox services."""

from pathlib import Path
import subprocess
import sys
import tempfile

SOURCE = Path(__file__).parent / "src" / "ServerScriptService" / "Main.server.lua"
CLIENT = Path(__file__).parent / "src" / "StarterPlayerScripts" / "RuleUI.client.lua"

STUBS = r"""
local function node(name, parent)
	local properties = { Name = name, Parent = parent }
	local children = {}
	local obj
	function properties:FindFirstChild(key) return children[key] end
	function properties:WaitForChild(key) return children[key] end
	function properties:Destroy() self.Parent = nil end
	function properties:addChild(child) children[child.Name] = child end
	function properties:removeChild(child) children[child.Name] = nil end
	obj = setmetatable({}, {
		__index = function(_, key)
			if properties[key] ~= nil then return properties[key] end
			return children[key]
		end,
		__newindex = function(_, key, value)
			if key == "Parent" and properties.Parent then properties.Parent:removeChild(obj) end
			properties[key] = value
			if key == "Parent" and value then value:addChild(obj) end
		end,
	})
	if parent then parent:addChild(obj) end
	return obj
end
local function makeCharacter()
	local char = node("Character")
	return char, node("HumanoidRootPart", char)
end
local function captureSignal()
	local signal = {}
	function signal:Connect(fn) self.callback = fn end
	return signal
end
local function values(...) return table.pack(...) end
local Instance = { new = node }
local function vector()
	return setmetatable({}, { __add = vector })
end
local Vector3 = { new = vector, xAxis = vector() }
local CFrame = { lookAt = values }
local Color3 = { fromRGB = values }
local ColorSequence = { new = values }
local NumberSequence = { new = values }
local currentOwnership = false
local lookups = 0
local onLookup
local MarketplaceService = { PromptGamePassPurchaseFinished = captureSignal() }
function MarketplaceService:UserOwnsGamePassAsync(userId, passId)
	assert(userId == 88 and passId == 123)
	lookups += 1
	if onLookup then return onLookup() end
	return currentOwnership
end
local Rules = { TRAIL_GAMEPASS_ID = 0 }
local character, root = makeCharacter()
local attributes = {}
local Players = node("Players")
Players.PlayerAdded = captureSignal()
local player = node("Tester", Players)
player.Character, player.UserId, player.CharacterAdded = character, 88, captureSignal()
function player:SetAttribute(name, value) attributes[name] = value end
function player:GetAttribute(name) return attributes[name] end
local allowProgress = true
local saves = {}
local progressStore = {
	open = function() coroutine.yield(); return if allowProgress then { data = { stage = 2 } } else nil end,
	save = function(_, session, snapshot, release)
		table.insert(saves, { session = session, snapshot = snapshot, release = release })
		return true
	end,
}
local HttpService = { GenerateGUID = function() return "test-session" end }
local sessions, loading, shuttingDown = {}, 0, false
local FINISH = 3
local checkpoints = { { Position = vector() }, { Position = vector() } }
local function stageOf(who) return who:FindFirstChild("leaderstats"):FindFirstChild("Stage").Value end
local task = { wait = function() end, spawn = function(fn, ...) fn(...) end }
local workspace = { GetServerTimeNow = function() return 0 end }
local trailAccessSignals = 0
local obbyAnalytics = {
	start = function() end,
	trailAccess = function() trailAccessSignals += 1 end,
}
local function logTrailEligibility() end
"""

CHECKS = r"""
local purchased = MarketplaceService.PromptGamePassPurchaseFinished.callback
refreshTrail(player, character)
assert(lookups == 0 and attributes.GhostTrailActive == nil)
Rules.TRAIL_GAMEPASS_ID = 123
refreshTrail(player, character)
assert(attributes.GhostTrailActive == false and not root:FindFirstChild(TRAIL_NAME))
purchased(player, 987, true)
purchased(player, 123, false)
assert(lookups == 1)
purchased(player, 123, true)
assert(lookups == 2 and not root:FindFirstChild(TRAIL_NAME), "a prompt result alone must grant nothing")
assert(trailAccessSignals == 0)
currentOwnership = true
purchased(player, 123, true)
local trail = root:FindFirstChild(TRAIL_NAME)
assert(trail and trail.Attachment0 and trail.Attachment1 and attributes.GhostTrailActive)
assert(trailAccessSignals == 1)
refreshTrail(player, character)
assert(root:FindFirstChild(TRAIL_NAME) == trail, "rechecks must not stack effects")
onLookup = function() error("marketplace unavailable") end
refreshTrail(player, character)
assert(root:FindFirstChild(TRAIL_NAME) == trail, "a transient failure must preserve an already verified trail")
onLookup = nil

local newCharacter, newRoot = makeCharacter()
player.Character = newCharacter
refreshTrail(player, newCharacter)
assert(newRoot:FindFirstChild(TRAIL_NAME), "an owner must receive the trail on the next spawn")
currentOwnership = false
refreshTrail(player, newCharacter)
assert(attributes.GhostTrailActive == false and not newRoot:FindFirstChild(TRAIL_NAME))
assert(not newRoot:FindFirstChild(TRAIL_NAME .. "Top") and not newRoot:FindFirstChild(TRAIL_NAME .. "Bottom"))

-- An earlier ownership result must not undo a newer result.
onLookup = function() coroutine.yield(); return false end
local earlier = coroutine.create(function() refreshTrail(player, newCharacter) end)
assert(coroutine.resume(earlier))
onLookup = nil
currentOwnership = true
refreshTrail(player, newCharacter)
assert(coroutine.resume(earlier))
assert(attributes.GhostTrailActive and newRoot:FindFirstChild(TRAIL_NAME))

-- A lookup in flight must not grant to a character that has been replaced.
currentOwnership = false
refreshTrail(player, newCharacter)
onLookup = function() player.Character = makeCharacter(); return true end
refreshTrail(player, newCharacter)
assert(attributes.GhostTrailActive == false and not newRoot:FindFirstChild(TRAIL_NAME))

-- A character spawned while saved progress is loading still needs setup.
onLookup = nil
local loadedCharacter, loadedRoot = makeCharacter()
local pivots = 0
function loadedCharacter:PivotTo() pivots += 1 end
player.Character = nil
local join = coroutine.create(function() Players.PlayerAdded.callback(player) end)
assert(coroutine.resume(join))
player.Character = loadedCharacter
currentOwnership = true
assert(coroutine.resume(join))
assert(pivots == 1 and stageOf(player) == 2 and loadedRoot:FindFirstChild(TRAIL_NAME))
player.CharacterAdded.callback(loadedCharacter)
assert(pivots == 1, "the same spawn must never be initialized twice")
assert(attributes.ProgressAvailable == true)
saveProgress(player, false)
saveProgress(player, true)
saveProgress(player, true)
assert(#saves == 2 and not saves[1].release and saves[2].release and saves[2].snapshot.stage == 2)

allowProgress = false
player.Character = nil
player.leaderstats:Destroy()
local guest = coroutine.create(function() Players.PlayerAdded.callback(player) end)
assert(coroutine.resume(guest))
assert(coroutine.resume(guest))
assert(attributes.ProgressAvailable == false and stageOf(player) == 1)
saveProgress(player, false)
saveProgress(player, true)
assert(#saves == 2, "a guest created after a failed load must never save defaults")
print("Ghost Trail checks passed: disabled, canceled, verified purchase, respawn, expiry, error, stale callbacks, and early spawn")
"""

CLIENT_STUBS = r"""
local function signal()
	local result = {}
	function result:Connect(fn) self.callback = fn end
	return result
end
local objects = {}
local function create(class, parent)
	local obj = { ClassName = class, Parent = parent, Activated = signal() }
	function obj:Clone() return create(self.ClassName) end
	table.insert(objects, obj)
	return obj
end
local function pack(...) return table.pack(...) end
local Instance = { new = create }
local Vector2 = { new = pack }
local UDim2 = { new = pack, fromOffset = pack }
local UDim = { new = pack }
local Color3 = { new = pack, fromRGB = pack }
local Enum = { Font = { FredokaOne = "FredokaOne" } }
local workspace = { Gravity = 196.2 }
local task = { wait = function() end }
local stage = { Value = 1, Changed = signal() }
local attributesChanged = signal()
local player = { UserId = 88, ownership = false, attrs = {} }
function player:GetAttribute(name)
	if name == "GhostTrailActive" then return self.ownership end
	return self.attrs[name]
end
local otherSignals = {}
function player:GetAttributeChangedSignal(name)
	if name == "GhostTrailActive" then return attributesChanged end
	if not otherSignals[name] then otherSignals[name] = signal() end
	return otherSignals[name]
end
function player:WaitForChild(name)
	if name == "PlayerGui" then return {} end
	return { WaitForChild = function() return stage end }
end
local marketplace = { PromptGamePassPurchaseFinished = signal(), PromptProductPurchaseFinished = signal(), prompts = 0 }
function marketplace:PromptGamePassPurchase(who, id)
	assert(who == player and id == 123)
	self.prompts += 1
	if self.fail then error("could not open Roblox prompt") end
end
local services = {
	Players = { LocalPlayer = player }, MarketplaceService = marketplace,
	ReplicatedStorage = { WaitForChild = function() return {} end },
	RunService = { RenderStepped = signal() },
}
local game = { GetService = function(_, name) return services[name] end }
local rules = { stages = { { text = "Rule" } }, SKIP_PRODUCT_ID = 0, TRAIL_GAMEPASS_ID = 0 }
local require = function() return rules end
"""

CLIENT_CHECKS = r"""
local offer
for _, obj in objects do
	if obj.Name == "GhostTrailOffer" then offer = obj end
end
assert(offer and not offer.Visible)
local function click() offer.Activated.callback() end
local function reachFinish() stageValue.Value = FINISH; stageValue.Changed.callback() end
local promptDone = marketplace.PromptGamePassPurchaseFinished.callback
reachFinish()
click()
assert(marketplace.prompts == 0, "a disabled pass must never open a prompt")
rules.TRAIL_GAMEPASS_ID = 123
stageValue.Value = 1
stageValue.Changed.callback()
click()
assert(not offer.Visible and marketplace.prompts == 0)
reachFinish()
assert(offer.Visible)
click()
click()
assert(marketplace.prompts == 1, "repeated clicks must not stack prompts")
promptDone(player, 999, false)
click()
assert(marketplace.prompts == 1, "another pass must not reset this prompt")
promptDone(player, 123, false)
assert(offer.Text == "Get Ghost Trail")
marketplace.fail = true
click()
assert(marketplace.prompts == 2 and offer.Text == "Retry Ghost Trail")
marketplace.fail = false
click()
assert(marketplace.prompts == 3)
player.ownership = true
attributesChanged.callback()
promptDone(player, 123, true)
click()
assert(not offer.Visible and marketplace.prompts == 3, "owners must not be prompted again")
print("Ghost Trail offer checks passed: activation gate, cancellation, retry, prompt deduplication, and ownership")
"""

if __name__ == "__main__":
    luau = sys.argv[1] if len(sys.argv) > 1 else "luau"
    source = SOURCE.read_text(encoding="utf-8")
    effects = source.split('local TRAIL_NAME =', 1)[1].split("Players.PlayerRemoving:Connect", 1)[0]
    prompt_handler = source.split("MarketplaceService.PromptGamePassPurchaseFinished:Connect", 1)[1]
    with tempfile.TemporaryDirectory() as tmp:
        check = Path(tmp) / "check_ghost_trail.luau"
        check.write_text(
            STUBS + "local TRAIL_NAME =" + effects
            + "MarketplaceService.PromptGamePassPurchaseFinished:Connect" + prompt_handler
            + CHECKS, encoding="utf-8"
        )
        subprocess.run([luau, str(check)], check=True)
        check.write_text(CLIENT_STUBS + CLIENT.read_text(encoding="utf-8") + CLIENT_CHECKS, encoding="utf-8")
        subprocess.run([luau, str(check)], check=True)
