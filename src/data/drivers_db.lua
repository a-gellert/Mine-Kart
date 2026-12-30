-- Drivers: the difference is the special item, stats belong to the karts.
local M = {}
M.list = {
	{ id = "fox", price = 0, color = "ff7a1f" },
	{ id = "frog", price = 0, color = "4fc83a" },
	{ id = "panda", price = 1500, color = "f4f4f4" },
	{ id = "penguin", price = 2500, color = "3b6fd8" },
	{ id = "cat", price = 4000, color = "b46cf0" },
	{ id = "sheep", price = 5000, color = "fff2dc" },
	{ id = "bull", price = 6000, color = "d8342c" },
	{ id = "mummy", price = 8000, color = "e2c48a" },
	{ id = "shark", price = 9000, color = "35b7d8" },
	{ id = "ghost", price = 12000, color = "9fb4ff" },
	{ id = "robot", price = 14000, color = "ffd02a" },
	{ id = "unicorn", price = 18000, color = "ff8fd8" },
}
M.by_id = {}
for i, d in ipairs(M.list) do d.n = i M.by_id[d.id] = d end
return M
