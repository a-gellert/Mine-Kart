-- A race on the screen: the simulation, the karts, effects, sounds, the camera.
local world = require("src.view.world")
local T = require("src.sim.track")
local Race = require("src.sim.race")
local KartView = require("src.view.karts")
local shards = require("src.view.shards")
local models = require("src.view.models")
local Ents = require("src.view.ents")
local cam = require("src.view.camera")
local fx = require("src.view.fx")
local paints = require("src.view.paints")
local show = require("src.game.show")
local ghost = require("src.game.ghost")
local audio = require("src.platform.audio")
local app = require("src.app")
local data = require("src.data.tracks")
local themes = require("src.data.themes_db")

local M = {}
local sin, cos, max, min, abs, pi = math.sin, math.cos, math.max, math.min, math.abs, math.pi
local v3 = vmath.vector3
local s -- the race on the screen
M.INTRO = 3.0

function M.current() return s end
function M.track(id) return data[id] end

--- cfg: track, mirror, racers (the player has human = true, two of them share the screen), laps, base, level, items, ghost (time trial), knock, intro
function M.start(cfg)
	M.stop()
	local d = data[cfg.track]
	s = { cfg = cfg, track = T.new(d), acc = 0, t = 0, state = cfg.intro == false and "run" or "intro", st = 0, slow = 0 }
	s.race = Race.new({ track = s.track, racers = cfg.racers, laps = cfg.laps, base = cfg.base, level = cfg.level, seed = cfg.seed, items = cfg.items, kind = cfg.tutor, knock = cfg.knock })
	s.duo = #s.race.humans == 2
	s.eyes = {} -- whom the camera of every player follows, how long after the finish
	for n, k in ipairs(s.race.humans) do k.pn = n s.eyes[n] = { k = k, t = 0 } end
	s.ghost_material, s.ghost_block = M.ghost_material, M.ghost_block
	s.ropes = {}
	s.views, s.fxs = {}, {}
	fx.start()
	for i, k in ipairs(s.race.karts) do
		s.views[i] = KartView.new(paints.dress(cfg.racers[i]))
		s.fxs[i] = fx.kart(s.views[i], cfg.track)
	end
	s.ents = Ents.new(s.race)
	s.me = s.race.me
	if cfg.ghost ~= nil then
		s.rec = ghost.recorder()
		if cfg.ghost then
			s.ghost = cfg.ghost
			s.gview = KartView.new(paints.dress(cfg.ghost))
			s.gview:material(M.ghost_material, M.ghost_block)
		end
	end
	function s.near(_, q) return cam.near(q.x, q.z, 55 * 55) end
	cam.split(s.duo)
	fx.air(themes[cfg.track].air, s.duo)
	for n, k in ipairs(s.race.humans) do cam.reset(k, n) end
	msg.post("@render:", "mirror", { on = cfg.mirror or false })
	for i, k in ipairs(s.race.karts) do s.views[i]:pose(s.race, k, 1, 0.016) end
	return s
end

function M.stop()
	if not s then return end
	for i, v in ipairs(s.views) do s.fxs[i]:delete() v:delete() end
	if s.gview then s.gview:delete() end
	for _, o in pairs(s.ropes) do models.delete(o) end
	s.ents:delete()
	cam.split(false)
	shards.clear()
	fx.stop()
	audio.quiet()
	world.look(nil)
	s = nil
end

--- The place is loaded and the light is on.
function M.load(id, done)
	local d = data[id]
	world.parts = d.parts
	world.show(id, d.box, d.water, done)
end

local function controls(k)
	local c, i = app.ctls[k.pn], k.inp
	local auto = app.touch or s.duo -- fewer keys at once: a keyboard for two has its limits
	local steer = (c.right and 1 or 0) - (c.left and 1 or 0)
	if abs(c.axis) > abs(steer) then steer = c.axis end
	if s.cfg.mirror then steer = -steer end
	i.steer = steer
	i.auto = auto
	i.gas = c.gas or (auto and not c.brake)
	k.auto_gas = auto and not c.gas
	i.brake, i.drift, i.back, i.front = c.brake, c.drift, c.back or false, c.gas_up or false
	i.item = c.item or c.item_tap or false
end

--- The picture of two players becomes one again: the table comes next.
function M.whole(k)
	if not s or not s.duo then return end
	s.duo, s.me = false, k
	s.eyes = { { k = k, t = 0 } }
	k.pn = 1
	cam.split(false)
end

local function intro(dt)
	-- the camera flies over the start and comes down behind the kart
	s.st = s.st + dt
	local f = min(1, s.st / M.INTRO)
	local t = s.track
	local e = f * f * (3 - 2 * f)
	local a = 74 - 58 * e
	local x, y, z = t:point(1, a, (1 - e) * 7 - 2)
	local tx, ty, tz = t:point(1, t.length - 8 + 4 * (1 - e), 0)
	local h = 7.5 - 4.5 * e
	x, y, z = x, y + h, z
	local dx, dy, dz = tx - x, ty + 1 - y, tz - z
	for n = 1, s.duo and 2 or 1 do cam.place(x, y, z, math.atan2(dx, dz), math.atan2(dy, math.sqrt(dx * dx + dz * dz)), 0.95, n) end
	if f >= 1 then s.state, s.st = "run", 0 app.tell("ready") for n, k in ipairs(s.race.humans) do cam.reset(k, n) end end
end
function M.skip() if s and s.state == "intro" then s.st = M.INTRO end end

local function sounds(dt)
	local k = s.me
	if not k then audio.quiet() return end
	local r = s.race
	local two = s.duo and r.humans[2]
	if two then
		local w = max(0, two.v) / two.ph.vmax
		audio.loop("engine2", two.resp > 0 and 0 or 0.10 + 0.06 * min(1, w), 0.70 + 0.75 * w)
		-- what lasts is taken from the one who has more of it
		if (two.drift ~= 0 and 1 or 0) + (two.boost > 0 and 1 or 0) + two.rocket > (k.drift ~= 0 and 1 or 0) + (k.boost > 0 and 1 or 0) + k.rocket then
			audio.loop("engine", k.resp > 0 and 0.03 or 0.13 + 0.07 * min(1, max(0, k.v) / k.ph.vmax), 0.62 + 0.75 * max(0, k.v) / k.ph.vmax)
			k = two
		end
	end
	local v = max(0, k.v) / k.ph.vmax
	if two and k == two then -- the engine of the first player is already on
	elseif r.phase == "count" then
		local g = (k.inp.gas and not k.auto_gas or k.inp.drift) and 1 or 0
		s.rev = (s.rev or 0) + (g - (s.rev or 0)) * min(1, dt * 7)
		audio.loop("engine", 0.13 + 0.10 * s.rev, 0.62 + 0.75 * s.rev)
	else audio.loop("engine", k.resp > 0 and 0.03 or 0.13 + 0.07 * min(1, v), 0.62 + 0.75 * v + (k.ground and 0 or 0.16) + sin(s.t * 9) * 0.01) end
	audio.loop("drift", k.drift ~= 0 and k.ground and 0.34 or 0, 0.95 + 0.12 * k.tier)
	audio.loop("offroad", k.off and k.ground and k.v > 5 and 0.35 * v or 0, 0.8 + 0.4 * v)
	audio.loop("wind", (k.boost > 0 or k.glide) and 0.30 or 0, 1)
	audio.loop("rocket", k.rocket > 0 and 0.5 or 0, 1)
end

--- A bandage from one kart to another.
local function ropes()
	for _, k in ipairs(s.race.karts) do
		local o = s.ropes[k.n]
		if k.hook then
			if not o then o = models.new("bandage") s.ropes[k.n] = o end
			local a, b = s.views[k.n], s.views[k.hook.n]
			local ay, by = a.y + 1.3, b.y + 1.0 -- from the head to the head
			local dx, dy, dz = b.x - a.x, by - ay, b.z - a.z
			local d = max(0.5, math.sqrt(dx * dx + dy * dy + dz * dz))
			go.set_position(v3(a.x, ay, a.z), o.id)
			go.set_rotation(vmath.quat_rotation_y(math.atan2(dx, dz)) * vmath.quat_rotation_x(-math.asin(dy / d)), o.id)
			go.set_scale(v3(3.6 + sin(s.t * 30), 3.6 + cos(s.t * 26), d), o.id)
		elseif o then models.delete(o) s.ropes[k.n] = nil end
	end
end

--- The camera of player n.
local function look(n, dt)
	local e = s.eyes[n]
	local k = e.k
	local v = s.views[k.n]
	local own = s.race.humans[n] or k
	if k.out and s.duo and s.race.phase == "race" then
		-- out of the race: a look at what is left, then the eyes of somebody who is still driving
		e.t = e.t + dt
		if e.t > 2.6 then
			local q = s.race.humans[3 - n]
			if q.out then q = s.race.order[1] end
			s.eyes[n] = { k = q, t = 0, guest = true }
			cam.reset(q, n)
			return
		end
	end
	if k.finished or k.out then
		-- around the winner
		if not k.out or not s.duo then e.t = e.t + dt end
		local f = min(1, e.t / 1.8)
		f = f * f * (3 - 2 * f)
		local a = v.yaw + pi - (pi - 0.55) * f + sin(e.t * 0.4) * 0.3 * f
		local r = 6.2
		local x, z = v.x + sin(a) * r, v.z + cos(a) * r
		local y = v.y + 1.9
		local yaw = math.atan2(v.x - x, v.z - z)
		-- the right half of the screen belongs to the table
		local w, h = window.get_size()
		local off = s.duo and 0 or -0.36 * f * math.tan(0.475) * w / max(h, 1) * r * (s.cfg.mirror and -1 or 1)
		cam.place(x + cos(yaw) * off, y, z - sin(yaw) * off, yaw, math.atan2(v.y + 1.25 - y, r), 0.95, n)
	else cam.follow(v, k, dt, not e.guest and app.ctls[n].back and own.item == nil, n) end
end

function M.update(dt)
	if not s then return end
	s.t = s.t + dt
	local race = s.race
	local f = 1
	if s.state == "intro" then intro(dt)
	else
		if s.state == "run" then for _, k in ipairs(race.humans) do if not k.finished and not k.out then controls(k) end end end
		s.acc = s.acc + dt * (s.speed or 1)
		local n = 0
		while s.acc >= Race.DT do
			s.acc = s.acc - Race.DT
			race:step()
			if s.rec and race.phase == "race" and not s.me.finished then ghost.mark(s.rec, s.me) end
			n = n + 1
			if n > 12 and not s.speed then s.acc = 0 break end -- a slow device: the race waits for it
		end
		if n > 0 then for _, c in ipairs(app.ctls) do c.item_tap = false end end -- the race has seen it
		f = s.acc / Race.DT
		for _, e in ipairs(race:drain()) do show.event(s, e) end
	end
	for i, k in ipairs(race.karts) do s.views[i]:pose(race, k, f, dt, not s:near(k)) end
	for i, k in ipairs(race.karts) do s.fxs[i]:update(race, k, dt, not k.out and s:near(k)) end
	ropes()
	if s.gview then
		local x, y, z, yaw = ghost.at(s.ghost, race.phase == "count" and 0 or race.time)
		if x then s.gview:ghost(x, y, z, yaw, dt, race.time) elseif not s.gone then s.gone = true s.gview:ghost(0, -300, 0, 0, dt, 0) end
	end
	fx.update(dt, race.time + s.t)
	shards.update(dt)
	if s.state == "run" and s.me then
		for n = 1, #s.eyes do look(n, dt) end
		world.look(s.eyes[1].k.prog, s.duo and s.eyes[2].k.prog or nil)
		sounds(dt)
	else sounds(dt) end
	s.ents:update(dt, cam.state.x or 0, cam.state.z or 0, cam.near)
end

return M
