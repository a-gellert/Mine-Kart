-- Commands of the checks (tools/kart/web_smoke.js), debug builds only.
local film = require("src.game.film")
local M = { film = film }
local function put(s, k, at, u, v)
	local t = s.track
	at = at % t.length
	local x, y, z, yaw, i = t:point(1, at, u)
	k.road, k.i, k.s, k.u, k.x, k.y, k.z, k.yaw = 1, i, at, u, x, y, z, yaw
	k.ox, k.oy, k.oz, k.oyaw = x, y, z, yaw
	k.v, k.vy, k.px, k.pz, k.gv, k.slip, k.oslip, k.ground, k.stun, k.resp, k.inv, k.drift = v, 0, 0, 0, 0, 0, 0, true, 0, 0, 0, 0
end
function M.run(line, c)
	local a = {}
	for v in line:gmatch("[^ ~]+") do a[#a + 1] = tonumber(v) or v end
	local s = c.scene.current()
	local n = a[1]
	local k = s and s.me
	if s and s.duo then k = s.race.humans[M.who or 1] end
	if n == "as" then M.who = a[2] -- of two players: whom the next commands are about
	elseif n == "clock" then s.race.knock.t = a[2]
	elseif n == "lead" then -- in front of everybody
		local q = s.race.order[1]
		put(s, k, q.s + (a[2] or 12), 0, k.ph.vmax * 0.9)
		k.lap = q.lap c.cam.reset(k, s.duo and k.pn or 1)
	elseif n == "skip" then
		-- the race goes on without the picture; the player is driven by the computer
		if s.state == "intro" then s.state = "run" c.cam.reset(k, s.duo and k.pn or 1) end
		local was = k.auto
		for _, q in ipairs(s.race.humans) do q.auto = true end
		for _ = 1, a[2] * 60 do
			s.race:step()
			if k.finished and not s.duo or k.out and not s.duo or s.race.phase == "over" then break end
			if s.rec and s.race.phase == "race" then require("src.game.ghost").mark(s.rec, k) end
		end
		s.race:drain()
		for _, q in ipairs(s.race.humans) do q.auto = was end
		for i, q in ipairs(s.race.humans) do c.cam.reset(q, i) end
	elseif n == "lap" then k.lap, k.laps = 1, 1 for _, q in ipairs(s.race.karts) do q.lap = 1 end
	elseif n == "laps" then s.race.laps = a[2]
	elseif n == "auto" then k.auto = a[2] ~= 0
	elseif n == "wait" then
		k.auto = true
		if s.state == "intro" then s.state = "run" end
		for _ = 1, 3600 do
			s.race:step()
			s.race:drain()
			if (a[2] == "drift" and k.tier >= (a[3] or 1)) or (a[2] == "boost" and k.boost > 0.5) or (a[2] == "air" and not k.ground and not k.hop and k.air > 0.25) or (a[2] == "glide" and k.glide and k.air > 0.8) or (a[2] == "stun" and k.stun > 0.6) or (a[2] == "loot" and (function() for _, e in ipairs(s.race.loot) do if not e.off then local d = (e.s - k.s) % s.track.length if k.road == 1 and d > 8 and d < 12 then return true end end end end)())
				or (a[2] == "at" and k.s > a[3] and k.s < a[3] + 12) or k.finished then break end
		end
		c.cam.reset(k, s.duo and k.pn or 1)
	elseif n == "item" then k.item, k.count = a[2], a[3] or 1
	elseif n == "use" then c.items.use(s.race, a[2] and s.race.karts[a[2]] or k, true)
	elseif n == "foe" then local q = s.race.karts[a[2]] q.item, q.count = a[3], 1 c.items.use(s.race, q, true)
	elseif n == "var" then c.app.variant = a[2]
	elseif n == "speed" then s.speed = a[2]
	-- for the camera: "at 120 -2" puts the player on the road, "pack 9 2 -6 -1 …" puts the rivals around (metres ahead, metres aside)
	elseif n == "at" then put(s, k, a[2], a[3] or 0, k.ph.vmax * 0.95) c.cam.reset(k, s.duo and k.pn or 1)
	elseif n == "pack" then
		for i, q in ipairs(s.race.karts) do if q ~= k and a[i * 2 + 1] then put(s, q, k.s + a[i * 2], a[i * 2 + 1], k.v) end end
	elseif n == "strike" then k.inv = 0 s.race:hit(s.race.karts[a[2]], a[3] or "flip", k, "blast")
	elseif n == "boom" then local q = s.race.karts[a[2]] c.items.explode(s.race, q.x, q.y, q.z, a[3] or 7, k)
	elseif n == "nitro" then s.race:give_boost(k, a[2] or 1.5, 1.34, "nitro")
	elseif n == "smash" then local q = s.race.karts[a[2]] s.race:smash(q, a[3] or 12, k.x - q.x, k.z - q.z)
	elseif n == "frame" then require("src.game.stage").frame(a[2], a[3], a[4])
	elseif n == "later" then film.later(a[2], table.concat(a, " ", 3), c, M.run)
	elseif n == "film" then film.start(c, a)
	elseif n == "craft" then film.craft(a[2], a[3] or 3)
	elseif n == "fit" then -- fit cannon 3 spring 4: blocks of the kart that is driven now instead of its upper ones
		local list = c.P.blueprint()
		local at = -2
		for i = 2, #a, 2 do for _ = 1, a[i + 1] do at = at + 4 list[at % #list + 1][2] = a[i] end end
		c.P.set_blueprint(c.P.data.kart, list)
	elseif n == "photo" then c.app.photo = a[2] ~= 0
	elseif n == "blocks" then for _, b in ipairs(require("src.data.blocks_db").list) do if not b.free then c.P.data.blocks[b.id] = a[2] end end c.app.redraw()
	elseif n == "hide" or n == "show" then msg.post(msg.url("track_" .. c.P.data.track, "/track", a[2]), n == "hide" and "disable" or "enable")
	elseif n == "coins" then c.P.data.coins = a[2] c.app.redraw()
	elseif n == "stars" then
		for i = 1, #c.cups.cups do for q = 1, 3 do c.P.data.cups[i .. ":" .. q] = a[2] end end
		c.app.redraw()
	elseif n == "all" then
		for _, q in ipairs(require("src.data.karts_db").list) do c.P.data.karts[q.id] = true end
		for _, q in ipairs(require("src.data.drivers_db").list) do c.P.data.drivers[q.id] = true end
	elseif n == "look" then c.P.data.driver, c.P.data.kart = a[2], a[3] if a[4] then c.P.data.up[a[3]] = { engine = a[4], accel = a[4], tires = a[4], turbo = a[4] } end
	elseif n == "go" then
		local v = {}
		for i = 3, #a do if a[i] == "true" then v[i - 2] = true elseif a[i] == "false" then v[i - 2] = false else v[i - 2] = a[i] end end
		c.cmd[a[2]](#v > 1 and v or v[1])
	elseif n == "track" then c.cmd.quick({ a[2], a[3] == "mirror" })
	elseif n == "cup" then
		-- all races of the first cup on the track that is loaded, the last one comes next
		for i, q in ipairs(c.cups.cups[1].races) do q[1] = c.P.data.track end
		c.cmd.cup({ 1, 1 })
	elseif n == "podium" then
		c.app.final = { cup = 1, class = 1, place = 1, stars = 3, coins = 950 }
		c.podium(c.P.data.track, { c.P.look(), { driver = a[2] or "frog", kart = "coco", levels = { engine = 1, accel = 1, tires = 1, turbo = 1 } }, { driver = a[3] or "panda", kart = "bath", levels = { engine = 1, accel = 1, tires = 1, turbo = 1 } } })
	elseif n == "unlock" then c.news("i_cup_2", "Test") c.next_news()
	end
end
return M
