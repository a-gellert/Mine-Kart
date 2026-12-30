-- Colours of the shop -> what the models take.
local db = require("src.data.shop_db")
local M = {}
function M.hex(s, a) return vmath.vector4(tonumber(s:sub(1, 2), 16) / 255, tonumber(s:sub(3, 4), 16) / 255, tonumber(s:sub(5, 6), 16) / 255, a or 1) end
--- look: { driver, kart, levels, paint, trail } -> with paint1, paint2 for src/view/karts.lua
function M.dress(look)
	local p = db.by.paint[look.paint or "stock"]
	local t = db.by.trail[look.trail or "stock"]
	return { driver = look.driver, kart = look.kart, levels = look.levels, build = look.build, paint1 = p and p.a and M.hex(p.a) or nil, paint2 = p and p.b and M.hex(p.b) or nil,
		trail = t and t.c and (t.c == "rainbow" and "rainbow" or M.hex(t.c)) or nil }
end
return M
