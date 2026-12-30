-- A cup in progress: rivals, points, what comes next. Also the rivals of a quick race.
local cups = require("src.data.cups_db")
local karts = require("src.data.karts_db")
local drivers = require("src.data.drivers_db")
local rng = require("src.sim.rng")
local M = {}

--- Seven rivals: the strongest one is the last in the list, he starts in front of the player's place.
function M.rivals(mine, class, seed)
	local r = rng.new(seed)
	local c = cups.classes[class]
	local list = {}
	for _, d in ipairs(drivers.list) do if d.id ~= mine then list[#list + 1] = d.id end end
	for i = #list, 2, -1 do local j = r:int(1, i) list[i], list[j] = list[j], list[i] end
	while #list > 7 do list[#list] = nil end
	local pool = {}
	for _, k in ipairs(karts.list) do pool[#pool + 1] = k.id end
	local out = {}
	for i, id in ipairs(list) do
		local f = (i - 1) / (#list - 1)
		local lv = {}
		for _, p in ipairs(karts.parts) do lv[p] = r:int(c.up[1], c.up[2]) end
		local top = math.max(3, math.floor(3 + class * 1.5 + f * 1.5))
		out[i] = { driver = id, kart = pool[r:int(1, math.min(#pool, top))], levels = lv, skill = c.skill[1] + (c.skill[2] - c.skill[1]) * f }
	end
	return out
end

function M.start(cup, class, mine, seed)
	local s = { cup = cup, class = class, race = 1, seed = seed, rivals = M.rivals(mine, class, seed), points = { me = 0 } }
	for _, q in ipairs(s.rivals) do s.points[q.driver] = 0 end
	return s
end

function M.now(s) return cups.cups[s.cup].races[s.race] end
function M.count(s) return #cups.cups[s.cup].races end

--- order: list of { driver, human } from the first to the last. Adds the points, returns the table of the cup.
function M.add(s, order)
	s.gain = {}
	for i, q in ipairs(order) do
		local id = q.human and "me" or q.driver
		s.gain[id] = cups.points[i] or 0
		s.points[id] = (s.points[id] or 0) + s.gain[id]
	end
	s.last = {}
	for i, q in ipairs(order) do s.last[q.human and "me" or q.driver] = i end
	return M.table(s)
end

function M.table(s)
	local out = {}
	for id, p in pairs(s.points) do out[#out + 1] = { id = id, points = p, gain = s.gain and s.gain[id] or 0, last = s.last and s.last[id] or 9 } end
	table.sort(out, function(a, b)
		if a.points ~= b.points then return a.points > b.points end
		if a.last ~= b.last then return a.last < b.last end
		return a.id < b.id
	end)
	for i, q in ipairs(out) do q.place = i end
	return out
end

function M.place(s) for _, q in ipairs(M.table(s)) do if q.id == "me" then return q.place end end end

return M
