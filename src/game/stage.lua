-- The kart of the player between races: stands on the road of the place that is loaded, turns after the finger. Also the podium.
local KartView = require("src.view.karts")
local T = require("src.sim.track")
local cam = require("src.view.camera")
local fx = require("src.view.fx")
local paints = require("src.view.paints")
local data = require("src.data.tracks")
local themes = require("src.data.themes_db")
local W = require("src.game.workshop")
local models = require("src.view.models")
local mesh = require("src.view.block_mesh")
local frames = require("src.data.frames_db")
local shards = require("src.view.shards")
local M = {}
local v3 = vmath.vector3
local sin, cos, min, max, pi = math.sin, math.cos, math.min, math.max, math.pi
local AT = 16 -- metres after the start line

local s = { t = 0, spin = 0.5, off = 0, dist = 6.0 }
M.state = s

local function drop()
	for _, q in ipairs(s.list or {}) do q.v:delete() end
	s.list = {}
end
local function no_mark() if s.mark then models.delete(s.mark) s.mark, s.mark_id = nil, nil end end
function M.stop() drop() no_mark() shards.clear() s.id, s.work = nil, nil fx.air(nil) end

local function key(l) return table.concat({ l.driver, l.kart, l.paint or "", l.trail or "", l.build or "", l.levels.engine, l.levels.accel, l.levels.tires, l.levels.turbo }, ":") end

-- Everybody looks to the sunny side: the camera has the sun behind its shoulder.
local function sunny(id) local d = themes[id].sun_dir return math.atan2(d[1], d[3]) + (themes[id].stage or 0.45) end

--- One kart in front of the start gate.
function M.show(id, look, soft)
	local k = key(look)
	if s.id == id and s.key == k and s.kind == "one" then return end
	local fresh = s.id ~= id
	drop()
	if fresh then
		s.track = T.new(data[id])
		fx.air(themes[id].air)
		msg.post("@render:", "mirror", { on = false })
	end
	s.id, s.key, s.kind = id, k, "one"
	local x, y, z = s.track:point(1, AT, 0)
	local yaw = sunny(id) - 0.55
	s.list[1] = { v = KartView.new(paints.dress(look)), x = x, y = y, z = z, yaw = yaw, hands = 0, pop = soft and 0.2 or 1, place = 1 }
	s.x, s.y, s.z, s.yaw = x, y, z, yaw
end

--- Three winners: looks from the first to the third.
function M.podium(id, looks)
	drop()
	if s.id ~= id then
		s.track = T.new(data[id])
		fx.air(themes[id].air)
		msg.post("@render:", "mirror", { on = false })
	end
	s.id, s.kind, s.key, s.t0 = id, "podium", nil, 0
	local yaw = sunny(id)
	local ox, oy, oz = s.track:point(1, AT, 0)
	s.x, s.y, s.z, s.yaw = ox, oy, oz, yaw
	for i, l in ipairs(looks) do
		local a, b = i == 1 and 1.5 or -0.5, i == 1 and 0 or i == 2 and -3.7 or 3.7
		local x, y, z = ox + sin(yaw) * a + cos(yaw) * b, oy, oz + cos(yaw) * a - sin(yaw) * b
		s.list[i] = { v = KartView.new(paints.dress(l)), x = x, y = y, z = z, yaw = yaw + (i == 2 and 0.28 or i == 3 and -0.28 or 0), hands = 1, pop = 1, place = i }
	end
	s.boom = 0
end

function M.pop() if s.list and s.list[1] then s.list[1].pop = 0.55 s.happy = 1.2 fx.play("sparkle", s.x, s.y + 1, s.z, 1.6) end end
function M.drag(d, dy)
	s.spin = s.spin + d
	s.idle = 0
	if s.work then s.tilt = max(-0.05, min(1.35, s.tilt - (dy or 0))) end
end

-- ================================================================ the workshop
--- The kart stands still, the camera goes around and over it.
function M.work(on)
	if on and not s.work then s.tilt, s.zoom = 0.42, 1 end
	if not on then no_mark() end
	s.work = on or nil
end
function M.zoom(k) if s.work then s.zoom = max(0.55, min(1.5, s.zoom * k)) end end
--- Shows the blocks of the workshop. cells: what has just been put or taken off.
function M.rebuild(what, cells)
	local q = s.list and s.list[1]
	if not q then return end
	q.v:blocks(W.at)
	for _, c in ipairs(cells or {}) do
		local p = q.v:cell(c[1])
		if what == "erase" then shards.throw(c[2], p, v3((p.x - q.x) * 3, 4, (p.z - q.z) * 3), q.y, q.v.paint1, q.v.paint2, q.v.light)
		else fx.play("land", p.x, p.y - 0.1, p.z, 0.35) end
	end
end
--- Point of the screen (0..1 from the left bottom corner) -> cell of the kart and the free one in front of it.
function M.pick(px, py)
	local q = s.list and s.list[1]
	if not (q and s.eye) then return nil end
	local e = s.eye
	local w, h = window.get_size()
	local t = math.tan(go.get("/camera#camera", "fov") / 2)
	local a, b = (px * 2 - 1) * t * w / max(h, 1), (py * 2 - 1) * t
	local d = vmath.rotate(vmath.quat_rotation_y(e.yaw + pi) * vmath.quat_rotation_x(e.pitch), v3(a, b, -1))
	local back = vmath.quat_rotation_y(-q.yaw)
	local o = vmath.rotate(back, v3(e.x - q.x, e.y - q.y, e.z - q.z)) * (1 / KartView.SCALE)
	d = vmath.normalize(vmath.rotate(back, d))
	return W.ray(o.x, o.y, o.z, d.x, d.y, d.z)
end
--- A blinking block where the mouse points: what will be put or taken off.
function M.hover(px, py)
	local hit, side
	if px then hit, side = M.pick(px, py) end
	local k, id = side, W.block
	if W.tool == "erase" then k, id = W.at[hit or 0] and hit, W.at[hit or 0] elseif k and (not require("src.sim.build").free(W.kart, k) or W.at[k]) then k = nil end
	if not k then no_mark() return end
	local q = s.list[1]
	if not s.mark then s.mark = models.new("block") go.set_parent(s.mark.id, q.v.root.id) end
	if s.mark_id ~= id then
		s.mark_id = id
		go.set(s.mark.url, "vertices", mesh.cube(id))
		models.paint(s.mark, q.v.paint1, q.v.paint2)
	end
	local x, y, z = frames.at(k)
	local big = W.tool == "erase" and 1.1 or 0.96
	go.set_position(v3((x - 5) * 0.2, y * 0.2 + 0.1 - mesh.CUBE_Y * big, (z - 7) * 0.2), s.mark.id)
	go.set_scale(v3(big), s.mark.id)
end
--- off: where the kart stands on the screen, -1 left edge … 1 right edge; dist: metres; low: how much the kart is lifted, metres
function M.where() return s.x, s.y, s.z, s.yaw end
function M.frame(off, dist, low) s.woff, s.wdist, s.low = off, dist, low end

function M.update(dt)
	if not s.id then return end
	s.t = s.t + dt
	s.idle = (s.idle or 9) + dt
	if s.idle > 3 and not s.work then s.spin = s.spin + (0.55 + 0.35 * sin(s.t * 0.25) - s.spin) * min(1, dt * 0.8) end
	s.off = s.off + ((s.woff or 0) - s.off) * min(1, dt * 6)
	s.dist = s.dist + ((s.wdist or 6) - s.dist) * min(1, dt * 6)
	s.lift = (s.lift or 0) + ((s.low or 0) - (s.lift or 0)) * min(1, dt * 6)
	s.happy = max(0, (s.happy or 0) - dt)
	shards.update(dt)
	if s.mark then models.tint(s.mark, vmath.vector4(1, 1, 1, 0.30 + 0.25 * sin(s.t * 9))) end
	for _, q in ipairs(s.list) do
		q.pop = min(1, q.pop + dt * 3.2)
		local k = 1 + 0.22 * sin(q.pop * pi) * (q.pop < 1 and 1 or 0)
		q.v:stand(v3(q.x, q.y, q.z), q.yaw, s.work and 0 or s.t + q.place, q.hands > 0 and 1 or s.happy > 0 and 1 or 0, k * (q.pop < 1 and (0.6 + 0.4 * q.pop) or 1))
	end
	if s.kind == "podium" then
		s.t0 = s.t0 + dt
		s.boom = s.boom - dt
		if s.boom <= 0 and s.t0 < 14 then
			s.boom = 0.7
			local a = s.t0 * 2.3
			local b = sin(a * 1.7) * 5
			local x, y, z = s.x + cos(s.yaw) * b, s.y, s.z - sin(s.yaw) * b
			fx.play(s.t0 * 10 % 2 < 1 and "confetti" or "sparkle", x, y + 3.4 + sin(a), z, 1.2)
		end
	end
	-- the camera: in front of the kart, a little below the eyes of the driver
	local a = s.yaw + s.spin * (s.kind == "podium" and 0.35 or 1)
	local d = s.dist
	local cx, cz = s.x + sin(a) * d, s.z + cos(a) * d
	local cy = s.y + (s.kind == "podium" and 2.3 or 1.75)
	local up = s.kind == "podium" and 0.9 or 0.72
	if s.work then
		d = d * s.zoom
		up = 0.95
		cx, cy, cz = s.x + sin(a) * cos(s.tilt) * d, s.y + up + sin(s.tilt) * d, s.z + cos(a) * cos(s.tilt) * d
	end
	local yaw = math.atan2(s.x - cx, s.z - cz)
	-- shift sideways so that panels do not cover the kart
	local w, h = window.get_size()
	local half = math.tan(0.80 / 2) * w / max(h, 1)
	local shift = s.off * half * d
	cx, cz = cx + cos(yaw) * shift, cz - sin(yaw) * shift
	local flat = s.work and cos(s.tilt) * d or d
	local pitch = math.atan2(s.y + up - s.lift - cy, max(0.01, flat))
	s.eye = { x = cx, y = cy, z = cz, yaw = yaw, pitch = pitch }
	cam.place(cx, cy, cz, yaw, pitch, 0.80)
	fx.update(dt, s.t)
end

return M
