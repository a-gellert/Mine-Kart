-- Commands of the checks (tools/kart/web_smoke.js), debug builds only.
local M = {}
function M.run(line, c)
	local a = {}
	for v in line:gmatch("[^ ~]+") do a[#a + 1] = tonumber(v) or v end
	local s = c.scene.current()
	local n = a[1]
	local k = s and s.me
	if n == "skip" then
		-- the race goes on without the picture; the player is driven by the computer
		if s.state == "intro" then s.state = "run" c.cam.reset(k) end
		local was = k.auto
		k.auto = true
		for _ = 1, a[2] * 60 do
			s.race:step()
			if k.finished then break end
			if s.rec and s.race.phase == "race" then require("src.game.ghost").mark(s.rec, k) end
		end
		s.race:drain()
		k.auto = was
		c.cam.reset(k)
	elseif n == "lap" then k.lap, k.laps = 1, 1 for _, q in ipairs(s.race.karts) do q.lap = 1 end
	elseif n == "laps" then s.race.laps = a[2]
	elseif n == "auto" then k.auto = a[2] ~= 0
	elseif n == "wait" then
		k.auto = true
		if s.state == "intro" then s.state = "run" end
		for _ = 1, 3600 do
			s.race:step()
			s.race:drain()
			if (a[2] == "drift" and k.tier >= (a[3] or 1)) or (a[2] == "boost" and k.boost > 0.5) or (a[2] == "air" and not k.ground and not k.hop and k.air > 0.25) or (a[2] == "glide" and k.glide and k.air > 0.8) or (a[2] == "stun" and k.stun > 0.6)
				or (a[2] == "at" and k.s > a[3] and k.s < a[3] + 12) or k.finished then break end
		end
		c.cam.reset(k)
	elseif n == "item" then k.item, k.count = a[2], a[3] or 1
	elseif n == "use" then c.items.use(s.race, a[2] and s.race.karts[a[2]] or k, true)
	elseif n == "foe" then local q = s.race.karts[a[2]] q.item, q.count = a[3], 1 c.items.use(s.race, q, true)
	elseif n == "var" then c.app.variant = a[2]
	elseif n == "speed" then s.speed = a[2]
	elseif n == "photo" then c.app.photo = a[2] ~= 0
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
