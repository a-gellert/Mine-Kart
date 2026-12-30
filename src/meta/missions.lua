-- Three missions at a time. A taken one is replaced by the next from the list, goals grow with experience.
local db = require("src.data.missions_db")
local M = {}
local by = {}
for _, m in ipairs(db) do by[m.id] = m end
M.ORDER = { "race", "drift", "podium", "coin", "loot", "trick", "win", "start", "hit", "pink", "special", "draft", "clean", "outlast" }

function M.fill(d)
	for i = 1, 3 do
		local q = d.missions[i]
		if type(q) ~= "table" or not by[q.id] or not by[q.id].goal[q.lv or 0] then
			for _ = 1, #M.ORDER do
				local id = M.ORDER[d.mission_n % #M.ORDER + 1]
				local round = math.floor(d.mission_n / #M.ORDER)
				d.mission_n = d.mission_n + 1
				local busy = false
				for j = 1, 3 do if j ~= i and type(d.missions[j]) == "table" and d.missions[j].id == id then busy = true end end
				if not busy then
					d.missions[i] = { id = id, lv = math.min(3, 1 + round), n = 0 }
					break
				end
			end
		end
	end
	return d.missions
end

function M.info(q)
	local m = by[q.id]
	return { id = q.id, goal = m.goal[q.lv], coins = m.coins[q.lv], n = math.min(q.n, m.goal[q.lv]), done = q.n >= m.goal[q.lv] }
end

--- add: { race = 1, drift = 5, ... }. Returns the ids that have just been finished.
function M.count(d, add)
	local out = {}
	for _, q in ipairs(M.fill(d)) do
		local was = M.info(q).done
		q.n = q.n + (add[q.id] or 0)
		if not was and M.info(q).done then out[#out + 1] = q.id end
	end
	return out
end

function M.take(d, i)
	local q = d.missions[i]
	if not q then return nil end
	local m = M.info(q)
	if not m.done then return nil end
	d.missions[i] = false
	M.fill(d)
	return m.coins
end

function M.ready(d)
	for _, q in ipairs(M.fill(d)) do if M.info(q).done then return true end end
	return false
end

return M
