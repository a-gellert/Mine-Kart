-- Windows and the screens after a race.
local K = require("src.ui.kit")
local V = require("src.ui.view")
local app = require("src.app")
local i18n = require("src.platform.i18n")
local portal = require("src.platform.portal")
local P = require("src.meta.profile")
local R = require("src.meta.rewards")
local Mi = require("src.meta.missions")
local cups = require("src.data.cups_db")
local hud = require("src.ui.hud")
local hud2 = require("src.ui.hud2")
local tr, num = i18n.t, i18n.num
local M = {}
local C, v3 = K.C, vmath.vector3
local min, max, floor = math.min, math.max, math.floor
local function send(n, a) return function() app.send(n, a) end end

local function window_(name, w, h, title, close)
	local g = K.open(name)
	g.modal = true
	local x, y = V.w / 2, V.h / 2
	local s = K.box(x, y, V.w * 1.2, V.h * 1.2, "white", K.hex("06102e", 0.62))
	K.box(x, y, w, h, "panel")
	if title then
		K.box(x, y + h / 2 - 4, min(w - 60, max(520, K.text_w(title, 50) + 190)), 124, "ribbon", nil, { slice = 0 })
		K.text(x, y + h / 2 + 8, title, 50, C.white, { w = w - 220 })
	end
	if close ~= false then K.button({ id = "close", x = x + w / 2 - 34, y = y + h / 2 - 34, w = 100, h = 96, kind = "red", icon = "s_close", isize = 50, on = send("popup") }) end
	return x, y
end

local function toggle(id, x, y, w, icon, text, on, fn)
	K.button({ id = id, x = x, y = y, w = w, h = 108, img = on and "btn_green" or "btn_off", icon = icon, isize = 56, text = text, size = 34, on = fn })
end

function M.settings()
	local st = P.data.settings
	local w, h = 1240, 820
	local x, y = window_("popup", w, h, tr("settings"))
	local cw = w / 2 - 60
	local L, Q = x - cw / 2 - 14, x + cw / 2 + 14
	toggle("sound", L, y + 250, cw, "s_sound", tr("set_sound"), st.sound, send("set", { "sound", not st.sound }))
	toggle("music", Q, y + 250, cw, "s_music", tr("set_music"), st.music, send("set", { "music", not st.music }))
	toggle("assist", L, y + 126, cw, "s_wheel", tr("set_assist"), st.assist, send("set", { "assist", not st.assist }))
	toggle("shake", Q, y + 126, cw, "s_bolt", tr("set_shake"), st.shake, send("set", { "shake", not st.shake }))
	K.button({ id = "steer", x = L, y = y + 2, w = cw, h = 108, kind = "blue", text = tr("set_steer") .. ": " .. tr("steer_" .. st.steer), size = 34, on = send("set", { "steer", st.steer == "stick" and "buttons" or "stick" }) })
	toggle("left", Q, y + 2, cw, "s_mirror", tr("set_left"), st.left, send("set", { "left", not st.left }))
	local n = #i18n.LANGS
	for i, code in ipairs(i18n.LANGS) do
		K.button({ id = "lang_" .. code, x = x + (i - (n + 1) / 2) * 182, y = y - 150, w = 172, h = 96, img = i18n.lang == code and "tab_on" or "tab", text = ({ ru = "RU", en = "EN", tr = "TR", es = "ES", pt = "PT", de = "DE" })[code], size = 40, on = send("lang", code) })
	end
	if not app.touch then K.text(x, y - 262, tr("keys"), 28, C.dim, { wrap = true, w = w - 120, h = 110 })
	elseif portal.can_authorize() then K.button({ id = "auth", x = x, y = y - 286, w = 640, h = 104, kind = "main", text = tr("login"), size = 36, on = send("auth") }) end
	if not app.touch and portal.can_authorize() then K.button({ id = "auth", x = x, y = y - 352, w = 560, h = 88, kind = "main", text = tr("login"), size = 32, on = send("auth") }) end
end

function M.pause()
	local mode = app.mode
	local again = mode ~= "cup"
	local w, h = 760, again and 760 or 630
	local x, y = window_("popup", w, h, tr("pause"), false)
	local yy = y + h / 2 - 170
	K.button({ id = "resume", x = x, y = yy, w = 560, h = 150, kind = "main", text = tr("resume"), size = 54, icon = "s_play", on = send("resume") })
	if again then yy = yy - 150 K.button({ id = "again", x = x, y = yy, w = 560, h = 124, kind = "blue", text = tr("again"), size = 44, icon = "s_retry", on = send("again") }) end
	yy = yy - 142
	K.button({ id = "p_settings", x = x, y = yy, w = 560, h = 124, kind = "violet", text = tr("settings"), size = 44, icon = "s_gear", on = send("popup", "settings") })
	yy = yy - 138
	K.button({ id = "leave", x = x, y = yy, w = 560, h = 124, kind = "red", text = tr("leave"), size = 44, icon = "s_home", on = send("leave") })
end

function M.gift()
	local n, ready = R.gift_state(P.data, portal.time(), portal.zone())
	local w, h = min(V.w - 60, 1380), 640
	local x, y = window_("popup", w, h, tr("gift"))
	local cw = (w - 100) / 7
	for i = 1, 7 do
		local cx, cy = x + (i - 4) * cw, y + 50
		local now = i == n
		local got = not ready and i <= n or i < n
		K.box(cx, cy, cw - 12, 300, now and ready and "card_on" or "card")
		K.text(cx, cy + 112, tr("day_n", i), 28, C.white, { w = cw - 30 })
		local ic = K.icon(cx, cy + 14, i == 7 and 130 or 104, i == 7 and "i_gift" or i > 4 and "i_coins_3" or i > 2 and "i_coins_2" or "i_coins_1", got and K.hex("8094c0") or C.white)
		if now and ready then gui.animate(ic, "scale", v3(1.12, 1.12, 1), gui.EASING_INOUTSINE, 0.5, 0, nil, gui.PLAYBACK_LOOP_PINGPONG) end
		K.text(cx, cy - 100, "+" .. R.GIFTS[i], 32, C.gold, { w = cw - 24 })
		if got then K.icon(cx, cy + 10, 96, "s_check", C.green) end
	end
	if ready then
		local two = portal.rewarded_supported()
		K.button({ id = "gift_take", x = x - (two and 220 or 0), y = y - 210, w = 390, h = 134, kind = "green", text = tr("take"), size = 50, on = send("gift") })
		if two then K.button({ id = "gift_ad", x = x + 220, y = y - 210, w = 390, h = 134, kind = "violet", icon = "i_ad", icolor = C.white, text = "×2", size = 58, on = send("gift", true) }) end
	else K.text(x, y - 206, tr("gift_later"), 40, C.white, { w = w - 100 }) end
end

function M.tasks()
	local w, h = 1180, 760
	local x, y = window_("popup", w, h, tr("tasks"))
	for i, q in ipairs(Mi.fill(P.data)) do
		local m = Mi.info(q)
		local cy = y + 200 - (i - 1) * 206
		K.box(x, cy, w - 70, 190, m.done and "card_on" or "card")
		K.text(x - w / 2 + 80, cy + 34, tr("q_" .. m.id, m.goal), 38, C.white, { pivot = "w", w = w - 430 })
		local bw = w - 440
		K.box(x - w / 2 + 80 + bw / 2, cy - 36, bw, 48, "bar_bg")
		if m.n > 0 then K.box(x - w / 2 + 86, cy - 36, max(36, (bw - 12) * m.n / m.goal), 36, "bar", m.done and C.gold or K.hex("5cd8ff"), { pivot = "w" }) end
		K.text(x - w / 2 + 80 + bw / 2, cy - 35, m.n .. " / " .. m.goal, 30, C.white)
		if m.done then K.button({ id = "task" .. i, x = x + w / 2 - 190, y = cy, w = 260, h = 124, kind = "green", icon = "i_coin", icolor = C.white, text = tostring(m.coins), size = 46, on = send("mission", i) })
		else K.icon(x + w / 2 - 250, cy, 70, "i_coin") K.text(x + w / 2 - 206, cy, tostring(m.coins), 46, C.gold, { pivot = "w" }) end
	end
end

function M.board()
	local w, h = 980, 900
	local x, y = window_("popup", w, h, tr("board"))
	local b = app.board
	if not b or b == "wait" then K.text(x, y, tr("wait"), 44, C.white) return end
	if b == "fail" or #b == 0 then K.text(x, y, tr(b == "fail" and "board_fail" or "board_empty"), 40, C.white, { wrap = true, w = w - 140 })
	else
		for i = 1, min(#b, 10) do
			local q = b[i]
			local cy = y + h / 2 - 130 - (i - 1) * 66
			K.box(x, cy, w - 90, 60, q.me and "tab_on" or "tab", nil, { slice = 26 })
			K.text(x - w / 2 + 96, cy, tostring(q.rank), 34, i <= 3 and C.gold or C.white)
			K.text(x - w / 2 + 150, cy, q.name ~= "" and q.name or tr("nobody"), 32, C.white, { pivot = "w", w = w - 440 })
			K.icon(x + w / 2 - 190, cy, 46, "i_star")
			K.text(x + w / 2 - 150, cy, num(q.score), 34, C.gold, { pivot = "w" })
		end
	end
	if portal.can_authorize() then K.button({ id = "auth", x = x, y = y - h / 2 + 84, w = 620, h = 104, kind = "main", text = tr("login"), size = 34, on = send("auth") }) end
end

--- Something new: a cup, a class, a thing for money.
function M.unlock()
	local u = app.unlock or { icon = "i_gift", text = "" }
	local x, y = window_("popup", 860, 700, u.title or tr("new"), false)
	local rays = K.box(x, y + 60, 620, 620, "rays", K.hex("fff2a0", 0.5), { slice = 0 })
	gui.animate(rays, "euler.z", 360, gui.EASING_LINEAR, 14, 0, nil, gui.PLAYBACK_LOOP_FORWARD)
	local n = K.icon(x, y + 70, 270, u.icon)
	K.pop(n, 0.2, 0.5)
	K.text(x, y - 124, u.text, 42, C.white, { wrap = true, w = 720, h = 110 })
	K.button({ id = "ok", x = x, y = y - 252, w = 360, h = 130, kind = "main", text = tr("ok"), size = 52, on = send("unlock_ok") })
end

-- ============================================================= after the race
local function row(q, i, x, y, w, h, t)
	-- q: { driver, me, time or points, gain }
	local bg = K.box(x, y, w, h - 6, q.me and "tab_on" or "tab", nil, { slice = 24 })
	local all = { bg }
	local function put(n) all[#all + 1] = n return n end
	if q.pn then put(K.box(x - w / 2 + 116, y, h * 0.86, h * 0.86, "round", hud2.COLORS[q.pn])) end
	put(K.text(x - w / 2 + 46, y, tostring(i), h * 0.56, i == 1 and C.gold or C.white))
	put(K.icon(x - w / 2 + 116, y, h * 1.02, "d_" .. q.driver))
	put(K.text(x - w / 2 + 166, y, q.pn and tr("player_n", q.pn) or q.me and tr("you") or tr("n_" .. q.driver), h * 0.48, C.white, { pivot = "w", w = w * 0.38 }))
	if q.gain then
		put(K.text(x + w / 2 - 176, y, "+" .. q.gain, h * 0.46, C.green))
		put(K.text(x + w / 2 - 70, y, tostring(q.points), h * 0.56, C.gold))
	else put(K.text(x + w / 2 - 30, y, q.text, h * 0.46, C.white, { pivot = "e" })) end
	for _, n in ipairs(all) do K.slide(n, V.w * 0.6, 0, 0.35, 0.05 * i) end
end

function M.result()
	local r = app.result
	local W, H = V.w, V.h
	K.open("result")
	K.box(W / 2, H * 0.5, W * 1.1, H * 1.1, "white", K.hex("06123a", 0.35))
	if r.mode == "trial" then
		K.box(W / 2, H - 130, 760, 140, "ribbon", nil, { slice = 0 })
		K.text(W / 2, H - 116, tr(r.record and "record" or "finish"), 58, C.white, { w = 520 })
		K.box(W / 2, H * 0.54, 900, 460, "panel")
		local n = K.text(W / 2, H * 0.54 + 130, hud.time(r.time), 130, C.gold)
		K.pop(n, 1.8, 0.3)
		if r.best then K.text(W / 2, H * 0.54 + 34, tr("best") .. " " .. hud.time(r.best), 38, C.blue) end
		for q = 1, 3 do
			local x = W / 2 + (q - 2) * 230
			K.box(x - 60, H * 0.54 - 100, 88, 88, "round", C.navy)
			K.box(x - 60, H * 0.54 - 100, 74, 74, "round", r.medal >= q and ({ K.hex("e08a4a"), K.hex("d8e4f4"), K.hex("ffd22e") })[q] or K.hex("20407c"))
			K.text(x - 8, H * 0.54 - 100, hud.time(cups.medals[r.track][q]):sub(1, -4), 38, r.medal >= q and C.white or C.dim, { pivot = "w" })
		end
	else
		-- table on the right, the place on the left
		local tw = min(860, W * 0.52)
		local tx = W - tw / 2 - 40
		local rh = min(84, (H - 330) / 8)
		if r.table then K.text(tx, H - 62, tr("cup_race", r.race, r.races), 44, C.white, { w = tw }) else K.text(tx, H - 62, tr("t_" .. r.track), 44, C.white, { w = tw }) end
		for i, q in ipairs(r.table or r.list) do row(q, i, tx, H - 140 - (i - 1) * rh, tw, rh) end
		local lx = (W - tw - 40) / 2
		local n = K.text(lx, H - 190, r.pn and tr("duo_win", r.pn) or tr("place_" .. r.place), r.pn and 110 or 170, r.place <= 3 and C.gold or C.white, { w = lx * 1.8 })
		K.pop(n, 2, 0.35)
		if r.tip then K.text(lx, H - 320, tr(r.tip), 32, C.white, { wrap = true, w = lx * 1.6, h = 110 }) end
	end
	-- coins
	local two = r.mode ~= "trial" and min(860, W * 0.52) or 0
	local lx = r.mode == "trial" and W / 2 or (W - two - 40) / 2
	if r.coins and r.coins.total > 0 then
		local y = r.mode == "trial" and 236 or 400
		local ads = not r.doubled and portal.rewarded_supported()
		if r.mode == "trial" then
			K.box(lx, y + 20, 380, 96, "plate")
			K.icon(lx - 130, y + 20, 96, "i_coin")
			M.sum = K.text(lx + 36, y + 21, "+" .. num(r.coins.total * (r.doubled and 2 or 1)), 62, C.gold)
			if ads then K.button({ id = "double", x = lx + 340, y = y + 20, w = 330, h = 118, kind = "violet", icon = "i_ad", icolor = C.white, text = "×2", size = 58, on = send("double") }) end
		else
			-- under the kart: what the coins are for, the sum, the buttons
			local half = min(420, lx - 28)
			y = (ads or r.retry) and 250 or 110
			local a, b = lx - half / 2 - 8, lx + half / 2 + 8
			K.box(a, y, half, 156, "plate")
			for i, q in ipairs({ { "r_place", r.coins.place }, { "r_coins", r.coins.coins }, { "r_style", r.coins.style } }) do
				K.text(a - half / 2 + 30, y + 45 - (i - 1) * 44, tr(q[1]), 31, C.white, { pivot = "w", w = half - 170 })
				K.text(a + half / 2 - 30, y + 45 - (i - 1) * 44, "+" .. q[2], 33, C.gold, { pivot = "e" })
			end
			K.box(b, y, half, 156, "plate")
			K.icon(b - half / 2 + 76, y, 116, "i_coin")
			M.sum = K.text(b + 56, y + 1, "+" .. num(r.coins.total * (r.doubled and 2 or 1)), 74, C.gold, { w = half - 180 })
			if r.blocks and r.block_n > 0 then -- blocks found on the road and given for the place
				local by, n = y + 146, #r.blocks
				local bw = min(half * 2 + 16, 190 + n * 122)
				K.box(lx, by, bw, 112, "plate")
				K.text(lx - bw / 2 + 28, by, tr("r_blocks"), 31, C.white, { pivot = "w", w = 140 })
				for i, q in ipairs(r.blocks) do
					local bx = lx - bw / 2 + 210 + (i - 1) * 122
					K.pop(K.icon(bx, by, 84, "b_" .. q[1]), 0.1, 0.35, 0.5 + i * 0.15)
					K.text(bx + 44, by - 26, "×" .. q[2], 30, C.gold, { pivot = "w" })
				end
			end
			local both = ads and r.retry
			if ads then K.button({ id = "double", x = both and a or lx, y = 92, w = both and half or 400, h = 124, kind = "violet", icon = "i_ad", icolor = C.white, text = "×2", size = 58, on = send("double") }) end
			if r.retry then K.button({ id = "retry_ad", x = both and b or lx, y = 92, w = half, h = 124, kind = "pink", icon = "i_ad", icolor = C.white, text = tr("retry_ad"), size = 34, on = send("retry") }) end
		end
		K.pop(M.sum, 1.6, 0.3, 0.3)
	elseif r.retry then K.button({ id = "retry_ad", x = lx, y = 116, w = 420, h = 118, kind = "pink", icon = "i_ad", icolor = C.white, text = tr("retry_ad"), size = 34, on = send("retry") }) end
	local bx, bw = W - 40 - min(860, W * 0.52) / 2, min(860, W * 0.52)
	if r.mode == "trial" then bx, bw = W / 2, 860 end
	if r.mode == "cup" then K.button({ id = "next", x = bx, y = 86, w = bw, h = 136, kind = "main", text = tr(r.last and "to_podium" or "next_race"), size = 54, icon = "s_next", on = send("next") })
	else
		K.button({ id = "again", x = bx - bw / 4 - 6, y = 86, w = bw / 2 - 12, h = 136, kind = "blue", text = tr("again"), size = 46, icon = "s_retry", on = send("again") })
		K.button({ id = "next", x = bx + bw / 4 + 6, y = 86, w = bw / 2 - 12, h = 136, kind = "main", text = tr("to_menu"), size = 46, icon = "s_home", on = send("next") })
	end
end

function M.podium()
	local r = app.final
	local W, H = V.w, V.h
	K.open("result")
	K.box(W / 2, H - 120, 980, 160, "ribbon", nil, { slice = 0 })
	K.text(W / 2, H - 104, tr("cup_" .. r.cup), 64, C.white, { w = 700 })
	K.text(W / 2, H - 236, tr("place_" .. r.place), 84, r.place <= 3 and C.gold or C.white)
	if r.place <= 3 then
		for i = 1, 3 do
			local on = i <= r.stars
			local x = W / 2 + (i - 2) * 170
			K.icon(x, H - 372 + (i == 2 and 16 or 0), 150, "i_star", K.hex("06123a", 0.7))
			if on then K.pop(K.icon(x, H - 372 + (i == 2 and 16 or 0), 150, "i_star"), 0.05, 0.45, 0.4 + i * 0.35) end
		end
	else K.text(W / 2, H - 340, tr("cup_try"), 40, C.white, { w = W * 0.7 }) end
	local two = not r.doubled and portal.rewarded_supported()
	K.box(W / 2 - (two and 380 or 330), 96, 330, 110, "plate")
	K.icon(W / 2 - (two and 480 or 430), 96, 100, "i_coin")
	K.text(W / 2 - (two and 350 or 300), 97, "+" .. num(r.coins * (r.doubled and 2 or 1)), 58, C.gold, { w = 220 })
	if two then K.button({ id = "double", x = W / 2, y = 96, w = 330, h = 134, kind = "violet", icon = "i_ad", icolor = C.white, text = "×2", size = 60, on = send("double") }) end
	K.button({ id = "next", x = W / 2 + (two and 380 or 160), y = 96, w = 380, h = 134, kind = "main", text = tr("next"), size = 52, icon = "s_next", on = send("next") })
end

-- ============================================================= small things
function M.toast(o, again)
	local g = K.open("toast")
	g.passive = true
	local w = min(V.w - 200, K.text_w(o.text, 38) + 190)
	local x, y = V.w / 2, V.h - 210
	if app.screen == "result" and app.result and app.result.mode ~= "trial" then x, y = (V.w - min(860, V.w * 0.52) - 40) / 2, 410 w = min(w, x * 1.9)
	elseif app.screen == "podium" then y = 250
	elseif app.popup then y = 74
	elseif app.screen == "menu" and app.page == "build" then x, y = 560 + (V.w - min(620, V.w * 0.42) - 580) / 2, 226 end
	local all = { K.box(x, y, w, 110, "panel"), K.text(x + (o.icon and 44 or 0), y + 1, o.text, 38, C.white, { w = w - 170 }) }
	if o.icon then all[3] = K.icon(x - w / 2 + 66, y, 84, o.icon) end
	if not again then for _, n in ipairs(all) do K.slide(n, 0, y < V.h / 2 and -260 or 260, 0.3) end end
end

function M.portrait()
	local g = K.open("gate")
	g.modal = true
	K.box(V.w / 2, V.h / 2, V.w * 3, V.h * 3, "white", K.hex("123a86"))
	local n = K.box(V.w / 2, V.h / 2 + 120, 210, 380, "panel_white")
	gui.animate(n, "euler.z", 90, gui.EASING_INOUTBACK, 1.0, 0.5, nil, gui.PLAYBACK_LOOP_PINGPONG)
	K.text(V.w / 2, V.h / 2 - 230, tr("rotate"), 80, C.white, { wrap = true, w = V.w * 0.8 })
end

return M
