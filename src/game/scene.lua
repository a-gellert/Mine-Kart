-- A race on the screen: the simulation, the karts, effects, sounds, the camera.
local world = require("src.view.world")
local T = require("src.sim.track")
local Race = require("src.sim.race")
local KartView = require("src.view.karts")
local shards = require("src.view.shards")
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

--- cfg: track, mirror, racers (the player has human = true), laps, base, level, items, ghost (time trial), intro
function M.start(cfg)
	M.stop()
	local d = data[cfg.track]
	s = { cfg = cfg, track = T.new(d), acc = 0, t = 0, state = cfg.intro == false and "run" or "intro", st = 0, slow = 0 }
	s.race = Race.new({ track = s.track, racers = cfg.racers, laps = cfg.laps, base = cfg.base, level = cfg.level, seed = cfg.seed, items = cfg.items, kind = cfg.tutor })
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
	function s.near(_, q)
		local c = cam.state
		return (q.x - (c.x or 0)) ^ 2 + (q.z - (c.z or 0)) ^ 2 < 55 * 55
	end
	fx.air(themes[cfg.track].air)
	if s.me then cam.reset(s.me) end
	msg.post("@render:", "mirror", { on = cfg.mirror or false })
	for i, k in ipairs(s.race.karts) do s.views[i]:pose(s.race, k, 1, 0.016) end
	return s
end

function M.stop()
	if not s then return end
	for i, v in ipairs(s.views) do s.fxs[i]:delete() v:delete() end
	if s.gview then s.gview:delete() end
	s.ents:delete()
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
	local c, i = app.ctl, k.inp
	local steer = (c.right and 1 or 0) - (c.left and 1 or 0)
	if abs(c.axis) > abs(steer) then steer = c.axis end
	if s.cfg.mirror then steer = -steer end
	i.steer = steer
	i.auto = app.touch
	i.gas = c.gas or (app.touch and not c.brake)
	k.auto_gas = app.touch and not c.gas
	i.brake, i.drift, i.back, i.front = c.brake, c.drift, c.back or false, c.gas_up or false
	i.item = c.item or c.item_tap or false
	c.item_tap = false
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
	cam.place(x, y, z, math.atan2(dx, dz), math.atan2(dy, math.sqrt(dx * dx + dz * dz)), 0.95)
	if f >= 1 then s.state, s.st = "run", 0 app.tell("ready") if s.me then cam.reset(s.me) end end
end
function M.skip() if s and s.state == "intro" then s.st = M.INTRO end end

local function sounds(dt)
	local k = s.me
	if not k then audio.quiet() return end
	local r = s.race
	local v = max(0, k.v) / k.ph.vmax
	if r.phase == "count" then
		local g = (k.inp.gas and not k.auto_gas or k.inp.drift) and 1 or 0
		s.rev = (s.rev or 0) + (g - (s.rev or 0)) * min(1, dt * 7)
		audio.loop("engine", 0.13 + 0.10 * s.rev, 0.62 + 0.75 * s.rev)
	else audio.loop("engine", k.resp > 0 and 0.03 or 0.13 + 0.07 * min(1, v), 0.62 + 0.75 * v + (k.ground and 0 or 0.16) + sin(s.t * 9) * 0.01) end
	audio.loop("drift", k.drift ~= 0 and k.ground and 0.34 or 0, 0.95 + 0.12 * k.tier)
	audio.loop("offroad", k.off and k.ground and k.v > 5 and 0.35 * v or 0, 0.8 + 0.4 * v)
	audio.loop("wind", (k.boost > 0 or k.glide) and 0.30 or 0, 1)
	audio.loop("rocket", k.rocket > 0 and 0.5 or 0, 1)
end

function M.update(dt)
	if not s then return end
	s.t = s.t + dt
	local race = s.race
	local f = 1
	if s.state == "intro" then intro(dt)
	else
		if s.state == "run" and s.me and not s.me.finished then controls(s.me) end
		s.acc = s.acc + dt * (s.speed or 1)
		local n = 0
		while s.acc >= Race.DT do
			s.acc = s.acc - Race.DT
			race:step()
			if s.rec and race.phase == "race" and not s.me.finished then ghost.mark(s.rec, s.me) end
			n = n + 1
			if n > 12 and not s.speed then s.acc = 0 break end -- a slow device: the race waits for it
		end
		f = s.acc / Race.DT
		for _, e in ipairs(race:drain()) do show.event(s, e) end
	end
	for i, k in ipairs(race.karts) do s.views[i]:pose(race, k, f, dt, not s:near(k)) end
	for i, k in ipairs(race.karts) do s.fxs[i]:update(race, k, dt, s:near(k)) end
	if s.gview then
		local x, y, z, yaw = ghost.at(s.ghost, race.phase == "count" and 0 or race.time)
		if x then s.gview:ghost(x, y, z, yaw, dt, race.time) elseif not s.gone then s.gone = true s.gview:ghost(0, -300, 0, 0, dt, 0) end
	end
	fx.update(dt, race.time + s.t)
	shards.update(dt)
	if s.state == "run" and s.me then
		local k, v = s.me, s.views[s.me.n]
		if k.finished then
			-- around the winner
			s.st = s.st + dt
			local e = min(1, s.st / 1.8)
			e = e * e * (3 - 2 * e)
			local a = v.yaw + pi - (pi - 0.55) * e + sin(s.st * 0.4) * 0.3 * e
			local r = 6.2
			local x, z = v.x + sin(a) * r, v.z + cos(a) * r
			local y = v.y + 1.9
			local yaw = math.atan2(v.x - x, v.z - z)
			-- the right half of the screen belongs to the table
			local w, h = window.get_size()
			local off = -0.36 * e * math.tan(0.475) * w / max(h, 1) * r * (s.cfg.mirror and -1 or 1)
			cam.place(x + cos(yaw) * off, y, z - sin(yaw) * off, yaw, math.atan2(v.y + 1.25 - y, r), 0.95)
		else cam.follow(v, k, dt, app.ctl.back and k.item == nil) end
		world.look(k.prog)
		sounds(dt)
	else sounds(dt) end
	s.ents:update(dt, cam.state.x or 0, cam.state.z or 0)
end

return M
