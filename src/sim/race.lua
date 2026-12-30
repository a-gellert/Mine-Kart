-- One race: karts, items on the road, standings. Fixed step, no engine calls: the same code runs in tests.
-- The view reads the state and takes the events: race:drain() -> { { id = "boost", k = kart, ... }, ... }
local T = require("src.sim.track")
local rng = require("src.sim.rng")
local karts_db = require("src.data.karts_db")
local items = require("src.sim.items")
local ai = require("src.sim.ai")
local B = require("src.sim.build")

local M = {}
M.__index = M
M.DT = 1 / 60
local DT = M.DT
local sin, cos, abs, max, min, floor, sqrt, exp, atan2, pi = math.sin, math.cos, math.abs, math.max, math.min, math.floor, math.sqrt, math.exp, math.atan2, math.pi
local GRAVITY, GLIDE = 26, 6.5
local RADIUS = 0.95
local TIERS = { 0.72, 1.65, 2.80 }
local TIER_BOOST = { 0.65, 1.15, 1.9 }
local LOSS = { flip = 7, spin = 4, freeze = 2 } -- blocks that fall off after a hit
M.TIERS = TIERS
M.COUNT = 3.6 -- seconds before GO

local function clamp(v, a, b) return v < a and a or v > b and b or v end
local function wrap(a) return (a + pi) % (2 * pi) - pi end
M.wrap = wrap

--- opt: track (sim.track), racers = { { driver, kart, levels, build, human, skill, assist } }, laps, base (m/s), seed, items (false = none), level 0..1,
-- knock = { first, every } (seconds): no laps, the last one is out every time the clock runs down, the one who is left wins.
-- There may be several humans: race.humans, race.me is the first of them.
function M.new(opt)
	local t = opt.track
	local self = setmetatable({
		track = t, laps = opt.laps or 3, base = opt.base or 29, rnd = rng.new(opt.seed or 1), level = opt.level or 0.5,
		brnd = rng.new((opt.seed or 1) + 77), time = 0, count = M.COUNT, phase = "count", karts = {}, order = {}, ents = {}, ev = {}, tick = 0, finished = 0, no_items = opt.items == false, kind = opt.kind, humans = {},
	}, M)
	if opt.knock then self.knock = { t = opt.knock.first, every = opt.knock.every, first = opt.knock.first } self.laps = 999 end
	self.alive = #opt.racers
	local L = t.length
	for n, r in ipairs(opt.racers) do
		local row = n - 1
		local s = L - 5.5 - row * 3.6
		local hw = t.main.wl[t.main.n] * 0.46
		local u = (row % 2 == 0) and -hw or hw
		local x, y, z, yaw, i = t:point(1, s, u)
		local k = {
			n = n, driver = r.driver, kart = r.kart, human = r.human, skill = r.skill or 0.5, assist = r.assist or 0, name = r.name,
			levels = r.levels or {}, b = B.new(r.kart, r.build and B.decode(r.kart, r.build) or B.stock(r.kart)),
			road = 1, i = i, s = s, u = u, x = x, y = y, z = z, yaw = yaw, ox = x, oy = y, oz = z, oyaw = yaw,
			v = 0, vy = 0, px = 0, pz = 0, gv = 0, ground = true, air = 0, st = 0, slip = 0, oslip = 0,
			lap = -1, prog = s, dist = s - L, place = n, coins = 0, best = nil, laps = {}, lap_t = 0,
			drift = 0, charge = 0, tier = 0, boost = 0, bpow = 1.3, stun = 0, inv = 0, shield = 0, star = 0, storm = 0, emp = 0, rocket = 0,
			ghost = 0, flat = 0, tied = 0, gun = 3, magnet = 0, resp = 0, draft = 0, roll = 0, rub = 1, stuck = 0, fire = 0, wrong = 0,
			inp = { steer = 0, gas = false, brake = false, drift = false, item = false, back = false },
			stat = { hits = 0, taken = 0, drifts = 0, boosts = 0, tricks = 0, coins = 0, items = 0, falls = 0, top = 0 },
		}
		self:refit(k)
		self.karts[n] = k
		self.order[n] = k
		if k.human then self.humans[#self.humans + 1] = k self.me = self.me or k end
	end
	self.seed = opt.seed
	items.setup(self)
	items.loot(self, 4)
	return self
end

function M:emit(id, k, a, b, c)
	self.ev[#self.ev + 1] = { id = id, k = k, a = a, b = b, c = c }
end

function M:drain()
	local e = self.ev
	self.ev = {}
	return e
end

-- ------------------------------------------------------------------- blocks
--- The numbers of a kart follow the blocks that are still on it.
function M:refit(k)
	local e = k.b.eff
	local ph = karts_db.physics(k.kart, k.levels, self.base, B.more(k.kart, e))
	ph.armor, ph.bounce, ph.ram, ph.magnet, ph.glide = e.armor, e.bounce, e.ram, e.magnet, e.glide
	ph.spring, ph.prop, ph.spikes, ph.cannon = e.spring, e.prop, e.spikes, e.cannon
	k.ph = ph
end

--- About n blocks fall off on the side where (wx, wz), a direction in the world, points to.
function M:smash(k, n, wx, wz)
	local c, s = cos(k.yaw), sin(k.yaw)
	local d = max(0.01, sqrt(wx * wx + wz * wz))
	local list = B.smash(k.b, n, (wx * c - wz * s) / d, (wx * s + wz * c) / d, self.brnd)
	if #list == 0 then return end
	self:refit(k)
	k.stat.lost = (k.stat.lost or 0) + #list
	self:emit("break", k, list)
	for _, q in ipairs(list) do
		if q[2] == "dynamite" then items.explode(self, k.x, k.y, k.z, 6.5, k) break end
	end
end

function M:rebuild(k)
	if B.restore(k.b) then self:refit(k) self:emit("rebuild", k) end
end

-- ------------------------------------------------------------------- what happens to a kart
function M:give_boost(k, time, pow, kind)
	k.boost = max(k.boost, time)
	k.bpow = pow or 1.30
	k.bkind = kind or "pad"
	k.v = max(k.v, k.ph.vmax * 0.92)
	k.stat.boosts = k.stat.boosts + 1
	self:emit("boost", k, kind, time)
end

local function stop_drift(k)
	k.drift, k.charge, k.tier = 0, 0, 0
end

--- kind: spin, flip, freeze. Returns true when it worked.
function M:hit(k, kind, by, src)
	if k.resp > 0 or k.star > 0 or k.rocket > 0 or k.ghost > 0 then return false end
	if k.shield > 0 then
		k.shield = 0
		k.inv = max(k.inv, 0.7)
		self:emit("pop", k, by)
		return false
	end
	if k.inv > 0 or k.stun > 0 then return false end
	stop_drift(k)
	k.boost, k.glide, k.trick, k.hook = 0, nil, nil, nil
	k.stunkind = kind
	if kind == "spin" then k.stun = 0.95 k.v = k.v * 0.55
	elseif kind == "flip" then
		k.stun = 1.30
		k.v = k.v * 0.25
		k.vy, k.ground = 8.5, false
	else k.stun = 1.7 k.v = k.v * 0.5 end
	k.stun = k.stun * (1.12 - 0.30 * k.ph.armor)
	k.stun0 = k.stun
	k.inv = k.stun + (k.human and 2.2 or 1.3)
	local lost = min(3, k.coins)
	k.coins = k.coins - lost
	k.stat.taken = k.stat.taken + 1
	if by and by ~= k then by.stat.hits = by.stat.hits + 1 end
	self:emit("hit", k, kind, by, src)
	local a = self.brnd:next() * 2 * pi
	if by and by ~= k and (src == "ram" or src == "shock") then self:smash(k, LOSS[kind], by.x - k.x, by.z - k.z) else self:smash(k, LOSS[kind], sin(a), cos(a)) end
	if lost > 0 then self:emit("lose_coins", k, lost) end
	return true
end

function M:fall(k, splash)
	if k.resp > 0 then return end
	stop_drift(k)
	k.resp = 1.0 + 0.75 * (1 - 0.7 * k.ph.prop) -- propellers bring it back sooner and nothing is lost on the way
	k.stun, k.boost, k.star, k.rocket, k.ghost, k.glide, k.trick, k.hook = 0, 0, 0, 0, 0, nil, nil, nil
	if k.ph.prop < 0.25 then k.coins = max(0, k.coins - 2) end
	k.stat.falls = k.stat.falls + 1
	self:emit("fall", k, splash)
end

function M:put_back(k)
	local t = self.track
	local s = t:safe(k.road, k.s)
	local x, y, z, yaw, i = t:point(k.road, s, 0)
	k.x, k.y, k.z, k.yaw, k.i, k.s, k.u = x, y + 3.4, z, yaw, i, s, 0
	k.ox, k.oy, k.oz, k.oyaw = k.x, k.y, k.z, k.yaw
	k.v, k.vy, k.px, k.pz, k.gv, k.slip, k.ground = 0, 0, 0, 0, 0, 0, false
	self:emit("respawn", k)
end

-- ------------------------------------------------------------------- movement
local function try_road(self, k, road)
	local t = self.track
	local r = t.roads[road]
	local i
	if road == 1 then
		i = T.locate(r, t:progress(k.road, k.s))
	else
		local b = t.branches[road - 1]
		local span = (b.to - b.from) % t.length
		local d = (k.s - b.from) % t.length
		if d > span + 8 and d < t.length - 8 then return false end
		if d > span + 8 then d = 0 end
		i = T.locate(r, clamp(d / span, 0, 1) * r.length)
	end
	local a, b, f, s, u = T.project(r, i, k.x, k.z)
	local lo, hi = T.limits(r, a)
	if u < lo or u > hi then return false end
	if not r.closed and (s <= 0.01 or s >= r.length - 0.01) then return false end
	local y = t:height(road, a, b, f, s, u)
	if abs(y - k.y) > 3.2 then return false end
	k.road, k.i, k.s, k.u = road, a, s, u
	return true, a, b, f, s, u
end

local function drive(self, k)
	local ph, inp = k.ph, k.inp
	local steer = clamp(inp.steer, -1, 1)
	local free = k.stun <= 0
	if not free then steer = 0 end
	k.st = k.st + (steer - k.st) * min(1, DT * (abs(steer) < abs(k.st) and 14 or 9))
	steer = k.st

	-- top speed right now
	local r = self.track.roads[k.road]
	local off = k.ground and (k.u < -r.wl[k.i] or k.u > r.wr[k.i])
	k.off = off
	local mult = 1 + k.coins * 0.004
	if off and k.boost <= 0 and k.star <= 0 and k.rocket <= 0 and k.ghost <= 0 then mult = mult * ph.grass end
	if k.storm > 0 then mult = mult * 0.74 end
	if k.emp > 0 then mult = mult * 0.72 end
	if k.magnet > 0 then mult = mult * 1.06 end
	if k.ghost > 0 then mult = mult * 1.10 end
	if k.flat > 0 then mult = mult * 0.84 end
	if k.tied > 0 then mult = mult * 0.74 end
	if k.boost > 0 then mult = mult * k.bpow end
	if k.rocket > 0 then mult = max(mult, 1) * (k.rpow or 1.42) end
	local top = ph.vmax * mult * k.rub
	k.top = top
	if free then
		if inp.brake and not (k.rocket > 0) then
			k.v = k.v > 0 and max(0, k.v - 30 * DT) or max(-8, k.v - 12 * DT)
		elseif inp.gas or k.boost > 0 or k.rocket > 0 then
			if k.v < top then
				local a = (k.boost > 0 or k.rocket > 0) and 46 or ph.accel * (1.12 - 0.95 * (max(k.v, 0) / top) ^ 2)
				if k.v < 0 then a = 30 end
				k.v = min(top, k.v + a * DT)
			else
				k.v = max(top, k.v - (off and 30 or 11) * DT)
			end
		else
			k.v = k.v > 0 and max(0, k.v - 9 * DT) or min(0, k.v + 14 * DT)
		end
	elseif k.ground then
		k.v = k.v * exp(-(k.stunkind == "freeze" and 1.2 or 1.6) * DT)
	end

	-- hop and drift
	local pressed = inp.drift and not k.pdrift
	k.pdrift = inp.drift
	if free and pressed then
		if k.ground and k.rocket <= 0 then
			if k.ramp then k.trickask = 0.3
			else
				k.ground, k.vy, k.hop = false, 3.5 * (1 + 0.9 * ph.spring), true -- springs jump over slime and fire
				self:emit("hop", k)
			end
		else k.trickask = 0.3 end
	end
	if k.trickask then
		k.trickask = k.trickask - DT
		if k.trickask <= 0 then k.trickask = nil
		elseif not k.ground and not k.hop and not k.trick and k.air < 0.45 and k.resp <= 0 then
			k.trick, k.trickask = true, nil
			k.stat.tricks = k.stat.tricks + 1
			self:emit("trick", k)
		end
	end
	if k.drift == 0 and free and inp.drift and k.ground and not k.off and k.v > ph.vmax * 0.42 and abs(steer) > 0.22 and k.rocket <= 0 then
		k.drift = steer > 0 and 1 or -1
		k.charge, k.tier = 0, 0
		self:emit("drift", k)
	end
	if ph.prop > 0 and free and not k.ground and not k.hop then k.v = max(k.v, min(k.v + 16 * ph.prop * DT, top * 1.2)) end
	local turn = 0
	if k.drift ~= 0 then
		local into = steer * k.drift
		turn = -k.drift * ph.turn * (0.92 + 0.60 * into)
		k.slip = k.slip + (k.drift * (0.40 + 0.17 * into) - k.slip) * min(1, DT * 9)
		if k.ground then
			k.charge = k.charge + DT * ph.charge * (0.72 + 0.48 * max(0, into))
			local q = k.charge >= TIERS[3] and 3 or k.charge >= TIERS[2] and 2 or k.charge >= TIERS[1] and 1 or 0
			if q > k.tier then
				k.tier = q
				self:emit("spark", k, q)
			end
		end
		if not inp.drift or not free or k.v < ph.vmax * 0.36 then
			local q = k.tier
			stop_drift(k)
			if q > 0 and free then
				k.stat.drifts = k.stat.drifts + 1
				if q == 3 then k.stat.pink = (k.stat.pink or 0) + 1 end
				self:give_boost(k, TIER_BOOST[q] * ph.boost, 1.24 + q * 0.03, "drift" .. q)
			end
		end
	else
		local q = clamp(k.v / 8, -1, 1)
		turn = -ph.turn * steer * q * (1.06 - 0.16 * min(1, abs(k.v) / ph.vmax))
		k.slip = k.slip + (steer * 0.10 * max(0, q) - k.slip) * min(1, DT * 8)
	end
	if not k.ground then turn = turn * (k.glide and 0.62 or k.hop and 0.9 or 0.35) end
	k.yaw = wrap(k.yaw + turn * DT)
end

local function wall(self, k, r, a, b, f, lim, side)
	-- side: +1 the right wall, -1 the left one
	local fx, fz = T.at(r.fx, a, b, f), T.at(r.fz, a, b, f)
	local rx, rz = -fz, fx
	local over = k.u - lim
	k.x, k.z = k.x - rx * over, k.z - rz * over
	k.u = lim
	local vx, vz = sin(k.yaw) * k.v + k.px, cos(k.yaw) * k.v + k.pz
	local out = (vx * rx + vz * rz) * side
	if out <= 0 then return end
	local along = vx * fx + vz * fz
	local dir = along >= 0 and 1 or -1
	local ty = atan2(fx * dir - rx * side * 0.05, fz * dir - rz * side * 0.05)
	k.v = (k.v >= 0 and 1 or -1) * abs(along) * (1 - min(0.32, out * 0.016))
	if k.v < 0 then ty = ty + pi end
	k.yaw = wrap(ty)
	local push = min(5.5, 0.8 + out * 0.30)
	k.px, k.pz = -rx * side * push, -rz * side * push
	if out > 3.5 and self.time - (k.bumped or -9) > 0.25 then
		k.bumped = self.time
		self:emit("bump", k, out, side)
	end
	if out > 9 then
		stop_drift(k)
		if self.time - (k.dented or -9) > 1 then k.dented = self.time self:smash(k, 1, rx * side, rz * side) end
	end
end

local function move(self, k)
	local t = self.track
	local vx, vz = sin(k.yaw) * k.v + k.px, cos(k.yaw) * k.v + k.pz
	k.x, k.z = k.x + vx * DT, k.z + vz * DT
	local decay = exp(-3.4 * DT)
	k.px, k.pz = k.px * decay, k.pz * decay
	local r = t.roads[k.road]
	local a, b, f, s, u = T.project(r, k.i, k.x, k.z)
	k.i, k.s, k.u = a, s, u
	if k.road ~= 1 and (s >= r.length - 1.5 or s <= 0.5) then
		local ok, a2, b2, f2, s2, u2 = try_road(self, k, 1)
		if ok then r = t.main a, b, f, s, u = a2, b2, f2, s2, u2 end
	end
	local lo, hi, el, er = T.limits(r, a)
	lo, hi = lo + RADIUS * 0.8, hi - RADIUS * 0.8
	local nofloor = false
	if u < lo or u > hi then
		local ok, a2, b2, f2, s2, u2
		if k.road == 1 then
			for q = 1, #t.branches do
				ok, a2, b2, f2, s2, u2 = try_road(self, k, q + 1)
				if ok then break end
			end
		else ok, a2, b2, f2, s2, u2 = try_road(self, k, 1) end
		if ok then
			r = t.roads[k.road]
			a, b, f, s, u = a2, b2, f2, s2, u2
		elseif u < lo then
			if el == 1 then wall(self, k, r, a, b, f, lo, -1) u = lo elseif u < lo - 1.2 then nofloor = true end
		else
			if er == 1 then wall(self, k, r, a, b, f, hi, 1) u = hi elseif u > hi + 1.2 then nofloor = true end
		end
	end
	local h, ramp = t:height(k.road, a, b, f, s, u)
	if (f < 0.5 and r.gap[a] or r.gap[b]) == 1 then nofloor = true end
	if k.ground then
		if nofloor then
			k.ground, k.air, k.hop = false, 0, nil
			if k.ramp then
				k.vy = max(k.gv, k.ramp.kind == 2 and 12.5 or 6.4)
				if k.ramp.kind == 2 then k.glide = true end
				self:emit("jump", k, k.ramp.kind)
			else k.vy = min(k.gv, 0) end
			k.ramp = nil
		else
			local lift = h - k.y
			if (k.ramp and k.ramp ~= ramp and k.v > 7) or (k.gv > 2.6 and lift < k.gv * DT - 0.5 * GRAVITY * DT * DT - 0.03) or lift < -0.55 then
				k.ground, k.air, k.hop = false, 0, nil
				local q = k.ramp
				k.vy = clamp(k.gv, -2, 13)
				if q then
					k.vy = max(k.vy, q.kind == 2 and 12.5 or 6.4)
					if q.kind == 2 then k.glide = true end
					self:emit("jump", k, q.kind)
				end
				k.y = k.y + k.vy * DT
			else
				k.gv = k.gv + (lift / DT - k.gv) * 0.4
				k.y = h
			end
			k.ramp = ramp
		end
	else
		k.air = k.air + DT
		local g = GRAVITY
		if k.glide and k.vy < 3 then g = GLIDE * (1 - 0.25 * k.ph.glide) end
		k.vy = k.vy - g * DT
		if k.glide then k.vy = max(k.vy, -5.5) end
		k.y = k.y + k.vy * DT
		if not nofloor and k.y <= h then
			if k.y < h - 1.8 then self:fall(k, false)
			else
				k.y, k.ground = h, true
				local hard = -k.vy
				k.gv = 0
				local hop = k.hop
				k.hop, k.glide, k.ramp = nil, nil, ramp
				if not hop then self:emit("land", k, hard) end
				if k.trick then
					k.trick = nil
					self:give_boost(k, 0.85 * k.ph.boost * (1 + 0.8 * k.ph.spring), 1.27, "trick")
				end
				if k.frog then k.frog = nil items.shock(self, k) end
			end
			k.air = 0
		elseif nofloor and (k.y < h - 7 or (t.water and k.y < t.water - 0.5)) then
			self:fall(k, t.water and k.y < t.water + 2)
		end
	end
	k.nofloor = nofloor
end

-- ------------------------------------------------------------------- one kart
local function drop_timer(k, f)
	if k[f] > 0 then k[f] = max(0, k[f] - DT) return k[f] == 0 end
end

local function track_progress(self, k)
	local t = self.track
	local L = t.length
	local p = t:progress(k.road, k.s)
	local d = p - k.prog
	if d < -L * 0.5 then
		k.lap = k.lap + 1
		if k.lap >= 1 and not k.finished and k.lap > (k.top_lap or 0) then
			k.top_lap = k.lap
			local lt = self.time - k.lap_t
			k.lap_t = self.time
			k.laps[k.lap] = lt
			if not k.best or lt < k.best then k.best = lt end
			if k.lap >= self.laps then
				self.finished = self.finished + 1
				k.finished = self.time
				k.place = self.finished
				self:emit("finish", k, k.place)
			else self:emit("lap", k, k.lap + 1, lt) end
			self:rebuild(k)
		end
	elseif d > L * 0.5 then k.lap = k.lap - 1 end
	k.prog = p
	k.dist = k.lap * L + p
	-- the wrong way
	local r = t.roads[k.road]
	local c = sin(k.yaw) * r.fx[k.i] + cos(k.yaw) * r.fz[k.i]
	k.wrong = (c < -0.35 and k.v > 3) and k.wrong + DT or 0
end

local function step_kart(self, k)
	if k.out then
		k.ox, k.oy, k.oz, k.oyaw, k.oslip = k.x, k.y, k.z, k.yaw, k.slip
		if not k.ground then
			local _, y = self.track:point(k.road, k.s, k.u)
			k.vy = k.vy - GRAVITY * DT
			k.y = k.y + k.vy * DT
			if k.y <= y then k.y, k.ground = y, true end
		end
		return
	end
	k.ox, k.oy, k.oz, k.oyaw, k.oslip = k.x, k.y, k.z, k.yaw, k.slip
	if k.resp > 0 then
		local was = k.resp
		k.resp = k.resp - DT * (was > 1.0 and 1 or 1 + 0.8 * k.ph.prop)
		if was > 1.0 and k.resp <= 1.0 then self:put_back(k)
		elseif k.resp > 1.0 then
			k.vy = max(-18, k.vy - GRAVITY * DT)
			k.y = k.y + k.vy * DT * 0.6
			k.x, k.z = k.x + sin(k.yaw) * k.v * DT * 0.3, k.z + cos(k.yaw) * k.v * DT * 0.3
		elseif k.resp <= 0 then
			k.resp = 0
			k.inv = 1.4
			k.vy, k.ground = 0, false
		end
		return
	end
	if drop_timer(k, "boost") then self:emit("boost_end", k) end
	drop_timer(k, "stun")
	drop_timer(k, "inv")
	if drop_timer(k, "shield") then self:emit("shield_end", k) end
	if drop_timer(k, "star") then self:emit("star_end", k) end
	drop_timer(k, "storm")
	drop_timer(k, "emp")
	drop_timer(k, "magnet")
	drop_timer(k, "flat")
	drop_timer(k, "tied")
	if drop_timer(k, "ghost") then self:emit("ghost_end", k) k.inv = max(k.inv, 0.5) end
	if k.hook then -- the mummy: a bandage between two karts pulls one and holds the other
		local q = k.hook
		k.hook_t = k.hook_t - DT
		if k.hook_t <= 0 or q.resp > 0 or q.finished or q.dist - k.dist < 3.5 then
			k.hook = nil
			self:emit("unhook", k, q)
			self:give_boost(k, 0.7, 1.26, "hook")
		else k.boost, k.bpow, q.tied = max(k.boost, 0.1), 1.5, max(q.tied, 0.15) end
	end
	if drop_timer(k, "rocket") then self:emit("rocket_end", k) k.boost, k.rpow, k.rkind = max(k.boost, 0.5), nil, nil end
	if not k.human or k.auto or k.rocket > 0 then ai.think(self, k, DT) elseif k.assist > 0 then ai.assist(self, k) end
	items.kart(self, k, DT)
	drive(self, k)
	move(self, k)
	track_progress(self, k)
	k.stat.top = max(k.stat.top, k.v)
	-- boost pads
	if k.ground then
		local list = self.track.pads[k.road]
		for q = 1, #list do
			local p = list[q]
			local d = k.s - p.s
			if d > -0.5 and d < p.L + 0.5 and abs(k.u - p.u) < p.w * 0.5 + 0.5 and (k.pad ~= p or self.time - k.padt > 1) then
				k.pad, k.padt = p, self.time
				self:give_boost(k, 0.95 * k.ph.boost, 1.32, "pad")
			end
		end
	end
	-- help for those who do not move
	if abs(k.v) < 2.5 and k.stun <= 0 and not k.human then
		k.stuck = k.stuck + DT
		if k.stuck > 2 then k.stuck = 0 self:fall(k, false) end
	else k.stuck = 0 end
end

local function collide(self)
	local K = self.karts
	for i = 1, #K - 1 do
		local a = K[i]
		if a.resp <= 0 then
			for j = i + 1, #K do
				local b = K[j]
				local dx, dz = b.x - a.x, b.z - a.z
				local d2 = dx * dx + dz * dz
				if b.resp <= 0 and d2 < 4 * RADIUS * RADIUS and abs(a.y - b.y) < 1.7 and (a.ghost > 0 or b.ghost > 0) then
					if a.ghost > 0 then items.scare(self, a, b) end
					if b.ghost > 0 then items.scare(self, b, a) end
				elseif b.resp <= 0 and d2 < 4 * RADIUS * RADIUS and abs(a.y - b.y) < 1.7 then
					local d = max(sqrt(d2), 0.05)
					local nx, nz = dx / d, dz / d
					local sa, sb = a.star > 0 or a.rocket > 0, b.star > 0 or b.rocket > 0
					if sa ~= sb then
						if sa then self:hit(b, "flip", a, "ram") else self:hit(a, "flip", b, "ram") end
					end
					local wa, wb = a.ph.weight * (sa and 6 or 1), b.ph.weight * (sb and 6 or 1)
					local ka, kb = wb / (wa + wb), wa / (wa + wb)
					local o = 2 * RADIUS - d
					a.x, a.z = a.x - nx * o * ka, a.z - nz * o * ka
					b.x, b.z = b.x + nx * o * kb, b.z + nz * o * kb
					local rel = (sin(a.yaw) * a.v + a.px - sin(b.yaw) * b.v - b.px) * nx + (cos(a.yaw) * a.v + a.pz - cos(b.yaw) * b.v - b.pz) * nz
					if rel > 0 then
						local p = min(9, 2.2 + rel * 0.75)
						local pa, pb = p * (1 + 0.8 * b.ph.bounce) * (1 - 0.4 * a.ph.bounce), p * (1 + 0.8 * a.ph.bounce) * (1 - 0.4 * b.ph.bounce) -- slime
						-- sideways: a push; from behind: the front one is pushed, the back one loses speed
						local fa = sin(a.yaw) * nx + cos(a.yaw) * nz
						local fb = sin(b.yaw) * nx + cos(b.yaw) * nz
						a.px, a.pz = a.px - nx * pa * ka * (1 - abs(fa) * 0.6), a.pz - nz * pa * ka * (1 - abs(fa) * 0.6)
						b.px, b.pz = b.px + nx * pb * kb * (1 - abs(fb) * 0.6), b.pz + nz * pb * kb * (1 - abs(fb) * 0.6)
						a.v = a.v - rel * fa * ka * 0.5
						b.v = b.v + rel * fb * kb * 0.5
						if self.time - (a.touched or -9) > 0.3 then
							a.touched = self.time
							self:emit("touch", a, rel, b)
							if rel > 3 then -- obsidian knocks blocks off the others
								if a.ph.ram > 0.15 and b.inv <= 0 then self:smash(b, a.ph.ram > 0.5 and 2 or 1, -nx, -nz) end
								if b.ph.ram > 0.15 and a.inv <= 0 then self:smash(a, b.ph.ram > 0.5 and 2 or 1, nx, nz) end
							end
							if rel > 1.2 then items.prick(self, a, b) items.prick(self, b, a) end
						end
					end
				end
			end
		end
	end
end

--- Air behind another kart: a second close to its tail gives a push.
local function draft(self, k)
	local best
	if k.ground and k.boost <= 0 and k.v > k.ph.vmax * 0.7 and k.resp <= 0 then
		local fx, fz = sin(k.yaw), cos(k.yaw)
		for _, q in ipairs(self.karts) do
			if q ~= k and q.resp <= 0 and q.v > k.ph.vmax * 0.6 then
				local dx, dz = q.x - k.x, q.z - k.z
				local d = dx * fx + dz * fz
				if d > 2 and d < 13 and abs(dx * -fz + dz * fx) < 1.5 then best = q end
			end
		end
	end
	if best then
		k.draft = k.draft + DT
		if k.draft > 1.15 then
			k.draft = 0
			k.stat.drafts = (k.stat.drafts or 0) + 1
			self:give_boost(k, 0.8, 1.2, "draft")
		end
	else k.draft = max(0, k.draft - DT * 2) end
end

local function standings(self)
	local o = self.order
	for i = 2, #o do -- almost sorted all the time
		local k = o[i]
		local j = i - 1
		local kd = k.finished and 1e9 - k.finished or k.dist
		while j >= 1 do
			local q = o[j]
			if (q.finished and 1e9 - q.finished or q.dist) >= kd then break end
			o[j + 1] = q
			j = j - 1
		end
		o[j + 1] = k
	end
	for i = 1, #o do
		local k = o[i]
		if not k.finished and k.place ~= i then
			if self.phase == "race" and self.time > 2 then self:emit("place", k, i, k.place) end
			k.place = i
		end
	end
end

function M:step()
	self.tick = self.tick + 1
	if self.phase == "count" then
		local was = self.count
		self.count = was - DT
		for n = 3, 1, -1 do if was > n and self.count <= n then self:emit("count", nil, n) end end
		for _, k in ipairs(self.karts) do
			local g = k.inp.gas and not k.auto_gas or k.inp.drift
			if k.human and g and not k.pgas then k.rev = self.count end
			k.pgas = g
			if not k.human then k.rev = nil end
		end
		if self.count <= 0 then
			self.phase = "race"
			self:emit("go")
			for _, k in ipairs(self.karts) do
				if k.human then
					if k.rev and k.pgas and k.rev <= 1.25 and k.rev > 0.05 then self:give_boost(k, 1.3, 1.30, "start") k.stat.start = true
					elseif k.rev and k.pgas and k.rev > 2.1 and not k.auto_gas and not self.kind then k.stun, k.stunkind, k.stun0 = 0.7, "stall", 0.7 self:emit("stall", k) end
				elseif self.rnd:chance(0.15 + 0.6 * k.skill) then self:give_boost(k, self.rnd:range(0.5, 1.1), 1.26, "start") end
				k.lap_t = 0
			end
		end
		return
	end
	self.time = self.time + DT
	for i = 1, #self.karts do step_kart(self, self.karts[i]) end
	collide(self)
	for i = 1, #self.karts do draft(self, self.karts[i]) end
	items.step(self, DT)
	standings(self)
	if self.phase == "race" then
		if self.knock then self:knock_step() end
		self:ending()
	end
end

-- ------------------------------------------------------------------- the race for survival
--- The last one falls apart and leaves the race.
function M:drop(k)
	if k.resp > 1 then self:put_back(k) end
	k.out, k.out_t, k.place = true, self.time, self.alive
	k.v, k.boost, k.star, k.rocket, k.ghost, k.stun, k.shield, k.storm, k.flat, k.tied, k.inv, k.magnet, k.emp, k.drift, k.tier, k.st = 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
	k.trick, k.glide, k.hop = nil, nil, nil
	self.alive = self.alive - 1
	k.resp, k.item, k.hook, k.fire = 1e9, nil, nil, 0
	k.dist = -1e6 * k.place
	self:emit("out", k, k.place)
end

function M:knock_step()
	local q = self.knock
	local was = q.t
	q.t = was - DT
	for n = 5, 1, -1 do if was > n and q.t <= n then self:emit("knock_tick", self.order[self.alive], n) end end
	if q.t > 0 then return end
	self:drop(self.order[self.alive])
	q.t = q.every
	if self.alive == 1 then
		local k = self.order[1]
		k.finished, k.place, self.finished = self.time, 1, 1
		self:emit("finish", k, 1)
	end
end

M.WAIT = 30 -- seconds the second player has after the first one came
--- The race is over when there is no human on the road.
function M:ending()
	local left, came = 0, nil
	for _, k in ipairs(self.humans) do
		if k.finished or k.out then
			k.auto = true
			came = math.min(came or 1e9, k.finished or 1e9)
		else left = left + 1 end
	end
	if #self.humans == 0 then return end
	if left == 0 or self.knock and self.alive == 1 or came and self.time - came > M.WAIT then
		self.phase = "over"
		self:emit("over", self.me)
	end
end

--- Order at the finish: those who are still driving get the time they would need.
function M:results()
	local out = {}
	if self.knock then -- how long everybody holds out is known from the place
		local n = #self.karts
		for i, k in ipairs(self.order) do out[i] = { k = k, time = self.knock.first + (n - max(i, 2)) * self.knock.every, place = i } end
		return out
	end
	for i, k in ipairs(self.order) do
		local t = k.finished
		if not t then
			local left = self.laps * self.track.length - k.dist
			t = self.time + left / max(k.ph.vmax * 0.9, 5)
		end
		out[i] = { k = k, time = t, place = i }
	end
	for i = 2, #out do if out[i].time < out[i - 1].time then out[i].time = out[i - 1].time + 0.11 end end
	return out
end

return M
