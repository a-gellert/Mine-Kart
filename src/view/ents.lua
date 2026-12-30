-- Boxes, coins and everything thrown on the road.
local models = require("src.view.models")
local mesh = require("src.view.block_mesh")
local M = {}
M.__index = M
local v3, v4 = vmath.vector3, vmath.vector4
local rot_x, rot_y, rot_z = vmath.quat_rotation_x, vmath.quat_rotation_y, vmath.quat_rotation_z
local sin, cos, max, min, abs, pi = math.sin, math.cos, math.max, math.min, math.abs, math.pi

local MODEL = { slime = "slime", coconut = "coconut", crab = "crab", bomb = "bomb", wave = "wave", gull = "gull", fire = "fire", lamb = "sheep", ball = "ball" }
local SIZE = { slime = 1.25, coconut = 1.35, crab = 1.45, bomb = 1.5, gull = 1.8, fire = 1.25, ball = 1.3 }
local FLAT = { slime = 0, fire = 0 }

function M.new(race)
	local self = setmetatable({ race = race, list = {}, boxes = {}, coins = {} }, M)
	for i, e in ipairs(race.boxes) do
		local o = models.new("box", v3(e.x, e.y + 1.05, e.z))
		models.anim(o, v4(0, i * 1.7, 0, 0))
		local q = models.new("question", v3(e.x, e.y + 1.05, e.z))
		self.boxes[i] = { o = o, q = q, k = 1 }
	end
	self.movers = {}
	for i, e in ipairs(race.movers) do self.movers[i] = { o = models.new(e.model, v3(e.x, e.y, e.z)), sh = models.new("shadow"), x = e.x, z = e.z, a = 0 } end
	for i, e in ipairs(race.coins) do self.coins[i] = { o = models.new("coin", v3(e.x, e.y + 0.75, e.z)), k = 1 } end
	self.loot = {}
	for i, e in ipairs(race.loot) do
		local o = models.new("block", v3(e.x, e.y, e.z))
		go.set(o.url, "vertices", mesh.cube(e.id))
		self.loot[i] = { o = o, k = 1 }
	end
	return self
end

function M:delete()
	for _, q in ipairs(self.loot) do models.delete(q.o) end
	for _, b in ipairs(self.boxes) do models.delete(b.o) models.delete(b.q) end
	for _, c in ipairs(self.coins) do models.delete(c.o) end
	for _, q in ipairs(self.movers) do models.delete(q.o) models.delete(q.sh) end
	for _, q in pairs(self.list) do models.delete(q.o) if q.sh then models.delete(q.sh) end end
	self.list = {}
end

function M:add(e)
	local name = MODEL[e.kind]
	if not name then return end
	local o = models.take(name)
	local q = { o = o, t = 0, e = e }
	if e.kind == "fire" then
		models.tint(o, v4(1, 0.42, 0.06, 1))
		models.anim(o, v4(0.55, e.id * 0.7, 0.35, 0.8))
	elseif e.kind == "slime" then models.paint(o, v4(1), v4(1)) end
	if not FLAT[e.kind] and e.kind ~= "wave" then q.sh = models.take("shadow") end
	self.list[e] = q
end

function M:remove(e)
	local q = self.list[e]
	if not q then return end
	models.give(q.o)
	if q.sh then models.give(q.sh) end
	self.list[e] = nil
end

--- near(x, z, r2): is it close to a camera; things far away are not touched every frame. cx, cz: the eyes the question marks look at.
function M:update(dt, cx, cz, near)
	local race = self.race
	local t = race.time + race.count
	self.t = (self.t or 0) + dt
	t = self.t
	local turn = rot_y(t * 1.6)
	local qx = rot_y(t * 1.6) * rot_x(0.35) * rot_z(0.3)
	for i, e in ipairs(race.boxes) do
		local b = self.boxes[i]
		local dx, dz = e.x - cx, e.z - cz
		if near(e.x, e.z, 14000) then
			local want = e.off > 0 and 0 or 1
			if b.k ~= want then b.k = want > b.k and min(1, b.k + dt * 4) or max(0, b.k - dt * 9) end
			local s = max(0.001, b.k * (1.2 + 0.3 * sin(b.k * pi)))
			local y = e.y + 1.10 + sin(t * 2.2 + i) * 0.12
			go.set_position(v3(e.x, y, e.z), b.o.id)
			go.set_rotation(qx, b.o.id)
			go.set_scale(v3(s), b.o.id)
			go.set_position(v3(e.x, y, e.z), b.q.id)
			go.set_rotation(rot_y(math.atan2(-dx, -dz)), b.q.id)
			go.set_scale(v3(s * 1.05), b.q.id)
		end
	end
	for i, e in ipairs(race.coins) do
		local c = self.coins[i]
		if near(e.x, e.z, 9000) then
			local want = e.off > 0 and 0 or 1
			if c.k ~= want then
				c.k = want > c.k and min(1, c.k + dt * 4) or max(0, c.k - dt * 6)
				go.set_scale(v3(max(0.001, c.k * 1.25)), c.o.id)
			end
			if c.k > 0 then go.set_rotation(rot_y(t * 3.4 + i * 0.5), c.o.id) end
		end
	end
	for i, e in ipairs(race.loot) do -- a block that waits for the player: turns and jumps
		local q = self.loot[i]
		if q.k > 0 then
			if e.off then q.k = max(0, q.k - dt * 7) end
			local s = max(0.001, 4.2 * q.k)
			go.set_position(v3(e.x, e.y - mesh.CUBE_Y * s + 0.95 + 0.16 * sin(t * 3 + i), e.z), q.o.id)
			go.set_rotation(rot_y(t * 2 + i), q.o.id)
			go.set_scale(v3(s), q.o.id)
		end
	end
	-- things that belong to the track. style: walk (waddles across, looks where it goes), roll (a ball, the origin is its middle),
	-- drive (a vehicle, looks along its way), slide (keeps the direction of the road)
	for i, e in ipairs(race.movers) do
		local q = self.movers[i]
		if near(e.x, e.z, 40000) then
			local y, rot, k = e.y, nil, 1
			if e.roll then k = max(0, min(1, e.w * 14, (1 - e.w) * 14)) end
			local mx, mz = e.x - q.x, e.z - q.z
			local d2 = mx * mx + mz * mz
			if d2 > 0.0001 and d2 < 9 then q.yaw = math.atan2(mx, mz) q.a = q.a + math.sqrt(d2) / e.r end
			q.x, q.z = e.x, e.z
			if e.kicked and race.time - e.kicked < 1 then
				local f = race.time - e.kicked
				y = y + 9 * f * (1 - f) * 2
				rot = rot_y(q.yaw or 0) * rot_x(f * 14)
			elseif e.style == "roll" then
				y = y + e.r
				rot = rot_y(q.yaw or 0) * rot_x(q.a)
			elseif e.style == "slide" then rot = rot_y(e.yaw or 0)
			else
				q.look = q.look or q.yaw or 0
				local d = ((q.yaw or 0) - q.look + pi) % (2 * pi) - pi
				q.look = q.look + d * min(1, dt * 6)
				rot = rot_y(q.look)
				if e.style == "walk" then
					rot = rot * rot_z(sin(q.a * 3.2) * 0.12)
					y = y + abs(sin(q.a * 3.2)) * 0.16
				end
			end
			go.set_position(v3(e.x, y, e.z), q.o.id)
			go.set_rotation(rot, q.o.id)
			go.set_scale(v3(max(0.001, k * (e.size or 1))), q.o.id)
			go.set_position(v3(e.x, e.y + 0.05, e.z), q.sh.id)
			go.set_rotation(rot_y(q.look or e.yaw or 0), q.sh.id)
			go.set_scale(v3(e.r * 2.5 * k + 0.001, 1, e.r * 2.5 * k + 0.001), q.sh.id)
		end
	end
	for e, q in pairs(self.list) do
		q.t = q.t + dt
		local s = SIZE[e.kind] or 1
		local x, y, z, rot = e.x, e.y, e.z, nil
		local k = max(0.001, min(1, q.t * 7))
		if e.kind == "coconut" then rot = rot_y(e.yaw) * rot_x(q.t * (e.v > 0 and 14 or -14))
		elseif e.kind == "crab" then
			rot = rot_y(e.yaw + sin(q.t * 22) * 0.18) * rot_z(sin(q.t * 30) * 0.10)
			y = y - 0.3 + abs(sin(q.t * 26)) * 0.16
		elseif e.kind == "bomb" then rot = rot_y(e.yaw) * rot_x(q.t * 7)
		elseif e.kind == "ball" then rot = rot_y(e.yaw) * rot_x(q.t * 16)
		elseif e.kind == "lamb" then rot = rot_y(e.yaw) * rot_x(-sin(e.t * 18) * 0.18)
		elseif e.kind == "gull" then
			rot = rot_y(e.yaw)
			local d = race.track:ahead(e.s, e.target.prog)
			if d < 26 then y = y - (1 - max(d, 0) / 26) * 4.8 end
			local flap = 0.5 + 0.5 * sin(q.t * 16)
			models.anim(q.o, v4(0, 0, 0, flap * 0.4 - 0.15))
		elseif e.kind == "wave" then
			rot = rot_y(e.yaw)
			local g = max(0, min(1, q.t * 3) * min(1, e.life * 2)) -- the life may end below zero, the engine takes no such scale
			go.set_scale(v3(e.w * 1.05, 1.35 * g + 0.01, 1.35), q.o.id)
		elseif e.kind == "slime" then
			rot = rot_y(e.yaw)
			if e.thrown then
				local f = min(1, e.t / 0.5)
				x, z = e.fx + (e.x - e.fx) * f, e.fz + (e.z - e.fz) * f
				y = e.fy + (e.y - e.fy) * f + 10 * f * (1 - f)
			end
		elseif e.kind == "fire" then
			rot = rot_y(e.id)
			k = k * min(1, e.life * 1.6)
		end
		go.set_position(v3(x, y, z), q.o.id)
		if rot then go.set_rotation(rot, q.o.id) end
		if e.kind == "slime" then
			local w = 1 + 0.05 * sin(q.t * 5)
			go.set_scale(v3(s * k * w, s * k * (2 - w), s * k * w), q.o.id)
		elseif e.kind ~= "wave" then go.set_scale(v3(max(s * k, 0.001)), q.o.id) end
		if q.sh then
			local gy = e.kind == "bomb" and e.ty + (e.fy - 1 - e.ty) * (1 - min(1, e.t / e.fuse)) or e.kind == "gull" and e.y - 6 or e.kind == "ball" and e.y - 0.9 or e.kind == "lamb" and e.y - abs(sin(e.t * 9)) * 0.7 or e.y - (e.kind == "coconut" and 0.5 or 0.3)
			go.set_position(v3(x, gy + 0.04, z), q.sh.id)
			go.set_scale(v3(1.7, 1, 1.7), q.sh.id)
		end
	end
end

return M
