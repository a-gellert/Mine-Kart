-- Boxes, coins and everything that flies, rolls or lies on the road.
-- An entity on the road is { kind, road, s, u, x, y, z, i, ... }; the view draws it by kind and removes it when `dead`.
local T = require("src.sim.track")
local db = require("src.data.items_db")
local blocks = require("src.data.blocks_db")
local rng = require("src.sim.rng")

local M = {}
local sin, cos, abs, max, min, floor, sqrt, atan2 = math.sin, math.cos, math.abs, math.max, math.min, math.floor, math.sqrt, math.atan2
local function clamp(v, a, b) return v < a and a or v > b and b or v end

local function place(race, e, lift)
	local t = race.track
	local r = t.roads[e.road]
	if r.closed then e.s = e.s % r.length end
	local x, y, z, yaw, i = t:point(e.road, e.s, e.u)
	e.x, e.y, e.z, e.yaw, e.i = x, y + (lift or 0), z, yaw, i
end

function M.setup(race)
	local d = race.track.data
	race.boxes, race.coins = {}, {}
	if not race.no_items then
		for _, q in ipairs(d.boxes or {}) do
			local e = { kind = "box", road = q[1] + 1, s = q[2], u = q[3], off = 0 }
			place(race, e, q[4] or 0)
			race.boxes[#race.boxes + 1] = e
		end
	end
	for _, q in ipairs(d.coins or {}) do
		local e = { kind = "coin", road = q[1] + 1, s = q[2], u = q[3], off = 0 }
		place(race, e, q[4] or 0)
		race.coins[#race.coins + 1] = e
	end
	race.movers = {}
	for _, q in ipairs(d.movers or {}) do
		local e = { kind = "mover", road = (q.road or 0) + 1, s = q.s, u = q.u0, u0 = q.u0, u1 = q.u1, period = q.period or 4, phase = q.phase or 0, r = q.r or 1.2, model = q.model, hit = q.hit or "spin", s0 = q.s, roll = q.roll, style = q.style, size = q.size, w = 0 }
		place(race, e)
		race.movers[#race.movers + 1] = e
	end
end

--- Blocks for the player lie on the road, every one once a race.
function M.loot(race, n)
	race.loot = {}
	if race.no_items or not race.me then return end
	n = n + #race.humans - 1
	local t, rnd = race.track, rng.new((race.seed or 1) + 5)
	local r = t.main
	for i = 1, n do
		for _ = 1, 12 do
			local s = r.length * ((i - 1 + rnd:range(0.15, 0.85)) / n)
			local q = T.locate(r, s)
			local clear = s > 60 and s < r.length - 20
			for d = -14, 26, 4 do if r.gap[(T.locate(r, (s + d) % r.length))] == 1 then clear = false end end
			for _, p in ipairs(t.ramps and t.ramps[1] or {}) do if s > p.s0 - 6 and s < p.s1 + 30 then clear = false end end
			if clear then
				local w = rnd:chance(0.5) and -r.wl[q] or r.wr[q]
				local e = { kind = "loot", id = M.loot_id(t.id, rnd), road = 1, s = s, u = w * rnd:range(0.15, 0.72) }
				place(race, e)
				race.loot[#race.loot + 1] = e
				break
			end
		end
	end
end
--- A block of this place: the first of its list comes more often.
function M.loot_id(track, rnd)
	local list = blocks.loot[track] or blocks.loot.beach
	local total = 0
	for i = 1, #list do total = total + #list - i + 1.5 end
	local x = rnd:next() * total
	for i = 1, #list do
		x = x - (#list - i + 1.5)
		if x <= 0 then return list[i] end
	end
	return list[1]
end

local function add(race, e)
	race.ents[#race.ents + 1] = e
	e.id = race.ent_n or 1
	race.ent_n = e.id + 1
	race:emit("ent", e.owner, e)
	return e
end

-- ------------------------------------------------------------------- roulette
local function weight(w, f)
	local q = f * 3
	local i = min(2, floor(q))
	return w[i + 1] + (w[i + 2] - w[i + 1]) * (q - i)
end

function M.roll(race, k)
	local n = race.alive
	local f = n > 1 and (k.place - 1) / (n - 1) or 0
	local total, W = 0, {}
	for i, it in ipairs(db.list) do
		local w = weight(it.w, f)
		if it.id == k.last_item then w = w * 0.35 end
		if (it.id == "gull" or it.id == "storm" or it.id == "crab") and k.place == 1 then w = 0 end
		if it.id == "storm" and race.time - (race.last_storm or -99) < 25 then w = 0 end
		if it.id == "gull" and race.time - (race.last_gull or -99) < 18 then w = 0 end
		if n == 1 then w = it.id == "nitro3" and 1 or 0 end
		W[i] = w
		total = total + w
	end
	local x = race.rnd:next() * total
	for i, it in ipairs(db.list) do
		x = x - W[i]
		if x <= 0 and W[i] > 0 then return it.id end
	end
	return "nitro"
end

function M.give(race, k, id)
	k.item, k.count = id, db.count[id] or 1
	k.last_item = id
	k.item_t = race.time
	race:emit("item", k, id)
end

-- ------------------------------------------------------------------- effects
function M.explode(race, x, y, z, r, by, kind)
	race:emit("explosion", by, x, y, z)
	for _, k in ipairs(race.karts) do
		local d = sqrt((k.x - x) ^ 2 + (k.z - z) ^ 2)
		if d < r and abs(k.y - y) < 5 then race:hit(k, kind or "flip", by, "bomb") end
	end
end

--- The frog lands: a ring that turns everybody near around.
function M.shock(race, k)
	local r = db.special.frog.r
	race:emit("shock", k, r)
	for _, q in ipairs(race.karts) do
		if q ~= k and (q.x - k.x) ^ 2 + (q.z - k.z) ^ 2 < r * r and abs(q.y - k.y) < 4 then race:hit(q, "spin", k, "shock") end
	end
end

local special = {}
function special.fox(race, k, p) k.fire, k.fire_t = p.time, 0 race:give_boost(k, p.time, p.power, "fire") end
function special.panda(race, k, p) k.star = p.time k.star_kind = "roll" race:give_boost(k, p.time, p.power, "star") end
function special.bull(race, k, p) k.star = p.time k.star_kind = "ram" race:give_boost(k, p.time, p.power, "star") end
function special.frog(race, k, p)
	k.frog, k.ground, k.hop, k.air = true, false, nil, 0
	k.vy, k.star, k.star_kind = p.up, 1.0, "jump"
	k.v = max(k.v, k.ph.vmax * 0.9)
	k.px, k.pz = k.px + sin(k.yaw) * p.push, k.pz + cos(k.yaw) * p.push
end
function special.penguin(race, k, p)
	race:emit("frost", k, p.r)
	for _, q in ipairs(race.karts) do
		if q ~= k and (q.x - k.x) ^ 2 + (q.z - k.z) ^ 2 < p.r * p.r and abs(q.y - k.y) < 5 then race:hit(q, "freeze", k, "frost") end
	end
	race:give_boost(k, 0.7, 1.22, "ice")
end
function special.shark(race, k, p)
	local e = add(race, { kind = "wave", owner = k, road = k.road, s = k.s + 2, u = k.u, v = max(k.v, 12) + p.speed, life = p.life, w = p.w, done = {} })
	place(race, e)
	race:give_boost(k, 0.8, 1.24, "wave")
end
function special.cat(race, k, p)
	k.magnet = p.time
	local best, bd
	for _, q in ipairs(race.karts) do
		local d = q.dist - k.dist
		if q ~= k and q.item and d > -4 and d < 60 and (not bd or d < bd) then best, bd = q, d end
	end
	if best then
		race:emit("steal", k, best, best.item)
		k.next_item, k.next_count = best.item, best.count
		if best.item == "special" then k.next_item, k.next_count = "nitro3", 3 end
		best.item = nil
	end
	race:give_boost(k, 0.8, 1.24, "cat")
end
function special.robot(race, k, p)
	race:emit("emp", k, p.range)
	for _, q in ipairs(race.karts) do
		local d = q.dist - k.dist
		if q ~= k and d > -12 and d < p.range and q.star <= 0 and q.rocket <= 0 and q.resp <= 0 then
			if q.shield > 0 then q.shield = 0 race:emit("pop", q, k)
			else
				q.emp = p.time
				q.boost = 0
				if q.item and not q.human then q.item = nil end
				race:emit("emp_hit", q, k)
			end
		end
	end
end

--- Nobody touches the ghost; the ones it drives through drop what they hold.
function special.ghost(race, k, p)
	k.ghost, k.scared = p.time, {}
	race:emit("ghost", k)
	race:give_boost(k, 0.8, 1.24, "ghost")
end
function M.scare(race, k, q)
	if q.ghost > 0 or q.star > 0 or q.rocket > 0 or k.scared[q] then return end
	k.scared[q] = true
	if q.shield > 0 then return end
	if q.item then q.item, q.next_item = nil, nil end
	q.v, q.boost = q.v * 0.72, 0
	k.stat.hits = k.stat.hits + 1
	race:emit("scare", q, k)
end
--- The one ahead is caught with a bandage; the leader ties up the one behind.
function special.mummy(race, k, p)
	local best, bd
	for _, q in ipairs(race.karts) do
		local d = q.dist - k.dist
		if q ~= k and q.resp <= 0 and not q.finished and q.star <= 0 and q.rocket <= 0 and q.ghost <= 0 and d > 5 and d < p.range and (not bd or d < bd) then best, bd = q, d end
	end
	if best and best.shield > 0 then best.shield = 0 race:emit("pop", best, k) best = nil race:give_boost(k, 0.8, 1.24, "hook") return end
	if best then
		k.hook, k.hook_t = best, p.time
		k.stat.hits = k.stat.hits + 1
		race:emit("hook", k, best)
		race:give_boost(k, 0.3, 1.5, "hook")
		return
	end
	for _, q in ipairs(race.karts) do
		local d = k.dist - q.dist
		if q ~= k and q.resp <= 0 and d >= -5 and d < p.range * 0.6 and (not bd or d < bd) then best, bd = q, d end
	end
	if best and race:hit(best, "spin", k, "hook") then best.tied = p.tie end
	race:give_boost(k, 0.8, 1.24, "hook")
end
--- Three sheep run in front of the kart and knock down whoever is there.
function special.sheep(race, k, p)
	for i = -1, 1 do
		local e = { kind = "lamb", owner = k, road = k.road, s = k.s + 3, u = k.u + i * 0.8, ku = i * p.wide, v = max(k.v, 12) + p.speed, life = p.life + i * 0.1, r = p.r, t = i * 0.2, done = {} }
		place(race, e)
		add(race, e)
	end
	race:give_boost(k, 0.8, 1.24, "sheep")
end
--- A dash along the rainbow: drives by itself, very fast.
function special.unicorn(race, k, p) k.rocket, k.rpow, k.rkind = p.time, p.power, "rainbow" race:emit("rainbow", k) end

-- ------------------------------------------------------------------- blocks that fight
--- Spikes of q: a flat tyre for k.
function M.prick(race, k, q)
	local a = q.ph.spikes
	if a < 0.1 or k.inv > 0 or k.shield > 0 or k.star > 0 or k.rocket > 0 or k.flat > 0 then return end
	k.flat = 1.0 + 2.2 * a
	q.stat.hits = q.stat.hits + 1
	race:emit("flat", k, q)
end

--- Cannons shoot by themselves at the one ahead.
local function cannon(race, k, dt)
	k.gun = k.gun - dt
	if k.gun > 0 or k.stun > 0 or k.finished or not k.ground then return end
	local best, bd
	for _, q in ipairs(race.karts) do
		local d = q.dist - k.dist
		if q ~= k and q.road == k.road and q.resp <= 0 and q.ghost <= 0 and d > 4 and d < db.ball.range and abs(q.u - k.u) < 4 + d * 0.14 and (not bd or d < bd) then best, bd = q, d end
	end
	if not best then return end
	k.gun = db.ball.slow - (db.ball.slow - db.ball.fast) * k.ph.cannon
	local e = { kind = "ball", owner = k, target = best, road = k.road, s = k.s + 2, u = k.u, v = max(k.v, 10) + db.ball.speed, life = db.ball.life, r = db.ball.r }
	place(race, e, 0.9)
	add(race, e)
	race:emit("shot", k, e)
end

local use = {}
function use.nitro(race, k) race:give_boost(k, db.nitro.time * k.ph.boost, db.nitro.power, "nitro") end
use.nitro3 = use.nitro
function use.bubble(race, k) k.shield = db.bubble.time race:emit("shield", k) end
function use.slime(race, k, back)
	local e = { kind = "slime", owner = k, road = k.road, s = k.s - 2.6, u = k.u, life = db.slime.life, r = db.slime.r, t = 0 }
	if back == false then e.s = k.s + 22 e.thrown = 0.5 e.fx, e.fy, e.fz = k.x, k.y, k.z end
	local r = race.track.roads[k.road]
	if not r.closed then e.s = clamp(e.s, 0, r.length) end
	place(race, e)
	if r.gap[e.i] == 1 then return end
	add(race, e)
end
function use.coconut(race, k, back)
	local r = race.track.roads[k.road]
	local rel = race.wrap(k.yaw - r.yaw[k.i])
	local v = back and -14 or max(k.v, 8) + db.coconut.speed
	local e = add(race, { kind = "coconut", owner = k, road = k.road, s = k.s + (back and -2 or 2), u = k.u, v = v, vu = back and 0 or -sin(rel) * v * 0.9, life = db.coconut.life, r = db.coconut.r, safe = 0.35 })
	place(race, e, 0.5)
end
function use.crab(race, k)
	local target
	for _, q in ipairs(race.karts) do if q.place == k.place - 1 then target = q end end
	local e = add(race, { kind = "crab", owner = k, target = target, road = k.road, s = k.s + 2, u = k.u, v = max(k.v, 10) + db.crab.speed, life = db.crab.life, r = db.crab.r, safe = 0.3 })
	place(race, e, 0.3)
	if target then race:emit("warn", target, "crab", e) end
end
function use.bomb(race, k, back)
	local r = race.track.roads[k.road]
	local s = k.s + (back and -9 or db.bomb.range + k.v * db.bomb.fuse)
	if not r.closed then s = clamp(s, 0, r.length) end
	local x, y, z = race.track:point(k.road, s, k.u)
	add(race, { kind = "bomb", owner = k, road = k.road, s = s, u = k.u, fx = k.x, fy = k.y + 1, fz = k.z, tx = x, ty = y, tz = z, x = k.x, y = k.y + 1, z = k.z, t = 0, life = db.bomb.fuse + 0.02, fuse = db.bomb.fuse, i = 1, yaw = k.yaw })
end
function use.storm(race, k)
	race.last_storm = race.time
	race:emit("storm", k)
	for _, q in ipairs(race.karts) do
		if q.place < k.place and not q.finished then
			if q.shield > 0 then q.shield = 0 race:emit("pop", q, k)
			elseif q.star <= 0 and q.rocket <= 0 then
				q.storm = db.storm.time * (0.7 + 0.3 * (1 - (q.place - 1) / 7))
				q.boost = 0
				race:emit("storm_hit", q, k)
			end
		end
	end
end
function use.rocket(race, k) k.rocket = db.rocket.time race:emit("rocket", k) end
function use.gull(race, k)
	local target = race.order[1]
	if target == k then target = race.order[2] end
	if not target then return end
	race.last_gull = race.time
	local e = add(race, { kind = "gull", owner = k, target = target, road = 1, s = race.track:progress(k.road, k.s), u = k.u, v = db.gull.speed, life = 30 })
	place(race, e, 6)
	race:emit("warn", target, "gull", e)
end
function use.special(race, k)
	k.stat.special = (k.stat.special or 0) + 1
	race:emit("special", k, k.driver)
	special[k.driver](race, k, db.special[k.driver])
end

function M.use(race, k, back)
	local id = k.item
	if not id or k.stun > 0 or k.resp > 0 or k.rocket > 0 then return false end
	k.count = k.count - 1
	if k.count <= 0 then k.item = nil end
	k.used_t = race.time
	k.stat.items = k.stat.items + 1
	race:emit("use", k, id)
	if id == "slime" then use.slime(race, k, back) else use[id](race, k, back) end
	if not k.item and k.next_item then k.item, k.count, k.next_item = k.next_item, k.next_count, nil race:emit("item", k, k.item) end
	return true
end

-- ------------------------------------------------------------------- every step
function M.kart(race, k, dt)
	if k.roll > 0 then
		k.roll = k.roll - dt
		if k.roll <= 0 then
			k.roll = 0
			M.give(race, k, k.fixed_item or M.roll(race, k))
		end
	end
	local p = k.inp.item and not k.pitem
	k.pitem = k.inp.item
	if p then
		local back = k.inp.back
		if k.item == "slime" and k.inp.front then back = false elseif k.item == "slime" then back = true end
		M.use(race, k, back)
	end
	if k.ph.cannon > 0 and race.time > 4 then cannon(race, k, dt) end
	if k.fire > 0 then
		k.fire = max(0, k.fire - dt)
		k.fire_t = k.fire_t - dt
		if k.fire_t <= 0 and k.ground then
			k.fire_t = 0.16
			local e = { kind = "fire", owner = k, road = k.road, s = k.s - 1.5, u = k.u, life = 3.2, r = 1.15, t = 0 }
			if race.track.roads[k.road].closed or e.s > 0 then
				place(race, e)
				add(race, e)
			end
		end
	end
end

local function touch(k, e, r, h) return k.resp <= 0 and k.ghost <= 0 and (k.x - e.x) ^ 2 + (k.z - e.z) ^ 2 < r * r and abs(k.y - e.y) < (h or 1.8) end

local function kill(race, e, how)
	if e.dead then return end
	e.dead = true
	race:emit("gone", e.owner, e, how)
end

--- Movement along the road for things that roll; false at the end of it.
local function run(race, e, dt, lift)
	local t = race.track
	e.s = e.s + e.v * dt
	local r = t.roads[e.road]
	if not r.closed and (e.s >= r.length - 1 or e.s < 0) then
		local p = t:progress(e.road, clamp(e.s, 0, r.length))
		local x, z = e.x, e.z
		e.road = 1
		local i, _, _, s, u = T.project(t.main, (T.locate(t.main, p)), x, z)
		e.i, e.s, e.u = i, s + e.v * dt, u
	end
	place(race, e, lift)
end

local step = {}
function step.slime(race, e, dt)
	if e.thrown then e.t = e.t + dt if e.t < e.thrown then return end e.thrown = nil end
	for _, k in ipairs(race.karts) do
		if touch(k, e, e.r + 0.4) and k.ground and not (k == e.owner and 60 - e.life < 0.8) then
			race:hit(k, "spin", e.owner, "slime")
			kill(race, e, "hit")
			return
		end
	end
end
function step.fire(race, e)
	for _, k in ipairs(race.karts) do
		if k ~= e.owner and touch(k, e, e.r + 0.3) and k.ground then race:hit(k, "spin", e.owner, "fire") end
	end
end
function step.coconut(race, e, dt)
	e.safe = e.safe - dt
	e.u = e.u + e.vu * dt
	run(race, e, dt, 0.5)
	local r = race.track.roads[e.road]
	local lo, hi = T.limits(r, e.i)
	if e.u < lo + 0.6 then e.u = lo + 0.6 e.vu = abs(e.vu) race:emit("bounce", e.owner, e) elseif e.u > hi - 0.6 then e.u = hi - 0.6 e.vu = -abs(e.vu) race:emit("bounce", e.owner, e) end
	for _, k in ipairs(race.karts) do
		if (k ~= e.owner or e.safe < -1) and touch(k, e, e.r + 0.9) then
			race:hit(k, "flip", e.owner, "coconut")
			return kill(race, e, "hit")
		end
	end
end
function step.crab(race, e, dt)
	e.safe = e.safe - dt
	local q = e.target
	if q and not q.finished and q.resp <= 0 then
		local d = race.track:ahead(race.track:progress(e.road, e.s), q.prog)
		if d > -3 and d < 45 then
			if q.road == e.road or d > 12 then e.u = e.u + clamp(q.u - e.u, -11 * dt, 11 * dt) end
			if q.road ~= e.road and d < 10 then e.road = q.road e.s = q.s - d end
			e.v = max(e.v, q.v + 9)
		else
			local r = race.track.roads[e.road]
			e.u = e.u + clamp(r.line[e.i] * 0.8 - e.u, -7 * dt, 7 * dt)
		end
	end
	run(race, e, dt, 0.3)
	for _, k in ipairs(race.karts) do
		if k ~= e.owner and touch(k, e, e.r + 0.9) then
			race:hit(k, "flip", e.owner, "crab")
			return kill(race, e, "hit")
		end
	end
end
function step.bomb(race, e, dt)
	e.t = e.t + dt
	local f = min(1, e.t / e.fuse)
	e.x, e.z = e.fx + (e.tx - e.fx) * f, e.fz + (e.tz - e.fz) * f
	e.y = e.fy + (e.ty - e.fy) * f + 4 * 5.5 * f * (1 - f)
	if f >= 1 then
		M.explode(race, e.tx, e.ty, e.tz, db.bomb.r, e.owner)
		kill(race, e, "boom")
	end
end
function step.wave(race, e, dt)
	run(race, e, dt)
	for _, k in ipairs(race.karts) do
		if k ~= e.owner and not e.done[k] and k.road == e.road and k.resp <= 0 then
			local d = race.track:ahead(race.track:progress(e.road, e.s), k.prog)
			if abs(d) < 2.5 and abs(k.u - e.u) < e.w then
				e.done[k] = true
				race:hit(k, "spin", e.owner, "wave")
			end
		end
	end
end
function step.lamb(race, e, dt)
	e.t = e.t + dt
	local r = race.track.roads[e.road]
	local lo, hi = T.limits(r, e.i)
	e.off = min(1, (e.off or 0.25) + dt * 2)
	local want = clamp((e.owner.road == e.road and r.line[e.i] * 0.4 or 0) + e.ku, lo + 1, hi - 1)
	e.u = e.u + clamp(want - e.u, -6 * dt, 6 * dt)
	run(race, e, dt, abs(sin(e.t * 9)) * 0.7)
	for _, k in ipairs(race.karts) do
		if k ~= e.owner and touch(k, e, e.r + 0.8, 2.4) then
			race:hit(k, "flip", e.owner, "sheep")
			return kill(race, e, "hit")
		end
	end
end
function step.ball(race, e, dt)
	local q = e.target
	if q.road == e.road then e.u = e.u + clamp(q.u - e.u, -7 * dt, 7 * dt) end
	run(race, e, dt, 0.9)
	for _, k in ipairs(race.karts) do
		if k ~= e.owner and touch(k, e, e.r + 0.8, 2.2) then
			if k.star <= 0 and k.rocket <= 0 and k.shield <= 0 and k.inv <= 0 then
				k.v = k.v * 0.78
				e.owner.stat.hits = e.owner.stat.hits + 1
				race:emit("ball_hit", k, e)
				race:smash(k, 2, -sin(k.yaw), -cos(k.yaw))
			end
			return kill(race, e, "hit")
		end
	end
end
function step.gull(race, e, dt)
	local q = e.target
	if q.finished or q.out then return kill(race, e, "away") end
	local d = race.track:ahead(e.s, q.prog)
	e.v = d > 40 and 85 or max(46, q.v + 14)
	e.u = e.u + clamp(q.u - e.u, -9 * dt, 9 * dt)
	run(race, e, dt, 6)
	if d < 40 and not e.near then e.near = true race:emit("gull_near", q, e) end
	if abs(d) < 3 then
		race:hit(q, "flip", e.owner, "gull")
		kill(race, e, "hit")
	end
end

function M.step(race, dt)
	local K = race.karts
	for _, e in ipairs(race.boxes) do
		if e.off > 0 then
			e.off = e.off - dt
			if e.off <= 0 then e.off = 0 race:emit("box_back", nil, e) end
		else
			for i = 1, #K do
				local k = K[i]
				local dx = k.x - e.x
				if dx < 1.9 and dx > -1.9 then
					local dz = k.z - e.z
					if dz < 1.9 and dz > -1.9 and k.y - e.y < 2.6 and k.y - e.y > -1.5 and k.resp <= 0 then
						e.off = 3.2
						race:emit("box", k, e)
						if not k.item and k.roll <= 0 and not k.finished then k.roll = k.human and 1.25 or 0.8 end
						break
					end
				end
			end
		end
	end
	for _, e in ipairs(race.coins) do
		if e.off > 0 then
			e.off = e.off - dt
			if e.off <= 0 then e.off = 0 race:emit("coin_back", nil, e) end
		else
			for i = 1, #K do
				local k = K[i]
				local w = k.magnet > 0 and 7.5 or 1.6 + 2.6 * k.ph.magnet
				local dx = k.x - e.x
				if dx < w and dx > -w then
					local dz = k.z - e.z
					if dz < w and dz > -w and abs(k.y - e.y) < (k.magnet > 0 and 6 or 2.4) and k.resp <= 0 then
						e.off = 10
						k.coins = min(10, k.coins + 1)
						k.stat.coins = k.stat.coins + 1
						k.v = min(k.v + 0.6, k.ph.vmax * 1.3)
						race:emit("coin", k, e)
						break
					end
				end
			end
		end
	end
	for _, me in ipairs(race.humans) do for _, e in ipairs(race.loot) do
		if not e.off and me.resp <= 0 and abs(me.y - e.y) < 2.6 and (me.x - e.x) ^ 2 + (me.z - e.z) ^ 2 < (2.1 + 2.6 * me.ph.magnet) ^ 2 then
			e.off = true
			me.loot = me.loot or {}
			me.loot[#me.loot + 1] = e.id
			race:emit("loot", me, e)
		end
	end end
	for _, e in ipairs(race.movers) do
		local w = (race.time / e.period + e.phase) % 1
		local f = 0.5 - 0.5 * cos(w * 2 * math.pi)
		e.dir = w < 0.5 and 1 or -1
		e.u = e.u0 + (e.u1 - e.u0) * f
		if e.roll then e.s = e.s0 - e.roll * w e.u = e.u0 + (e.u1 - e.u0) * w end
		place(race, e)
		e.w = w
		for i = 1, #K do
			local k = K[i]
			if touch(k, e, e.r + 0.7, 2.2) and not (e.roll and (w < 0.06 or w > 0.94)) then
				if k.star > 0 or k.rocket > 0 then
					if race.time - (e.kicked or -9) > 1 then e.kicked = race.time race:emit("kick", k, e) end
				else race:hit(k, e.hit, nil, e.model) end
			end
		end
	end
	local E = race.ents
	local n = 1
	for i = 1, #E do
		local e = E[i]
		if not e.dead then
			e.life = e.life - dt
			if e.life <= 0 then kill(race, e, "old") else step[e.kind](race, e, dt) end
		end
		if not e.dead then E[n] = e n = n + 1 end
	end
	for i = n, #E do E[i] = nil end
end

return M
