-- luajit tools/kart/dump_karts.lua <out.json>: the block karts of the shop as the game builds them, for the pictures made in Blender.
package.path = "./?.lua;" .. package.path
hash = function(s) return s end
buffer = {}
local frames = require("src.data.frames_db")
local mesh = require("src.view.block_mesh")
local function arr(t, n) local o = {} for i = 1, n do o[i] = ("%.5g"):format(t[i]) end return "[" .. table.concat(o, ",") .. "]" end
local out = {}
for id, f in pairs(frames.list) do
	local at = {}
	for _, q in ipairs(f.stock) do at[q[1]] = q[2] end
	for stage = 0, 2 do
		local p, u, e, n = mesh.faces(f, at, stage)
		local w = f.wheels
		out[#out + 1] = ('"%s%d":{"pos":%s,"uv":%s,"ex":%s,"paint":["%s","%s"],"front":%s,"rear":%s,"hover":%s,"seat":%s}'):format(
			id, stage, arr(p, n * 3), arr(u, n * 2), arr(e, n * 2), f.paint[1], f.paint[2], arr(w.front, 4), arr(w.rear, 4), tostring(w.hover or false), arr(frames.seat, 3))
	end
end
local h = assert(io.open(arg[1], "w"))
h:write("{" .. table.concat(out, ",\n") .. "}")
h:close()
