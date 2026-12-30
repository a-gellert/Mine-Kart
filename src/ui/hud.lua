-- The race screen: place, lap, coins, item, map, touch buttons, big words.
local K = require("src.ui.kit")
local V = require("src.ui.view")
local app = require("src.app")
local i18n = require("src.platform.i18n")
local audio = require("src.platform.audio")
local bridge = require("src.platform.test_bridge")
local scene = require("src.game.scene")
local P = require("src.meta.profile")
local T = require("src.sim.track")
local hud2 = require("src.ui.hud2")
local tr = i18n.t
local M = {}
local v3, C = vmath.vector3, K.C
local sin, cos, min, max, abs, floor, pi = math.sin, math.cos, math.min, math.max, math.abs, math.floor, math.pi

local h = {}      -- nodes and what they show
local fingers = {}
local function text_time(t) return ("%d:%05.2f"):format(floor(t / 60), t % 60) end
M.time = text_time

function M.close()
	K.close("hud") K.close("pads") K.close("big") K.close("lines")
	hud2.close()
	h = {}
	M.release_all()
end

function M.release_all()
	fingers = {}
	for _, c in ipairs(app.ctls) do c.left, c.right, c.axis, c.gas, c.brake, c.drift, c.item, c.back, c.item_tap, c.gas_up = false, false, 0, false, false, false, false, false, false, false c.keys = {} end
end

local ITEMS = { "nitro", "slime", "coconut", "bubble", "crab", "bomb", "rocket", "storm", "gull" }
local function item_icon(id, driver) return id == "special" and "i_sp_" .. driver or "i_" .. id end

local function build_map(s, x, y, size)
	local r = s.track.main
	local x0, x1, z0, z1 = 1e9, -1e9, 1e9, -1e9
	for i = 1, r.n do x0, x1, z0, z1 = min(x0, r.x[i]), max(x1, r.x[i]), min(z0, r.z[i]), max(z1, r.z[i]) end
	local k = size / max(x1 - x0, z1 - z0)
	local mx = s.cfg.mirror and 1 or -1
	local cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
	function h.at(px, pz) return x + (px - cx) * k * mx, y + (pz - cz) * k end
	local N = 54
	local pts = {}
	for i = 0, N - 1 do
		local a = floor(i * r.n / N) + 1
		pts[i + 1] = { h.at(r.x[a], r.z[a]) }
	end
	for pass = 1, 2 do
		for i = 1, N do
			local a, b = pts[i], pts[i % N + 1]
			local dx, dy = b[1] - a[1], b[2] - a[2]
			local l = math.sqrt(dx * dx + dy * dy)
			K.box((a[1] + b[1]) / 2, (a[2] + b[2]) / 2, l + (pass == 1 and 12 or 5), pass == 1 and 19 or 9, "white", pass == 1 and C.navy or C.white, { rot = math.deg(math.atan2(dy, dx)), slice = 0, a = pass == 1 and 0.85 or 1 })
		end
	end
	local sx, sy = h.at(r.x[1], r.z[1])
	K.box(sx, sy, 24, 12, "check_bg", nil, { rot = math.deg(math.atan2(r.fz[1], r.fx[1] * mx)) + 90 })
	h.dots = {}
	for i, q in ipairs(s.race.karts) do
		if not q.human then h.dots[i] = K.icon(0, 0, s.duo and 32 or 38, "d_" .. q.driver) end
	end
	if s.gview then h.gdot = K.box(0, 0, 26, 26, "round", K.hex("7fe8ff", 0.9)) end
	h.dot_bg = {}
	for n, q in ipairs(s.race.humans) do
		h.dot_bg[q.n] = K.box(0, 0, s.duo and 54 or 62, s.duo and 54 or 62, "round", s.duo and hud2.COLORS[n] or C.gold)
		h.dots[q.n] = K.icon(0, 0, s.duo and 44 or 52, "d_" .. q.driver)
	end
end

function M.build()
	M.close()
	local s = scene.current()
	if not s then return end
	local me = s.me
	local W, H = V.w, V.h
	local touch = app.touch
	h.s, h.trial = s, s.cfg.mode == "trial"
	if s.duo then hud2.build(s, build_map) return end
	h.knock = s.race.knock
	local lines = K.open("lines")
	lines.passive = true
	h.lines = {}
	for i = 1, 16 do h.lines[i] = { n = K.box(0, 0, 10, 10, "speed", C.white, { a = 0, slice = 0 }), t = i / 16, a = i * 2.4 } end

	local g = K.open("hud")
	local px, py = touch and 122 or W - 140, touch and H - 108 or 128
	if not h.trial then
		h.place = K.text(px, py, tostring(me.place), touch and 150 or 190, C.gold, { pivot = "c" })
		h.place_s = gui.get_scale(h.place)
	end
	-- lap and coins
	local bx, by = touch and (h.trial and 150 or 330) or 150, touch and H - 72 or 70
	K.box(bx, by, 220, 72, "plate")
	K.icon(bx - 70, by, 48, h.knock and "s_person" or "s_flag")
	h.lap = K.text(bx + 26, by + 1, "", 42, C.white)
	local cx, cy = touch and bx or bx + 236, touch and by - 82 or by
	K.box(cx, cy, 200, 72, "plate")
	h.coin_i = K.icon(cx - 60, cy, 56, "i_coin")
	h.coin = K.text(cx + 22, cy + 1, "0", 42, C.gold)
	if h.trial then
		K.box(W / 2, H - 62, 330, 84, "plate")
		h.time = K.text(W / 2, H - 60, "0:00.00", 54, C.white)
		if s.cfg.record then K.text(W / 2, H - 128, tr("best") .. " " .. text_time(s.cfg.record), 30, C.blue) end
	end
	if h.knock then
		K.box(W / 2, H - 66, 290, 100, "plate")
		K.icon(W / 2 - 96, H - 66, 80, "i_bomb")
		h.clock = K.text(W / 2 + 34, H - 65, "", 66, C.white)
	end
	-- item
	local ix, iy = touch and W - 170 or 128, touch and 470 or H - 128
	if touch and P.data.settings.left then ix = 170 end
	h.ix, h.iy = ix, iy
	h.slot = K.box(ix, iy, 190, 190, "slot")
	h.item = K.icon(ix, iy, 128, "i_nitro", nil, { a = 0 })
	if h.trial then gui.set_enabled(h.slot, false) end -- no items against the clock
	h.count = K.text(ix + 62, iy - 62, "", 50, C.gold)
	if not touch then h.key = K.text(ix, iy - 122, "E", 30, C.white, { a = 0 }) end
	-- map and pause
	K.button({ id = "pause", x = W - 74, y = H - 74, w = 104, h = 100, kind = "blue", icon = "s_pause", isize = 54, on = function() app.send("pause") end })
	build_map(s, W - 170, touch and H - 262 or H - 270, 210)
	h.wrong = K.text(W / 2, H * 0.60, tr("wrong_way"), 74, C.red, { a = 0, w = W * 0.7 })
	h.warn = K.icon(W / 2, 170, 120, "i_crab", nil, { a = 0 })
	h.warn_t = 0
	h.tip = nil
	M.pads()
	h.last = {}
	h.roll = 0
	K.open("big").passive = true
	M.tick(0)
end

-- ============================================================= touch
function M.pads()
	K.close("pads")
	h.pads = nil
	if not app.touch then return end
	local g = K.open("pads")
	g.passive = true
	local W = V.w
	local set = P.data.settings
	local left = set.left
	local function X(x) return left and W - x or x end
	h.pads = {}
	local function pad(id, x, y, d, img)
		h.pads[id] = { x = X(x), y = y, d = d, n = K.box(X(x), y, d, d, img, nil, { a = 0.92 }) }
	end
	if set.steer == "stick" then
		h.ring = K.box(X(260), 230, 290, 290, "pad_ring", nil, { a = 0.8 })
		h.cap = K.box(X(260), 230, 130, 130, "pad_cap", nil, { a = 0.95 })
		h.home = { X(260), 230 }
	else
		local a, b = 150, 392
		if left then a, b = b, a end
		pad("left", a, 180, 224, "pad_left")
		pad("right", b, 180, 224, "pad_right")
	end
	pad("drift", W - 176, 196, 260, "pad_drift")
	pad("brake", W - 392, 112, 142, "pad_brake")
	if not h.trial then h.pads.item = { x = h.ix, y = h.iy, d = 230, n = h.slot } end
end

local function press(id, down)
	local p = h.pads[id]
	if p then gui.cancel_animations(p.n, "scale") gui.animate(p.n, "scale", v3(down and 0.90 or 1), gui.EASING_OUTQUAD, 0.07) end
	local c = app.ctl
	if id == "item" then if down then c.item_tap = true end
	else c[id] = down end
end

local function which(x, y)
	local best, bd
	for id, p in pairs(h.pads) do
		local d = ((x - p.x) ^ 2 + (y - p.y) ^ 2) ^ 0.5 / (p.d * 0.5)
		if d < 1.35 and (not bd or d < bd) then best, bd = id, d end
	end
	return best
end

function M.touch(key, phase, x, y)
	if not h.pads then return end
	scene.skip()
	local stick = P.data.settings.steer == "stick"
	local side = (x < V.w * 0.45) ~= (P.data.settings.left == true)
	if phase == "down" then
		local id = which(x, y)
		if stick and side and (not id or id == "left" or id == "right") then
			fingers[key] = { stick = true, x = x, y = y }
			gui.set_position(h.ring, v3(x, y, 0))
			gui.set_position(h.cap, v3(x, y, 0))
		else
			-- the whole half of the screen steers: no need to look at the buttons
			if not id and not stick and side and y < V.h * 0.55 then id = x < (h.pads.left.x + h.pads.right.x) / 2 and "left" or "right" end
			fingers[key] = { id = id }
			if id then press(id, true) end
		end
	elseif phase == "move" then
		local f = fingers[key]
		if not f then return end
		if f.stick then
			local dx = x - f.x
			local R = 105
			if abs(dx) > R then f.x = x - (dx > 0 and R or -R) dx = x - f.x end
			gui.set_position(h.ring, v3(f.x, f.y, 0))
			gui.set_position(h.cap, v3(x, f.y, 0))
			local a = dx / R
			app.ctl.axis = abs(a) < 0.10 and 0 or (abs(a) - 0.10) / 0.90 * (a > 0 and 1 or -1)
		elseif f.id == "left" or f.id == "right" then
			local id = x < (h.pads.left.x + h.pads.right.x) / 2 and "left" or "right"
			if id ~= f.id and ((x < V.w * 0.45) ~= (P.data.settings.left == true)) then press(f.id, false) f.id = id press(id, true) end
		end
	else
		local f = fingers[key]
		fingers[key] = nil
		if not f then return end
		if f.stick then
			app.ctl.axis = 0
			gui.set_position(h.ring, v3(h.home[1], h.home[2], 0))
			gui.set_position(h.cap, v3(h.home[1], h.home[2], 0))
		elseif f.id then press(f.id, false) end
	end
end

-- ============================================================= words
local function big(s, size, color, time, y)
	if K.groups.big then K.close("big") end
	K.open("big").passive = true
	local n = K.text(V.w / 2, V.h * (y or 0.64), s, size, color, { w = V.w * 0.8 })
	K.pop(n, 2.2, 0.22)
	gui.animate(n, "color.w", 0, gui.EASING_INQUAD, 0.22, time or 0.8)
	gui.animate(n, "outline.w", 0, gui.EASING_INQUAD, 0.22, time or 0.8)
	return n
end

local floats = 0
local function small(s, color, icon)
	if K.groups.hud == nil then return end
	K.use("hud")
	floats = (floats + 1) % 3
	local x, y = V.w / 2, V.h * 0.40 + floats * 64
	local n = K.text(x + (icon and 34 or 0), y, s, 46, color)
	local all = { n }
	if icon then all[2] = K.icon(x - K.text_w(s, 46) / 2 - 10, y, 72, icon) end
	for _, q in ipairs(all) do
		K.pop(q, 0.3, 0.2)
		local p = gui.get_position(q)
		gui.animate(q, "position.y", p.y + 90, gui.EASING_OUTQUAD, 1.0)
		gui.animate(q, "outline.w", 0, gui.EASING_INQUAD, 0.25, 0.7)
		gui.animate(q, "color.w", 0, gui.EASING_INQUAD, 0.3, 0.7, function() gui.delete_node(q) end)
	end
end

local E = {}
function E.ready()
	if h.knock and (P.data.tips.knock or 0) < 2 then P.data.tips.knock = (P.data.tips.knock or 0) + 1 h.knock_tip = 9 M.say_tip("tip_knock") end
	if h.s.cfg.tutor then M.say_tip(app.touch and "tip_start_touch" or "tip_start") end end
function E.count(n) big(tostring(n), 330, n == 1 and C.orange or C.gold, 0.55, 0.6) end
function E.go() big(tr("go"), 260, C.green, 0.7, 0.6) if h.s.cfg.tutor then M.say_tip(nil) end end
function E.lap(n) big(n == h.s.cfg.laps and tr("last_lap") or tr("lap_n", n), 120, n == h.s.cfg.laps and C.pink or C.white, 1.3, 0.70) end
function E.finish(place) big(h.trial and tr("finish") or tr("place_" .. place), h.trial and 170 or 200, place <= 3 and C.gold or C.white, 2.4, 0.74) M.pads_off() end
function E.word(id, icon) small(tr(id), id == "w_drift3" and C.pink or id == "w_drift2" and C.orange or id == "w_drift1" and C.blue or C.gold, icon) end
function E.target(name, icon) small(tr("w_hit", tr("n_" .. name)), C.green, icon) end
function E.loot(id) small("+1 " .. tr("b_" .. id), C.green, "b_" .. id) end
function E.last() big(tr("kn_last"), 110, C.red, 1.6, 0.70) end
function E.out() big(tr("kn_out"), 170, C.red, 2.4, 0.72) M.pads_off() end
function E.gone(name) small(tr("kn_gone", tr("n_" .. name)), C.white, "d_" .. name) end
function E.warn(icon) gui.play_flipbook(h.warn, icon) h.warn_t = 1.6 end
function E.lap_time(t) small(text_time(t), C.blue, "s_clock") end

function M.pads_off() K.close("pads") h.pads = nil M.release_all() end

function M.say_tip(id)
	K.close("tip")
	h.tip_id = id
	if not id then return end
	K.open("tip").passive = true
	local s = tr(id)
	local w = min(V.w * 0.62, 1000)
	local th = K.text_h(s, 40, w - 60)
	local y = V.h * 0.80
	K.box(V.w / 2, y, w, th + 56, "panel")
	local n = K.text(V.w / 2, y, s, 40, C.white, { wrap = true, w = w - 60 })
	K.fade_in(n, 0.2)
end

-- the first race teaches: one thing at a time, the next one after it was done
local function tutor(me, race, dt)
	local st = h.tutor or { n = 1, t = 0 }
	h.tutor = st
	st.t = st.t + dt
	local STEP = { { "steer", function() return abs(me.st) > 0.3 end, 2.5 }, { "drift", function() return me.stat.drifts > 0 end, 5 }, { "item", function() return me.stat.items > 0 end, 0.1, function() return me.item end } }
	local q = STEP[st.n]
	if race.phase ~= "race" or not q or me.finished then if h.tip_id then M.say_tip(nil) end return end
	local on = not q[4] or q[4]()
	local id = "tip_" .. q[1] .. (app.touch and "_touch" or "")
	if on and h.tip_id ~= id and not st.done then M.say_tip(id) st.t = 0 end
	if h.tip_id == id and q[2]() and st.t > 1 then st.done = true end
	if h.tip_id == id and (st.done or st.t > 14) then
		M.say_tip(nil)
		if st.done and q[1] ~= "steer" then audio.play("star") end
		st.n, st.done, st.t = st.n + 1, nil, 0
	end
end

-- ============================================================= every frame
--- Everybody on the map; who is out goes away.
local function dots(s, race)
	for i, k in ipairs(race.karts) do
		local n = h.dots[i]
		if n then
			local x, y = h.at(k.x, k.z)
			gui.set_position(n, v3(x, y, 0))
			if h.dot_bg[i] then gui.set_position(h.dot_bg[i], v3(x, y, 0)) end
			if k.out then
				gui.delete_node(n)
				if h.dot_bg[i] then gui.delete_node(h.dot_bg[i]) end
				h.dots[i], h.dot_bg[i] = nil, nil
			end
		end
	end
end
function M.tick(dt)
	local s = h.s
	if not s or s ~= scene.current() then return end
	local race, me, L = s.race, s.me, h.last
	local feed = app.feed
	app.feed = {}
	if s.duo then hud2.feed(feed) hud2.tick(dt) dots(s, race) return end
	for _, e in ipairs(feed) do if E[e.id] then E[e.id](e.a, e.b) end end
	if h.clock then hud2.clock(h.clock, race, h) end
	if h.knock_tip then
		h.knock_tip = h.knock_tip - dt
		if h.knock_tip <= 0 then h.knock_tip = nil if h.tip_id == "tip_knock" then M.say_tip(nil) end end
	end
	if h.place and L.place ~= me.place then
		local up = L.place and me.place < L.place
		L.place = me.place
		gui.set_text(h.place, tostring(me.place))
		gui.set_color(h.place, me.place == 1 and C.gold or me.place <= 3 and C.white or C.dim)
		gui.cancel_animations(h.place, "scale")
		gui.set_scale(h.place, h.place_s * (up and 1.5 or 0.7))
		gui.animate(h.place, "scale", h.place_s, gui.EASING_OUTBACK, 0.35)
	end
	local lap = h.knock and race.alive or max(1, min(me.lap + 1, s.cfg.laps))
	if L.lap ~= lap then L.lap = lap gui.set_text(h.lap, h.knock and lap .. "/" .. #race.karts or lap .. "/" .. s.cfg.laps) end
	if L.coins ~= me.coins then
		if L.coins then gui.cancel_animations(h.coin_i, "scale") gui.set_scale(h.coin_i, v3(1.5)) gui.animate(h.coin_i, "scale", v3(1), gui.EASING_OUTBACK, 0.3) end
		L.coins = me.coins
		gui.set_text(h.coin, tostring(me.coins))
	end
	if h.time then gui.set_text(h.time, text_time(me.finished or race.time)) end
	-- item: the roulette runs through the pictures
	if me.roll > 0 then
		h.roll = h.roll + dt
		local n = floor(h.roll * 13) % #ITEMS + 1
		if L.item ~= n then
			L.item = n
			gui.set_alpha(h.item, 1)
			gui.play_flipbook(h.item, "i_" .. ITEMS[n])
			audio.play("tick", 0.8, 0.9 + n * 0.03)
		end
		if L.slot ~= 1 then L.slot = 1 gui.play_flipbook(h.slot, "slot_on") end
	else
		local id = me.item and item_icon(me.item, me.driver) or false
		if L.item ~= id then
			L.item = id
			gui.set_alpha(h.item, id and 1 or 0)
			if h.key then gui.set_alpha(h.key, id and 1 or 0) gui.set_outline(h.key, vmath.vector4(0.06, 0.15, 0.36, id and 1 or 0)) end
			if id then
				gui.play_flipbook(h.item, id)
				gui.cancel_animations(h.item, "scale")
				gui.set_scale(h.item, v3(0.4))
				gui.animate(h.item, "scale", v3(1), gui.EASING_OUTBACK, 0.3)
			end
			L.slot = nil
			gui.play_flipbook(h.slot, id and "slot_on" or "slot")
		end
	end
	local cnt = me.item and me.count > 1 and "×" .. me.count or ""
	if L.count ~= cnt then L.count = cnt gui.set_text(h.count, cnt) end
	-- map
	dots(s, race)
	if h.gdot and s.gview then
		local p = go and s.ghost and require("src.game.ghost").at(s.ghost, race.phase == "count" and 0 or race.time)
		if p then local x, _, z = require("src.game.ghost").at(s.ghost, race.phase == "count" and 0 or race.time) local mx, my = h.at(x, z) gui.set_position(h.gdot, v3(mx, my, 0)) end
	end
	-- the wrong way, danger from behind
	local wr = me.wrong > 0.9 and not me.finished and (0.65 + 0.35 * sin(race.time * 9)) or 0
	if wr > 0 or L.wrong then gui.set_alpha(h.wrong, wr) gui.set_outline(h.wrong, vmath.vector4(0.06, 0.15, 0.36, wr)) L.wrong = wr > 0 end
	if h.warn_t > 0 then
		h.warn_t = h.warn_t - dt
		local a = h.warn_t > 0 and 0.55 + 0.45 * sin(h.warn_t * 22) or 0
		gui.set_alpha(h.warn, a)
		gui.set_scale(h.warn, v3(1 + 0.12 * sin(h.warn_t * 22)))
	end
	-- lines of speed
	local want = (me.boost > 0 or me.rocket > 0) and 1 or 0
	h.fast = (h.fast or 0) + (want - (h.fast or 0)) * min(1, dt * 8)
	if h.fast > 0.02 or L.fast then
		local W, H = V.w, V.h
		for i, q in ipairs(h.lines) do
			q.t = q.t + dt * (1.9 + (i % 4) * 0.35)
			if q.t > 1 then q.t = q.t - 1 q.a = q.a + 2.4 + (i % 3) * 0.7 end
			local r = 0.42 + q.t * 0.55
			local x, y = W / 2 + cos(q.a) * W * 0.62 * r, H * 0.54 + sin(q.a) * H * 0.85 * r
			local dx, dy = x - W / 2, y - H * 0.54
			gui.set_position(q.n, v3(x, y, 0))
			gui.set_euler(q.n, v3(0, 0, math.deg(math.atan2(dy, dx))))
			gui.set_size(q.n, v3(160 + 240 * q.t, 7 + 9 * q.t, 0))
			gui.set_alpha(q.n, h.fast * min(1, q.t * 3) * (1 - q.t) * 0.95)
		end
		L.fast = h.fast > 0.02
	end
	if s.cfg.tutor then tutor(me, race, dt) end
end

function M.report()
	if not bridge.enabled() or not h.pads then return end
	for id, p in pairs(h.pads) do bridge.set_button("pad_" .. id, p.x * V.s, V.win_h - p.y * V.s) end
end

return M
