-- How hard the classes are: ../_tools/luajit/luajit-64.exe tools/kart/test_class.lua [seeds]
-- The player is driven by the computer in three ways: a beginner (no drifts, loses speed now and then), an average and a good one.
package.path = "./?.lua;" .. package.path
local T = require("src.sim.track")
local Race = require("src.sim.race")
local items = require("src.sim.items")
local cups = require("src.data.cups_db")
local S = require("src.meta.season")
local seeds = tonumber(arg[1]) or 3
local WHO = { { "beginner", skill = 0.1, nodrift = true, slip = 9, wait = 4 }, { "average", skill = 0.5, slip = 25, wait = 2 }, { "good", skill = 1, slip = 1e9, wait = 1 } }
local UP = { 0, 2, 4 }
for class = 1, 3 do
	for _, who in ipairs(WHO) do
		local n, sum, top, win, gap, line = 0, 0, 0, 0, 0, ""
		for _, id in ipairs(cups.tracks) do
			local track, here = T.new(require("src.data.gen.track_" .. id)), 0
			for seed = 1, seeds do
				local list = {}
				for _, q in ipairs(S.rivals("fox", class, seed * 977 + class)) do table.insert(list, 1, { driver = q.driver, kart = q.kart, levels = q.levels, skill = q.skill }) end
				local u = UP[class]
				list[8] = { driver = "fox", kart = class == 1 and "buggy" or "bee", levels = { engine = u, accel = u, tires = u, turbo = u }, skill = who.skill, human = true, assist = 0 }
				local c = cups.classes[class]
				local race = Race.new({ track = track, racers = list, laps = 3, base = c.base, level = c.level, seed = seed * 31 })
				local me = race.karts[8]
				me.auto = true
				local held = 0
				while not me.finished and race.time < 400 do
					if who.nodrift then me.dwait = 9 end
					race:step()
					race:drain()
					if race.phase == "race" and race.tick % (who.slip * 60) == 0 then me.v = me.v * 0.6 end
					held = me.item and held + 1 / 60 or 0
					if held > who.wait then items.use(race, me, false) held = 0 end
				end
				n, sum, here = n + 1, sum + me.place, here + me.place / seeds
				if me.place <= 3 then top = top + 1 end
				if me.place == 1 then win = win + 1 end
				local res = race:results()
				gap = gap + me.finished - res[1].time
			end
			line = line .. (" %s %.1f"):format(id, here)
		end
		print(("class %d %-9s place %.1f, first three %d%%, wins %d%%, behind the winner %.1f s |%s"):format(class, who[1], sum / n, top / n * 100, win / n * 100, gap / n, line))
	end
end
