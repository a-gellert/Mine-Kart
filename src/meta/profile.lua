-- Everything the player has: saved on the device and in the cloud of the portal. No engine calls outside load and save.
local cups = require("src.data.cups_db")
local karts = require("src.data.karts_db")
local drivers = require("src.data.drivers_db")
local shop = require("src.data.shop_db")
local blocks = require("src.data.blocks_db")
local B = require("src.sim.build")

local M = {}
local VERSION = 3 -- 2: karts of blocks, 3: seven cups
local FILE = "coco"
local storage -- the portal, set by M.sync

-- blocks of a new player besides those of his first frame
local START = { wood = 6, stone = 4, rubber = 2, piston = 1, glass = 2, glow = 2 }

local function add_blocks(d, n) for id, c in pairs(n) do if not blocks.by_id[id].free then d.blocks[id] = (d.blocks[id] or 0) + c end end end
--- A frame comes with the blocks of its blueprint.
local function add_frame(d, id) add_blocks(d, B.count(B.stock(id))) end

function M.defaults()
	local d = {
		version = VERSION, saves = 0,
		coins = 0, driver = "fox", kart = "buggy",
		drivers = { fox = true, frog = true }, karts = { buggy = true },
		up = {},          -- up.buggy = { engine = 1, accel = 0, tires = 0, turbo = 0 }
		blocks = {},      -- blocks.iron = 13: all the frames share them, nothing is used up
		build = {},       -- build.buggy = blueprint of src/sim/build.lua; nothing = from the factory
		paint = {},       -- paint.buggy = "red"
		paints = { stock = true }, trails = { stock = true }, trail = "stock",
		cups = {},        -- cups["1:2"] = stars of the first cup in the second class
		opened = 0,       -- cups up to this one were open before new cups came in between, they stay open
		best = {},        -- best.beach = seconds of the time trial
		medal = {},       -- medal.beach = 1..3
		missions = {}, mission_n = 0,
		gift = { day = 0, streak = 0 }, free = { day = 0, count = 0, t = 0 },
		races = 0, wins = 0, points = 0, earned = 0, hits = 0, losses_row = 0,
		tips = {}, bought = {}, noads = false, class = 1, cup = 1, track = "beach",
		two = { driver = "frog", kart = "buggy", knock = false }, -- the second player on the same screen
		settings = { sound = true, music = true, shake = true, left = false, steer = "buttons", assist = true, tilt = false },
	}
	add_blocks(d, START)
	add_frame(d, "buggy")
	return d
end

M.data = M.defaults()

local function merge(dst, src)
	for k, v in pairs(src) do
		if type(v) == "table" and type(dst[k]) == "table" then merge(dst[k], v)
		elseif dst[k] == nil or type(dst[k]) == type(v) then dst[k] = v end
	end
	return dst
end

local function int(v, a, b) v = tonumber(v) or a return math.max(a, math.min(b, math.floor(v))) end

--- A save from a file or the cloud: missing things are taken from the defaults, broken and unknown ones are dropped.
function M.sane(raw)
	if type(raw) ~= "table" or not (raw.version == 1 or raw.version == 2 or raw.version == VERSION) then return nil end
	local old = raw.version == 1
	local d = merge(M.defaults(), raw)
	d.version = VERSION
	d.coins = int(d.coins, 0, 9999999)
	for id in pairs(d.karts) do if not karts.by_id[id] then d.karts[id] = nil end end
	for id in pairs(d.drivers) do if not drivers.by_id[id] then d.drivers[id] = nil end end
	d.karts.buggy = true
	if old then for id in pairs(d.karts) do if id ~= "buggy" then add_frame(d, id) end end end
	for id, n in pairs(d.blocks) do d.blocks[id] = blocks.by_id[id] and int(n, 0, 9999) or nil end
	for id, text in pairs(d.build) do
		local list = karts.by_id[id] and B.decode(id, text)
		d.build[id] = list and B.encode(B.afford(list, d.blocks)) or nil
	end
	if not d.karts[d.kart] then d.kart = "buggy" end
	if not d.drivers[d.driver] then d.driver = "fox" end
	if not (shop.by.trail[d.trail] and d.trails[d.trail]) then d.trail = "stock" end
	for id, u in pairs(d.up) do
		if type(u) ~= "table" or not karts.by_id[id] then d.up[id] = nil
		else for _, p in ipairs(karts.parts) do u[p] = int(u[p], 0, karts.max_level) end end
	end
	for id, p in pairs(d.paint) do if not (shop.by.paint[p] and d.paints[p]) then d.paint[id] = nil end end
	if (raw.version or 1) < 3 then -- two cups have been put between the old ones
		local was, PLACE = d.cups, { 1, 2, 4, 5, 7 }
		d.cups, d.opened = {}, 0
		for k, v in pairs(was) do
			local c, class = tostring(k):match("^(%d+):(%d+)$")
			c = tonumber(c)
			if PLACE[c] then
				d.cups[PLACE[c] .. ":" .. class] = v
				if int(v, 0, 3) > 0 then d.opened = math.max(d.opened, PLACE[math.min(c + 1, #PLACE)]) end
			end
		end
		d.cup = PLACE[d.cup] or 1
	end
	for k, v in pairs(d.cups) do d.cups[k] = int(v, 0, 3) end
	if d.tips.knock then d.tips.knock = int(d.tips.knock, 0, 9) end
	if not cups.track_n[d.track] then d.track = "beach" end
	d.class, d.cup, d.opened = int(d.class, 1, #cups.classes), int(d.cup, 1, #cups.cups), int(d.opened, 0, #cups.cups)
	return d
end

local function path() return sys.get_save_file("turbo_paws", FILE) end

function M.load()
	local ok, raw = pcall(function() return sys.load(path()) end)
	M.data = ok and M.sane(raw) or M.defaults()
	return M.data
end

function M.stars(d)
	local n = 0
	for _, v in pairs((d or M.data).cups) do n = n + v end
	return n
end

-- Which save goes on: more stars, then more races, then the fresher one. Purchases of both are kept.
local function ahead(a, b)
	local x, y = M.stars(a), M.stars(b)
	if x ~= y then return x > y end
	if a.races ~= b.races then return a.races > b.races end
	return a.saves > b.saves
end

--- The cloud: the save where more is done wins. Nothing is written there until it has been read.
function M.sync(platform, done)
	storage = platform
	M.cloud_ok = false
	platform.load_cloud(FILE, function(text, status)
		local changed = false
		if status == "ok" then
			local ok, raw = pcall(function() return type(text) == "string" and json.decode(text) or text end)
			local cloud = ok and M.sane(raw)
			if cloud and ahead(cloud, M.data) then
				local mine = M.data
				M.data, changed = cloud, true
				if mine.noads then cloud.noads = true end
				for k in pairs(mine.bought) do cloud.bought[k] = true end
			end
		end
		M.cloud_ok = status == "ok" or status == "empty"
		if done then done(changed) end
	end)
end

--- quiet: only on the device (the cloud has a limit of writes).
function M.save(quiet)
	M.data.saves = M.data.saves + 1
	if not sys then return end
	pcall(function() sys.save(path(), M.data) end)
	if storage and M.cloud_ok and not quiet then storage.save_cloud(FILE, json.encode(M.data)) end
end

function M.reset()
	local d = M.data
	local n = M.defaults()
	n.settings, n.saves, n.noads, n.bought = d.settings, d.saves, d.noads, d.bought
	M.data = n
	M.save()
end

-- ================================================================ things
function M.levels(kart)
	local u = M.data.up[kart or M.data.kart] or {}
	return { engine = u.engine or 0, accel = u.accel or 0, tires = u.tires or 0, turbo = u.turbo or 0 }
end

function M.earn(n)
	n = math.floor(n + 0.5)
	M.data.coins = M.data.coins + n
	M.data.earned = M.data.earned + n
	return n
end

local function pay(price)
	if M.data.coins < price then return false end
	M.data.coins = M.data.coins - price
	return true
end

function M.upgrade_price(part, kart)
	local lv = M.levels(kart)[part]
	return karts.prices[lv + 1]
end

function M.upgrade(part)
	local price = M.upgrade_price(part)
	if not price then return false, "max" end
	if not pay(price) then return false, "coins" end
	local id = M.data.kart
	local lv = M.levels(id)
	lv[part] = lv[part] + 1
	M.data.up[id] = lv
	return true
end

local LISTS = { kart = { "karts", karts.by_id }, driver = { "drivers", drivers.by_id }, paint = { "paints", shop.by.paint }, trail = { "trails", shop.by.trail } }

function M.owns(kind, id) return M.data[LISTS[kind][1]][id] == true end
function M.item(kind, id) return LISTS[kind][2][id] end

function M.buy(kind, id)
	local it = M.item(kind, id)
	if not it or M.owns(kind, id) then return false, "owned" end
	if not pay(it.price) then return false, "coins" end
	M.give(kind, id)
	M.wear(kind, id)
	return true
end

--- Not bought: from a set for money.
function M.give(kind, id)
	if kind == "kart" and not M.owns(kind, id) then add_frame(M.data, id) end
	M.data[LISTS[kind][1]][id] = true
end

-- ================================================================ blocks
function M.block_count(id) return blocks.by_id[id].free and 999 or M.data.blocks[id] or 0 end
function M.add_block(id, n) M.data.blocks[id] = (M.data.blocks[id] or 0) + n end
function M.buy_block(id)
	local b = blocks.by_id[id]
	if b.free or not pay(b.price) then return false end
	M.add_block(id, b.pack)
	return true
end

--- Blueprint of a frame as a list of { key, block }.
function M.blueprint(kart)
	kart = kart or M.data.kart
	local text = M.data.build[kart]
	return text and B.decode(kart, text) or B.stock(kart)
end
function M.set_blueprint(kart, list)
	local text = B.encode(list)
	if text == B.encode(B.stock(kart)) then text = nil end
	M.data.build[kart] = text
end
--- What the blocks give: numbers of B.effect.
function M.effect(kart) return B.effect(B.count(M.blueprint(kart))) end

function M.wear(kind, id)
	if not M.owns(kind, id) then return false end
	if kind == "paint" then M.data.paint[M.data.kart] = id else M.data[kind] = id end
	return true
end

--- What the player drives now, for the simulation and the view.
function M.look(over)
	local d = M.data
	over = over or {}
	local kart = over.kart or d.kart
	return { driver = over.driver or d.driver, kart = kart, levels = over.levels or M.levels(kart), build = d.karts[kart] and d.build[kart] or nil, paint = over.paint or d.paint[kart] or "stock", trail = over.trail or d.trail }
end

--- The second player: only what is owned, never the same driver as the first one.
function M.second()
	local d = M.data
	local t = d.two
	if not d.karts[t.kart] then t.kart = "buggy" end
	if not d.drivers[t.driver] or t.driver == d.driver then
		for _, q in ipairs(drivers.list) do if d.drivers[q.id] and q.id ~= d.driver then t.driver = q.id break end end
	end
	return t
end

--- The next or the previous thing that is owned. n: player.
function M.turn(n, kind, step)
	local d, t = M.data, M.second()
	local list = kind == "kart" and karts.list or drivers.list
	local have, at = {}, 1
	local now = n == 1 and d[kind] or t[kind]
	for _, q in ipairs(list) do
		if M.owns(kind, q.id) and not (kind == "driver" and q.id == (n == 1 and t.driver or d.driver)) then
			have[#have + 1] = q.id
			if q.id == now then at = #have end
		end
	end
	local id = have[(at - 1 + step) % #have + 1]
	if not id or id == now then return false end
	if n == 1 then M.wear(kind, id) else t[kind] = id end
	return true
end

-- ================================================================ cups
local function key(cup, class) return cup .. ":" .. class end
function M.cup_stars(cup, class) return M.data.cups[key(cup, class)] or 0 end

--- A cup opens after a star in the previous one, a class after a star in the previous class of the same cup.
function M.cup_open(cup, class)
	class = class or 1
	if class > 1 then return M.cup_stars(cup, class - 1) > 0 end
	if cup == 1 or cup <= M.data.opened then return true end
	for c = 1, #cups.classes do if M.cup_stars(cup - 1, c) > 0 then return true end end
	return false
end

function M.class_open(class)
	if class == 1 then return true end
	for c = 1, #cups.cups do if M.cup_stars(c, class - 1) > 0 then return true end end
	return false
end

--- The first cup with this track.
function M.track_cup(id, mirror)
	for c, cup in ipairs(cups.cups) do
		for _, r in ipairs(cup.races) do if r[1] == id and (r[2] or false) == (mirror or false) then return c end end
	end
end
function M.track_open(id, mirror)
	for c, cup in ipairs(cups.cups) do
		if M.cup_open(c) then for _, r in ipairs(cup.races) do if r[1] == id and (r[2] or false) == (mirror or false) then return true end end end
	end
	return false
end
function M.mirror_open()
	for _, id in ipairs(cups.tracks) do if M.track_open(id, true) then return true end end
	return false
end

--- place: 1..8 in the cup. Returns the stars and how many of them are new.
function M.cup_done(cup, class, place)
	local s = math.max(0, 4 - place)
	local was = M.cup_stars(cup, class)
	if s > was then M.data.cups[key(cup, class)] = s end
	return s, math.max(0, s - was)
end

return M
