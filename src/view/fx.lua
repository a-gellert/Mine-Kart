-- Effects: bursts of particles, rings of light, everything that hangs on a kart (sparks, jets, bubble, ice, cloud, rocket).
local models = require("src.view.models")
local trails = require("src.view.trails")
local cam = require("src.view.camera")
local M = {}
local v3, v4 = vmath.vector3, vmath.vector4
local rot_x, rot_y = vmath.quat_rotation_x, vmath.quat_rotation_y
local sin, cos, abs, max, min, floor, pi = math.sin, math.cos, math.abs, math.max, math.min, math.floor, math.pi
local TINT = hash("tint")

M.TIER = { v4(0.25, 0.65, 1.0, 1), v4(1.0, 0.55, 0.10, 1), v4(1.0, 0.30, 0.90, 1) }
local JET = {
	drift1 = v4(0.08, 0.45, 1, 1), drift2 = v4(1, 0.42, 0.04, 1), drift3 = v4(1, 0.14, 0.75, 1), nitro = v4(0.04, 0.48, 1, 1), pad = v4(1, 0.58, 0.06, 1),
	start = v4(1, 0.38, 0.05, 1), trick = v4(1, 0.20, 0.75, 1), fire = v4(1, 0.35, 0.05, 1), star = v4(1, 0.68, 0.08, 1), draft = v4(0.22, 0.62, 1, 1), ice = v4(0.20, 0.75, 1, 1),
	wave = v4(0.25, 0.80, 1, 1), cat = v4(0.80, 0.50, 1, 1), ghost = v4(0.55, 0.50, 1, 1), hook = v4(1, 0.80, 0.40, 1), sheep = v4(0.45, 1, 0.30, 1),
}
local SURF = { default = v4(0.95, 0.84, 0.62, 1), jungle = v4(0.55, 0.72, 0.30, 1), candy = v4(1, 0.85, 0.92, 1), snow = v4(0.95, 0.98, 1, 1), mine = v4(0.62, 0.50, 0.46, 1), neon = v4(0.45, 0.50, 0.75, 1),
	desert = v4(0.96, 0.78, 0.48, 1), farm = v4(0.80, 0.66, 0.36, 1), castle = v4(0.48, 0.56, 0.62, 1), sky = v4(0.95, 0.95, 1, 1) }

local pool, at, N, rings = {}, 0, 12, {}

function M.init()
	for i = 1, N do pool[i] = factory.create("/fx#once") end
	trails.init(factory.create("/fx#trail"))
end
function M.start() trails.clear() end
function M.stop()
	for _, r in ipairs(rings) do models.give(r.o) end
	rings = {}
	trails.clear()
	trails.update(0)
end

local function rainbow(t)
	local function c(p) return 0.5 + 0.5 * cos(t * 5 + p) end
	return v4(c(0), c(2.1), c(4.2), 1)
end

local WHITE = v4(1)
--- A burst turned to the camera.
function M.play(name, x, y, z, scale, tint)
	at = at % N + 1
	local id = pool[at]
	go.set_position(v3(x, y, z), id)
	local s = cam.state
	if cam.count == 2 then -- to the player who is closer
		local b = cam.states[2]
		if (x - (b.x or 0)) ^ 2 + (z - (b.z or 0)) ^ 2 < (x - (s.x or 0)) ^ 2 + (z - (s.z or 0)) ^ 2 then s = b end
	end
	go.set_rotation(rot_y((s.look or 0) + pi), id)
	go.set_scale(scale or 1, id)
	local url = msg.url(nil, id, name)
	particlefx.play(url)
	if tint then for _, e in ipairs(M.emitters[name] or {}) do particlefx.set_constant(url, e, TINT, tint) end end
end

--- A ring of light on the ground.
function M.ring(x, y, z, r0, r1, life, color)
	local o = models.take("ring")
	go.set_position(v3(x, y + 0.15, z), o.id)
	go.set_scale(v3(r0, 1, r0), o.id)
	models.anim(o, v4(0.6, x, 0.2, 0.8))
	rings[#rings + 1] = { o = o, t = 0, r0 = r0, r1 = r1, life = life, c = color }
end

-- ------------------------------------------------------------------- one kart
local K = {}
K.__index = K

function M.kart(view, theme)
	local id = factory.create("/fx#kart")
	go.set_parent(id, view.root.id)
	local self = setmetatable({ id = id, view = view, on = {}, jets = {}, theme = theme, jet = 0, icy = 0, bub = 0, cld = 0, rock = 0 }, K)
	for i = 1, 2 do
		local o = models.new("jet")
		go.set_parent(o.id, view.ch.id)
		local s = i == 1 and 1 or -1
		self.jets[i] = { o = o, x = s * 0.11, y = 0.30, z = -1.32 } -- the pipe of the frame
		go.set_position(v3(self.jets[i].x, self.jets[i].y, self.jets[i].z), o.id)
		msg.post(o.url, "disable")
	end
	return self
end

function K:url(name) return msg.url(nil, self.id, name) end
function K:loop(name, want, tint)
	local key = want and (tint or true) or nil
	if self.on[name] == key then return end
	if want then
		if not self.on[name] then particlefx.play(self:url(name)) end
		if tint then for _, e in ipairs(M.emitters[name]) do particlefx.set_constant(self:url(name), e, TINT, tint) end end
	else particlefx.stop(self:url(name)) end
	self.on[name] = key
end

local function hang(self, field, model, parent, want, dt, setup)
	local k = self[field]
	local goal = want and 1 or 0
	if k == goal and k == 0 then return end
	k = goal > k and min(1, k + dt * 6) or max(0, k - dt * 8)
	if goal > 0 and not self[model] then
		self[model] = models.take(model)
		go.set_parent(self[model].id, parent)
		if setup then setup(self[model]) end
	end
	self[field] = k
	if k == 0 and self[model] then
		go.set_parent(self[model].id, nil)
		models.give(self[model])
		self[model] = nil
	end
	return self[model], k
end

local BUB = v4(1, 1, 1, 1)
function K:update(race, k, dt, near)
	local view, t = self.view, race.time
	local moving = k.v > 6 and k.ground and k.resp <= 0
	self:loop("drift", near and k.drift ~= 0 and k.tier > 0 and k.ground, M.TIER[k.tier])
	self:loop("smoke", near and k.drift ~= 0 and k.ground and k.tier == 0)
	self:loop("dust", near and k.off and moving, SURF[self.theme] or SURF.default)
	self:loop("stun", near and (k.stun > 0 and k.stunkind ~= "freeze" or k.flat > 0))
	self:loop("magic", near and (k.star > 0 or k.magnet > 0 or k.ghost > 0 or k.rkind ~= nil), k.star > 0 and JET.star or JET.cat)
	self:loop("gloom", near and (k.storm > 0 or k.tied > 0))
	-- jets
	local power = (k.boost > 0 or k.rocket > 0) and 1 or 0
	self.jet = self.jet + (power - self.jet) * min(1, dt * (power > 0 and 16 or 7))
	local mine = k.rkind or view.look.trail
	local c = mine == "rainbow" and rainbow(t) or mine or JET[k.bkind] or JET.nitro
	self:loop("jet", near and self.jet > 0.3)
	if self.jet > 0.03 then
		if not self.lit then self.lit = true for _, j in ipairs(self.jets) do msg.post(j.o.url, "enable") end end
		for i, j in ipairs(self.jets) do
			local s = self.jet * (1 + 0.14 * sin(t * 61 + i * 2)) * (k.rocket > 0 and 1.8 or 1)
			go.set_scale(v3(0.46 * s, 0.46 * s, 1.75 * s + 0.01), j.o.id)
			if j.c ~= c and (mine ~= "rainbow" or floor(t * 12) ~= j.q) then j.q = floor(t * 12) j.c = c models.tint(j.o, v4(c.x, c.y, c.z, 0.72)) models.anim(j.o, v4(1.5, i * 3, 0.35, 0.75)) end
		end
	elseif self.lit then self.lit = false for _, j in ipairs(self.jets) do msg.post(j.o.url, "disable") end end
	-- ribbons behind the rear wheels
	local rear = view.geo.wheels.rear
	local s = view.SCALE
	local on = (k.drift ~= 0 and k.tier > 0 and M.TIER[k.tier]) or (power > 0 and c) or nil
	if k.resp > 0 or not k.ground and k.hop then on = nil end
	local fx, fz = sin(view.yaw), cos(view.yaw)
	for side = 1, -1, -2 do
		local x = view.x + (fx * rear[2] + fz * rear[1] * side) * s
		local z = view.z + (fz * rear[2] - fx * rear[1] * side) * s
		trails.feed(k.n * 4 + side, x, view.y + 0.14, z, fz * (k.rkind and 0.7 or 0.26), -fx * (k.rkind and 0.7 or 0.26), on and near and v4(on.x, on.y, on.z, 0.62) or nil, t)
	end
	-- things over the kart
	local o, q = hang(self, "bub", "bubble", view.ch.id, k.shield > 0, dt, function(m) models.anim(m, v4(0.5, k.n, 0, 0)) go.set_position(v3(0, 0.66, 0), m.id) go.set_rotation(vmath.quat(), m.id) end)
	if o then
		go.set_scale(v3(1.42 * q * (1 + 0.02 * sin(t * 5))), o.id)
		local a = k.shield < 2 and floor(t * 9) % 2 == 0 and 0.45 or 1
		if a ~= self.ba then self.ba = a models.tint(o, v4(1, 1, 1, a)) end
	end
	o, q = hang(self, "icy", "ice", view.root.id, k.stun > 0 and k.stunkind == "freeze", dt, function(m) go.set_position(v3(), m.id) go.set_rotation(vmath.quat(), m.id) end)
	if o then go.set_scale(v3(1.05 * q, 1.0 * q, 1.35 * q), o.id) end
	o, q = hang(self, "cld", "cloud", view.root.id, k.storm > 0, dt)
	if o then
		go.set_position(v3(sin(t * 2.3) * 0.15, 2.15 + sin(t * 3.1) * 0.08, 0), o.id)
		go.set_rotation(rot_y(pi + sin(t * 1.3) * 0.3), o.id)
		go.set_scale(v3(0.85 * q), o.id)
	end
	o, q = hang(self, "rock", "rocket", view.root.id, k.rocket > 0 and not k.rkind, dt, function(m) go.set_position(v3(0, 0.42, 0.2), m.id) go.set_rotation(vmath.quat(), m.id) end)
	if o then go.set_scale(v3(1.05 * q, 1.05 * q, 1.15 * q), o.id) end
end

-- What hangs on the kart goes away together with it: an object taken off in the same frame would be deleted all the same,
-- so it must not get back to the stock.
function K:delete()
	for _, m in ipairs({ "bubble", "ice", "cloud", "rocket" }) do self[m] = nil end
end

function M.update(dt, t)
	for i = #rings, 1, -1 do
		local r = rings[i]
		r.t = r.t + dt
		local f = r.t / r.life
		if f >= 1 then
			models.give(r.o)
			table.remove(rings, i)
		else
			local e = 1 - (1 - f) ^ 3
			local s = r.r0 + (r.r1 - r.r0) * e
			go.set_scale(v3(s, 1 + 2 * (1 - f), s), r.o.id)
			models.tint(r.o, v4(r.c.x, r.c.y, r.c.z, 1.3 * (1 - f)))
		end
	end
	trails.update(t)
end

--- The air of the place in front of the camera.
local air = {}
function M.air(name, two)
	for _, id in ipairs(air) do go.delete(id) end
	air = {}
	if not name then return end
	for n = 1, two and 2 or 1 do
		air[n] = factory.create("/fx#air")
		go.set_parent(air[n], n == 1 and "/camera" or "/camera2")
		particlefx.play(msg.url(nil, air[n], name))
	end
end

M.emitters = require("src.data.gen.fx_emitters")
return M
