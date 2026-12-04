local ObbyAnalytics = {}
local FUNNEL = "Unassisted Obby Run"

function ObbyAnalytics.new(service, newId, finish)
	local runs = setmetatable({}, { __mode = "k" })
	local sent = setmetatable({}, { __mode = "k" })
	local analytics = {}

	local function step(player, run, stage, label)
		local ok = pcall(service.LogFunnelStepEvent, service, player, FUNNEL, run.id, stage, label)
		run.stage = if ok then stage else nil
	end

	function analytics:start(player)
		if runs[player] then return end
		local run = { id = newId() }
		runs[player] = run
		step(player, run, 1, "Entered Rule 1")
	end

	function analytics:checkpoint(player, stage)
		local run = runs[player]
		if not run or not run.stage or stage <= run.stage or stage > finish then return end
		if stage ~= run.stage + 1 then
			run.stage = nil
			return
		end
		step(player, run, stage, ("Cleared Rule %d"):format(stage - 1))
	end

	function analytics:reset(player)
		runs[player] = nil
	end

	function analytics:skipUsed(player, stage)
		if runs[player] then runs[player].stage = nil end
		pcall(service.LogCustomEvent, service, player, "Skip Credit Used", 1, {
			CustomField01 = ("Rule %d"):format(stage),
		})
	end

	local function once(player, name)
		if not sent[player] then sent[player] = {} end
		if sent[player][name] then return end
		sent[player][name] = pcall(service.LogCustomEvent, service, player, name, 1) or nil
	end

	function analytics:trailEligible(player)
		once(player, "Ghost Trail Offer Eligible")
	end

	function analytics:trailAccess(player)
		once(player, "Ghost Trail Access Confirmed")
	end

	return analytics
end

return ObbyAnalytics
