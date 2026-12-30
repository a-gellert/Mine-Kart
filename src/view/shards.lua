-- Blocks that have fallen off the karts: they fly, jump on the road and melt away.
local models = require("src.view.models")
local mesh = require("src.view.block_mesh")
local M = {}
local v3, v4 = vmath.vector3, vmath.vector4
local sin, cos, max, min, pi = math.sin, math.cos, math.max, math.min, math.pi
local TINT, P1, P2 = hash("tint"), hash("paint1"), hash("paint2")
local rnd = math.random
local MAX = 44
local list, idle = {}, {}

local function take(id)
	local o = table.remove(idle)
	if not o then
		if #list >= MAX then return nil end
		-- the cube turns around its middle: a node carries it
		local n = models.new("node")
		o = models.new("block", v3(0, -mesh.CUBE_Y, 0))
		go.set_parent(o.id, n.id)
		o.node = n
	end
	msg.post(o.url, "enable")
	go.set(o.url, "vertices", mesh.cube(id))
	return o
end

--- p: place, v: speed, floor: height of the road under it.
function M.throw(id, p, v, floor, a, b, light, size)
	local o = take(id)
	if not o then return end
	go.set(o.url, P1, a)
	go.set(o.url, P2, b)
	go.set(o.url, TINT, v4(light.x, light.y, light.z, 0))
	list[#list + 1] = { o = o, p = v3(p), v = v3(v), floor = floor, t = 0, life = 1.5 + rnd() * 0.7, s = size or 1.22, rx = (rnd() - 0.5) * 22, ry = (rnd() - 0.5) * 18, ax = rnd() * 6, ay = rnd() * 6 }
end

--- The blocks of a kart fly away from its middle. e: list of { key, block }.
function M.burst(view, e, k, floor, most)
	local a, b = view.paint1, view.paint2
	local vx, vz = sin(k.yaw) * k.v * 0.55, cos(k.yaw) * k.v * 0.55
	for i, q in ipairs(e) do
		if i > (most or 12) then break end
		local p = view:cell(q[1])
		local dx, dz = p.x - k.x, p.z - k.z
		M.throw(q[2], p, v3(vx + dx * (3 + rnd() * 4), 4 + rnd() * 6, vz + dz * (3 + rnd() * 4)), floor, a, b, view.light)
	end
end

function M.update(dt)
	for i = #list, 1, -1 do
		local q = list[i]
		q.t = q.t + dt
		q.v.y = q.v.y - 24 * dt
		q.p = q.p + q.v * dt
		local r = 0.1 * q.s
		if q.p.y < q.floor + r and q.v.y < 0 then
			q.p.y = q.floor + r
			q.v.x, q.v.y, q.v.z = q.v.x * 0.6, -q.v.y * 0.42, q.v.z * 0.6
			q.rx, q.ry = q.rx * 0.5, q.ry * 0.5
			if q.v.y < 1.2 then q.v.y, q.rx, q.ry, q.ax = 0, 0, 0, math.floor(q.ax / (pi / 2) + 0.5) * pi / 2 end
		end
		q.ax, q.ay = q.ax + q.rx * dt, q.ay + q.ry * dt
		if q.t > q.life then
			msg.post(q.o.url, "disable")
			idle[#idle + 1] = q.o
			table.remove(list, i)
		else
			local n = q.o.node.id
			go.set_position(q.p, n)
			go.set_rotation(vmath.quat_rotation_y(q.ay) * vmath.quat_rotation_x(q.ax), n)
			go.set_scale(v3(max(0.001, q.s * min(1, (q.life - q.t) * 4))), n)
		end
	end
end

function M.clear()
	for _, q in ipairs(list) do go.delete(q.o.node.id, true) end
	for _, o in ipairs(idle) do go.delete(o.node.id, true) end
	list, idle = {}, {}
end

return M
