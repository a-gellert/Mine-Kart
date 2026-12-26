-- Ribbons of light behind the wheels: one mesh for everybody, rewritten every frame while somebody shines.
local M = {}
local MAX = 1800
local KEEP = 15
local list, res, buf, pos, col, used

function M.init(id)
	list, used = {}, 0
	res = go.get(msg.url(nil, id, "m"), "vertices")
	buf = resource.get_buffer(res)
	pos, col = buffer.get_stream(buf, "position"), buffer.get_stream(buf, "color")
end

--- key: anything; x, y, z: the middle; rx, rz: half of the width as a vector; color: vector4 or nil = the ribbon fades out.
function M.feed(key, x, y, z, rx, rz, color, t)
	local r = list[key]
	if not r then
		if not color then return end
		r = { n = 0, p = {} }
		list[key] = r
	end
	local p = r.p
	if color then
		local last = p[1]
		if last and (x - last.x) ^ 2 + (z - last.z) ^ 2 > 60 then r.p = {} p = r.p last = nil end
		if not last or (x - p[1].bx) ^ 2 + (z - p[1].bz) ^ 2 > 0.5 then
			table.insert(p, 1, { x = x, y = y, z = z, rx = rx, rz = rz, r = color.x, g = color.y, b = color.z, a = color.w, t = t, bx = x, bz = z })
			if #p > KEEP then p[#p] = nil end
		else
			local q = p[1]
			q.x, q.y, q.z, q.rx, q.rz, q.t = x, y, z, rx, rz, t
		end
	end
end

function M.clear() list = {} end

function M.update(t, life)
	if not res then return end
	life = life or 0.42
	local v, c = 0, 0
	local function put(q, side, k)
		pos[v + 1], pos[v + 2], pos[v + 3] = q.x + q.rx * side, q.y, q.z + q.rz * side
		v = v + 3
		col[c + 1], col[c + 2], col[c + 3], col[c + 4] = q.r, q.g, q.b, k
		c = c + 4
	end
	for key, r in pairs(list) do
		local p = r.p
		while #p > 0 and t - p[#p].t > life do p[#p] = nil end
		if #p == 0 then list[key] = nil
		else
			for i = 1, #p - 1 do
				if v / 3 + 12 > MAX then break end
				local a, b = p[i], p[i + 1]
				local ka = math.max(0, 1 - (t - a.t) / life) * a.a
				local kb = math.max(0, 1 - (t - b.t) / life) * b.a
				-- bright in the middle, nothing on the edges
				put(a, -1, 0) put(a, 0, ka) put(b, 0, kb)
				put(a, -1, 0) put(b, 0, kb) put(b, -1, 0)
				put(a, 0, ka) put(a, 1, 0) put(b, 1, 0)
				put(a, 0, ka) put(b, 1, 0) put(b, 0, kb)
			end
		end
	end
	local n = v / 3
	if n == 0 and used == 0 then return end
	for i = v + 1, used * 3 do pos[i] = 0 end
	for i = c + 1, used * 4 do col[i] = 0 end
	used = n
	resource.set_buffer(res, buf)
end

return M
