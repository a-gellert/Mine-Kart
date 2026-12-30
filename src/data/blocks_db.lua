-- What karts are built of. The kart is a grid of 9 x 7 x 13 cells, a block takes one cell.
-- w: weight, hp: how much it softens a hit. What the others do is in src/sim/build.lua, M.effect.
-- tile, top: pictures of the sides and of the top and bottom (src/data/gen/tiles.lua), paint: takes the first or the second colour.
-- code: letter in the saved blueprint, must never change. pack, price: how many are sold at once and for how much.
local M = {}

M.list = {
	{ id = "panel", code = "a", tile = "paint", paint = 1, w = 0.25, hp = 0.5, free = true },
	{ id = "panel2", code = "b", tile = "paint", paint = 2, w = 0.25, hp = 0.5, free = true },
	{ id = "wood", code = "c", tile = "wood", top = "wood_top", w = 0.35, hp = 1, pack = 8, price = 80 },
	{ id = "stone", code = "d", tile = "stone", w = 0.9, hp = 2, pack = 8, price = 120 },
	{ id = "iron", code = "e", tile = "iron", w = 1.0, hp = 3.2, pack = 6, price = 180 },
	{ id = "glass", code = "f", tile = "glass", w = 0.2, hp = 0.2, pack = 6, price = 90 },
	{ id = "glow", code = "g", tile = "glow", glow = true, w = 0.2, hp = 0.3, pack = 4, price = 100 },
	{ id = "rubber", code = "h", tile = "rubber", w = 0.4, hp = 1.2, pack = 4, price = 200 },
	{ id = "piston", code = "i", tile = "piston", top = "piston_top", w = 0.6, hp = 1, pack = 3, price = 240 },
	{ id = "motor", code = "j", tile = "motor", top = "motor_top", w = 0.8, hp = 1, pack = 3, price = 300 },
	{ id = "slime", code = "k", tile = "slime", w = 0.3, hp = 1.5, pack = 4, price = 220 },
	{ id = "ice", code = "l", tile = "ice", w = 0.4, hp = 0.6, pack = 4, price = 240 },
	{ id = "cloud", code = "m", tile = "cloud", w = -0.7, hp = 0.2, pack = 4, price = 260 },
	{ id = "dynamite", code = "n", tile = "dynamite", top = "dynamite_top", w = 0.5, hp = 0.2, pack = 2, price = 260 },
	{ id = "magnet", code = "o", tile = "magnet", w = 0.7, hp = 1, pack = 2, price = 300 },
	{ id = "spark", code = "p", tile = "spark", w = 0.6, hp = 1.4, pack = 3, price = 320 },
	{ id = "obsidian", code = "q", tile = "obsidian", w = 1.8, hp = 5, pack = 4, price = 400 },
	{ id = "gold", code = "r", tile = "gold", w = 1.4, hp = 1.6, pack = 2, price = 500 },
	{ id = "diamond", code = "s", tile = "diamond", w = 0.5, hp = 4, pack = 1, price = 600 },
	{ id = "spring", code = "t", tile = "spring", top = "spring_top", w = 0.4, hp = 1.2, pack = 3, price = 260 },
	{ id = "prop", code = "u", tile = "prop", top = "prop_top", w = 0.3, hp = 0.6, pack = 3, price = 280 },
	{ id = "spikes", code = "v", tile = "spikes", w = 0.8, hp = 2, pack = 3, price = 320 },
	{ id = "cannon", code = "w", tile = "cannon", top = "cannon_top", w = 1.2, hp = 1.6, pack = 1, price = 380 },
}
M.by_id, M.by_code = {}, {}
for i, b in ipairs(M.list) do
	b.n = i
	M.by_id[b.id], M.by_code[b.code] = b, b
end

M.limit = 110 -- blocks on one kart

-- What lies on the road and is given for a place: common ones first.
M.loot = {
	beach = { "wood", "rubber", "cloud", "glass" },
	jungle = { "wood", "stone", "slime", "piston" },
	candy = { "slime", "glow", "cloud", "piston" },
	snow = { "ice", "iron", "glass", "motor" },
	mine = { "stone", "iron", "dynamite", "gold", "obsidian" },
	neon = { "glow", "motor", "magnet", "spark", "diamond" },
	desert = { "stone", "spikes", "rubber", "gold" },
	farm = { "wood", "spring", "motor", "slime" },
	castle = { "iron", "cannon", "spark", "obsidian" },
	sky = { "cloud", "prop", "magnet", "diamond" },
}

return M
