local ProgressStore = require("./src/ServerScriptService/ProgressStore")

local now = 1000
local sleeps = 0
local attempts = 0
local failures = 0
local lostResponses = 0
local record = { stage = 7, wins = 2, best = 85.25, extra = "legacy field" }
local store = {}
local keyInfo = {
	GetUserIds = function() return { 42 } end,
	GetMetadata = function() return { cohort = "beta" } end,
}
function store:UpdateAsync(key, transform)
	assert(key == "u42")
	attempts += 1
	if failures > 0 then
		failures -= 1
		error("simulated DataStore error")
	end
	local nextRecord, userIds, metadata = transform(record, if record then keyInfo else nil)
	if nextRecord then
		if record then assert(userIds[1] == 42 and metadata.cohort == "beta") end
		record = nextRecord
		if lostResponses > 0 then
			lostResponses -= 1
			error("write committed but response was lost")
		end
	end
	return nextRecord
end

local function profile()
	return ProgressStore.new(store, function() return now end, function() sleeps += 1 end)
end

local alpha, beta = profile(), profile()
failures = 3
assert(alpha:open(42, "failed") == nil and sleeps == 2)
assert(record.stage == 7 and record._lease == nil, "a transient load failure must not reset progress")

failures = 2
local a = assert(alpha:open(42, "alpha"))
assert(a.data.stage == 7 and a.data.wins == 2 and a.data.best == 85.25, "read legacy progress")
assert(beta:open(42, "beta") == nil, "do not load an active profile from another server")
local expires = record._lease.expires
now += 45
assert(alpha:save(a, { stage = 9, wins = 2, best = 85.25 }, false))
assert(record.stage == 9 and record._lease.expires > expires)

failures = 3
local failedSave, failedReason = alpha:save(a, { stage = 11, wins = 2, best = 85.25 }, false)
assert(not failedSave and failedReason == "unavailable" and record.stage == 9)
now += 150
local b = assert(beta:open(42, "beta"))
assert(b.data.stage == 9, "an expired session recovers the most recent successful autosave")
local before = attempts
local stale, staleReason = alpha:save(a, { stage = 11, wins = 2 }, true)
assert(not stale and staleReason == "lost" and attempts == before + 1)
assert(record._lease.token == "beta" and record.stage == 9)

assert(beta:save(b, { stage = 1, wins = 3, best = 76.8 }, true), "persist Play again even though it lowers the stage")
assert(record.stage == 1 and record.wins == 3 and record._lease == nil and record.extra == "legacy field")
a = assert(alpha:open(42, "alpha-again"))
assert(a.data.stage == 1 and a.data.wins == 3 and a.data.best == 76.8)

record = "corrupt"
assert(beta:open(42, "corrupt-profile") == nil and record == "corrupt")
record = nil
b = assert(beta:open(42, "new-player"))
assert(b.data.stage == nil and record._lease.token == "new-player")
assert(beta:save(b, { stage = 1, wins = 0 }, true))
assert(record.stage == 1 and record.wins == 0 and record._lease == nil)

print("Progress checks passed: legacy records, new players, retries, autosave, rejoin leases, stale writes, and replay reset")

b = assert(beta:open(42, "shop"))
lostResponses = 1
assert(beta:grantSkipCredit(b, "receipt-a").skipCredits == 1, "a lost purchase response must not grant twice")
assert(beta:grantSkipCredit(b, "receipt-a").skipCredits == 1)
assert(beta:grantSkipCredit(b, "receipt-b").skipCredits == 2)
assert(record.stage == 1, "buying a credit must never change stage")
lostResponses = 1
local spent = assert(beta:spendSkipCredit(b, "redeem-a", { stage = 1, wins = 2, best = 77 }, 2))
assert(spent.skipCredits == 1 and spent.stage == 2 and spent.wins == 2 and spent.best == 77)
assert(beta:spendSkipCredit(b, "redeem-a", { stage = 1, wins = 2, best = 77 }, 2).skipCredits == 1)
assert(beta:save(b, { stage = 4, wins = 2, best = 77 }, true))

a = assert(alpha:open(42, "shop-rejoin"))
assert(a.data.stage == 4 and a.data.skipCredits == 1 and a.data.skipReceipts["receipt-b"])
assert(not beta:grantSkipCredit(b, "stale-receipt"), "a stale server cannot grant to a new profile session")
assert(alpha:grantSkipCredit(a, "receipt-b").skipCredits == 1, "a redelivery after reconnect must be idempotent")
assert(alpha:spendSkipCredit(a, "redeem-b", { stage = 4, wins = 2, best = 77 }, 5).skipCredits == 0)
local empty, reason = alpha:spendSkipCredit(a, "redeem-c", { stage = 5, wins = 2, best = 77 }, 6)
assert(not empty and reason == "empty" and record.stage == 5)

assert(alpha:grantSkipCredit(a, "receipt-c").skipCredits == 1)
lostResponses = 3
local unknown, unavailable = alpha:spendSkipCredit(a, "redeem-d", { stage = 5, wins = 2, best = 77 }, 6)
assert(not unknown and unavailable == "unavailable")
assert(alpha:save(a, nil, true), "release without overwriting an unconfirmed redemption")
b = assert(beta:open(42, "shop-recovered"))
assert(b.data.stage == 6 and b.data.skipCredits == 0, "recover the committed stage and balance together")
print("Skip wallet checks passed: lost responses, duplicate receipts, atomic redemption, relogin, and empty wallet")
