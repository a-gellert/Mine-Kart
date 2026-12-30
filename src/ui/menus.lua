-- Pages between races: home, cups, quick race and time trial, garage, shop.
local K = require("src.ui.kit")
local V = require("src.ui.view")
local app = require("src.app")
local i18n = require("src.platform.i18n")
local portal = require("src.platform.portal")
local iap = require("src.platform.iap")
local P = require("src.meta.profile")
local R = require("src.meta.rewards")
local Mi = require("src.meta.missions")
local cups = require("src.data.cups_db")
local karts = require("src.data.karts_db")
local drivers = require("src.data.drivers_db")
local shop = require("src.data.shop_db")
local hud = require("src.ui.hud")
local blocks = require("src.data.blocks_db")
local frames = require("src.data.frames_db")
local B = require("src.sim.build")
local Wk = require("src.game.workshop")
local tr, num = i18n.t, i18n.num
local M = {}
local C, v3 = K.C, vmath.vector3
local min, max, floor = math.min, math.max, math.floor

local function send(n, a) return function() app.send(n, a) end end

--- Bar over every page: back, coins, stars, settings.
local function top(back, title)
	local W, H = V.w, V.h
	if back then
		K.button({ id = "back", x = 84, y = H - 80, w = 118, h = 108, kind = "blue", icon = "s_back", isize = 58, on = send("page", back) })
		K.text(170, H - 78, title, 62, C.white, { pivot = "w", w = W - 980 })
	end
	K.button({ id = "settings", x = W - 76, y = H - 78, w = 108, h = 104, kind = "blue", icon = "s_gear", isize = 58, on = send("popup", "settings") })
	local n = K.text(W - 300, H - 77, num(P.data.coins), 44, C.gold, { w = 160 })
	K.box(W - 302, H - 78, 290, 76, "plate")
	K.icon(W - 426, H - 78, 74, "i_coin")
	M.coin_node = n
	if app.page ~= "shop" then K.button({ id = "coins", x = W - 184, y = H - 78, w = 78, h = 78, img = "btn_green", icon = "s_plus", isize = 40, on = send("page", "shop") }) end
	K.box(W - 578, H - 78, 200, 76, "plate")
	K.icon(W - 654, H - 78, 72, "i_star")
	K.text(W - 562, H - 77, tostring(P.stars()), 44, C.white)
end

local function stars(x, y, n, size, gap)
	for i = 1, 3 do K.icon(x + (i - 2) * (gap or size * 0.95), y + (i == 2 and size * 0.10 or 0), size, "i_star", i <= n and C.white or K.hex("06123a", 0.75)) end
end

local function classes(y, on)
	local names = { "class_1", "class_2", "class_3" }
	local w = 290
	for i = 1, 3 do
		local open = P.class_open(i)
		local x = V.w / 2 + (i - 2) * (w + 14)
		K.button({ id = "class" .. i, x = x, y = y, w = w, h = 88, img = P.data.class == i and "tab_on" or "tab", icon = not open and "s_lock" or nil, isize = 44, text = tr(names[i]), size = 38,
			on = open and send("class", i) or function() app.note(tr("class_locked"), "i_star") end })
	end
end

-- ==================================================================== home
local pages = {}
function pages.home()
	local W, H = V.w, V.h
	top()
	local logo = K.box(330, H - 170, 604, 280, i18n.lang == "ru" and "logo_ru" or "logo_en", nil, { slice = 0 })
	gui.animate(logo, "scale", v3(1.035, 1.035, 1), gui.EASING_INOUTSINE, 1.6, 0, nil, gui.PLAYBACK_LOOP_PINGPONG)
	-- races
	local x = W - 300
	local go = K.button({ id = "cups", x = x, y = 528, w = 520, h = 190, kind = "main", text = tr("m_cups"), size = 74, icon = "s_trophy", isize = 96, on = send("page", "cups") })
	for _, n in ipairs(go.nodes) do gui.animate(n, "scale", gui.get_scale(n) * 1.03, gui.EASING_INOUTSINE, 0.8, 0, nil, gui.PLAYBACK_LOOP_PINGPONG) end
	local two = not app.touch -- one keyboard for two: only where there is one
	K.button({ id = "quick", x = x, y = 366, w = 520, h = 118, kind = "blue", text = tr("m_quick"), size = 46, icon = "s_flag", isize = 62, on = send("page", "quick") })
	K.button({ id = "knock", x = x, y = 240, w = 520, h = 118, kind = "red", text = tr("m_knock"), size = 46, icon = "i_bomb", icolor = C.white, isize = 78, badge = not P.data.tips.knock or nil, on = send("page", "knock") })
	K.button({ id = "trial", x = two and x - 133 or x, y = 114, w = two and 254 or 520, h = 118, kind = "violet", text = tr("m_trial"), size = two and 32 or 46, icon = "s_clock", isize = two and 52 or 62, stack = two, on = send("page", "trial") })
	if two then K.button({ id = "duo", x = x + 133, y = 114, w = 254, h = 118, kind = "green", text = tr("m_duo"), size = 32, icon = "s_two", isize = 58, stack = true, on = send("page", "duo") }) end
	-- bottom
	local can = false
	for _, p in ipairs(karts.parts) do local c = P.upgrade_price(p) if c and c <= P.data.coins then can = true end end
	local room = W - 580 -- up to the buttons of the races
	local q = min(1, room / 1090)
	K.button({ id = "build", x = 36 + 190 * q, y = 116, w = 380 * q, h = 156, kind = "main", text = tr("m_build"), size = 48, icon = "b_panel", icolor = C.white, isize = 92, badge = not P.data.tips.build or nil, on = send("page", "build") })
	K.button({ id = "garage", x = 36 + 544 * q, y = 116, w = 310 * q, h = 150, kind = "green", text = tr("m_garage"), size = 46, icon = "s_wheel", isize = 70, badge = can or nil, on = send("page", "garage") })
	K.button({ id = "shop", x = 36 + 869 * q, y = 116, w = 320 * q, h = 150, kind = "pink", text = tr("m_shop"), size = 42, icon = "s_cart", isize = 62, on = send("page", "shop") })
	-- left side
	local _, ready = R.gift_state(P.data, portal.time(), portal.zone())
	local y = H * 0.56
	K.button({ id = "gift", x = 108, y = y, w = 156, h = 150, kind = "violet", icon = "i_gift", isize = 108, icolor = C.white, badge = ready or nil, on = send("popup", "gift") })
	K.button({ id = "tasks", x = 108, y = y - 172, w = 156, h = 150, kind = "blue", icon = "s_list", isize = 84, badge = Mi.ready(P.data) or nil, on = send("popup", "tasks") })
	if portal.board_type() == "in_game" or portal.board_type() == "native" then
		K.button({ id = "board", x = 282, y = y - 172, w = 156, h = 150, kind = "main", icon = "s_trophy", isize = 84, on = send("board") })
	end
end

-- ==================================================================== cups
function pages.cups()
	local W, H = V.w, V.h
	K.box(W / 2, H / 2, W * 1.1, H * 1.1, "white", K.hex("0b3a8c", 0.55))
	top("home", tr("m_cups"))
	classes(H - 216, true)
	local class = P.data.class
	local cw, gap = 330, 22
	local n = #cups.cups
	local full = n * (cw + gap) + gap
	local vw = min(W, full)
	K.hscroll("cups", (W - vw) / 2, H - 290, vw, 720, full, function()
		for i, cup in ipairs(cups.cups) do
			local x, y = gap + (i - 0.5) * (cw + gap) - gap / 2, -350
			local open = P.cup_open(i, class)
			local st = P.cup_stars(i, class)
			K.button({ id = "cup" .. i, x = x, y = y, w = cw, h = 640, img = st >= 3 and "card_on" or "card", on = open and send("cup", { i, class }) or function()
				app.note(tr(class > 1 and P.cup_stars(i, class - 1) == 0 and P.cup_open(i, class - 1) and "cup_locked_class" or "cup_locked"), "i_star")
			end })
			if open then
				local rays = K.box(x, y + 160, 320, 320, "rays", K.hex("ffffff", 0.22), { slice = 0 })
				gui.animate(rays, "euler.z", 360, gui.EASING_LINEAR, 24, 0, nil, gui.PLAYBACK_LOOP_FORWARD)
			end
			K.icon(x, y + 160, 250, "i_cup_" .. i, open and C.white or K.hex("08143a", 0.8))
			if not open then K.icon(x, y + 150, 110, "s_lock") end
			K.text(x, y + 12, tr("cup_" .. i), 40, C.white, { w = cw - 40 })
			local k = #cup.races
			for q, race in ipairs(cup.races) do
				local tw = k == 3 and 92 or 70
				local tx = x + (q - (k + 1) / 2) * (tw + 8)
				K.box(tx, y - 78, tw, 100, "soft", C.navy, { slice = 18 })
				K.box(tx, y - 78, tw - 8, 92, "t_" .. race[1], open and C.white or K.hex("8090b0"), { slice = 0 })
				if race[2] then K.icon(tx, y - 108, 38, "s_mirror") end
			end
			stars(x, y - 210, st, 84)
		end
	end)
end

-- ============================================================ quick, trial
local function tracks(mode)
	local W, H = V.w, V.h
	local one = mode ~= "trial"
	K.box(W / 2, H / 2, W * 1.1, H * 1.1, "white", K.hex(({ trial = "4a1a9c", knock = "8c1430", duo = "0f6a3c" })[mode] or "0b3a8c", 0.55))
	top(mode == "duo" and "duo" or "home", tr("m_" .. mode))
	local mirror = app.mirror and P.mirror_open() or false
	if one then classes(H - 216) end
	if P.mirror_open() then
		K.button({ id = "mirror", x = one and W - 190 or W / 2, y = H - 216, w = 300, h = 88, img = mirror and "tab_on" or "tab", icon = "s_mirror", isize = 50, text = tr("mirror"), size = 34, on = send("mirror", not mirror) })
	end
	-- two rows; what does not fit is scrolled sideways
	local cols, gap = math.ceil(#cups.tracks / 2), 18
	local cw = max(330, min(480, (W - 40 - gap * (cols + 1)) / cols))
	local ch = min(350, (H - 290 - 40) / 2 - gap)
	local full = cols * (cw + gap) + gap
	local vw = min(W, full)
	local function card(i, id)
		local col, row = (i - 1) % cols, floor((i - 1) / cols)
		local x, y = gap + cw / 2 + col * (cw + gap), -8 - ch / 2 - row * (ch + gap)
		local open = P.track_open(id, mirror)
		K.button({ id = "track_" .. id, x = x, y = y, w = cw, h = ch, img = "card", on = open and send(mode, { id, mirror }) or function() app.note(tr("track_locked"), "i_cup_" .. P.track_cup(id, mirror)) end })
		K.box(x, y + 34, cw - 26, ch - 94, "t_" .. id, open and C.white or K.hex("5a6a90"), { slice = 0, scale = 1 })
		if mirror then K.icon(x + cw / 2 - 58, y + ch / 2 - 60, 60, "s_mirror") end
		if not open then K.icon(x, y + 36, 110, "s_lock") end
		K.text(x, y - ch / 2 + 48, tr("t_" .. id), 38, C.white, { w = cw * 0.86 })
		if mode == "trial" and open then
			local key = id .. (mirror and "_m" or "")
			local best, medal = P.data.best[key], P.data.medal[key]
			if best then
				K.box(x + cw / 2 - 98, y - ch / 2 + 104, 154, 46, "soft", C.navy, { slice = 18 })
				K.text(x + cw / 2 - 98, y - ch / 2 + 104, hud.time(best), 32, C.gold, { w = 140 })
			end
			for q = 1, 3 do
				K.box(x - cw / 2 + 52 + (q - 1) * 50, y + ch / 2 - 52, 46, 46, "round", C.navy)
				K.box(x - cw / 2 + 52 + (q - 1) * 50, y + ch / 2 - 52, 36, 36, "round", (medal or 0) >= q and ({ K.hex("e08a4a"), K.hex("d8e4f4"), K.hex("ffd22e") })[q] or K.hex("20407c"))
			end
		end
	end
	K.hscroll("tracks", (W - vw) / 2, H - 278, vw, 2 * (ch + gap) + 16, full, function() for i, id in ipairs(cups.tracks) do card(i, id) end end)
end
function pages.quick() tracks("quick") end
function pages.trial() tracks("trial") end
function pages.knock() tracks("knock") end
function pages.duo_tracks() tracks("duo") end

-- ================================================================ two players
--- Who drives what: arrows go through what has been bought. The second one is kept apart from the first one.
function pages.duo()
	local W, H = V.w, V.h
	K.box(W / 2, H / 2, W * 1.1, H * 1.1, "white", K.hex("0f6a3c", 0.60))
	top("home", tr("m_duo"))
	local two = P.second()
	local cw = min(700, (W - 120) / 2)
	for n = 1, 2 do
		local x, y = W / 2 + (n * 2 - 3) * (cw / 2 + 18), H / 2 + 24
		local col = require("src.ui.hud2").COLORS[n]
		local driver, kart = n == 1 and P.data.driver or two.driver, n == 1 and P.data.kart or two.kart
		K.box(x, y, cw, 640, "card")
		K.box(x, y + 268, cw - 60, 76, "soft", col, { slice = 18 })
		K.text(x, y + 269, tr("player_n", n), 44, C.white, { w = cw - 120 })
		local function row(kind, yy, icon, size, name)
			K.icon(x, yy, size, icon)
			K.text(x, yy - 92, name, 32, C.white, { w = cw - 260 })
			K.button({ id = kind .. n .. "_prev", x = x - cw / 2 + 84, y = yy - 12, w = 104, h = 120, kind = "blue", icon = "s_back", isize = 50, on = send("two", { n, kind, -1 }) })
			K.button({ id = kind .. n .. "_next", x = x + cw / 2 - 84, y = yy - 12, w = 104, h = 120, kind = "blue", icon = "s_next", isize = 50, on = send("two", { n, kind, 1 }) })
		end
		row("driver", y + 138, "d_" .. driver, 150, tr("n_" .. driver))
		row("kart", y - 76, "k_" .. kart, 158, tr("k_" .. kart))
		K.box(x, y - 248, cw - 44, 120, "soft", C.navy, { slice = 18 })
		K.text(x, y - 232, tr("duo_keys" .. n), 27, C.white, { wrap = true, w = cw - 80, h = 76 })
		K.text(x, y - 288, tr(n == 2 and "duo_pad" or "duo_gas"), 24, C.gold, { w = cw - 80 })
	end
	local bw = 330
	for i, id in ipairs({ "duo_race", "m_knock" }) do
		local on = (i == 2) == (two.knock == true)
		K.button({ id = id, x = W / 2 - 420 + (i - 1) * (bw + 12), y = 90, w = bw, h = 108, img = on and "tab_on" or "tab", text = tr(id), size = 34, icon = i == 1 and "s_flag" or "i_bomb", icolor = C.white, isize = 54, on = send("two_knock", i == 2) })
	end
	K.button({ id = "next", x = W / 2 + 390, y = 92, w = 440, h = 136, kind = "main", text = tr("duo_go"), size = 48, icon = "s_next", isize = 60, on = send("page", "duo_tracks") })
end

-- ================================================================== garage
local TABS = { { "kart", "s_wheel" }, { "driver", "s_person" }, { "up", "s_up" }, { "paint", "s_brush" }, { "trail", "s_bolt" } }
local PARTS = { engine = "s_bolt", accel = "s_next", tires = "s_wheel", turbo = "s_up" }
local PCOL = { engine = "ff8a3a", accel = "5cd0ff", tires = "9cf04a", turbo = "ff7ac0" }

local function price_button(o)
	-- { id, x, y, w, h, price, on }
	local poor = P.data.coins < o.price
	return K.button({ id = o.id, x = o.x, y = o.y, w = o.w, h = o.h, kind = poor and "off" or "green", icon = "i_coin", icolor = C.white, text = num(o.price), size = o.size or 46,
		on = poor and function() app.send("poor") end or o.on })
end

local function bars(id, x, y, w, more, armor)
	-- stats of a kart, the light part: what the upgrades add; more: what its blocks give besides the ones from the factory
	local k = karts.by_id[id]
	local L = P.levels(id)
	if not more then
		local e = P.owns("kart", id) and P.effect(id) or B.stock_effect(id)
		more, armor = B.more(id, e), e.armor
	end
	local rows = { { "speed", k.speed + more.speed, L.engine, "ff8a3a", more.speed }, { "accel", k.accel + more.accel, L.accel, "5cd0ff", more.accel }, { "grip", k.grip + more.grip, L.tires, "9cf04a", more.grip },
		{ "weight", k.weight + more.weight, 0, "c89aff", more.weight }, { "armor", armor * 14, 0, "ffd23a" } }
	for i, r in ipairs(rows) do
		local yy = y - (i - 1) * 44
		K.text(x, yy, tr("s_" .. r[1]), 27, C.white, { pivot = "w", w = w * 0.40 })
		local bx, bw = x + w * 0.43, w * 0.57
		K.box(bx + bw / 2, yy, bw, 32, "bar_bg")
		local f = max(0, min(1, (r[2] + r[3] * 0.8) / 14))
		if r[3] > 0 then K.box(bx + 5, yy, max(26, (bw - 10) * f), 22, "bar", K.hex("ffffff"), { pivot = "w" }) end
		K.box(bx + 5, yy, max(26, (bw - 10) * max(0, min(1, r[2] / 14))), 22, "bar", K.hex(r[4]), { pivot = "w" })
		local d = r[5] or 0
		if math.abs(d) >= 0.05 then K.text(bx + bw + 12, yy, ("%+.1f"):format(d), 25, d > 0 and C.green or C.red, { pivot = "w" }) end
	end
end

function pages.garage()
	local W, H = V.w, V.h
	top("home", tr("m_garage"))
	local tab = app.tab or "kart"
	local pw = min(860, W * 0.50)
	local px = W - pw / 2 - 24
	local ptop = H - 250
	-- tabs
	local tw = (pw - 4 * 10) / 5
	for i, t in ipairs(TABS) do
		K.button({ id = "tab_" .. t[1], x = W - 24 - pw + tw / 2 + (i - 1) * (tw + 10), y = H - 196, w = tw, h = 100, img = tab == t[1] and "tab_on" or "tab", icon = t[2], isize = 62, on = send("tab", t[1]) })
	end
	local ph = ptop - 24
	K.box(px, 24 + ph / 2, pw, ph, "panel")
	K.text(px, ptop - 46, tr("g_" .. tab), 40, C.white, { w = pw - 80 })
	local pv = app.preview or {}
	local kart = pv.kart or P.data.kart
	-- under the kart
	local lx = (W - pw - 24) / 2
	if tab == "up" then
		local lv = P.levels()
		local rh = (ph - 96) / 4
		for i, part in ipairs(karts.parts) do
			local y = ptop - 84 - rh * (i - 0.5)
			K.box(px, y, pw - 44, rh - 10, "card")
			local col = K.hex(PCOL[part])
			K.box(px - pw / 2 + 96, y, 104, 104, "round", K.hex("0a1a44"))
			K.box(px - pw / 2 + 96, y, 92, 92, "round", col)
			K.icon(px - pw / 2 + 96, y, 64, PARTS[part])
			local tx = px - pw / 2 + 166
			K.text(tx, y + 54, tr("u_" .. part), 36, C.white, { pivot = "w", w = pw - 166 - 270 })
			K.text(tx, y + 4, tr("u_" .. part .. "_d"), 26, C.dim, { pivot = "w", w = pw - 166 - 270, wrap = true, h = 66 })
			for q = 1, karts.max_level do
				K.box(tx + 26 + (q - 1) * 52, y - 54, 54, 34, "pip", C.navy, { slice = 0 })
				K.box(tx + 26 + (q - 1) * 52, y - 54, 44, 26, "pip", q <= lv[part] and col or K.hex("2a4a90"), { slice = 0 })
			end
			local price = P.upgrade_price(part)
			local bx = px + pw / 2 - 150
			if price then price_button({ id = "up_" .. part, x = bx, y = y, w = 220, h = 108, price = price, size = 42, on = send("upgrade", part) })
			else K.text(bx, y, tr("max"), 44, C.gold) end
		end
		K.text(lx, 304, tr("k_" .. P.data.kart), 54, C.white, { w = lx * 1.7 })
		bars(P.data.kart, lx - 240, 244, 440)
		return
	end
	if tab == "kart" and P.owns("kart", kart) then
		K.button({ id = "build", x = 660, y = H - 78, w = 400, h = 108, kind = "main", icon = "b_panel", icolor = C.white, isize = 86, text = tr("m_build"), size = 50, badge = not P.data.tips.build or nil, on = send("page", "build") })
	end
	-- a grid of things
	local list = tab == "kart" and karts.list or tab == "driver" and drivers.list or tab == "paint" and shop.paints or shop.trails
	local cols = tab == "kart" and 2 or 4
	if tab == "driver" then cols = 4 end
	local cw = (pw - 60) / cols
	local ch = tab == "kart" and 190 or tab == "driver" and 236 or 176
	local worn = tab == "kart" and P.data.kart or tab == "driver" and P.data.driver or tab == "paint" and (P.data.paint[P.data.kart] or "stock") or P.data.trail
	local sel = pv[tab] or worn
	local rows = math.ceil(#list / cols)
	local view = ph - 96
	K.scroll("garage_" .. tab, px - pw / 2 + 30, ptop - 80, pw - 60, view, rows * ch + 10, function()
		for i, it in ipairs(list) do
			local x, y = ((i - 1) % cols + 0.5) * cw, -(floor((i - 1) / cols) + 0.5) * ch
			local own = P.owns(tab, it.id)
			K.button({ id = tab .. "_" .. it.id, x = x, y = y, w = cw - 12, h = ch - 12, img = sel == it.id and "card_on" or "card", on = send("pick", { tab, it.id }) })
			if tab == "kart" then K.icon(x - 10, y + 14, 128, "k_" .. it.id)
			elseif tab == "driver" then K.icon(x, y + 26, 134, "d_" .. it.id)
			elseif tab == "paint" then
				local g = require("src.data.frames_db").list[P.data.kart].paint
				local a = K.hex(it.a or g[1])
				local b = K.hex(it.b or g[2])
				K.box(x, y + 16, 108, 108, "round", C.navy)
				K.box(x, y + 16, 98, 98, "round", a)
				K.box(x + 20, y - 4, 52, 52, "round", C.navy)
				K.box(x + 20, y - 4, 44, 44, "round", b)
			else
				local c = it.c and it.c ~= "rainbow" and K.hex(it.c) or C.white
				if it.c == "rainbow" then for q, s in ipairs({ "ff4a4a", "ffd23a", "4ae06a", "4ab0ff", "c05aff" }) do K.box(x + (q - 3) * 20, y + 18, 60, 60, "glow", K.hex(s), { slice = 0, add = false }) end
				elseif it.c then K.box(x, y + 18, 120, 120, "glow", c, { slice = 0 }) K.box(x, y + 18, 60, 60, "glow", C.white, { slice = 0 })
				else K.icon(x, y + 18, 70, "s_bolt", C.dim) end
			end
			local ty = y - ch / 2 + 32
			if own then
				if worn == it.id then K.icon(x + cw / 2 - 44, y + ch / 2 - 44, 54, "s_check", C.green) end
				if tab == "kart" or tab == "driver" then K.text(x, ty, tr((tab == "kart" and "k_" or "n_") .. it.id), 27, C.white, { w = cw - 40 }) end
			else
				K.icon(x - 44, ty, 40, "i_coin")
				K.text(x - 18, ty, num(it.price), 30, P.data.coins >= it.price and C.gold or K.hex("ffb0a0"), { pivot = "w" })
			end
		end
	end)
	-- the thing under the eye
	local it = P.item(tab, sel)
	local own = P.owns(tab, sel)
	local name = tab == "driver" and "n_" .. (pv.driver or P.data.driver) or "k_" .. kart
	local y0 = own and (tab == "driver" and 236 or 304) or 424
	K.text(lx, y0, tr(name), 54, C.white, { w = lx * 1.7 })
	if tab == "driver" then
		local d = sel
		local bw = min(620, lx * 1.8)
		K.box(lx, y0 - 116, bw, 150, "panel")
		K.icon(lx - bw / 2 + 80, y0 - 116, 112, "i_sp_" .. d)
		K.text(lx - bw / 2 + 150, y0 - 116, tr("sp_" .. d), 29, C.white, { pivot = "w", wrap = true, w = bw - 180, h = 120 })
	else bars(kart, lx - 240, y0 - 60, 440) end
	if not own then
		local two = tab == "kart" and portal.rewarded_supported()
		price_button({ id = "buy", x = lx - (two and 160 or 0), y = 96, w = 290, h = 128, price = it.price, size = 50, on = send("buy", { tab, sel }) })
		if two then K.button({ id = "try", x = lx + 160, y = 96, w = 300, h = 128, kind = "violet", icon = "i_ad", icolor = C.white, text = tr("try"), size = 34, on = send("try", sel) }) end
	end
end

-- ================================================================= workshop
local TOOLS = { { "mirror", "s_mirror" }, { "erase", "s_close" }, { "undo", "s_retry" }, { "stock", "s_home" } }
function pages.build()
	local W, H = V.w, V.h
	local id = Wk.block
	local b = blocks.by_id[id]
	top("garage", tr("m_build"))
	local g = K.cur
	local pw = min(620, W * 0.42)
	local px = W - pw / 2 - 20
	local ptop = H - 150
	-- the chosen block: what it does, how many are left, where to get more
	local cols, gap = 5, 2
	local ch = 276
	K.box(px, 20 + ch / 2, pw, ch, "panel")
	local tint = id == "panel" and 1 or id == "panel2" and 2
	local fp = shop.by.paint[P.data.paint[Wk.kart] or "stock"]
	local colors = { K.hex(fp and fp.a or frames.list[Wk.kart].paint[1]), K.hex(fp and fp.b or frames.list[Wk.kart].paint[2]) }
	local function pic(x, y, size, q, dim)
		local t = q == "panel" and colors[1] or q == "panel2" and colors[2] or C.white
		return K.icon(x, y, size, q == "panel2" and "b_panel" or "b_" .. q, dim and vmath.vector4(t.x * 0.45, t.y * 0.45, t.z * 0.55, 1) or t)
	end
	pic(px - pw / 2 + 92, 20 + ch - 88, 124, id)
	local tx, tw = px - pw / 2 + 168, pw - 200
	K.text(tx, 20 + ch - 56, tr("b_" .. id), 38, C.white, { pivot = "w", w = tw })
	K.text(tx, 20 + ch - 122, tr("bd_" .. (tint and "panel" or id)), 26, C.dim, { pivot = "w", wrap = true, w = tw, h = 84 })
	if b.free then K.text(px, 78, tr("wb_free"), 32, C.green, { w = pw - 80 })
	else
		local left = Wk.left(id)
		K.text(px - pw / 2 + 40, 100, tr("wb_left"), 26, C.dim, { pivot = "w", w = pw * 0.40 })
		K.text(px - pw / 2 + 40, 62, tr("wb_of", left, P.block_count(id)), 36, left > 0 and C.white or C.red, { pivot = "w", w = pw * 0.40 })
		local poor = P.data.coins < b.price
		K.button({ id = "buy_block", x = px + pw / 4 - 16, y = 80, w = pw / 2 - 20, h = 106, kind = poor and "off" or "green", icon = "i_coin", icolor = C.white, isize = 52, text = num(b.price), size = 38, sub = tr("wb_pack", b.pack), on = poor and send("poor") or send("buy_block", id) })
	end
	-- the palette
	local ph = ptop - ch - 34
	K.box(px, 34 + ch + ph / 2, pw, ph, "panel")
	local cw = (pw - 56) / cols
	local rows = math.ceil(#blocks.list / cols)
	K.scroll("blocks", px - pw / 2 + 22, ptop - 22, pw - 56, ph - 44, rows * (cw + gap), function()
		for i, q in ipairs(blocks.list) do
			local x, y = ((i - 1) % cols + 0.5) * cw, -(floor((i - 1) / cols) + 0.5) * (cw + gap)
			local left = Wk.left(q.id)
			K.button({ id = "b_" .. q.id, x = x, y = y, w = cw - 8, h = cw, img = id == q.id and Wk.tool == "put" and "card_on" or "card", on = send("block", q.id) })
			pic(x, y + (q.free and 0 or 10), cw * 0.66, q.id, left < 1)
			if not q.free then K.text(x + cw / 2 - 18, y - cw / 2 + 24, tostring(left), 28, left > 0 and C.white or C.red, { pivot = "e" }) end
		end
	end)
	-- what came out
	g.walls = { { px, H / 2 - 60, pw, H - 140 }, { 270, 176, 560, 330 } }
	K.box(270, 176, 540, 326, "panel")
	bars(Wk.kart, 34, 290, 400, Wk.more, Wk.effect.armor)
	K.text(34, 58, tr("wb_count"), 27, C.white, { pivot = "w", w = 170 })
	K.text(206, 58, Wk.total .. " / " .. blocks.limit, 32, Wk.total >= blocks.limit and C.red or C.gold, { pivot = "w" })
	-- tools
	local lx = 96
	for i, t in ipairs(TOOLS) do
		local on = t[1] == "mirror" and Wk.mirror or t[1] == "erase" and Wk.tool == "erase"
		local y = H - 230 - (i - 1) * 128
		K.button({ id = "tool_" .. t[1], x = lx, y = y, w = 130, h = 116, img = on and "tab_on" or "tab", icon = t[2], isize = 62, on = send("tool", t[1]) })
		K.text(lx, y - 38, tr("wt_" .. t[1]), 21, C.white, { w = 116 })
	end
	local free = W - pw - 20 - 560
	K.button({ id = "drive", x = 560 + free / 2, y = 88, w = min(400, free - 20), h = 132, kind = "main", icon = "s_flag", isize = 70, text = tr("wb_drive"), size = 44, on = send("drive") })
	if P.data.races < 6 and Wk.total == #frames.list[Wk.kart].stock and #Wk.back == 0 then
		local w = min(900, W - pw - 230)
		K.box(180 + w / 2, H - 208, w, 116, "panel")
		K.text(180 + w / 2, H - 208, tr(app.touch and "wb_tip_touch" or "wb_tip"), 28, C.white, { wrap = true, w = w - 50, h = 90 })
	end
end

-- ==================================================================== shop
function pages.shop()
	local W, H = V.w, V.h
	K.box(W / 2, H / 2, W * 1.1, H * 1.1, "white", K.hex("a01860", 0.50))
	top("home", tr("m_shop"))
	local cards = {}
	if portal.rewarded_supported() then cards[1] = { free = true } end
	for _, p in ipairs(shop.iap) do
		local own = p.once and P.data.bought[p.id] or p.id == "noads" and P.data.noads
		if iap.price(p.id) and not own then cards[#cards + 1] = p end
	end
	if #cards == 0 then K.text(W / 2, H / 2, tr("shop_empty"), 46, C.white, { w = W * 0.8 }) return end
	local cw, gap = 350, 24
	local full = #cards * (cw + gap) + gap
	local vw = min(W, full)
	K.hscroll("shop", (W - vw) / 2, H - 200, vw, 760, full, function()
		for i, p in ipairs(cards) do
			local x, y = gap / 2 + (i - 0.5) * (cw + gap), -370
			local id = p.free and "free" or p.id
			K.box(x, y, cw, 640, p.id == "starter" and "card_on" or "card")
			local rays = K.box(x, y + 120, 340, 340, "rays", K.hex("ffffff", 0.20), { slice = 0 })
			gui.animate(rays, "euler.z", 360, gui.EASING_LINEAR, 26, 0, nil, gui.PLAYBACK_LOOP_FORWARD)
			K.icon(x, y + 120, p.id == "starter" and 190 or 230, p.free and "i_coins_1" or p.icon)
			K.text(x, y + 276, tr("p_" .. id), 38, C.white, { w = cw - 36 })
			K.text(x, y - 76, p.free and tr("p_free_d", num(shop.free.coins)) or p.coins and not p.once and "+" .. num(p.coins) or tr("p_" .. id .. "_d", num(p.coins or 0)), p.coins and not p.once and 52 or 29, p.coins and not p.once and C.gold or C.white, { wrap = true, w = cw - 50, h = 130 })
			if p.free then
				local wait, left = R.free_state(P.data, portal.time(), portal.zone())
				local ok = wait <= 0 and left > 0
				local b = K.button({ id = "free", x = x, y = y - 228, w = cw - 50, h = 130, kind = ok and "violet" or "off", off = not ok, icon = "i_ad", icolor = C.white, text = ok and tr("watch") or left <= 0 and tr("tomorrow") or ("%d:%02d"):format(floor(wait / 60), wait % 60), size = 40, on = send("free") })
				app.free_wait = not ok and left > 0
			else K.button({ id = "iap_" .. p.id, x = x, y = y - 228, w = cw - 50, h = 130, kind = "green", text = iap.price(p.id), size = 46, on = send("iap", p.id) }) end
		end
	end)
	K.keep = K.keep or {}
end

function M.build(page)
	K.open("menu")
	if pages[page] then pages[page]() end
end

--- The coins run up or down to the new number.
function M.tick(dt)
	if not K.groups.menu or not M.coin_node then return end
	local c = P.data.coins
	M.shown = M.shown or c
	if M.shown ~= c then
		local d = c - M.shown
		M.shown = math.abs(d) < 2 and c or M.shown + d * min(1, dt * 9)
		pcall(K.retext, M.coin_node, num(M.shown), 44, 170)
	end
end

return M
