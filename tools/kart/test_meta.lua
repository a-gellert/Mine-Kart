-- Progress without the engine: ../_tools/luajit/luajit-64.exe tools/kart/test_meta.lua
package.path = "./?.lua;" .. package.path
local P = require("src.meta.profile")
local R = require("src.meta.rewards")
local Mi = require("src.meta.missions")
local S = require("src.meta.season")
local cups = require("src.data.cups_db")
local karts = require("src.data.karts_db")
local drivers = require("src.data.drivers_db")
local shop = require("src.data.shop_db")
local n, bad = 0, 0
local function ok(v, text) n = n + 1 if not v then bad = bad + 1 print("FAIL " .. text) end end

-- save
ok(P.sane(nil) == nil and P.sane({ version = 9 }) == nil, "unknown versions are dropped")
local d = P.sane({ version = 1, coins = -5, kart = "nope", driver = "shark", karts = { nope = true }, up = { buggy = { engine = 99, accel = "x" }, zzz = {} }, cups = { ["1:1"] = 7 }, trail = "gold", paint = { buggy = "gold" }, track = "moon" })
ok(d.coins == 0 and d.kart == "buggy" and d.driver == "fox" and d.karts.nope == nil and d.karts.buggy, "broken save is repaired")
ok(d.up.buggy.engine == 5 and d.up.buggy.accel == 0 and d.up.zzz == nil and d.cups["1:1"] == 3 and d.trail == "stock" and d.paint.buggy == nil and d.track == "beach", "limits")
-- purchases
P.data = P.defaults()
ok(not P.buy("kart", "coco") and not P.owns("kart", "coco"), "no coins, no kart")
P.earn(1200)
ok(P.buy("kart", "coco") and P.data.coins == 0 and P.data.kart == "coco", "a kart is bought and taken")
ok(select(2, P.buy("kart", "coco")) == "owned", "not twice")
P.earn(10000)
for i = 1, 5 do ok(P.upgrade("engine"), "upgrade " .. i) end
ok(select(2, P.upgrade("engine")) == "max" and P.levels().engine == 5 and P.data.coins == 10000 - 4800, "five steps, then the end")
ok(P.buy("paint", "red") and P.look().paint == "red" and P.look({ kart = "buggy" }).paint == "stock", "paint belongs to a kart")
-- cups
P.data = P.defaults()
ok(P.cup_open(1) and not P.cup_open(2) and not P.cup_open(1, 2) and not P.class_open(2), "start: one cup, one class")
ok(P.sane({ version = 2, cups = { ["2:1"] = 3, ["3:1"] = 2, ["5:3"] = 1 }, cup = 5 }).cups["4:1"] == 2 and P.sane({ version = 2, cups = { ["5:3"] = 1 } }).cups["7:3"] == 1 and P.sane({ version = 2, cups = { ["2:1"] = 3 } }).cups["2:1"] == 3, "old cups move to their new places")
P.data = P.sane({ version = 2, cups = { ["1:1"] = 2, ["2:1"] = 1 }, cup = 3 })
ok(P.cup_open(4) and P.cup_open(3) and not P.cup_open(5) and P.track_open("beach", true) and P.data.cup == 4 and P.sane(P.data).opened == 4, "what was open before the new cups stays open")
P.data = P.sane({ version = 2, cups = { ["1:1"] = 1, ["2:1"] = 1, ["3:1"] = 1, ["4:2"] = 1 } })
ok(P.cup_open(7) and P.cup_open(4) and P.cup_open(6), "the last cup too")
P.data = P.sane({ version = 2, cups = { ["1:1"] = 0 } })
ok(not P.cup_open(2) and P.data.opened == 0, "no stars, nothing is open")
P.data = P.defaults()
ok(P.track_cup("desert") == 3 and P.track_cup("desert", true) == 6 and P.track_cup("beach", true) == 4 and not P.mirror_open(), "every track knows its cup")
for _, id in ipairs(cups.tracks) do ok(P.track_cup(id) and P.track_cup(id, true), id .. " is in the cups, mirrored too") end
ok(P.track_open("beach") and not P.track_open("beach", true) and not P.track_open("neon"), "tracks open with cups")
local s, fresh = P.cup_done(1, 1, 2)
ok(s == 2 and fresh == 2 and P.cup_open(2) and P.cup_open(1, 2) and P.class_open(2), "second place opens things")
s, fresh = P.cup_done(1, 1, 5)
ok(s == 0 and fresh == 0 and P.cup_stars(1, 1) == 2, "a bad cup takes nothing away")
s, fresh = P.cup_done(1, 1, 1)
ok(fresh == 1 and P.stars() == 3, "only new stars count")
-- season
local q = S.start(1, 1, "fox", 5)
ok(#q.rivals == 7 and S.count(q) == 3 and S.now(q)[1] == "beach", "cup")
local order = { { driver = "fox", human = true } }
for _, r in ipairs(q.rivals) do order[#order + 1] = r ok(r.driver ~= "fox", "no twins") end
local t = S.add(q, order)
ok(t[1].id == "me" and t[1].points == 15 and S.place(q) == 1 and #t == 8, "points")
-- missions
P.data = P.defaults()
local m = Mi.fill(P.data)
ok(m[1].id == "race" and m[2].id == "drift" and m[3].id == "podium", "first missions")
local done = Mi.count(P.data, { race = 2, drift = 3 })
ok(#done == 1 and done[1] == "race" and Mi.ready(P.data) and Mi.take(P.data, 2) == nil and Mi.take(P.data, 1) == 120, "take")
ok(P.data.missions[1].id == "coin", "next one: " .. tostring(P.data.missions[1].id))
for i = 1, 200 do
	local add = {}
	for _, o in ipairs(Mi.ORDER) do add[o] = 500 end
	Mi.count(P.data, add)
	Mi.take(P.data, i % 3 + 1)
	local a = P.data.missions
	if a[1].id == a[2].id or a[2].id == a[3].id or a[1].id == a[3].id then ok(false, "same missions") break end
end
-- gifts
local day, zone = 86400, 5 * 3600
local g = P.data
local sum = 0
for i = 1, 8 do local c, k = R.gift_take(g, day * (1000 + i), zone) sum = sum + (c or 0) if i == 8 then ok(k == 1, "the week starts again") end end
ok(R.gift_take(g, day * 1008 + 60, zone) == nil, "once a day")
local k, ready = R.gift_state(g, day * 1012, zone)
ok(ready and k == 1, "a missed day starts from the first")
local wait, left = R.free_state(g, 5000, zone)
ok(wait == 0 and left == shop.free.day, "video is ready")
R.free_take(g, 5000, zone)
wait, left = R.free_state(g, 5060, zone)
ok(wait == shop.free.wait - 60 and left == shop.free.day - 1, "video waits")

-- two players on one screen: only what is owned, never the same driver
P.data = P.defaults()
ok(P.second().driver == "frog" and P.second().kart == "buggy", "second player from the start")
P.data.driver = "frog"
ok(P.second().driver == "fox", "the second one gives way to the first")
ok(not P.turn(2, "driver", 1), "nobody else to choose")
P.data.drivers.panda = true
ok(P.turn(2, "driver", 1) and P.second().driver == "panda" and P.turn(1, "driver", -1) and P.data.driver == "fox", "arrows skip what is taken")
ok(not P.turn(1, "kart", 1), "a single kart stays")
local odd = P.defaults()
odd.two = { driver = "unicorn", kart = "ufo", knock = true }
P.data = P.sane(odd)
ok(P.second().driver == "frog" and P.second().kart == "buggy" and P.data.two.knock, "a strange save of the second player")
odd = P.defaults()
odd.two = 5
P.data = P.sane(odd)
ok(P.second().kart == "buggy", "a broken save of the second player")
odd = P.defaults()
odd.two = nil
P.data = P.sane(odd)
ok(P.second().kart == "buggy", "an old save without the second player")

-- how long does it take: a player with places around the third, 40 % of videos taken
P.data = P.defaults()
local total = 0
for _, v in ipairs(karts.list) do total = total + v.price end
for _, v in ipairs(drivers.list) do total = total + v.price end
local per_kart = 0
for _, v in ipairs(karts.prices) do per_kart = per_kart + v * 4 end
local races, first = 0, nil
while P.data.coins < total + per_kart * 2 do
	races = races + 1
	local class = races < 15 and 1 or races < 45 and 2 or 3
	local r = R.race(races % 4 + 1, class, { coins = 14, drifts = 9, tricks = 3, hits = 2 })
	P.earn(r.total * (races % 5 < 2 and 2 or 1))
	if races % 3 == 0 then P.earn(R.cup(races % 3 + 1, class, races < 60 and 1 or 0)) end
	if races % 2 == 0 then P.earn(180) end
	if not first and P.data.coins >= 1200 then first = races end
	if races > 5000 then break end
end
print(("all karts and drivers + two full karts: %d coins, about %d races (%.1f hours); the first kart after %d races"):format(total + per_kart * 2, races, races * 2.2 / 60, first))
ok(first <= 9 and first >= 3, "the first kart comes in time")
ok(races > 120 and races < 420, "long enough, not endless")
print(("%d checks, %d failed"):format(n, bad))
os.exit(bad == 0 and 0 or 1)
