-- The workshop: the player puts blocks on the frame with a finger. Keeps the blueprint, the history and the chosen block.
-- The page draws the panels (src/ui/menus.lua), the stage shows the kart and finds the cell under the finger (src/game/stage.lua).
local frames = require("src.data.frames_db")
local blocks = require("src.data.blocks_db")
local B = require("src.sim.build")
local P = require("src.meta.profile")
local M = { block = "panel", tool = "put", mirror = true }
local floor = math.floor

function M.open(kart)
	M.kart = kart
	M.at, M.n, M.total = {}, {}, 0
	for _, q in ipairs(P.blueprint(kart)) do M.at[q[1]] = q[2] end
	M.back = {}
	M.count()
end

function M.count()
	M.n, M.total = {}, 0
	for _, id in pairs(M.at) do M.n[id] = (M.n[id] or 0) + 1 M.total = M.total + 1 end
	M.effect = B.effect(M.n)
	M.more = B.more(M.kart, M.effect)
end

function M.list()
	local out = {}
	for k, id in pairs(M.at) do out[#out + 1] = { k, id } end
	table.sort(out, function(a, b) return a[1] < b[1] end)
	return out
end
function M.save() P.set_blueprint(M.kart, M.list()) end
function M.left(id) return P.block_count(id) - (M.n[id] or 0) end

local function twin(k)
	local x, y, z = frames.at(k)
	return frames.key(10 - x, y, z)
end

local function remember()
	local copy = {}
	for k, v in pairs(M.at) do copy[k] = v end
	M.back[#M.back + 1] = copy
	if #M.back > 60 then table.remove(M.back, 1) end
end

--- A finger on the kart: hit = the cell that was touched, side = the free cell in front of it (or nil).
-- Returns "put", "erase" with the cells, or nil and the reason: fixed, busy, none, limit.
function M.tap(hit, side, erase)
	if erase or M.tool == "erase" then
		if not hit or not M.at[hit] then return nil, "fixed" end
		remember()
		local cells = { { hit, M.at[hit] } }
		M.at[hit] = nil
		local t = twin(hit)
		if M.mirror and M.at[t] then cells[2] = { t, M.at[t] } M.at[t] = nil end
		M.count()
		return "erase", cells
	end
	if not side or not B.free(M.kart, side) or M.at[side] then return nil, "busy" end
	local cells = { { side, M.block } }
	local t = twin(side)
	if M.mirror and t ~= side and B.free(M.kart, t) and not M.at[t] then cells[2] = { t, M.block } end
	local left = M.left(M.block)
	if left < 1 then return nil, "none" end
	if left < #cells then cells[2] = nil end
	if M.total + #cells > blocks.limit then return nil, "limit" end
	remember()
	for _, q in ipairs(cells) do M.at[q[1]] = q[2] end
	M.count()
	return "put", cells
end

function M.undo()
	local a = table.remove(M.back)
	if not a then return false end
	M.at = a
	M.count()
	return true
end
--- The blueprint from the factory, without the blocks that the player does not have (they can be on sale only).
function M.stock()
	remember()
	M.at = {}
	for _, q in ipairs(B.afford(B.stock(M.kart), P.data.blocks)) do M.at[q[1]] = q[2] end
	M.count()
end
function M.clear() remember() M.at = {} M.count() end

--- First cell on a ray, in the metres of the kart: origin and direction. Returns the cell, the free cell in front of it.
-- The wheels and the driver are solid; next to the driver nothing can stand.
function M.ray(ox, oy, oz, dx, dy, dz)
	local f = frames.list[M.kart]
	local C = frames.CELL
	-- in cells: cell (x, y, z) takes x-1 .. x
	local p = { ox / C + 4.5, (oy - frames.LIFT) / C, oz / C + 6.5 }
	local d = { dx, dy, dz }
	local N = { frames.X, frames.Y, frames.Z }
	local t0, t1, axis = 0, 1e9, 1
	for i = 1, 3 do
		if math.abs(d[i]) < 1e-9 then
			if p[i] < 0 or p[i] > N[i] then return nil end
		else
			local a, b = -p[i] / d[i], (N[i] - p[i]) / d[i]
			if a > b then a, b = b, a end
			if a > t0 then t0, axis = a, i end
			if b < t1 then t1 = b end
		end
	end
	if t0 >= t1 then return nil end
	local c, step, tmax, tdel = {}, {}, {}, {}
	for i = 1, 3 do
		local v = p[i] + d[i] * (t0 + 1e-6)
		c[i] = math.max(0, math.min(N[i] - 1, floor(v)))
		step[i] = d[i] > 0 and 1 or -1
		tdel[i] = math.abs(d[i]) < 1e-9 and 1e9 or 1 / math.abs(d[i])
		tmax[i] = math.abs(d[i]) < 1e-9 and 1e9 or ((d[i] > 0 and c[i] + 1 or c[i]) - p[i]) / d[i]
	end
	local prev
	for _ = 1, 40 do
		local k = frames.key(c[1] + 1, c[2] + 1, c[3] + 1)
		if M.at[k] or f.fixed[k] then return k, prev end
		if f.empty[k] then
			local x = c[1] + 1
			if x >= 4 and x <= 6 and c[3] + 1 >= 5 and c[3] + 1 <= 8 then return nil end -- the driver
			return k, prev
		end
		prev = k
		local i = tmax[1] < tmax[2] and (tmax[1] < tmax[3] and 1 or 3) or (tmax[2] < tmax[3] and 2 or 3)
		c[i] = c[i] + step[i]
		if c[i] < 0 or c[i] >= N[i] then return nil end
		tmax[i] = tmax[i] + tdel[i]
	end
end

return M
