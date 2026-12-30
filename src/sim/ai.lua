-- Drivers without a player: the racing line, a personal lane, drifting in bends, hazards, boxes, items.
local T = require("src.sim.track")

local M = {}
local abs, max, min, atan2, pi, sin, cos = math.abs, math.max, math.min, math.atan2, math.pi, math.sin, math.cos
local function clamp(v, a, b) return v < a and a or v > b and b or v end
local function wrap(a) return (a + pi) % (2 * pi) - pi end

--- Mean curvature between two distances ahead.
local function bend(r, s, d0, d1)
	local c, n = 0, 0
	for d = d0, d1, 4 do
		c = c + r.curv[(T.locate(r, s + d))]
		n = n + 1
	end
	return c / n
end

local function branch_ahead(t, k)
	for q, b in ipairs(t.branches) do
		local d = (b.from - k.s) % t.length
		if d < 30 or d > t.length - 14 then return b, d end
	end
end

local function rubber(race, k)
	local gap -- > 0: ahead of the player, of the nearest one when there are two
	for _, q in ipairs(race.humans) do
		if q == k then return 1 end
		local d = k.dist - q.dist
		if not q.out and (not gap or abs(d) < abs(gap)) then gap = d end
	end
	if not gap then return 1 end
	local lv = race.level
	local base = 0.905 + 0.085 * lv + (k.skill - 0.5) * 0.055
	if gap > 0 then return base - min(gap / 90, 1) * (0.10 - 0.045 * lv) end
	return base + min(-gap / 140, 1) * (0.065 + 0.02 * lv)
end

local function decide_item(race, k, dt)
	local id = k.item
	if not id then k.wait = nil return false end
	k.wait = k.wait or race.rnd:range(0.6, 2.6) * (1.3 - k.skill * 0.6)
	k.wait = k.wait - dt
	if k.wait > 0 or k.stun > 0 or not k.ground then return false end
	local r = race.track.roads[k.road]
	local straight = abs(bend(r, k.s, 6, 34)) < 1 / 90
	local ahead, behind = 1e9, 1e9
	for _, q in ipairs(race.karts) do
		if q ~= k and not q.out then
			local d = q.dist - k.dist
			if d > 0 then ahead = min(ahead, d) else behind = min(behind, -d) end
		end
	end
	local late = k.wait < -7
	if id == "nitro" or id == "nitro3" then return straight or late
	elseif id == "slime" then return behind < 22 or late
	elseif id == "coconut" then return (ahead < 45 and straight) or late
	elseif id == "bomb" then return (ahead > 12 and ahead < 48) or late
	elseif id == "bubble" then return true
	elseif id == "special" then
		local d = k.driver
		if d == "penguin" or d == "frog" then return ahead < 11 or behind < 9 or late end
		if d == "shark" or d == "sheep" then return ahead < 40 or late end
		if d == "ghost" then return ahead < 16 or behind < 5 or late end
		if d == "mummy" then return (ahead > 10 and ahead < 60 and straight) or late end
		return straight or late
	end
	return true
end

function M.think(race, k, dt)
	local t, inp = race.track, k.inp
	local r = t.roads[k.road]
	k.rub = k.human and 1 or rubber(race, k)
	inp.gas, inp.brake, inp.back, inp.front = true, false, false, false
	local v = max(k.v, 6)
	local look = 6 + v * 0.40
	local s2 = k.s + look
	-- the personal lane slowly wanders
	k.lane_t = (k.lane_t or 0) - dt
	if k.lane_t <= 0 then
		k.lane_t = race.rnd:range(1.5, 4)
		k.lane = race.rnd:range(-1, 1) * (2.6 - k.skill * 1.2)
	end
	local a = T.locate(r, s2)
	local lo, hi = -r.wl[a], r.wr[a]
	local tu = r.line[a] * (0.55 + 0.35 * k.skill) + k.lane
	-- the shortcut
	if k.road == 1 and #t.branches > 0 then
		local b, d = branch_ahead(t, k)
		if b then
			if k.way ~= b then k.way = b k.short = race.rnd:chance(b.ai or 0.4) and k.v > k.ph.vmax * 0.6 end
			if k.short then
				local q = t.roads[b.road]
				local ds = look - (d < 60 and d or d - t.length)
				if ds > 0 then
					local x, _, z = t:point(b.road, min(ds + 3, q.length), 0)
					local err = wrap(atan2(x - k.x, z - k.z) - k.yaw)
					inp.drift = false
					inp.steer = clamp(-err * 3.0, -1, 1)
					inp.item = false
					return
				end
				tu = b.side * (r.wr[a] - 2)
			end
		else k.way = nil end
	end
	if k.road == 1 and not k.human then
		-- boxes when empty-handed, coins when there is nothing better
		if not k.item and k.roll <= 0 then
			local best, bd
			for _, e in ipairs(race.boxes) do
				if e.off <= 0 and e.road == k.road then
					local d = e.s - k.s
					if d > 6 and d < 42 then
						local c = abs(e.u - k.u) + ((e.u * 7 + k.n * 3) % 3)
						if not bd or c < bd then best, bd = e, c end
					end
				end
			end
			if best then tu = best.u end
		end
	end
	-- things to go around
	if k.star <= 0 and k.rocket <= 0 and k.ghost <= 0 then
		local function avoid(e, rad)
			if e.road == k.road and not e.dead then
				local d = e.s - k.s
				if d > 0 and d < 24 + v * 0.3 and (k.human or (e.id or 1) % 7 < 3 + k.skill * 4) then
					local w = rad + 1.4
					local lane = k.u + (tu - k.u) * min(1, d / look)
					if abs(lane - e.u) < w then
						tu = e.u + (lane >= e.u and w + 0.6 or -w - 0.6)
						if tu > hi - 0.5 then tu = e.u - w - 0.6 elseif tu < lo + 0.5 then tu = e.u + w + 0.6 end
					end
				end
			end
		end
		for _, e in ipairs(race.ents) do if (e.kind == "slime" or e.kind == "fire") and e.owner ~= k then avoid(e, e.r) end end
		for _, e in ipairs(race.movers) do avoid(e, e.r) end
	end
	tu = clamp(tu, lo + 1.2, hi - 1.2)
	local s3 = r.closed and s2 or min(s2, r.length)
	local x, _, z = t:point(k.road, s3, tu)
	if not r.closed and s2 > r.length then
		-- the end of a side road: aim along the main one
		x, _, z = t:point(1, t:progress(k.road, r.length) + s2 - r.length, clamp(tu, -3, 3))
	end
	local err = wrap(atan2(x - k.x, z - k.z) - k.yaw)
	local need = err * v / look * 2.1 -- yaw rate that brings it to the point
	local steer = clamp(-need / k.ph.turn, -1, 1)
	local c = bend(r, k.s, 5, 26)
	local ahead = bend(r, k.s, 14, 40)
	local tight = abs(c) * v
	if k.drift ~= 0 then
		local d = k.drift
		steer = clamp((-need * d / k.ph.turn - 0.92) / 0.60, -1, 1) * d
		local want = -need * d / k.ph.turn
		local leave
		if k.tier > 0 then leave = want < 0.12 or (tight < 0.32 and abs(ahead) * v < 0.35)
		else leave = want < -0.42 or (tight < 0.20 and abs(ahead) * v < 0.24) end -- no sparks yet: hold on
		inp.drift = not leave
	else
		local curve = tight > 0.40 and abs(ahead) * v > 0.34 and c * need > 0 and abs(steer) > 0.27
		k.dwait = max(0, (k.dwait or 0) - dt)
		-- the button is held through the hop: the drift begins one step after the landing
		if inp.drift and not k.hop and k.dwait < 0.35 then inp.drift = false
		elseif curve and k.ground and not k.off and k.dwait <= 0 and k.v > k.ph.vmax * 0.6 and k.rocket <= 0 then
			if race.rnd:chance(0.10 + 0.85 * k.skill) then inp.drift = true k.dwait = 1.1 else k.dwait = 1.4 end
		end
	end
	-- tricks on the ramps
	if k.ramp and k.ramp.kind and k.drift == 0 and k.v > 12 then
		if k.tramp ~= k.ramp then k.tramp = k.ramp k.wants = race.rnd:chance(0.25 + 0.6 * k.skill) end
		if k.wants and k.s > k.ramp.s1 - 3.5 then inp.drift = true end
	else k.tramp = nil end
	-- too fast for the bend without a drift
	if tight > 1.55 and k.drift == 0 and k.v > k.ph.vmax * 0.7 and abs(err) > 0.55 then inp.gas = false end
	inp.steer = steer
	if not k.finished and not k.human then inp.item = decide_item(race, k, dt) and not k.pitem else inp.item = false end
	if k.human and k.rocket > 0 then inp.drift = false end
end

--- Soft help for the player: pulls away from the edge of the road, never fights a drift in the right direction.
function M.assist(race, k)
	local r = race.track.roads[k.road]
	local inp = k.inp
	if k.v < 8 or not k.ground then return end
	local a = T.locate(r, k.s + k.v * 0.55)
	local rel = wrap(k.yaw - r.yaw[a])
	local fu = k.u - sin(rel) * k.v * 0.55
	local lo, hi = -r.wl[a] + 1.0, r.wr[a] - 1.0
	local help = 0
	if fu > hi then help = -clamp((fu - hi) / 4, 0, 1) elseif fu < lo then help = clamp((lo - fu) / 4, 0, 1) end
	if help ~= 0 then
		local w = k.assist * abs(help)
		inp.steer = clamp(inp.steer * (1 - w * 0.75) + help * k.assist, -1, 1)
	end
end

return M
