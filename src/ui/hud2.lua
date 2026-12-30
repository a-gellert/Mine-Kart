-- The race screen for two players on one keyboard: everything twice, a half of the window for each. The single one: hud.lua.
local K = require("src.ui.kit")
local V = require("src.ui.view")
local app = require("src.app")
local i18n = require("src.platform.i18n")
local audio = require("src.platform.audio")
local tr = i18n.t
local M = {}
local v3, C = vmath.vector3, K.C
local min, max, sin, floor = math.min, math.max, math.sin, math.floor
local h
local ROLL = { "nitro", "slime", "coconut", "bubble", "crab", "bomb", "rocket", "storm", "gull" }
local PCOL = { K.hex("5cd0ff"), K.hex("ffb03a") } -- the colours of the players
M.COLORS = PCOL

local function item_icon(id, driver) return id == "special" and "i_sp_" .. driver or "i_" .. id end

function M.close()
	K.close("hud") K.close("big1") K.close("big2")
	h = nil
end

--- map: function of hud.lua that draws the track.
function M.build(s, map)
	h = { s = s, last = { {}, {} }, p = {} }
	local W, H = V.w, V.h
	local half, race = W / 2, s.race
	K.open("hud")
	K.box(half, H / 2, 12, H * 1.02, "white", C.navy)
	for n = 1, 2 do
		local k = s.race.humans[n]
		local x0 = (n - 1) * half
		local p = { k = k, x = x0 + half / 2 }
		local xl, xr = x0 + (n == 2 and 116 or 0), x0 + half - (n == 1 and 214 or 96) -- the map stands in the middle
		local xs = x0 + (n == 2 and race.knock and 240 or 106) -- the clock stands in the middle
		p.slot = K.box(xs, H - 106, 160, 160, "slot")
		p.item = K.icon(xs, H - 106, 108, "i_nitro", nil, { a = 0 })
		p.count = K.text(xs + 54, H - 158, "", 42, C.gold)
		p.key = K.text(xs, H - 208, n == 1 and "E" or "L", 28, C.white, { a = 0 })
		-- who is who
		K.box(xl + 96, 84, 92, 92, "round", C.navy)
		K.box(xl + 96, 84, 84, 84, "round", PCOL[n])
		K.icon(xl + 96, 86, 80, "d_" .. k.driver)
		K.box(xl + 246, 54, 168, 60, "plate")
		K.icon(xl + 190, 54, 40, s.race.knock and "s_person" or "s_flag")
		p.lap = K.text(xl + 268, 55, "", 34, C.white)
		K.box(xl + 236, 118, 148, 56, "plate")
		K.icon(xl + 190, 118, 44, "i_coin")
		p.coin = K.text(xl + 252, 119, "0", 32, C.gold)
		p.place = K.text(xr, 100, tostring(k.place), 150, C.gold)
		p.place_s = gui.get_scale(p.place)
		p.wrong = K.text(p.x, H * 0.60, tr("wrong_way"), 56, C.red, { a = 0, w = half * 0.8 })
		p.warn = K.icon(p.x, 190, 104, "i_crab", nil, { a = 0 })
		p.warn_t, p.roll, p.floats = 0, 0, 0
		h.p[n] = p
	end
	map(s, half, 118, 170)
	if s.race.knock then
		K.box(half, H - 56, 250, 84, "plate")
		K.icon(half - 82, H - 56, 66, "i_bomb")
		h.clock = K.text(half + 30, H - 55, "", 54, C.white)
	end
	K.button({ id = "pause", x = W - 58, y = H - 56, w = 88, h = 84, kind = "blue", icon = "s_pause", isize = 44, on = function() app.send("pause") end })
	M.tick(0)
end

local function big(n, s, size, color, time, y)
	local id = "big" .. n
	if K.groups[id] then K.close(id) end
	K.open(id).passive = true
	local t = K.text(h.p[n].x, V.h * (y or 0.66), s, size, color, { w = V.w * 0.42 })
	K.pop(t, 2.0, 0.22)
	if time then
		gui.animate(t, "color.w", 0, gui.EASING_INQUAD, 0.22, time)
		gui.animate(t, "outline.w", 0, gui.EASING_INQUAD, 0.22, time)
	end
end

local function small(n, s, color, icon)
	local p = h.p[n]
	K.use("hud")
	p.floats = (p.floats + 1) % 3
	local y = V.h * 0.42 + p.floats * 54
	local t = K.text(p.x + (icon and 28 or 0), y, s, 38, color, { w = V.w * 0.36 })
	local all = { t }
	if icon then all[2] = K.icon(p.x - min(K.text_w(s, 38), V.w * 0.36) / 2 - 10, y, 60, icon) end
	for _, q in ipairs(all) do
		K.pop(q, 0.3, 0.2)
		gui.animate(q, "position.y", y + 80, gui.EASING_OUTQUAD, 1.0)
		gui.animate(q, "outline.w", 0, gui.EASING_INQUAD, 0.25, 0.7)
		gui.animate(q, "color.w", 0, gui.EASING_INQUAD, 0.3, 0.7, function() gui.delete_node(q) end)
	end
end

local E = {}
function E.count(n, d) big(n, tostring(d), 260, d == 1 and C.orange or C.gold, 0.55, 0.6) end
function E.go(n) big(n, tr("go"), 170, C.green, 0.7, 0.6) end
function E.lap(n, d) local last = d == h.s.cfg.laps big(n, last and tr("last_lap") or tr("lap_n", d), 84, last and C.pink or C.white, 1.2, 0.70) end
function E.finish(n, place) big(n, tr("place_" .. place), 130, place <= 3 and C.gold or C.white, nil, 0.74) end
function E.word(n, id, icon) small(n, tr(id), id == "w_drift3" and C.pink or id == "w_drift2" and C.orange or id == "w_drift1" and C.blue or C.gold, icon) end
function E.target(n, name, icon) small(n, tr("w_hit", tr("n_" .. name)), C.green, icon) end
function E.loot(n, id) small(n, "+1 " .. tr("b_" .. id), C.green, "b_" .. id) end
function E.warn(n, icon) local p = h.p[n] gui.play_flipbook(p.warn, icon) p.warn_t = 1.6 end
function E.last(n) big(n, tr("kn_last"), 76, C.red, 1.6, 0.70) end
function E.out(n) big(n, tr("kn_out"), 110, C.red, 2.2, 0.72) end
function E.gone(n, name) small(n, tr("kn_gone", tr("n_" .. name)), C.white, "d_" .. name) end

--- What happened since the last frame; every message is for one of the players or for both.
function M.feed(list)
	for _, e in ipairs(list) do
		local f = E[e.id]
		if f then for n = 1, 2 do if not e.n or e.n == n then f(n, e.a, e.b) end end end
	end
end

local function half_tick(n, dt)
	local p, L = h.p[n], h.last[n]
	local k, race = p.k, h.s.race
	if L.place ~= k.place then
		local up = L.place and k.place < L.place
		L.place = k.place
		gui.set_text(p.place, tostring(k.place))
		gui.set_color(p.place, k.out and C.red or k.place == 1 and C.gold or k.place <= 3 and C.white or C.dim)
		gui.cancel_animations(p.place, "scale")
		gui.set_scale(p.place, p.place_s * (up and 1.5 or 0.7))
		gui.animate(p.place, "scale", p.place_s, gui.EASING_OUTBACK, 0.35)
	end
	local lap = race.knock and race.alive or max(1, min(k.lap + 1, h.s.cfg.laps))
	if L.lap ~= lap then L.lap = lap gui.set_text(p.lap, race.knock and tostring(lap) or lap .. "/" .. h.s.cfg.laps) end
	if L.coins ~= k.coins then L.coins = k.coins gui.set_text(p.coin, tostring(k.coins)) end
	if k.roll > 0 then
		p.roll = p.roll + dt
		local i = floor(p.roll * 13) % #ROLL + 1
		if L.item ~= i then
			L.item = i
			gui.set_alpha(p.item, 1)
			gui.play_flipbook(p.item, "i_" .. ROLL[i])
			audio.play("tick", 0.6, 0.9 + i * 0.03)
		end
		if L.slot ~= 1 then L.slot = 1 gui.play_flipbook(p.slot, "slot_on") end
	else
		local id = k.item and item_icon(k.item, k.driver) or false
		if L.item ~= id then
			L.item, L.slot = id, nil
			gui.set_alpha(p.item, id and 1 or 0)
			gui.set_alpha(p.key, id and 1 or 0)
			gui.set_outline(p.key, vmath.vector4(0.06, 0.15, 0.36, id and 1 or 0))
			if id then
				gui.play_flipbook(p.item, id)
				gui.cancel_animations(p.item, "scale")
				gui.set_scale(p.item, v3(0.4))
				gui.animate(p.item, "scale", v3(1), gui.EASING_OUTBACK, 0.3)
			end
			gui.play_flipbook(p.slot, id and "slot_on" or "slot")
		end
	end
	local cnt = k.item and k.count > 1 and "×" .. k.count or ""
	if L.count ~= cnt then L.count = cnt gui.set_text(p.count, cnt) end
	local wr = k.wrong > 0.9 and not k.finished and not k.out and (0.65 + 0.35 * sin(race.time * 9)) or 0
	if wr > 0 or L.wrong then gui.set_alpha(p.wrong, wr) gui.set_outline(p.wrong, vmath.vector4(0.06, 0.15, 0.36, wr)) L.wrong = wr > 0 end
	if p.warn_t > 0 then
		p.warn_t = p.warn_t - dt
		gui.set_alpha(p.warn, p.warn_t > 0 and 0.55 + 0.45 * sin(p.warn_t * 22) or 0)
		gui.set_scale(p.warn, v3(1 + 0.12 * sin(p.warn_t * 22)))
	end
end

function M.tick(dt)
	if not h then return end
	for n = 1, 2 do half_tick(n, dt) end
	if h.clock then M.clock(h.clock, h.s.race, h) end
end

--- Seconds until the next one is out: red and beating at the end. keep: where to remember what is shown.
function M.clock(node, race, keep)
	local t = race.phase == "race" and max(0, math.ceil(race.knock.t)) or race.phase == "count" and race.knock.first or 0
	if keep.sec == t then return end
	keep.sec = t
	gui.set_text(node, tostring(t))
	local hot = t <= 5 and race.phase == "race"
	gui.set_color(node, hot and C.red or C.white)
	if hot then
		keep.sec_s = keep.sec_s or gui.get_scale(node)
		gui.cancel_animations(node, "scale")
		gui.set_scale(node, keep.sec_s * 1.45)
		gui.animate(node, "scale", keep.sec_s, gui.EASING_OUTQUAD, 0.4)
	end
end

return M
