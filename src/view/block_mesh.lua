-- Cells of a kart -> a mesh, made while the game runs: only the faces that are seen, darker in the corners between blocks.
local frames = require("src.data.frames_db")
local blocks = require("src.data.blocks_db")
local tiles = require("src.data.gen.tiles")
local M = {}
local floor = math.floor
local S, LIFT = frames.CELL, frames.LIFT
local NX, NY, NZ = frames.X, frames.Y, frames.Z

-- for every side: where it looks, its four corners counter-clockwise from outside, place of a corner in the picture
local FACES = {
	{ d = { 1, 0, 0 }, c = { { 1, 0, 1 }, { 1, 0, 0 }, { 1, 1, 0 }, { 1, 1, 1 } } },
	{ d = { -1, 0, 0 }, c = { { 0, 0, 0 }, { 0, 0, 1 }, { 0, 1, 1 }, { 0, 1, 0 } } },
	{ d = { 0, 1, 0 }, c = { { 0, 1, 1 }, { 1, 1, 1 }, { 1, 1, 0 }, { 0, 1, 0 } }, top = true },
	{ d = { 0, -1, 0 }, c = { { 0, 0, 0 }, { 1, 0, 0 }, { 1, 0, 1 }, { 0, 0, 1 } }, top = true },
	{ d = { 0, 0, 1 }, c = { { 0, 0, 1 }, { 1, 0, 1 }, { 1, 1, 1 }, { 0, 1, 1 } } },
	{ d = { 0, 0, -1 }, c = { { 1, 0, 0 }, { 0, 0, 0 }, { 0, 1, 0 }, { 1, 1, 0 } } },
}
local UV = { { 0, 0 }, { 1, 0 }, { 1, 1 }, { 0, 1 } }
for _, f in ipairs(FACES) do
	-- the three neighbours that shade a corner: two at its sides and the diagonal one, all in front of the face
	f.ao = {}
	local axes = {}
	for i = 1, 3 do if f.d[i] == 0 then axes[#axes + 1] = i end end
	for n, c in ipairs(f.c) do
		local a, b = { f.d[1], f.d[2], f.d[3] }, { f.d[1], f.d[2], f.d[3] }
		local q = { f.d[1], f.d[2], f.d[3] }
		a[axes[1]] = c[axes[1]] * 2 - 1
		b[axes[2]] = c[axes[2]] * 2 - 1
		q[axes[1]], q[axes[2]] = a[axes[1]], b[axes[2]]
		f.ao[n] = { a, b, q }
	end
end
M.FACES = FACES

local PLAIN = { glow = 0, lamp = 0, tail = 0 }
--- How a tile is painted: kind for the shader.
local function kind_of(tile, paint) return paint or PLAIN[tile] or 7 end
local LOOK = {} -- block id -> { side, top, kind }
for _, b in ipairs(blocks.list) do LOOK[b.id] = { b.tile, b.top or b.tile, b.glow and 0 or kind_of(b.tile, b.paint) } end
M.LOOK = LOOK

local function look_of(frame, at, k, stage)
	local id = at[k]
	if id then return LOOK[id] end
	local t = frame.fixed[k]
	if not t then return nil end
	if t == "engine" then t = "engine" .. stage end
	local l = LOOK["#" .. t]
	if not l then l = { t, t, kind_of(t) } LOOK["#" .. t] = l end
	return l
end

local AO = { [0] = 1.0, 0.86, 0.74, 0.62 }
local pos, uv, ex = {}, {}, {}
--- Numbers of the mesh: positions, places in the picture, shade and kind. stage: look of the engine, 0..2.
function M.faces(frame, at, stage)
	local p, u, e = 0, 0, 0
	local full = {}
	for k in pairs(frame.fixed) do full[k] = true end
	for k in pairs(at) do full[k] = true end
	local function solid(x, y, z) return x >= 1 and y >= 1 and z >= 1 and x <= NX and y <= NY and z <= NZ and full[(y - 1) * 117 + (z - 1) * 9 + x] or false end
	for k in pairs(full) do
		local x, y, z = frames.at(k)
		local l = look_of(frame, at, k, stage)
		local ox, oy, oz = (x - 5.5) * S, (y - 1) * S + LIFT, (z - 7.5) * S
		for i = 1, 6 do
			local f = FACES[i]
			local d = f.d
			if not solid(x + d[1], y + d[2], z + d[3]) then
				local t = tiles[f.top and l[2] or l[1]]
				local tx, ty = t % 8 * 32 + 8, floor(t / 8) * 32 + 8
				local a = { 0, 0, 0, 0 }
				for n = 1, 4 do
					local q = f.ao[n]
					local s1, s2 = solid(x + q[1][1], y + q[1][2], z + q[1][3]), solid(x + q[2][1], y + q[2][2], z + q[2][3])
					a[n] = s1 and s2 and 3 or (s1 and 1 or 0) + (s2 and 1 or 0) + (solid(x + q[3][1], y + q[3][2], z + q[3][3]) and 1 or 0)
				end
				local flip = a[1] + a[3] > a[2] + a[4]
				for j = 1, 6 do
					local n = flip and (j == 1 and 1 or j == 2 and 2 or j == 3 and 4 or j == 4 and 2 or j == 5 and 3 or 4) or (j == 1 and 1 or j == 2 and 2 or j == 3 and 3 or j == 4 and 1 or j == 5 and 3 or 4)
					local c, w = f.c[n], UV[n]
					pos[p + 1], pos[p + 2], pos[p + 3] = ox + c[1] * S, oy + c[2] * S, oz + c[3] * S
					uv[u + 1], uv[u + 2] = (tx + w[1] * 16) / 256, 1 - (ty + 16 - w[2] * 16) / 256
					ex[e + 1], ex[e + 2] = AO[a[n]], l[3]
					p, u, e = p + 3, u + 2, e + 2
				end
			end
		end
	end
	return pos, uv, ex, p / 3
end

local POSITION, T0, T1 = hash("position"), hash("texcoord0"), hash("texcoord1")
local made, free = 0, {}

--- A resource for the mesh of one kart; old ones are used again.
function M.buffer(frame, at, stage, res)
	local a, b, c, n = M.faces(frame, at, stage)
	local F = buffer.VALUE_TYPE_FLOAT32
	local buf = buffer.create(n, { { name = POSITION, type = F, count = 3 }, { name = T0, type = F, count = 2 }, { name = T1, type = F, count = 2 } })
	local s = buffer.get_stream(buf, POSITION)
	for i = 1, n * 3 do s[i] = a[i] end
	s = buffer.get_stream(buf, T0)
	for i = 1, n * 2 do s[i] = b[i] end
	s = buffer.get_stream(buf, T1)
	for i = 1, n * 2 do s[i] = c[i] end
	res = res or table.remove(free)
	if res then resource.set_buffer(res, buf)
	else
		made = made + 1
		res = resource.create_buffer("/kart_" .. made .. ".bufferc", { buffer = buf })
	end
	return res
end

-- one block by itself: pieces that fly off, blocks on the road, the block under the finger
local cubes = {}
local ALONE = { fixed = {} }
local KEY = frames.key(5, 1, 7)
function M.cube(id)
	if not cubes[id] then cubes[id] = M.buffer(ALONE, { [KEY] = id }, 0) end
	return cubes[id]
end
M.CUBE_Y = LIFT + S / 2 -- its middle is that high over the origin

function M.release(res) if res then free[#free + 1] = res end end

return M
