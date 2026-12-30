-- Coins for races, cups, gifts and videos.
local cups = require("src.data.cups_db")
local shop = require("src.data.shop_db")
local blocks = require("src.data.blocks_db")
local items = require("src.sim.items")
local rng = require("src.sim.rng")
local M = {}

M.PLACE = { 110, 80, 62, 48, 36, 28, 20, 15 }
M.CUP = { 500, 300, 180 }
M.STAR = 150            -- for every new star
M.GIFTS = { 150, 250, 350, 500, 650, 800, 1500 }

--- st: statistics of the kart of the player, gold: share added by the blocks of gold. Returns the parts, the sum is their total.
function M.race(place, class, st, gold)
	local k = cups.classes[class].coins
	local a = math.floor(M.PLACE[place] * k + 0.5)
	local b = math.min(60, st.coins) * 2
	local c = math.min(80, (st.drifts or 0) * 2 + (st.tricks or 0) * 3 + (st.hits or 0) * 4)
	local g = math.floor((a + b + c) * (gold or 0) + 0.5)
	return { place = a, coins = b, style = c + g, total = a + b + c + g }
end

--- Blocks after a race: what was picked up on the road and some for the place. Returns { { id, n }, ... } and the number of all.
M.BLOCKS = { 4, 3, 3, 2, 2, 1, 1, 1 }
function M.blocks(track, place, found, seed)
	local rnd = rng.new(seed)
	local n, out, all = {}, {}, 0
	for _, id in ipairs(found or {}) do n[id] = (n[id] or 0) + 1 end
	for _ = 1, M.BLOCKS[place] do local id = items.loot_id(track, rnd) n[id] = (n[id] or 0) + 1 end
	for _, b in ipairs(blocks.list) do if n[b.id] then out[#out + 1] = { b.id, n[b.id] } all = all + n[b.id] end end
	return out, all
end

function M.cup(place, class, fresh)
	local k = cups.classes[class].coins
	return math.floor((M.CUP[place] or 60) * k + 0.5) + fresh * M.STAR
end

local function day_of(t, zone) return math.floor((t + zone) / 86400) end

--- The gift of the day: which one waits and is it ready.
function M.gift_state(d, t, zone)
	local today = day_of(t, zone)
	local g = d.gift
	if g.day >= today then return (g.streak - 1) % #M.GIFTS + 1, false end
	local streak = g.day == today - 1 and g.streak or 0
	return streak % #M.GIFTS + 1, true
end

function M.gift_take(d, t, zone)
	local n, ready = M.gift_state(d, t, zone)
	if not ready then return nil end
	local today = day_of(t, zone)
	d.gift.streak = (d.gift.day == today - 1 and d.gift.streak or 0) + 1
	d.gift.day = today
	return M.GIFTS[n], n
end

--- Video for coins: seconds to wait and how many are left today.
function M.free_state(d, t, zone)
	local today = day_of(t, zone)
	local f = d.free
	local left = f.day == today and shop.free.day - f.count or shop.free.day
	return math.max(0, math.min(shop.free.wait, f.t + shop.free.wait - t)), left
end

function M.free_take(d, t, zone)
	local today = day_of(t, zone)
	local f = d.free
	if f.day ~= today then f.day, f.count = today, 0 end
	f.count, f.t = f.count + 1, t
	return shop.free.coins
end

return M
