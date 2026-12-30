-- Karts on the screen: the body of blocks, the driver and four wheels, moved by the state of the race.
local models = require("src.view.models")
local frames = require("src.data.frames_db")
local mesh = require("src.view.block_mesh")
local paints = require("src.view.paints")
local B = require("src.sim.build")
local T = require("src.sim.track")

local M = {}
M.__index = M
local v3, v4, quat = vmath.vector3, vmath.vector4, vmath.quat
local rot_x, rot_y, rot_z = vmath.quat_rotation_x, vmath.quat_rotation_y, vmath.quat_rotation_z
local sin, cos, abs, max, min, floor, atan2, atan, exp, pi = math.sin, math.cos, math.abs, math.max, math.min, math.floor, math.atan2, math.atan, math.exp, math.pi
local TINT, ANIM = hash("tint"), hash("anim")
local HALF = rot_y(pi)
M.SCALE = 1.22
local WHEEL_R, WHEEL_W = 0.40, 0.38
local function wrap(a) return (a + pi) % (2 * pi) - pi end

--- look: { driver, kart, levels, paint1, paint2, build = blueprint } -> a kart that can be moved with :pose()
function M.new(look)
	local g = frames.list[look.kart]
	local s = M.SCALE
	local root = models.new("node", v3(), quat(), v3(s))
	local ch = models.new("node")
	go.set_parent(ch.id, root.id)
	local self = setmetatable({ root = root, ch = ch, geo = g, parts = {}, wheels = {}, spin = 0, squash = 0, sv = 0, wob = 0, wv = 0, roll = 0, pitch = 0,
		light = v3(1), flash = 0, tint = v4(1, 1, 1, 0), nod = 0, hands = 0, look = look }, M)
	local L = look.levels or {}
	local a = look.paint1 or paints.hex(g.paint[1])
	local b = look.paint2 or paints.hex(g.paint[2])
	self.paint1, self.paint2 = a, b
	local function add(name, parent, pos, rot, scale)
		local o = models.new(name, pos, rot, scale)
		go.set_parent(o.id, parent.id)
		models.paint(o, a, b)
		self.parts[#self.parts + 1] = o
		return o
	end
	self.body = add("block", ch)
	self.stage = (L.engine or 0) > 0 and floor((L.engine - 1) / 2) or 0
	local at = {}
	for _, q in ipairs(look.build and B.decode(look.kart, look.build) or g.stock) do at[q[1]] = q[2] end
	self:blocks(at)
	self.driver = add("driver_" .. look.driver, ch, v3(frames.seat[1], frames.seat[2], frames.seat[3]))
	local st = ({ [0] = 0, 0, 1, 1, 2, 2 })[L.tires or 0]
	for n, q in ipairs({ g.wheels.front, g.wheels.rear }) do
		for side = 1, -1, -2 do
			local x, z, r, w = q[1] * side, q[2], q[3], q[4]
			local o
			if g.wheels.hover then o = add("disc" .. st, root, v3(x, 0.22, z), nil, v3(r / WHEEL_R, 1, r / WHEEL_R))
			else o = add("wheel" .. st, root, v3(x, r, z), nil, v3(w / WHEEL_W * (1 + 0.08 * st), r / WHEEL_R, r / WHEEL_R)) end
			self.wheels[#self.wheels + 1] = { o = o, front = n == 1, side = side, r = r, x = x, z = z, y = g.wheels.hover and 0.22 or r }
		end
	end
	self.shadow = models.new("shadow")
	return self
end

--- Another set of blocks: at[key] = block id.
function M:blocks(at)
	local fresh = not self.res
	self.res = mesh.buffer(self.geo, at, self.stage, self.res)
	if fresh then go.set(self.body.url, "vertices", self.res) end
end

--- Middle of a cell in the world.
function M:cell(k)
	local x, y, z = frames.at(k)
	return go.get_world_position(self.ch.id) + vmath.rotate(go.get_world_rotation(self.ch.id), v3((x - 5) * 0.2, y * 0.2 + 0.1, (z - 7) * 0.2)) * M.SCALE
end

function M:delete()
	go.delete(self.root.id, true)
	models.delete(self.shadow)
	mesh.release(self.res)
end

function M:set_tint(r, g, b, flash)
	local t = self.tint
	if abs(t.x - r) + abs(t.y - g) + abs(t.z - b) + abs(t.w - flash) < 0.03 then return end
	t.x, t.y, t.z, t.w = r, g, b, flash
	local v = v4(r, g, b, flash)
	-- the blocks of a ghost have no light of the place
	for _, o in ipairs(self.parts) do if not (self.plain and o == self.body) then go.set(o.url, TINT, v) end end
end

--- Stands still: garage and podium. yaw in radians.
function M:stand(pos, yaw, t, hands, scale)
	go.set_position(pos, self.root.id)
	go.set_scale(v3(M.SCALE * (scale or 1)), self.root.id)
	go.set_rotation(rot_y(yaw), self.root.id)
	self.hands = hands or 0
	go.set(self.driver.url, ANIM, v4(sin(t * 0.9) * 0.4, sin(t * 3.1) * 0.25, sin(t * 1.7) * 0.05, self.hands))
	go.set_scale(v3(1 + sin(t * 4) * 0.004, 1 + sin(t * 4 + 1) * 0.010, 1), self.ch.id)
	if self.geo.wheels.hover then
		go.set_position(v3(0, 0.05 * sin(t * 2), 0), self.ch.id)
		for i, w in ipairs(self.wheels) do go.set_rotation(rot_y(t * 3), w.o.id) end
	else
		for _, w in ipairs(self.wheels) do
			local q = rot_y(w.front and -sin(t * 0.9) * 0.4 or 0)
			go.set_rotation(w.side < 0 and q * HALF or q, w.o.id)
		end
	end
	go.set_position(v3(pos.x, pos.y + 0.03, pos.z), self.shadow.id)
	go.set_rotation(rot_y(yaw), self.shadow.id)
	go.set_scale(v3(3.0, 1, 4.0), self.shadow.id)
end

--- Another material for all the parts and one for the blocks: the ghost of the time trial.
function M:material(m, blocks)
	for _, o in ipairs(self.parts) do go.set(o.url, "material", o == self.body and blocks or m) end
	go.set_scale(v3(0.001), self.shadow.id)
end
--- Turns into a ghost for a while and back.
function M:haunt(m, blocks)
	if m then
		self.plain = {}
		for i, o in ipairs(self.parts) do self.plain[i] = go.get(o.url, "material") go.set(o.url, "material", o == self.body and blocks or m) end
	elseif self.plain then
		for i, o in ipairs(self.parts) do go.set(o.url, "material", self.plain[i]) end
		self.plain = nil
		for _, o in ipairs(self.parts) do models.paint(o, self.paint1, self.paint2) end
		self.tint.w = -1
	end
end
function M:ghost(x, y, z, yaw, dt, t)
	go.set_position(v3(x, y, z), self.root.id)
	go.set_rotation(rot_y(yaw), self.root.id)
	self.spin = (self.spin + dt * 40) % (2 * pi)
	local rx = rot_x(self.spin)
	for _, w in ipairs(self.wheels) do go.set_rotation(self.geo.wheels.hover and rot_y(t * 9) or w.side < 0 and rx * HALF or rx, w.o.id) end
end

local function ground_light(track, k, out)
	local list = track.data.light[k.road]
	if not list then return end
	local r = track.roads[k.road]
	local row = floor((k.i - 1) / 2) * 9
	local f = max(-1, min(1, k.u / (0.6 * (k.u < 0 and r.wl[k.i] or r.wr[k.i]))))
	local a, b, t = 3, 6, f
	if f < 0 then a, b, t = 0, 3, f + 1 end
	out.x = ((list[row + a + 1] or 60) * (1 - t) + (list[row + b + 1] or 60) * t) / 60
	out.y = ((list[row + a + 2] or 60) * (1 - t) + (list[row + b + 2] or 60) * t) / 60
	out.z = ((list[row + a + 3] or 60) * (1 - t) + (list[row + b + 3] or 60) * t) / 60
end
local lit = v3(1)

--- k: kart of the simulation, f: fraction of a step for smooth motion.
function M:pose(race, k, f, dt, far)
	local track = race.track
	if k.out then -- the others vanish at once, the kart of a player stays where it fell apart
		if not k.human then
			if not self.gone then self.gone = true go.set_position(v3(0, -400, 0), self.root.id) go.set_scale(v3(0.001), self.shadow.id) end
			return
		end
	end
	local x, y, z = k.ox + (k.x - k.ox) * f, k.oy + (k.y - k.oy) * f, k.oz + (k.z - k.oz) * f
	local yaw = k.oyaw + wrap(k.yaw - k.oyaw) * f
	local slip = k.oslip + (k.slip - k.oslip) * f
	self.x, self.y, self.z, self.yaw = x, y, z, yaw - slip
	-- slope under the wheels
	local r = track.roads[k.road]
	local i = k.i
	local rel = wrap(yaw - slip - r.yaw[i])
	local crel, srel = cos(rel), sin(rel)
	local pitch, roll
	local e = 1 - exp(-dt * 12)
	if k.ground then
		local _, y1 = track:point(k.road, k.s + 1.1, k.u)
		local _, y0 = track:point(k.road, max(k.s - 1.1, r.closed and -1e9 or 0), k.u)
		local slope = (y1 - y0) / 2.2
		local tilt = (k.u > -r.wl[i] and k.u < r.wr[i]) and r.tilt[i] * 0.1 or 0
		pitch = atan(slope * crel - tilt * srel)
		roll = -atan(tilt * crel + slope * srel)
	else
		pitch = max(-0.35, min(0.45, k.vy * 0.035))
		roll = 0
		e = 1 - exp(-dt * 5)
	end
	self.pitch = self.pitch + (pitch - self.pitch) * e
	self.roll = self.roll + (roll - self.roll) * e
	local root = self.root.id
	go.set_position(v3(x, y, z), root)
	go.set_rotation(rot_y(yaw - slip) * rot_x(-self.pitch) * rot_z(self.roll), root)
	-- the body on its springs
	self.sv = self.sv + (-self.squash * 260 - self.sv * 15) * dt
	self.squash = self.squash + self.sv * dt
	local sq = max(-0.28, min(0.28, self.squash))
	local lean = -k.st * 0.055 - k.drift * 0.07
	local bob = (k.ground and k.off and abs(k.v) > 4) and sin(race.time * 46 + k.n) * 0.035 or sin(race.time * 38 + k.n * 2) * 0.006
	if k.flat > 0 then lean = lean + sin(race.time * 21) * 0.07 end
	local q = rot_z(lean) * rot_x(-(k.boost > 0 and 0.07 or 0) + (k.inp.brake and k.v > 3 and 0.05 or 0))
	local cy = sq * 0.5 + bob
	if self.geo.wheels.hover then cy = cy + 0.05 * sin(race.time * 5 + k.n) end
	if k.stun > 0 then
		local p = 1 - k.stun / k.stun0
		if k.stunkind == "spin" then q = q * rot_y((1 - (1 - p) ^ 2) * 4 * pi)
		elseif k.stunkind == "flip" then
			q = rot_x(-p * 4 * pi)
			cy = cy + 0.6 * sin(p * pi)
		elseif k.stunkind == "stall" then cy = cy + sin(race.time * 70) * 0.05 end
	elseif k.trick and k.air < 0.55 then
		q = q * rot_y(-(k.air / 0.55) * 2 * pi * (k.st >= 0 and 1 or -1))
	elseif k.star > 0 and k.star_kind == "roll" then
		q = rot_x(race.time * 13)
		cy = cy + 0.25
	end
	if k.star > 0 and k.star_kind == "roll" or k.stun > 0 and k.stunkind == "flip" then
		-- around the middle of the body, not around the wheels
		local c = vmath.rotate(q, v3(0, 0.6, 0))
		go.set_position(v3(-c.x, 0.6 - c.y + cy, -c.z), self.ch.id)
	else go.set_position(v3(0, cy, 0), self.ch.id) end
	go.set_rotation(q, self.ch.id)
	go.set_scale(v3(1 - sq * 0.5, 1 + sq, 1 - sq * 0.4), self.ch.id)
	-- wheels
	self.spin = (self.spin + k.v * dt * 2.3 + (k.stun > 0 and 9 * dt or 0)) % (2 * pi)
	if not far then
		local steer = rot_y(-k.st * 0.42 + (k.drift ~= 0 and k.drift * 0.35 or 0))
		local rx = rot_x(self.spin)
		for n = 1, 4 do
			local w = self.wheels[n]
			if self.geo.wheels.hover then go.set_rotation(rot_y(race.time * 9), w.o.id)
			else
				local qw = w.front and steer * rx or rx
				go.set_rotation(w.side < 0 and qw * HALF or qw, w.o.id)
			end
			if not k.ground then go.set_position(v3(w.x, w.y - 0.10, w.z), w.o.id) w.low = true
			elseif w.low then go.set_position(v3(w.x, w.y, w.z), w.o.id) w.low = false end
		end
		-- springy bits and the driver
		local push = (k.v - (self.pv or k.v)) * 1.2 - k.st * 0.5 * dt * 60 * 0.03
		self.pv = k.v
		self.wv = self.wv + (-self.wob * 130 - self.wv * 5 + push * 26 - (k.ground and 0 or k.vy * 3)) * dt
		self.wob = max(-1.6, min(1.6, self.wob + self.wv * dt))
		local hands = (k.trick or k.finished or k.glide) and 1 or 0
		self.hands = self.hands + (hands - self.hands) * (1 - exp(-dt * 10))
		local nod = k.boost > 0 and -0.14 or k.stun > 0 and sin(race.time * 20) * 0.2 or 0
		self.nod = self.nod + (nod - self.nod) * e
		local st = k.st + k.drift * 0.6
		go.set(self.driver.url, ANIM, v4(max(-1.4, min(1.4, st)), self.wob, self.nod, self.hands))
	end
	-- light of the place, blinking when safe after a hit
	ground_light(track, k, lit)
	self.light = self.light + (lit - self.light) * min(1, dt * 8)
	local flash = self.flash
	if k.inv > 0 and k.stun <= 0 and k.shield <= 0 and floor(race.time * 11) % 2 == 0 then flash = max(flash, 0.45) end
	self.flash = max(0, self.flash - dt * 4)
	local L = self.light
	self:set_tint(L.x, L.y, L.z, flash)
	-- the shadow
	if k.nofloor or k.resp > 1.0 and not k.out then go.set_scale(v3(0.001), self.shadow.id)
	else
		local a, b, t = T.locate(r, k.s)
		local h = track:height(k.road, a, b, t, r.closed and k.s % r.length or k.s, k.u)
		local up = max(0, y - h)
		local s = 1 / (1 + up * 0.22)
		go.set_position(v3(x, h + 0.035, z), self.shadow.id)
		go.set_rotation(rot_y(yaw - slip) * rot_x(-self.pitch) * rot_z(self.roll), self.shadow.id)
		go.set_scale(v3(2.75 * s, 1, 3.75 * s), self.shadow.id)
	end
end

return M
