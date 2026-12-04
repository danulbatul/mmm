local ObbyAnalytics = require("./src/ServerScriptService/ObbyAnalytics")

local sent = {}
local ids = 0
local failing = false
local service = {}
function service:LogFunnelStepEvent(player, funnel, id, step, label)
	if failing then error("analytics unavailable") end
	assert(funnel == "Unassisted Obby Run")
	table.insert(sent, { player = player, id = id, step = step, label = label })
end
function service:LogCustomEvent(player, name, value, fields)
	if failing then error("analytics unavailable") end
	assert(value == 1)
	table.insert(sent, { player = player, name = name, fields = fields })
end

local analytics = ObbyAnalytics.new(service, function()
	ids += 1
	return "run-" .. ids
end, 13)
local player, other = {}, {}
analytics:checkpoint(other, 7)
assert(#sent == 0, "a resume must not backfill an unplayed funnel")
analytics:start(player)
analytics:start(player)
for stage = 2, 13 do
	analytics:checkpoint(player, stage)
	analytics:checkpoint(player, stage)
end
assert(#sent == 13 and ids == 1)
for index, row in sent do
	assert(row.step == index and row.id == "run-1")
end
assert(sent[13].label == "Cleared Rule 12")

analytics:reset(player)
analytics:start(player)
analytics:checkpoint(player, 2)
analytics:skipUsed(player, 2)
analytics:checkpoint(player, 4)
analytics:start(player)
assert(#sent == 16 and sent[14].id == "run-2" and sent[16].name == "Skip Credit Used")
assert(sent[16].fields.CustomField01 == "Rule 2")
analytics:trailEligible(player)
analytics:trailEligible(player)
analytics:trailAccess(player)
analytics:trailAccess(player)
assert(#sent == 18 and sent[17].name == "Ghost Trail Offer Eligible" and sent[18].name == "Ghost Trail Access Confirmed")

analytics:start(other)
analytics:checkpoint(other, 3)
analytics:checkpoint(other, 4)
assert(#sent == 19, "a gap must stop the funnel")
analytics:reset(other)
failing = true
analytics:start(other)
analytics:trailAccess(other)
failing = false
analytics:checkpoint(other, 2)
assert(#sent == 19, "a failed analytics call must not create a later inferred step")
analytics:trailAccess(other)
assert(#sent == 20)

print("Analytics checks passed: sequential runs, duplicate checkpoints, replay, skips, offer deduplication, and service failure")
