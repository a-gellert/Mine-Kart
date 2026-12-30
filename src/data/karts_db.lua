-- Frames of the karts: four stats from 1 to 10 with the blocks they are sold with. Upgrades and other blocks add to them.
-- speed: top speed, accel: how fast it is back after a hit, grip: steering and grass, weight: who pushes whom.
local M = {}

M.list = {
	{ id = "buggy", speed = 5, accel = 6, grip = 6, weight = 5, price = 0 },
	{ id = "coco", speed = 4, accel = 8, grip = 7, weight = 3, price = 1200 },
	{ id = "bath", speed = 5, accel = 5, grip = 9, weight = 4, price = 2400 },
	{ id = "hotrod", speed = 8, accel = 4, grip = 4, weight = 7, price = 4500 },
	{ id = "bee", speed = 6, accel = 9, grip = 6, weight = 2, price = 7000 },
	{ id = "truck", speed = 7, accel = 5, grip = 5, weight = 10, price = 9500 },
	{ id = "ufo", speed = 8, accel = 7, grip = 8, weight = 4, price = 14000 },
	{ id = "dragster", speed = 10, accel = 6, grip = 6, weight = 6, price = 20000 },
}
M.by_id = {}
for i, k in ipairs(M.list) do k.n = i M.by_id[k.id] = k end

M.parts = { "engine", "accel", "tires", "turbo" }
M.max_level = 5
M.prices = { 150, 350, 700, 1300, 2300 }

--- Real numbers of the race: base is the speed class in metres per second,
-- blocks: what the blocks give more or less than the ones from the factory (src/sim/build.lua, M.more).
function M.physics(id, levels, base, blocks)
	local k = M.by_id[id]
	if blocks then
		k = { speed = k.speed + blocks.speed, accel = k.accel + blocks.accel, grip = k.grip + blocks.grip, weight = math.max(1, k.weight + blocks.weight) }
	end
	local L = levels or {}
	local e, a, t, b = L.engine or 0, L.accel or 0, L.tires or 0, L.turbo or 0
	return {
		vmax = base * (0.955 + k.speed * 0.0075 + e * 0.011),
		accel = 9.5 + k.accel * 0.75 + a * 1.1,
		turn = 1.20 + k.grip * 0.022 + t * 0.022,
		grass = 0.56 + k.grip * 0.008 + t * 0.022,
		weight = 0.7 + k.weight * 0.09,
		charge = 0.94 + k.accel * 0.008 + b * 0.05 + (blocks and blocks.charge or 0),
		boost = 1 + b * 0.055 + (blocks and blocks.boost or 0),
	}
end

return M
