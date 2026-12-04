local ProgressStore = {}
local LEASE_SECONDS = 150
local ATTEMPTS = 3

function ProgressStore.new(store, now, wait)
	local function update(key, transform, retryCanceled)
		for attempt = 1, ATTEMPTS do
			local wrote = false
			local ok, result = pcall(store.UpdateAsync, store, key, function(current, keyInfo)
				local nextRecord = transform(current)
				wrote = nextRecord ~= nil
				if wrote and keyInfo then
					return nextRecord, keyInfo:GetUserIds(), keyInfo:GetMetadata()
				end
				return nextRecord
			end)
			if ok and wrote and result then return result end
			if ok and not retryCanceled then return nil, "lost" end
			if attempt < ATTEMPTS then wait(attempt) end
		end
		return nil, "unavailable"
	end

	local progress = {}

	local function updateSession(session, change)
		return update(session.key, function(current)
			if type(current) ~= "table" then return nil end
			local lease = current._lease
			if not lease or lease.token ~= session.token then return nil end
			local record = table.clone(current)
			record._lease = { token = session.token, expires = now() + LEASE_SECONDS }
			change(record)
			return record
		end, false)
	end

	function progress:open(userId, token)
		local key = "u" .. userId
		local data = update(key, function(current)
			if current ~= nil and type(current) ~= "table" then return nil end
			local record = table.clone(current or {})
			local lease = record._lease
			local t = now()
			if lease and lease.token ~= token and lease.expires > t then return nil end
			record._lease = { token = token, expires = t + LEASE_SECONDS }
			return record
		end, true)
		if not data then return nil end
		return { key = key, token = token, data = data }
	end

	function progress:save(session, snapshot, release)
		local data, reason = updateSession(session, function(record)
			if snapshot then record.stage, record.wins, record.best = snapshot.stage, snapshot.wins, snapshot.best end
			if release then record._lease = nil end
		end)
		return data ~= nil, reason
	end

	function progress:grantSkipCredit(session, purchaseId)
		return updateSession(session, function(record)
			local receipts = table.clone(record.skipReceipts or {})
			if not receipts[purchaseId] then
				receipts[purchaseId] = true
				record.skipReceipts = receipts
				record.skipCredits = (record.skipCredits or 0) + 1
			end
		end)
	end

	function progress:spendSkipCredit(session, redemptionId, snapshot, nextStage)
		local data, reason = updateSession(session, function(record)
			if record.lastSkipRedemption == redemptionId or (record.skipCredits or 0) <= 0 then return end
			record.skipCredits -= 1
			record.lastSkipRedemption = redemptionId
			record.stage, record.wins, record.best = nextStage, snapshot.wins, snapshot.best
		end)
		if data and data.lastSkipRedemption ~= redemptionId then return nil, "empty" end
		return data, reason
	end

	return progress
end

return ProgressStore
