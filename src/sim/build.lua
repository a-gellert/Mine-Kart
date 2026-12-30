-- A kart of blocks: rules of the grid, what the blocks give, what falls off after a hit. No engine calls.
-- A blueprint is a list of { key, block id } (src/data/frames_db.lua: key), saved as a string: two signs of the key and the letter of the block.
local frames = require("src.data.frames_db")
local blocks = require("src.data.blocks_db")
local M = {}
local floor, max, min, abs = math.floor, math.max, math.min, math.abs
local DIGITS = "0123456789abcdefghijklmnopqrstuvwxyz"

function M.free(id, k)
	local f = frames.list[id]
	return k >= 1 and k <= 819 and not f.fixed[k] and not f.empty[k]
end

function M.stock(id)
	local out = {}
	for i, q in ipairs(frames.list[id].stock) do out[i] = { q[1], q[2] } end
	return out
end

function M.encode(list)
	local t = {}
	for i, q in ipairs(list) do
		local a, b = floor(q[1] / 36), q[1] % 36
		t[i] = DIGITS:sub(a + 1, a + 1) .. DIGITS:sub(b + 1, b + 1) .. blocks.by_id[q[2]].code
	end
	return table.concat(t)
end

--- Wrong cells, unknown blocks, doubles and what is over the limit are left out. nil: not a blueprint at all.
function M.decode(id, s)
	if type(s) ~= "string" or #s % 3 ~= 0 then return nil end
	local out, seen = {}, {}
	for i = 1, #s, 3 do
		local a, b = DIGITS:find(s:sub(i, i), 1, true), DIGITS:find(s:sub(i + 1, i + 1), 1, true)
		local it = blocks.by_code[s:sub(i + 2, i + 2)]
		if a and b and it then
			local k = (a - 1) * 36 + b - 1
			if M.free(id, k) and not seen[k] and #out < blocks.limit then
				seen[k] = true
				out[#out + 1] = { k, it.id }
			end
		end
	end
	return out
end

function M.count(list)
	local n = {}
	for _, q in ipairs(list) do n[q[2]] = (n[q[2]] or 0) + 1 end
	return n
end

--- The same blueprint with no more blocks than there are: what is missing is left out.
function M.afford(list, owned)
	local used, out = {}, {}
	for _, q in ipairs(list) do
		local b = blocks.by_id[q[2]]
		local n = (used[q[2]] or 0) + 1
		if b.free or n <= (owned[q[2]] or 0) then
			used[q[2]] = n
			out[#out + 1] = q
		end
	end
	return out
end

-- ================================================================ what the blocks give
local function sat(n, top, k) return top * (1 - k ^ (n or 0)) end -- every next block gives less than the one before

--- n: { motor = 3, ... } -> numbers that are added to the stats of the frame.
function M.effect(n)
	local w, hp = 0, 0
	for id, c in pairs(n) do
		local b = blocks.by_id[id]
		w, hp = w + b.w * c, hp + b.hp * c
	end
	local gem = n.diamond or 0
	return {
		speed = sat(n.motor, 3.2, 0.80) + sat(gem, 1.2, 0.80),
		accel = sat(n.piston, 3.6, 0.78) + sat(gem, 1.2, 0.80) - max(-0.6, min(4.0, w * 0.032)),
		grip = sat(n.rubber, 3.4, 0.82) + sat(gem, 1.2, 0.80) - sat(n.ice, 0.8, 0.85),
		weight = max(-2, min(9, w * 0.07)),
		charge = sat(n.ice, 0.26, 0.82),
		boost = sat(n.spark, 0.32, 0.80),
		armor = 1 - 0.75 ^ (hp / 26),       -- 0..1
		bounce = sat(n.slime, 1, 0.80),
		ram = sat(n.obsidian, 1, 0.84),
		magnet = sat(n.magnet, 1, 0.70),
		gold = sat(n.gold, 0.30, 0.86),
		glide = sat(n.cloud, 1, 0.84),
		spring = sat(n.spring, 1, 0.72),   -- a higher hop, a longer push for a trick
		prop = sat(n.prop, 1, 0.70),       -- faster in the air, comes back sooner after a fall
		spikes = sat(n.spikes, 1, 0.78),   -- a flat tyre for those who touch the kart
		cannon = sat(n.cannon, 1, 0.66),   -- shoots at the one ahead by itself
		w = w, hp = hp,
	}
end

local stock_effect = {}
function M.stock_effect(id)
	if not stock_effect[id] then stock_effect[id] = M.effect(M.count(frames.list[id].stock)) end
	return stock_effect[id]
end

local STATS = { "speed", "accel", "grip", "weight", "charge", "boost" }
--- What these blocks give more (or less) than the blocks from the factory: the frame is balanced with those.
function M.more(id, eff)
	local e, out = M.stock_effect(id), {}
	for _, f in ipairs(STATS) do out[f] = eff[f] - e[f] end
	return out
end

-- ==================================================================== in a race
local SIDES = { { 1, 0, 0 }, { -1, 0, 0 }, { 0, 1, 0 }, { 0, -1, 0 }, { 0, 0, 1 }, { 0, 0, -1 } }
local function neighbour(k, d)
	local x, y, z = frames.at(k)
	x, y, z = x + d[1], y + d[2], z + d[3]
	if x < 1 or y < 1 or z < 1 or x > frames.X or y > frames.Y or z > frames.Z then return nil end
	return frames.key(x, y, z)
end

--- Everything that hangs on the frame; hung: blocks that hold by themselves from the start.
local function held(id, at, hung)
	local ok, todo = {}, {}
	for k in pairs(frames.list[id].fixed) do todo[#todo + 1] = k end
	for k in pairs(hung or {}) do if at[k] then ok[k] = true todo[#todo + 1] = k end end
	while #todo > 0 do
		local k = todo[#todo]
		todo[#todo] = nil
		for i = 1, 6 do
			local q = neighbour(k, SIDES[i])
			if q and at[q] and not ok[q] then ok[q] = true todo[#todo + 1] = q end
		end
	end
	return ok
end

--- State of the blocks of one kart: at[key] = block id for what is still on it.
function M.new(id, list)
	local b = { id = id, list = list, at = {}, n = {}, whole = true }
	for _, q in ipairs(list) do b.at[q[1]] = q[2] end
	local ok = held(id, b.at)
	b.hung = {}
	for k in pairs(b.at) do if not ok[k] then b.hung[k] = true end end
	b.n = M.count(list)
	b.eff = M.effect(b.n)
	return b
end

--- Takes off about n blocks on the side (dx, dz) of the kart (nose = +z), and what is left without support.
-- Returns the list of { key, block id }.
function M.smash(b, n, dx, dz, rnd)
	local best = {}
	for _, q in ipairs(b.list) do
		local k = q[1]
		if b.at[k] then
			local x, y, z = frames.at(k)
			local s = (x - 5) / 4 * dx + (z - 7) / 6 * dz + y * 0.06 + rnd:next() * 0.55 - blocks.by_id[q[2]].hp * 0.09
			local i = #best + 1
			while i > 1 and best[i - 1].s < s do i = i - 1 end
			if i <= n then
				table.insert(best, i, { k = k, s = s })
				best[n + 1] = nil
			end
		end
	end
	local out = {}
	local function off(k) out[#out + 1] = { k, b.at[k] } b.at[k] = nil end
	for _, q in ipairs(best) do off(q.k) end
	if #out == 0 then return out end
	local ok = held(b.id, b.at, b.hung)
	for _, q in ipairs(b.list) do if b.at[q[1]] and not ok[q[1]] then off(q[1]) end end
	b.n = {}
	for _, id in pairs(b.at) do b.n[id] = (b.n[id] or 0) + 1 end
	b.eff, b.whole = M.effect(b.n), false
	return out
end

function M.restore(b)
	if b.whole then return false end
	b.at = {}
	for _, q in ipairs(b.list) do b.at[q[1]] = q[2] end
	b.n = M.count(b.list)
	b.eff, b.whole = M.effect(b.n), true
	return true
end

M.neighbour, M.SIDES = neighbour, SIDES
return M
