-- What coins and money buy.
local M = {}
-- paints: any kart, two colours
M.paints = {
	{ id = "stock", price = 0 },
	{ id = "red", a = "f22b3a", b = "ffffff", price = 200 },
	{ id = "sky", a = "2aa8ff", b = "ffe23a", price = 200 },
	{ id = "lime", a = "7be026", b = "1f3a8a", price = 300 },
	{ id = "bubble", a = "ff7ac0", b = "8ef0ff", price = 300 },
	{ id = "night", a = "2a2f5e", b = "38f0ff", price = 500 },
	{ id = "orange", a = "ff8a14", b = "30305a", price = 500 },
	{ id = "mint", a = "5cf0c0", b = "ff5a8a", price = 700 },
	{ id = "violet", a = "8a3cf0", b = "ffd22e", price = 700 },
	{ id = "snow", a = "ffffff", b = "ff3a5a", price = 900 },
	{ id = "gold", a = "ffc21a", b = "fff2b0", price = 2500 },
	{ id = "rose", a = "ff9aa8", b = "ffd8b0", price = 2500 },
}
-- light behind the wheels and the fire of the nitro
M.trails = {
	{ id = "stock", price = 0 },
	{ id = "fire", c = "ff5a14", price = 600 },
	{ id = "ice", c = "6ff0ff", price = 600 },
	{ id = "toxic", c = "8aff2a", price = 900 },
	{ id = "love", c = "ff4ab0", price = 900 },
	{ id = "gold", c = "ffd23a", price = 1800 },
	{ id = "rainbow", c = "rainbow", price = 4000 },
}
M.by = { paint = {}, trail = {} }
for i, p in ipairs(M.paints) do p.n = i M.by.paint[p.id] = p end
for i, p in ipairs(M.trails) do p.n = i M.by.trail[p.id] = p end

-- real money: ids are the same in the console of the portal; price: shown when the portal does not tell its own
M.iap = {
	{ id = "starter", icon = "k_bee", price = "149 ₽", once = true, coins = 4000, kart = "bee", noads = true },
	{ id = "noads", icon = "i_noads", price = "99 ₽", once = true, noads = true },
	{ id = "coins_s", icon = "i_coins_1", price = "49 ₽", coins = 5000 },
	{ id = "coins_m", icon = "i_coins_2", price = "149 ₽", coins = 18000 },
	{ id = "coins_l", icon = "i_coins_3", price = "349 ₽", coins = 50000 },
}
M.iap_by = {}
for _, p in ipairs(M.iap) do M.iap_by[p.id] = p end

-- video for coins: how many, how often, how many times a day
M.free = { coins = 200, wait = 180, day = 8 }
return M
