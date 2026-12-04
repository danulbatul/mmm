"""Exercise the server receipt, redemption, and client buttons with Luau stubs."""

from pathlib import Path
import subprocess
import sys
import tempfile

from check_ghost_trail import CLIENT, CLIENT_STUBS, SOURCE, STUBS

SERVER_SETUP = r"""
local ReplicatedStorage = node("ReplicatedStorage")
local baseNew = Instance.new
Instance.new = function(kind)
	local obj = baseNew(kind)
	if kind == "RemoteEvent" then obj.OnServerEvent = captureSignal() end
	return obj
end
function Players:GetPlayerByUserId(id) if id == player.UserId then return player end end
local Enum = { ProductPurchaseDecision = { NotProcessedYet = "pending", PurchaseGranted = "granted" } }
local ls = node("leaderstats", player)
local stage, wins = node("Stage", ls), node("Wins", ls)
stage.Value, wins.Value = 1, 0
local function setStage(_, value) stage.Value = value end
local loads = 0
function player:LoadCharacter() loads += 1 end
local session = { skipCredits = 0 }
sessions[player] = session
player:SetAttribute("ProgressAvailable", true)
player:SetAttribute("RunStart", 100)
local grants, spends, durable = 0, 0, 0
local receipts = {}
local grantFailure, spendFailure
local extraClick
local skippedFrom
function obbyAnalytics:skipUsed(_, stageIndex) skippedFrom = stageIndex end
function progressStore:grantSkipCredit(profile, purchaseId)
	assert(profile == session and not profile.redeeming)
	grants += 1
	if grantFailure then return nil, grantFailure end
	if not receipts[purchaseId] then
		receipts[purchaseId] = true
		durable += 1
	end
	return { skipCredits = durable }
end
function progressStore:spendSkipCredit(profile, _, snapshot, nextStage)
	assert(profile == session and profile.redeeming and profile.saving)
	assert(nextStage == snapshot.stage + 1)
	spends += 1
	if extraClick then extraClick() end
	if spendFailure then return nil, spendFailure end
	durable -= 1
	return { skipCredits = durable, stage = nextStage }
end
"""

SERVER_CHECKS = r"""
local receipt = { ProductId = 432, PlayerId = 88, PurchaseId = "sale-a" }
local process = MarketplaceService.ProcessReceipt
local use = ReplicatedStorage.RedeemSkip.OnServerEvent.callback
extraClick = function() use(player) end
assert(process(receipt) == "pending" and grants == 0)
Rules.SKIP_PRODUCT_ID = 432
assert(process({ ProductId = 433, PlayerId = 88, PurchaseId = "wrong" }) == "pending")
assert(process({ ProductId = 432, PlayerId = 89, PurchaseId = "wrong-user" }) == "pending")
grantFailure = "unavailable"
assert(process(receipt) == "pending" and stage.Value == 1 and durable == 0)
grantFailure = nil
assert(process(receipt) == "granted" and process(receipt) == "granted")
assert(stage.Value == 1 and attributes.SkipCredits == 1 and loads == 0)
use(player)
assert(stage.Value == 2 and attributes.SkipCredits == 0 and loads == 1 and spends == 1)
assert(attributes.RunStart == nil and attributes.SkipBusy == false)
assert(skippedFrom == 1)
use(player)
assert(spends == 1 and wins.Value == 0)
receipt.PurchaseId = "sale-b"
assert(process(receipt) == "granted")
use(player)
assert(spends == 1 and stage.Value == FINISH - 1 and attributes.SkipCredits == 1)
stage.Value = 1
spendFailure = "unavailable"
use(player)
assert(spends == 2 and sessions[player] == nil and not attributes.ProgressAvailable)
assert(#saves == 1 and saves[1].release and saves[1].snapshot == nil, "do not overwrite an unconfirmed purchase operation")
print("Skip server checks passed: deferred receipts, duplicate clicks, last-stage gate, and uncertain redemption")
"""

CLIENT_SETUP = r"""
rules.stages = { {text = "1"}, {text = "2"}, {text = "3"} }
rules.SKIP_PRODUCT_ID = 432
local redemptions, launches = 0, 0
function marketplace:PromptProductPurchase(who, id)
	assert(who == player and id == 432)
	launches += 1
end
function services.ReplicatedStorage:WaitForChild(name)
	if name == "RedeemSkip" then return { FireServer = function() redemptions += 1 end } end
	return {}
end
"""

CLIENT_CHECKS = r"""
assert(not button.Visible)
player.attrs.ProgressAvailable = true
otherSignals.ProgressAvailable.callback()
assert(button.Visible and button.Text == "Buy skip credit")
button.Activated.callback()
button.Activated.callback()
assert(launches == 1 and redemptions == 0)
marketplace.PromptProductPurchaseFinished.callback(88, 432, true)
assert(redemptions == 0, "closing the purchase dialog must not redeem a credit")
player.attrs.SkipCredits = 1
otherSignals.SkipCredits.callback()
assert(button.Text == "Use skip (1 left)")
rules.SKIP_PRODUCT_ID = 0
button.Activated.callback()
assert(launches == 1 and redemptions == 1, "existing credits remain usable if sales are disabled")
player.attrs.SkipBusy = true
otherSignals.SkipBusy.callback()
button.Activated.callback()
assert(redemptions == 1)
stageValue.Value = FINISH - 1
stageValue.Changed.callback()
assert(not button.Visible)
print("Skip offer checks passed: separate purchase and redemption, in-flight lock, and last-stage gate")
"""


if __name__ == "__main__":
    luau = sys.argv[1] if len(sys.argv) > 1 else "luau"
    source = SOURCE.read_text(encoding="utf-8")
    read_progress = source[source.index("local function readProgress"):source.index("local function saveProgress")]
    handlers = source[source.index("local function applySkipBalance"):source.index("MarketplaceService.PromptGamePassPurchaseFinished:Connect")]
    with tempfile.TemporaryDirectory() as tmp:
        check = Path(tmp) / "check_skip_credits.luau"
        check.write_text(STUBS + SERVER_SETUP + read_progress + handlers + SERVER_CHECKS, encoding="utf-8")
        subprocess.run([luau, str(check)], check=True)
        check.write_text(CLIENT_STUBS + CLIENT_SETUP + CLIENT.read_text(encoding="utf-8") + CLIENT_CHECKS, encoding="utf-8")
        subprocess.run([luau, str(check)], check=True)
