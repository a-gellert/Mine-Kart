-- Medals of the time trial: ../_tools/luajit/luajit-64.exe tools/kart/medals.lua -> what computer drivers need,
-- the numbers for src/data/cups_db.lua are rounded by hand: a driver can meet a rolling stone and lose seconds
-- Bronze: an average driver on the first kart; silver: a very good one; gold: a very good one with upgrades at 2.
package.path = "./?.lua;" .. package.path
local T = require("src.sim.track")
local Race = require("src.sim.race")
local function time(id, skill, up)
	local best = 1e9
	for seed = 1, 3 do
		local race = Race.new({ track = T.new(require("src.data.gen.track_" .. id)), laps = 3, base = 29, seed = seed * 31, items = false, racers = {
			{ driver = "fox", kart = "buggy", levels = { engine = up, accel = up, tires = up, turbo = up }, skill = skill } } })
		while race.finished < 1 and race.time < 400 do race:step() race:drain() end
		best = math.min(best, race:results()[1].time)
	end
	return best
end
for _, id in ipairs(arg[1] and arg[1] ~= "all" and { arg[1] } or require("src.data.cups_db").tracks) do
	local a, b, c, d = time(id, 0.3, 0), time(id, 1, 0), time(id, 1, 2), time(id, 1, 5)
	print(("%-7s average %.1f, good %.1f, good with upgrades 2: %.1f, 5: %.1f"):format(id, a, b, c, d))
end
