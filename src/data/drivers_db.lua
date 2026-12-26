-- Drivers: the difference is the special item, stats belong to the karts.
local M = {}
M.list = {
	{ id = "fox", price = 0, color = "ff7a1f" },
	{ id = "frog", price = 0, color = "4fc83a" },
	{ id = "panda", price = 1500, color = "f4f4f4" },
	{ id = "penguin", price = 2500, color = "3b6fd8" },
	{ id = "cat", price = 4000, color = "b46cf0" },
	{ id = "bull", price = 6000, color = "d8342c" },
	{ id = "shark", price = 9000, color = "35b7d8" },
	{ id = "robot", price = 14000, color = "ffd02a" },
}
M.by_id = {}
for i, d in ipairs(M.list) do d.n = i M.by_id[d.id] = d end
return M
