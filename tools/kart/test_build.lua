-- Rules of the blocks: luajit tools/kart/test_build.lua
package.path = "./?.lua;" .. package.path
local F, B, D, R = require("src.data.frames_db"), require("src.sim.build"), require("src.data.blocks_db"), require("src.sim.rng")
local bad = 0
local function check(ok, what) if not ok then bad = bad + 1 print("FAIL " .. what) end end

for k = 1, 819 do local x, y, z = F.at(k) check(F.key(x, y, z) == k, "key " .. k) end
for id, f in pairs(F.list) do
	local n = B.count(f.stock)
	local t = {}
	for _, b in ipairs(D.list) do if n[b.id] then t[#t + 1] = b.id .. " " .. n[b.id] end end
	local e = B.stock_effect(id)
	print(("%-9s %2d blocks, weight %.1f, armour %.2f: %s"):format(id, #f.stock, e.w, e.armor, table.concat(t, ", ")))
	check(#f.stock <= D.limit, id .. ": too many blocks")
	local s = B.encode(f.stock)
	local back = B.decode(id, s)
	check(B.encode(back) == s, id .. ": blueprint is changed by a save")
	local b = B.new(id, back)
	check(next(b.hung) == nil, id .. ": a block hangs in the air")
	-- hits: something falls off, nothing hangs, the lap brings it all back
	local rnd = R.new(5)
	local left, hits = #b.list, 0
	while left > 0 and hits < 80 do
		local a = hits * 1.1
		local out = B.smash(b, 4, math.sin(a), math.cos(a), rnd)
		check(#out > 0, id .. ": a hit without a loss")
		left = left - #out
		hits = hits + 1
		local c = 0
		for _ in pairs(b.at) do c = c + 1 end
		check(c == left, id .. ": wrong count after a hit")
	end
	check(left == 0, id .. ": blocks are left")
	check(B.restore(b) and b.eff.w == e.w, id .. ": not restored")
end
check(B.decode("buggy", "zz") == nil and B.decode("buggy", 5) == nil, "broken blueprint")
check(#B.decode("buggy", "zza??!00a") == 0, "wrong cells are taken")
local many = {}
for k = 1, 819 do if B.free("buggy", k) then many[#many + 1] = { k, "obsidian" } end end
check(#B.decode("buggy", B.encode(many)) == D.limit, "limit")
check(#B.afford(many, { obsidian = 7 }) == 7, "more than owned")
local e0, e1, e2 = B.effect({}), B.effect({ motor = 3 }), B.effect({ motor = 6 })
check(e1.speed > 1 and e2.speed > e1.speed and e2.speed - e1.speed < e1.speed, "every next block gives less")
print(bad == 0 and "ok" or "failed: " .. bad)
os.exit(bad == 0 and 0 or 1)
