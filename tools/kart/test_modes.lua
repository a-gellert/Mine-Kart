-- The race for survival, what the drivers do, blocks that fight, two players: ../_tools/luajit/luajit-64.exe tools/kart/test_modes.lua
package.path = "./?.lua;" .. package.path
local T = require("src.sim.track")
local Race = require("src.sim.race")
local items = require("src.sim.items")
local B = require("src.sim.build")
local karts = require("src.data.karts_db")
local drivers = require("src.data.drivers_db")
local blocks = require("src.data.blocks_db")
local cups = require("src.data.cups_db")
local season = require("src.meta.season")
local bad, n = 0, 0
local function check(ok, text) n = n + 1 if not ok then bad = bad + 1 print("FAIL " .. text) end end
local LV = { engine = 2, accel = 2, tires = 2, turbo = 2 }
local tracks = {}
local function track(id) tracks[id] = tracks[id] or T.new(require("src.data.gen.track_" .. id)) return tracks[id] end
local function racers(count, humans, first)
	local r = {}
	for i = 1, count do r[i] = { driver = drivers.list[(i + (first or 0) - 1) % #drivers.list + 1].id, kart = karts.list[(i - 1) % 8 + 1].id, levels = LV, skill = 0.3 + i * 0.08, human = i > count - (humans or 0) } end
	return r
end
local function ok_numbers(race) for _, k in ipairs(race.karts) do if k.x ~= k.x or k.y ~= k.y or k.v ~= k.v then error("NaN " .. k.driver) end end end

-- every driver uses the special thing every few seconds, on every track
local hits, falls = {}, {}
for t, id in ipairs(cups.tracks) do
	for part = 0, 1 do
		local race = Race.new({ track = track(id), racers = racers(8, 0, part * 4), laps = 99, base = 29, seed = t * 7 + part })
		while race.time < 60 do
			for _, k in ipairs(race.karts) do if not k.item and k.roll <= 0 and race.tick % 240 == k.n * 20 then k.item, k.count = "special", 1 end end
			race:step()
			for _, e in ipairs(race:drain()) do if e.id == "fall" then falls[e.k.driver] = (falls[e.k.driver] or 0) + 1 end end
			ok_numbers(race)
		end
		for _, k in ipairs(race.karts) do hits[k.driver] = (hits[k.driver] or 0) + k.stat.hits / math.max(1, k.stat.special or 0) / 20 end
	end
end
local s = {}
for _, d in ipairs(drivers.list) do s[#s + 1] = ("%s %.1f/%d"):format(d.id, (hits[d.id] or 0), falls[d.id] or 0) end
print("hits for one use / falls: " .. table.concat(s, ", "))
for _, d in ipairs({ "ghost", "mummy", "sheep" }) do check(hits[d] > 0.15, d .. " does nothing: " .. hits[d]) end
check((falls.unicorn or 0) < 25, "the unicorn flies off the road: " .. (falls.unicorn or 0))

-- survival: seven are out one after another, the one who is left wins
for t, id in ipairs(cups.tracks) do
	local race = Race.new({ track = track(id), racers = racers(8, 0, t), base = 29, seed = t, knock = { first = 24, every = 13 } })
	local out, over = {}, 0
	while race.alive > 1 and race.time < 200 do
		race:step()
		for _, e in ipairs(race:drain()) do
			if e.id == "out" then out[#out + 1] = e.a end
			if e.id == "ent" and e.a.owner and e.a.owner.out then over = over + 1 end
		end
		ok_numbers(race)
	end
	check(table.concat(out, " ") == "8 7 6 5 4 3 2", id .. ": out in the order " .. table.concat(out, " "))
	check(math.abs(race.time - (24 + 6 * 13)) < 0.2, id .. ": the race lasts " .. race.time)
	check(over == 0, id .. ": those who are out still throw things")
	local res = race:results()
	local places = {}
	for i, q in ipairs(res) do places[i] = q.k.place end
	check(table.concat(places) == "12345678" and res[1].k.finished, id .. ": places " .. table.concat(places))
end

-- the human in the race for survival: over when out, over when won
for _, slow in ipairs({ true, false }) do
	local race = Race.new({ track = track("beach"), racers = racers(8, 1), base = 29, seed = 3, knock = { first = 24, every = 13 } })
	race.me.auto = true
	local over
	while not over and race.time < 200 do
		if slow then race.me.v = math.min(race.me.v, 6) else for _, k in ipairs(race.karts) do if k ~= race.me then k.v = math.min(k.v, 20) end end end
		race:step()
		for _, e in ipairs(race:drain()) do if e.id == "over" then over = race.time end end
	end
	check(over and race.me.place == (slow and 8 or 1), "survival, human: place " .. tostring(race.me.place) .. " over " .. tostring(over))
end

-- two humans: the race goes on until both have come
do
	local race = Race.new({ track = track("beach"), racers = racers(8, 2), laps = 2, base = 29, seed = 5, level = 0.5 })
	check(#race.humans == 2 and race.me == race.humans[1], "two humans")
	for _, k in ipairs(race.humans) do k.auto = true end
	local over, first
	while not over and race.time < 300 do
		if race.time > 5 then race.humans[2].v = math.min(race.humans[2].v, 24) end
		race:step()
		for _, e in ipairs(race:drain()) do
			if e.id == "finish" and e.k.human then first = first or race.time end
			if e.id == "over" then over = race.time end
		end
	end
	check(over and first and over - first <= Race.WAIT + 0.1, "two humans: over " .. tostring(over) .. " first " .. tostring(first))
	check(#race.loot == 5, "blocks on the road for two: " .. #race.loot)
end

-- the new blocks
local function one(id, count)
	local list = B.stock("buggy")
	local free = {}
	for k = 1, 819 do if B.free("buggy", k) then free[#free + 1] = k end end
	local used = {}
	for _, q in ipairs(list) do used[q[1]] = true end
	for _, k in ipairs(free) do if count > 0 and not used[k] then list[#list + 1] = { k, id } count = count - 1 end end
	return B.encode(list)
end
local function run(build, seconds, fn, seed)
	local r = racers(8, 1)
	r[8].kart, r[8].build = "buggy", build
	local race = Race.new({ track = track("sky"), racers = r, laps = 99, base = 29, seed = seed or 11 })
	race.me.auto = true
	local ev = {}
	while race.time < seconds do
		race:step()
		for _, e in ipairs(race:drain()) do ev[e.id] = (ev[e.id] or 0) + 1 if fn then fn(e, race) end end
		ok_numbers(race)
	end
	return race, ev
end
local _, ev = run(one("cannon", 3), 80)
check((ev.shot or 0) >= 3 and (ev.ball_hit or 0) >= 1, "cannon: shots " .. (ev.shot or 0) .. " hits " .. (ev.ball_hit or 0))
print("cannon x3 in 80 s: shots " .. (ev.shot or 0) .. ", hits " .. (ev.ball_hit or 0))
local flats = 0
run(one("spikes", 4), 80, function(e, race) if e.id == "flat" and e.a == race.me then flats = flats + 1 end end)
check(flats >= 1, "spikes: nobody is hurt")
print("spikes x4 in 80 s: flat tyres " .. flats)
local a, b = B.effect({ spring = 3 }), B.effect({ prop = 3 })
check(a.spring > 0.5 and a.spring < 1 and b.prop > 0.5 and b.prop < 1, "spring and propeller")
local function hop(build)
	local r = racers(8, 1)
	r[8].kart, r[8].build = "buggy", build
	local race = Race.new({ track = track("beach"), racers = r, laps = 9, base = 29, seed = 1 })
	local me, top = race.me, 0
	me.inp.gas = true
	for i = 1, 420 do me.inp.drift = i > 330 and i < 335 race:step() if i > 330 then top = math.max(top, me.y - race.track:height(me.road, me.i, me.i % race.track.main.n + 1, 0, me.s, me.u)) end end
	return top
end
local h0, h1 = hop(nil), hop(one("spring", 5))
print(("hop: %.2f m, with springs %.2f m"):format(h0, h1))
check(h1 > h0 * 1.8, "springs: the hop is not higher")
-- a blueprint with new blocks survives saving
local code = one("cannon", 2)
check(B.encode(B.decode("buggy", code)) == code, "blueprint with new blocks")
for _, q in ipairs(blocks.list) do check(blocks.by_code[q.code] == q, "code of " .. q.id) end
for id, l in pairs(blocks.loot) do for _, q in ipairs(l) do check(blocks.by_id[q], id .. ": unknown block " .. q) end end
for seed = 1, 20 do
	local r = season.rivals("ghost", 2, seed)
	local seen = {}
	for _, q in ipairs(r) do check(not seen[q.driver] and q.driver ~= "ghost", "a rival twice") seen[q.driver] = true end
	check(#r == 7, "rivals: " .. #r)
end
print(("%d checks, %d failed"):format(n, bad))
os.exit(bad == 0 and 0 or 1)
