-- Where the camera can be on a track, for tools/kart/cull.js: "section x y z" in lines.
--   ../_tools/luajit/luajit-64.exe tools/kart/dump_views.lua <track> <file>
package.path = "./?.lua;" .. package.path
local T = require("src.sim.track")
local Race = require("src.sim.race")
local karts, drivers = require("src.data.karts_db"), require("src.data.drivers_db")
local STEP = 20
local t = T.new(require("src.data.gen.track_" .. arg[1]))
local f = assert(io.open(arg[2], "w"))
local seen, n = {}, 0
local function add(p, x, y, z, all)
	local key = ("%d_%d_%d"):format(math.floor(x / 2.4), math.floor(y / 1.5), math.floor(z / 2.4))
	if seen[key] then return end
	seen[key], n = true, n + 1
	f:write(("%d %.2f %.2f %.2f\n"):format(all and -1 or math.floor(p % t.length / STEP), x, y, z))
end
-- along every road: the middle, both edges, low and high
for r, road in ipairs(t.roads) do
	for s = 0, road.length, 4 do
		local i = T.locate(road, s)
		local l, w = T.limits(road, i)
		local p = t:progress(r, s)
		for _, u in ipairs({ 0, -road.wl[i] * 0.8, road.wr[i] * 0.8, l + 1.0, w - 1.0 }) do
			local x, y, z = t:point(r, s, u)
			if math.abs(u) <= math.max(road.wl[i], road.wr[i]) then
				add(p, x, y + 1.2, z) add(p, x, y + 2.7, z) add(p, x, y + 4.6, z)
			else add(p, x, y + 2.7, z) end
		end
		-- over a ramp and behind it: flights of a player are not the same as those of the rivals
		for _, q in ipairs(t.ramps[r]) do
			if s % 8 == 0 and s > q.s0 - 10 and s < q.s1 + 70 then
				for h = 6, 12, 2 do for u = -4, 4, 4 do local x, y, z = t:point(r, s, u) add(p, x, y + h, z) end end
			end
		end
	end
end
-- where karts really were, jumps and flights too: the camera hangs behind each of them
for seed = 1, 2 do
	local racers = {}
	for i = 1, 8 do racers[i] = { driver = drivers.list[i].id, kart = karts.list[(i + seed) % 8 + 1].id, levels = { engine = 4, accel = 3, tires = 3, turbo = 3 }, skill = 0.3 + i * 0.08 } end
	local race = Race.new({ track = t, racers = racers, laps = 2, base = 31, seed = seed * 77 })
	local k = 0
	while race.finished < 8 and race.time < 200 do
		race:step() race:drain()
		k = k + 1
		if k % 8 == 0 then for _, q in ipairs(race.karts) do add(q.prog, q.x - math.sin(q.yaw) * 5.7, q.y + 2.55, q.z - math.cos(q.yaw) * 5.7) end end
	end
end
-- the flight over the start and the menu, where the camera goes around the kart
for a = 14, 76, 2 do for h = 2, 8, 1.5 do for u = -3, 6, 3 do local x, y, z = t:point(1, a, u) add(a, x, y + h, z) end end end
local x, y, z = t:point(1, 16, 0)
for a = 0, 23 do for _, d in ipairs({ 3, 5, 7, 10 }) do for _, h in ipairs({ 1.75, 3, 5, 8 }) do
	add(16, x + math.sin(a * math.pi / 12) * d, y + h, z + math.cos(a * math.pi / 12) * d, true)
end end end
f:close()
print(("%s: %d views, %d sections"):format(arg[1], n, math.ceil(t.length / STEP)))
