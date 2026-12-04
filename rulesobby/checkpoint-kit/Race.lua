local Race = {}

local function nonnegative(value)
	if type(value) ~= "number" or value ~= value or value == math.huge or value <= 0 then return 0 end
	return math.floor(value)
end

function Race.merge(previous, snapshot, stages)
	local record = if type(previous) == "table" then table.clone(previous) else {}
	local oldBest = nonnegative(record.bestMs)
	local newBest = nonnegative(snapshot.bestMs)
	record.bestMs = if oldBest == 0 then newBest elseif newBest == 0 then oldBest else math.min(oldBest, newBest)
	-- Preserve higher unlocks if the course is shortened temporarily.
	record.furthest = math.max(1, nonnegative(record.furthest), math.min(stages, nonnegative(snapshot.furthest)))
	return record
end

function Race.load(session, saved, stages)
	local record = Race.merge(saved, {}, stages)
	session.furthest = math.min(stages, record.furthest)
	session.stage = session.furthest
	session.bestMs = record.bestMs
end

function Race.new(saved, stages)
	local session = { startedAt = 0, result = "", restartedAt = -math.huge }
	Race.load(session, saved, stages)
	return session
end

function Race.touch(session, index, now)
	if index == 1 and session.stage == 1 and session.startedAt == 0 and session.result == "" then
		session.startedAt = now
		return true
	end
	if index ~= session.stage + 1 or session.result ~= "" then return false end
	session.stage = index
	if index > session.furthest then
		session.furthest = index
		session.dirty = true
	end
	return true
end

function Race.finish(session, stages, minimum, now)
	if session.stage ~= stages or session.result ~= "" then return false end
	local elapsed = now - session.startedAt
	if session.startedAt == 0 then
		session.result = "Practice clear. Restart to time a full run."
	elseif elapsed < minimum or elapsed <= 0 then
		session.result = "Clear below the minimum time. Restart for a timed run."
	else
		local ms = math.max(1, math.floor(elapsed * 1000 + 0.5))
		session.result = string.format("Clear in %.2f s", ms / 1000)
		if session.bestMs == 0 or ms < session.bestMs then
			session.bestMs = ms
			session.dirty = true
			session.result = session.result .. "  ·  Personal best"
		end
	end
	session.startedAt = 0
	return true
end

function Race.restart(session)
	session.stage = 1
	session.startedAt = 0
	session.result = ""
end

return Race
