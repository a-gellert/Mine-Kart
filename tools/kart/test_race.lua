-- Races without the engine: ../_tools/luajit/luajit-64.exe tools/kart/test_race.lua [track] [seeds]
package.path = "./?.lua;" .. package.path
local T = require("src.sim.track")
local Race = require("src.sim.race")
local karts = require("src.data.karts_db")
local drivers = require("src.data.drivers_db")

local ids = arg[1] and arg[1] ~= "all" and { arg[1] } or {}
if #ids == 0 then for _, id in ipairs({ "beach", "jungle", "candy", "snow", "mine", "neon" }) do if io.open("src/data/gen/track_" .. id .. ".lua") then ids[#ids + 1] = id end end end
local seeds = tonumber(arg[2]) or 3
local bad = 0
local function check(ok, text) if not ok then bad = bad + 1 print("FAIL " .. text) end end

for _, id in ipairs(ids) do
	local track = T.new(require("src.data.gen.track_" .. id))
	local n, falls, hits, bumps, drifts, tricks, items, short, laps, worst, stuck, wins = 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, {}
	local spread, best, last = 0, 0, 0
	for seed = 1, seeds do
		local racers = {}
		for i = 1, 8 do racers[i] = { driver = drivers.list[i].id, kart = karts.list[(i + seed) % 8 + 1].id, levels = { engine = 2, accel = 2, tires = 2, turbo = 2 }, skill = 0.3 + i * 0.08 } end
		local race = Race.new({ track = track, racers = racers, laps = 3, base = 29, seed = seed * 77 })
		local ev = {}
		while race.finished < 8 and race.time < 400 do
			race:step()
			for _, e in ipairs(race:drain()) do
				ev[e.id] = (ev[e.id] or 0) + 1
				if e.id == "fall" and os.getenv("V") then print(("  fall %s road %d s %.0f u %.1f v %.1f splash %s"):format(e.k.driver, e.k.road, e.k.s, e.k.u, e.k.v, tostring(e.a))) end
			end
			for _, k in ipairs(race.karts) do
				if k.x ~= k.x or k.y ~= k.y then error("NaN " .. k.driver) end
				if k.road ~= 1 then short = short + 1 end
			end
		end
		check(race.finished == 8, id .. " seed " .. seed .. ": finished " .. race.finished .. " of 8")
		local res = race:results()
		best = best + res[1].time / seeds
		last = last + res[8].time / seeds
		falls, hits, bumps, drifts = falls + (ev.fall or 0), hits + (ev.hit or 0), bumps + (ev.bump or 0), drifts + (ev.boost or 0)
		tricks, items = tricks + (ev.trick or 0), items + (ev.use or 0)
		wins[#wins + 1] = res[1].k.driver
	end
	local q = 1 / seeds / 8
	print(("%-7s %.0f m  winner %.1f s, last %.1f s | per kart: falls %.2f hits %.2f wall %.1f boosts %.1f tricks %.1f items %.1f side road %.1f s | winners %s"):format(
		id, track.length, best, last, falls * q, hits * q, bumps * q, drifts * q, tricks * q, items * q, short * q / 60, table.concat(wins, " ")))
	check(falls * q < 1.0, id .. ": too many falls")
	check(bumps * q < 14, id .. ": too many walls")
end
os.exit(bad == 0 and 0 or 1)
