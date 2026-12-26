-- Roads of a track. A road (ribbon) is a line of samples about 2 m apart made by tools/kart/blender/build_track.py.
-- Everything on the road is addressed by the ribbon, the distance s along it and the offset u, positive to the right.
-- Ground plane: forward = (sin yaw, cos yaw) in x, z; right = (-cos yaw, sin yaw).
local T = {}
T.__index = T
local floor, sqrt, atan2, max, min, abs = math.floor, math.sqrt, math.atan2, math.max, math.min, math.abs

local function prepare(r)
	local n = r.n
	r.fx, r.fz, r.rx, r.rz, r.yaw, r.curv = {}, {}, {}, {}, {}, {}
	r.length = r.closed and n * r.step or (n - 1) * r.step
	for i = 1, n do
		local a, b = i - 1, i + 1
		if r.closed then a, b = (a - 1) % n + 1, (b - 1) % n + 1 else a, b = max(a, 1), min(b, n) end
		local dx, dz = r.x[b] - r.x[a], r.z[b] - r.z[a]
		local l = sqrt(dx * dx + dz * dz)
		r.fx[i], r.fz[i] = dx / l, dz / l
		r.rx[i], r.rz[i] = -dz / l, dx / l
		r.yaw[i] = atan2(dx, dz)
	end
	for i = 1, n do
		local a, b = i - 2, i + 2
		if r.closed then a, b = (a - 1) % n + 1, (b - 1) % n + 1 else a, b = max(a, 1), min(b, n) end
		local d = r.yaw[b] - r.yaw[a]
		d = (d + math.pi) % (2 * math.pi) - math.pi
		r.curv[i] = d / (4 * r.step) -- > 0: turns left
	end
	return r
end

function T.new(data)
	local t = setmetatable({ data = data, id = data.id }, T)
	t.roads = { prepare(data.main) }
	t.main = t.roads[1]
	t.length = t.main.length
	t.water = data.water
	t.branches = {}
	for k, b in ipairs(data.branches or {}) do
		t.roads[k + 1] = prepare(b.road)
		t.branches[k] = { from = b.from, to = b.to, side = b.side, ai = b.ai, road = k + 1 }
	end
	t.ramps = {}
	for i = 1, #t.roads do t.ramps[i] = {} end
	for _, q in ipairs(data.ramps or {}) do
		local list = t.ramps[q[1] + 1]
		list[#list + 1] = { s0 = q[2], s1 = q[3], u0 = q[4], u1 = q[5], h = q[6], kind = q[7] }
	end
	t.pads = {}
	for i = 1, #t.roads do t.pads[i] = {} end
	for _, q in ipairs(data.pads or {}) do
		local list = t.pads[q[1] + 1]
		list[#list + 1] = { s = q[2], u = q[3], w = q[4], L = q[5] }
	end
	return t
end

--- Index and fraction of a distance.
function T.locate(r, s)
	local f = s / r.step
	if r.closed then f = f % r.n else f = max(0, min(f, r.n - 1.001)) end
	local i = floor(f)
	if i >= r.n then i = 0 f = 0 end
	local a = i + 1
	local b = a + 1
	if b > r.n then b = r.closed and 1 or r.n end
	return a, b, f - i
end
local locate = T.locate

local function at(v, a, b, t) return v[a] + (v[b] - v[a]) * t end
T.at = at

--- Height of the surface without ramps.
local function surface(r, i, u)
	local wl, wr = r.wl[i], r.wr[i]
	local c = u < -wl and -wl or u > wr and wr or u
	local out, sw = 0, 1
	if u < -wl then out, sw = -wl - u, r.sl[i] elseif u > wr then out, sw = u - wr, r.sr[i] end
	return r.y[i] + c * r.tilt[i] * 0.1 - r.drop[i] * min(out / max(sw, 0.01), 1.5)
end

function T:height(road, a, b, t, s, u)
	local r = self.roads[road]
	local y = surface(r, a, u) * (1 - t) + surface(r, b, u) * t
	local list = self.ramps[road]
	for k = 1, #list do
		local q = list[k]
		if s >= q.s0 and s < q.s1 and u > q.u0 and u < q.u1 then
			return y + q.h * ((s - q.s0) / (q.s1 - q.s0)) ^ 1.15, q
		end
	end
	return y, nil
end

--- World point of (s, u).
function T:point(road, s, u)
	local r = self.roads[road]
	local a, b, t = locate(r, s)
	local x, z = at(r.x, a, b, t) + at(r.rx, a, b, t) * u, at(r.z, a, b, t) + at(r.rz, a, b, t) * u
	local y, ramp = self:height(road, a, b, t, r.closed and s % r.length or s, u)
	return x, y, z, atan2(at(r.fx, a, b, t), at(r.fz, a, b, t)), a, ramp
end

--- Nearest place on a road, starting from the sample `i`: index, next index, fraction, s, u.
function T.project(r, i, x, z)
	local n, X, Z, FX, FZ = r.n, r.x, r.z, r.fx, r.fz
	local closed = r.closed
	for _ = 1, 40 do
		if (x - X[i]) * FX[i] + (z - Z[i]) * FZ[i] >= 0 then break end
		if i > 1 then i = i - 1 elseif closed then i = n else break end
	end
	local j
	for _ = 1, 40 do
		j = i + 1
		if j > n then if closed then j = 1 else i, j = n - 1, n break end end
		if (x - X[j]) * FX[j] + (z - Z[j]) * FZ[j] < 0 then break end
		i = j
	end
	j = i + 1
	if j > n then if closed then j = 1 else i, j = n - 1, n end end
	local d0 = (x - X[i]) * FX[i] + (z - Z[i]) * FZ[i]
	local d1 = (x - X[j]) * FX[j] + (z - Z[j]) * FZ[j]
	local t = d0 - d1 > 1e-6 and d0 / (d0 - d1) or 0
	t = t < 0 and 0 or t > 1 and 1 or t
	local cx, cz = X[i] + (X[j] - X[i]) * t, Z[i] + (Z[j] - Z[i]) * t
	local rx, rz = r.rx[i] + (r.rx[j] - r.rx[i]) * t, r.rz[i] + (r.rz[j] - r.rz[i]) * t
	local l = sqrt(rx * rx + rz * rz)
	return i, j, t, (i - 1 + t) * r.step, ((x - cx) * rx + (z - cz) * rz) / l
end

--- Nearest sample of a whole road (slow, for placing something new).
function T.nearest(r, x, z)
	local best, bi = 1e18, 1
	for i = 1, r.n do
		local d = (r.x[i] - x) ^ 2 + (r.z[i] - z) ^ 2
		if d < best then best, bi = d, i end
	end
	return bi, sqrt(best)
end

--- Left and right limits of the drivable corridor and what stands there (1 wall, 0 nothing).
function T.limits(r, i)
	return -(r.wl[i] + r.sl[i]), r.wr[i] + r.sr[i], r.el[i], r.er[i]
end

--- Distance along the main road for a place on any road.
function T:progress(road, s)
	if road == 1 then return s end
	local b = self.branches[road - 1]
	local span = (b.to - b.from) % self.length
	return (b.from + span * s / self.roads[road].length) % self.length
end

--- Shortest signed distance from a to b along the lap.
function T:ahead(a, b)
	local d = (b - a) % self.length
	return d > self.length * 0.5 and d - self.length or d
end

--- First good place for a kart that fell: solid, at least `free` metres before the next gap.
function T:safe(road, s)
	local r = self.roads[road]
	for _ = 1, 80 do
		local a = locate(r, s)
		local ok = true
		for k = -2, 3 do
			local i = a + k
			i = r.closed and (i - 1) % r.n + 1 or max(1, min(i, r.n))
			if r.gap[i] == 1 then ok = false break end
		end
		if ok then return s end
		s = s + r.step
		if not r.closed and s > r.length - 4 then return r.length - 4 end
	end
	return s
end

return T
