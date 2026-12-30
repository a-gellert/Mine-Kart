-- Frames of the karts: what cannot be taken off, places of the wheels and the driver, and the blueprint the frame is sold with.
-- Boxes: { dx0, dx1, y0, y1, z0, z1, what }: dx counts from the middle to both sides (0..4), y 1..7 from the bottom, z 1..13 from the tail to the nose.
local M = {}
M.CELL, M.LIFT = 0.2, 0.2 -- size of a cell and height of the floor, metres
M.X, M.Y, M.Z = 9, 7, 13

-- wheels: { x, z, radius, width }; paint: colours from the factory; no: cells that must stay empty
local CAR = { front = { 0.70, 0.8, 0.31, 0.30 }, rear = { 0.70, -0.8, 0.38, 0.34 } }
local BIG = { front = { 0.72, 0.8, 0.42, 0.36 }, rear = { 0.72, -0.8, 0.42, 0.38 } }
local LONG = { front = { 0.66, 1.0, 0.27, 0.22 }, rear = { 0.72, -0.8, 0.44, 0.40 } }
local HOVER = { front = { 0.62, 0.8, 0.30, 0.2 }, rear = { 0.62, -0.8, 0.30, 0.2 }, hover = true }

local WHEELS = { { 3, 4, 1, 2, 10, 12 }, { 3, 4, 1, 3, 2, 4 } }
local TALL = { { 3, 4, 1, 3, 10, 12 }, { 3, 4, 1, 3, 2, 4 } }
local SEAT = { 0, 1, 2, 7, 5, 8 }

-- the same skeleton under every car
local function core(more)
	local c = {
		{ 0, 1, 1, 1, 2, 12, "frame" }, { 2, 2, 1, 1, 3, 3, "dark" }, { 2, 2, 1, 1, 11, 11, "dark" },
		{ 0, 1, 2, 3, 4, 4, "seat" }, { 0, 0, 2, 2, 2, 3, "engine" }, { 0, 0, 2, 2, 9, 9, "dark" },
		{ 0, 0, 1, 1, 1, 1, "pipe" }, { 1, 1, 1, 1, 1, 1, "tail" }, { 0, 0, 1, 1, 13, 13, "grille" }, { 1, 1, 1, 1, 13, 13, "lamp" },
	}
	for _, q in ipairs(more or {}) do c[#c + 1] = q end
	return c
end

M.list = {
	buggy = { wheels = CAR, no = WHEELS, core = core(), paint = { "ff5a2c", "ffd23a" }, design = {
		{ 3, 4, 4, 4, 2, 4, "panel" }, { 3, 4, 3, 3, 10, 12, "panel" }, { 2, 2, 1, 1, 5, 9, "panel2" }, { 0, 1, 2, 2, 10, 12, "panel" }, { 0, 0, 3, 3, 10, 10, "panel2" },
		{ 2, 2, 2, 6, 4, 4, "iron" }, { 0, 1, 6, 6, 4, 4, "iron" }, { 0, 0, 3, 3, 2, 3, "motor" }, { 1, 1, 2, 3, 2, 3, "panel" }, { 2, 2, 2, 3, 11, 12, "panel" }, { 2, 2, 2, 2, 10, 10, "rubber" } } },
	coco = { wheels = CAR, no = WHEELS, core = core(), paint = { "3fc75a", "ff7fa8" }, design = {
		{ 2, 2, 1, 2, 5, 9, "wood" }, { 2, 2, 2, 2, 2, 4, "wood" }, { 0, 1, 2, 2, 10, 12, "wood" }, { 0, 0, 2, 2, 13, 13, "wood" }, { 2, 2, 2, 2, 10, 11, "wood" },
		{ 0, 0, 3, 6, 3, 3, "wood" }, { 0, 0, 7, 7, 2, 4, "panel" }, { 1, 2, 7, 7, 3, 3, "panel" }, { 3, 3, 6, 7, 3, 3, "panel" }, { 0, 0, 6, 7, 1, 1, "panel" },
		{ 1, 1, 3, 3, 11, 11, "panel2" }, { 2, 4, 4, 4, 3, 3, "panel" }, { 2, 2, 3, 3, 3, 3, "wood" }, { 2, 4, 3, 3, 11, 11, "panel" } } },
	bath = { wheels = CAR, no = WHEELS, core = core(), paint = { "f6f9ff", "38b6ff" }, design = {
		{ 2, 2, 1, 2, 5, 9, "panel" }, { 2, 2, 2, 2, 3, 4, "iron" }, { 2, 2, 2, 2, 10, 11, "iron" }, { 2, 2, 3, 3, 3, 11, "panel2" }, { 0, 1, 2, 2, 11, 11, "panel" }, { 0, 1, 3, 3, 11, 11, "panel2" }, { 0, 1, 2, 2, 12, 12, "rubber" },
		{ 0, 1, 3, 3, 3, 3, "panel2" }, { 0, 0, 3, 3, 12, 12, "gold" }, { 0, 0, 4, 4, 11, 11, "gold" }, { 1, 1, 4, 4, 11, 11, "cloud" }, { 2, 2, 4, 4, 4, 4, "cloud" }, { 1, 1, 4, 4, 3, 3, "cloud" }, { 3, 3, 3, 3, 11, 11, "rubber" } } },
	hotrod = { wheels = LONG, no = WHEELS, core = core(), paint = { "e32030", "ffb01f" }, design = {
		{ 2, 2, 1, 2, 4, 9, "panel" }, { 2, 2, 3, 3, 4, 5, "panel" }, { 0, 1, 2, 2, 10, 13, "panel" }, { 0, 0, 3, 3, 10, 12, "motor" }, { 1, 1, 3, 3, 10, 10, "panel2" }, { 1, 1, 3, 3, 12, 12, "iron" },
		{ 2, 2, 2, 2, 10, 12, "panel2" }, { 0, 1, 3, 4, 3, 3, "panel" }, { 0, 1, 3, 3, 2, 2, "panel" }, { 2, 2, 3, 4, 3, 3, "panel" }, { 3, 4, 4, 4, 2, 4, "panel" }, { 3, 3, 1, 1, 5, 7, "iron" } } },
	bee = { wheels = CAR, no = WHEELS, core = core(), paint = { "ffc61a", "ff8a1f" }, design = {
		{ 2, 2, 1, 2, 5, 6, "panel" }, { 2, 2, 1, 2, 7, 7, "rubber" }, { 2, 2, 1, 2, 8, 9, "panel" }, { 0, 2, 2, 2, 10, 10, "rubber" }, { 0, 1, 2, 3, 11, 12, "panel" }, { 1, 1, 3, 3, 13, 13, "glow" },
		{ 1, 1, 4, 5, 12, 12, "rubber" }, { 0, 1, 3, 3, 2, 3, "panel" }, { 2, 2, 2, 3, 3, 3, "rubber" }, { 2, 2, 4, 5, 3, 3, "cloud" }, { 3, 4, 5, 5, 3, 4, "cloud" }, { 0, 0, 2, 2, 1, 1, "iron" } } },
	truck = { wheels = BIG, no = TALL, core = core(), paint = { "2f6fe8", "ff7a1a" }, design = {
		{ 2, 2, 1, 3, 5, 8, "panel" }, { 0, 1, 2, 3, 10, 12, "panel" }, { 2, 2, 2, 3, 9, 12, "panel" }, { 0, 2, 2, 2, 13, 13, "iron" }, { 2, 2, 1, 1, 13, 13, "iron" }, { 2, 3, 4, 4, 10, 12, "panel2" },
		{ 3, 3, 4, 4, 2, 4, "panel2" }, { 2, 2, 2, 6, 3, 3, "iron" }, { 1, 1, 4, 4, 11, 11, "stone" }, { 0, 1, 3, 3, 2, 3, "stone" }, { 0, 0, 4, 4, 3, 3, "motor" } } },
	ufo = { wheels = HOVER, no = {}, core = core({ { 2, 2, 1, 1, 2, 2, "frame" }, { 2, 2, 1, 1, 12, 12, "frame" } }), paint = { "8a5cf0", "4fe0d0" }, design = {
		{ 2, 3, 2, 2, 3, 11, "panel" }, { 4, 4, 2, 2, 5, 9, "panel" }, { 0, 1, 2, 2, 10, 13, "panel" }, { 2, 2, 2, 2, 2, 2, "panel" }, { 2, 2, 2, 2, 12, 12, "panel" }, { 0, 1, 3, 3, 10, 10, "glass" }, { 2, 2, 3, 3, 5, 8, "glass" },
		{ 0, 1, 3, 3, 12, 12, "panel2" }, { 3, 3, 3, 3, 4, 4, "glow" }, { 3, 3, 3, 3, 10, 10, "glow" }, { 0, 0, 3, 5, 3, 3, "spark" }, { 0, 0, 6, 6, 3, 3, "diamond" } } },
	dragster = { wheels = LONG, no = WHEELS, core = core(), paint = { "f0337a", "fff3f8" }, design = {
		{ 2, 2, 1, 2, 4, 7, "panel" }, { 0, 0, 2, 2, 10, 13, "panel" }, { 1, 1, 2, 2, 10, 11, "panel2" }, { 0, 3, 1, 1, 13, 13, "panel2" }, { 0, 0, 3, 4, 2, 3, "motor" }, { 1, 1, 3, 3, 2, 3, "panel" },
		{ 2, 2, 2, 5, 1, 1, "iron" }, { 2, 2, 2, 2, 2, 2, "iron" }, { 0, 4, 6, 6, 1, 2, "panel" }, { 4, 4, 5, 7, 1, 2, "panel2" }, { 1, 1, 3, 3, 10, 10, "spark" }, { 2, 2, 2, 3, 3, 3, "iron" } } },
}

function M.key(x, y, z) return (y - 1) * 117 + (z - 1) * 9 + x end
function M.at(k)
	k = k - 1
	local y = math.floor(k / 117)
	k = k - y * 117
	return k % 9 + 1, y + 1, math.floor(k / 9) + 1
end

local function spread(boxes, put)
	for _, b in ipairs(boxes) do
		for dx = b[1], b[2] do for y = b[3], b[4] do for z = b[5], b[6] do
			put(M.key(5 + dx, y, z), b[7])
			if dx > 0 then put(M.key(5 - dx, y, z), b[7]) end
		end end end
	end
end

for id, f in pairs(M.list) do
	f.id = id
	f.fixed, f.empty, f.stock = {}, {}, {}  -- key -> tile; key -> true; list of { key, block }
	spread(f.core, function(k, t) f.fixed[k] = t end)
	spread(f.no, function(k) f.empty[k] = true end)
	spread({ SEAT }, function(k) f.empty[k] = true end)
	local seen = {}
	spread(f.design, function(k, t)
		if not f.fixed[k] and not f.empty[k] and not seen[k] then
			seen[k] = true
			f.stock[#f.stock + 1] = { k, t }
		end
	end)
	table.sort(f.stock, function(a, b) return a[1] < b[1] end)
end

M.seat = { 0, 0.40, -0.10 }
return M
