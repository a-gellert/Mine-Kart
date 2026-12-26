-- Game objects with one model: models.new("coin", pos, rot, scale) -> { id, url }
local M = {}
local v3, ONE = vmath.vector3, vmath.vector3(1)
local TINT, ANIM, P1, P2 = hash("tint"), hash("anim"), hash("paint1"), hash("paint2")
local pool, count = {}, {}

function M.new(name, pos, rot, scale)
	local id = factory.create("/objects#" .. name, pos or v3(), rot or vmath.quat(), nil, scale or ONE)
	return { id = id, url = name ~= "node" and msg.url(nil, id, "m") or nil, name = name }
end

--- Things that come and go are hidden and used again.
function M.take(name)
	local p = pool[name]
	if p and #p > 0 then
		local o = p[#p]
		p[#p] = nil
		go.set(o.url, TINT, o.tint0 or vmath.vector4(1))
		msg.post(o.url, "enable")
		return o
	end
	return M.new(name, v3(0, -200, 0))
end

function M.give(o)
	msg.post(o.url, "disable")
	go.set_position(v3(0, -200, 0), o.id)
	local p = pool[o.name] or {}
	pool[o.name] = p
	p[#p + 1] = o
end

function M.delete(o) if o then go.delete(o.id, true) end end
function M.forget() pool = {} end

function M.tint(o, v) go.set(o.url, TINT, v) end
function M.anim(o, v) go.set(o.url, ANIM, v) end
function M.paint(o, a, b)
	go.set(o.url, P1, a)
	go.set(o.url, P2, b)
end

return M
