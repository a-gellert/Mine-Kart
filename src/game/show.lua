-- What the events of the race look and sound like. show.event(scene, e); scene: src/game/scene.lua
local fx = require("src.view.fx")
local cam = require("src.view.camera")
local audio = require("src.platform.audio")
local app = require("src.app")
local shards = require("src.view.shards")
local M = {}
local v4 = vmath.vector4
local COL = { warm = v4(1, 0.55, 0.12, 1), blue = v4(0.3, 0.75, 1, 1), ice = v4(0.6, 0.95, 1, 1), green = v4(0.45, 1, 0.3, 1), pink = v4(1, 0.4, 0.9, 1), white = v4(1, 1, 1, 1) }

-- how loud: things of the player at full voice, others by the distance
local function vol(s, q)
	local H = s.race.humans
	if #H == 0 or q.human then return 1 end
	local d = 1e9
	for _, me in ipairs(H) do d = math.min(d, math.sqrt((q.x - me.x) ^ 2 + (q.z - me.z) ^ 2)) end
	return d > 48 and 0 or 0.75 * (1 - d / 48) ^ 1.3
end
local function play(s, q, name, gain, speed)
	local v = vol(s, q) * (gain or 1)
	if v > 0.03 then audio.play(name, v, speed) end
end


-- Words, shakes and the like go to the half of the screen of that player: number of the human or nil.
local function tell(k, id, a, b) app.tell(id, a, b, k.pn) end
local function shake(k, v) cam.shake(v, k.pn) end

local H = {}
function H.ent(s, e) s.ents:add(e.a) end
function H.gone(s, e) if e.b == "hit" then play(s, e.a, "bonk") end
	local q = e.a
	if e.b == "hit" and (q.kind == "coconut" or q.kind == "crab" or q.kind == "slime") then fx.play("bump", q.x, q.y + 0.5, q.z, 1.2) end
	s.ents:remove(q)
end
function H.bounce(s, e) play(s, e.a, "bonk", 0.7, 1.2) fx.play("bump", e.a.x, e.a.y, e.a.z, 0.7) end
function H.boost(s, e, v, me) play(s, e.k, (e.a == "nitro" or e.a == "drift3" or e.a == "start" or e.a == "fire" or e.a == "star") and "boost_big" or "boost")
	if me then
		local w = ({ drift1 = "w_drift1", drift2 = "w_drift2", drift3 = "w_drift3", start = "w_start", draft = "w_draft" })[e.a]
		if w then tell(e.k, "word", w) end
	end
	if not s:near(e.k) then return end
	fx.play("boost", v.x - math.sin(v.yaw) * 1.4, v.y + 0.7, v.z - math.cos(v.yaw) * 1.4, me and 0.8 or 0.7)
	v.sv = v.sv - 2.2
	if me then cam.punch(1, e.k.pn) shake(e.k, 0.12) end
end
function H.spark(s, e, v, me)
	if me then audio.play("spark" .. e.a) end
	if not s:near(e.k) then return end
	fx.play("tier", v.x - math.sin(v.yaw) * 1.1, v.y + 0.35, v.z - math.cos(v.yaw) * 1.1, 1, fx.TIER[e.a])
end
function H.hop(s, e, v, me) if me then audio.play("hop") end v.sv = v.sv + 2.5 end
function H.jump(s, e, v, me) if me then audio.play("whoosh") end v.sv = v.sv + 3 end
function H.land(s, e, v, me) if me and e.a > 2 then audio.play("land", math.min(1, 0.4 + e.a * 0.06)) end
	v.sv = v.sv - math.min(6.5, e.a * 0.55)
	if e.a > 5 and s:near(e.k) then
		fx.play("land", v.x, v.y + 0.2, v.z)
		if me then shake(e.k, math.min(0.5, e.a * 0.035)) end
	end
end
function H.trick(s, e, v, me) play(s, e.k, "trick") if me then tell(e.k, "word", "w_trick") end fx.play("trick", v.x, v.y + 0.9, v.z) end
function H.bump(s, e, v, me) play(s, e.k, e.a > 9 and "crash" or "bump", math.min(1, 0.3 + e.a * 0.06))
	if not s:near(e.k) then return end
	local a = v.yaw - e.b * 1.4
	fx.play("bump", v.x + math.sin(a) * 1.1, v.y + 0.6, v.z + math.cos(a) * 1.1, math.min(1.3, 0.5 + e.a * 0.06))
	if me then shake(e.k, math.min(0.6, e.a * 0.05)) end
end
function H.touch(s, e, v, me) play(s, e.k, "bump", 0.55, 1.15)
	if not s:near(e.k) then return end
	local q = s.views[e.b.n]
	fx.play("bump", (v.x + q.x) / 2, v.y + 0.7, (v.z + q.z) / 2, 0.55)
	if me then shake(e.k, 0.16) end
	if e.b.human then shake(e.b, 0.16) end
end
function H.hit(s, e, v, me) play(s, e.k, e.a == "freeze" and "freeze" or "spinout")
	if e.b and e.b.human and e.k ~= e.b then tell(e.b, "target", e.k.driver, "d_" .. e.k.driver) end
	if not s:near(e.k) then return end
	if e.a == "freeze" then fx.play("frost", v.x, v.y + 0.8, v.z, 0.7) else fx.play("hit", v.x, v.y + 1.0, v.z) end
	v.flash = 0.9
	if me then shake(e.k, 0.75) end
end
-- blocks: some of them fly off, a new lap brings all of them back
function H.break_(s, e, v, me)
	v:blocks(e.k.b.at)
	if not s:near(e.k) then return end
	shards.burst(v, e.a, e.k, e.k.y)
	play(s, e.k, "bonk", me and 0.9 or 0.5, 0.75 + math.random() * 0.2)
end
function H.rebuild(s, e, v, me)
	v:blocks(e.k.b.at)
	if not s:near(e.k) then return end
	fx.play("sparkle", v.x, v.y + 0.9, v.z, 1.2)
	v.sv = v.sv + 3
	if me then audio.play("upgrade", 0.8) tell(e.k, "word", "w_rebuild") end
end
function H.loot(s, e)
	audio.play("item")
	audio.play("coin", 0.7, 0.8)
	fx.play("box", e.a.x, e.a.y + 1.0, e.a.z)
	tell(e.k, "loot", e.a.id)
end
function H.lose_coins(s, e, v) fx.play("coins", v.x, v.y + 1, v.z) end
function H.pop(s, e, v) play(s, e.k, "pop") fx.play("pop", v.x, v.y + 0.9, v.z) end
function H.shield(s, e, v) play(s, e.k, "shield") fx.play("sparkle", v.x, v.y + 0.9, v.z, 1.3) end
function H.explosion(s, e) play(s, { x = e.a, z = e.c }, "explosion")
	fx.play("explosion", e.a, e.b + 1.2, e.c)
	fx.ring(e.a, e.b, e.c, 1, 9, 0.5, COL.warm)
	for _, me in ipairs(s.race.humans) do
		local d = math.sqrt((me.x - e.a) ^ 2 + (me.z - e.c) ^ 2)
		if d < 45 then shake(me, 0.8 * (1 - d / 45)) end
	end
end
function H.shock(s, e, v, me) play(s, e.k, "crash") fx.ring(v.x, v.y, v.z, 1, e.a * 1.1, 0.5, COL.green) fx.play("land", v.x, v.y + 0.2, v.z, 1.5) if me then shake(e.k, 0.5) end end
function H.frost(s, e, v) play(s, e.k, "freeze", 1, 0.85) fx.ring(v.x, v.y, v.z, 1, e.a, 0.65, COL.ice) fx.play("frost", v.x, v.y + 0.8, v.z, 1.3) end
function H.emp(s, e, v) play(s, e.k, "thunder", 0.8, 1.3) fx.ring(v.x, v.y, v.z, 1, 26, 0.8, COL.blue) fx.play("zap", v.x, v.y + 1.2, v.z) end
function H.emp_hit(s, e, v, me) if s:near(e.k) then fx.play("zap", v.x, v.y + 1.1, v.z, 0.8) v.flash = 0.7 end end
function H.storm_hit(s, e, v, me) play(s, e.k, "thunder", me and 1 or 0.6) if s:near(e.k) then fx.play("zap", v.x, v.y + 1.6, v.z) v.flash = 0.9 if me then shake(e.k, 0.5) end end end
function H.steal(s, e, v) play(s, e.k, "magnet") fx.play("trick", v.x, v.y + 1, v.z) end
function H.fall(s, e, v) local lava = s.race.track.id == "mine" -- the sea there is lava
	if e.a then play(s, e.k, lava and "explosion" or "splash") end
	if e.a and s:near(e.k) then fx.play(lava and "explosion" or "splash", v.x, s.race.track.water or v.y, v.z) end end
function H.respawn(s, e) play(s, e.k, "respawn") fx.play("spawn", e.k.x, e.k.y - 0.4, e.k.z) if e.k.human then cam.reset(e.k, e.k.pn) end end
function H.coin(s, e) if e.k.human then audio.play("coin", 1, 1 + 0.03 * e.k.coins) end if s:near(e.k) then fx.play("coin", e.a.x, e.a.y + 0.9, e.a.z) end end
function H.box(s, e) play(s, e.k, "box") if s:near(e.a) then fx.play("box", e.a.x, e.a.y + 1.1, e.a.z) end end
function H.rocket(s, e, v) play(s, e.k, "boost_big", 1, 0.85) fx.play("boost", v.x, v.y + 0.8, v.z, 1.3) end
function H.finish(s, e, v, me)
	if me then tell(e.k, "finish", e.a) audio.play("cheer") audio.play(e.a <= 3 and "final_lap" or "lap") end
	if me or s:near(e.k) then
		local x, y, z = s.race.track:point(1, 1, 0)
		for i = -1, 1 do
			local px, _, pz = s.race.track:point(1, 2, i * 6)
			fx.play("confetti", px, y + 4.5, pz)
		end
	end
end

function H.count(s, e) audio.play("count") app.tell("count", e.a) end
function H.go() audio.play("go") app.tell("go") end
function H.stall(s, e, v, me) if me then audio.play("deny") tell(e.k, "word", "w_stall") end end
function H.lap(s, e, v, me)
	if not me then return end
	if s.race.knock then return end
	local last = e.a == s.cfg.laps
	audio.play(last and "final_lap" or "lap")
	tell(e.k, "lap", e.a)
	if e.b and s.cfg.mode == "trial" then tell(e.k, "lap_time", e.b) end
	if last then audio.music(s.cfg.track, 1.12) end
end
function H.place(s, e, v, me) if me then audio.play(e.a < e.b and "place_up" or "place_down") end end
function H.item(s, e, v, me) if me then audio.play("item") end end
local THROW = { coconut = true, crab = true, bomb = true }
function H.use(s, e) if THROW[e.a] then play(s, e.k, "throw") elseif e.a == "slime" then play(s, e.k, "slime") end end
function H.special(s, e, v, me) if e.a == "shark" then play(s, e.k, "splash") elseif e.a == "cat" then play(s, e.k, "magnet") elseif e.a == "sheep" then play(s, e.k, "sheep") end end
function H.storm(s, e) play(s, e.k, "thunder", 0.7, 0.8) end
function H.warn(s, e, v, me) if me then audio.play("deny", 0.9, 1.2) tell(e.k, "warn", "i_" .. e.a) end end
function H.gull_near(s, e, v, me) if me then audio.play("gull", 1.6) tell(e.k, "warn", "i_gull") end end
function H.kick(s, e) play(s, e.k, "bonk", 1.2, 0.8) end
-- the ghost, the mummy, the sheep, the unicorn
function H.ghost(s, e, v) play(s, e.k, "boo") v:haunt(s.ghost_material, s.ghost_block) fx.play("frost", v.x, v.y + 0.9, v.z, 0.8) end
function H.ghost_end(s, e, v) v:haunt(nil) if s:near(e.k) then fx.play("spawn", v.x, v.y + 0.3, v.z) end end
function H.scare(s, e, v, me)
	play(s, e.k, "boo", 0.7, 1.35)
	if e.a.human then tell(e.a, "word", "w_scare", "d_" .. e.k.driver) end
	if me then shake(e.k, 0.3) tell(e.k, "warn", "i_sp_ghost") end
	if s:near(e.k) then fx.play("hit", v.x, v.y + 1.0, v.z) v.flash = 0.7 end
end
function H.hook(s, e, v, me)
	play(s, e.k, "throw")
	play(s, e.a, "whoosh")
	if me then tell(e.k, "target", e.a.driver, "d_" .. e.a.driver) end
	if e.a.human then tell(e.a, "warn", "i_sp_mummy") end
end
function H.unhook(s, e) play(s, e.k, "pop", 0.8, 0.8) end
function H.rainbow(s, e, v, me) play(s, e.k, "star") play(s, e.k, "boost_big", 1, 1.2) fx.play("trick", v.x, v.y + 0.9, v.z, 1.4) if me then cam.punch(1, e.k.pn) end end
-- blocks that fight
function H.shot(s, e, v) play(s, e.k, "shot") if s:near(e.k) then fx.play("bump", v.x + math.sin(v.yaw) * 1.8, v.y + 1.0, v.z + math.cos(v.yaw) * 1.8, 0.8) v.sv = v.sv - 1.5 end end
function H.ball_hit(s, e, v, me)
	play(s, e.k, "bonk", 1.1, 0.7)
	local o = e.a.owner
	if o.human then tell(o, "target", e.k.driver, "d_" .. e.k.driver) end
	if s:near(e.k) then fx.play("bump", v.x, v.y + 0.8, v.z, 1.2) v.flash = 0.6 if me then shake(e.k, 0.4) end end
end
function H.flat(s, e, v, me)
	play(s, e.k, "pop", 1, 0.7)
	if me then tell(e.k, "word", "w_flat") end
	if e.a.human then tell(e.a, "target", e.k.driver, "d_" .. e.k.driver) end
end
-- the race for survival
function H.knock_tick(s, e, v, me)
	if e.a <= 3 or me then audio.play("count", me and 1 or 0.5, me and 1.2 or 0.9) end
	if me and e.a == 5 then tell(e.k, "last") end
end
function H.out(s, e, v, me)
	local k, all = e.k, {}
	for q, id in pairs(k.b.at) do all[#all + 1] = { q, id } end
	if s:near(k) then
		shards.burst(v, all, k, k.y, 30)
		fx.play("explosion", v.x, v.y + 1.0, v.z)
		fx.ring(v.x, v.y, v.z, 1, 8, 0.5, COL.warm)
	end
	play(s, k, "explosion", me and 1 or 0.8)
	v:blocks({})
	v:haunt(nil)
	if me then shake(k, 0.9) tell(k, "out", k.place) audio.play("lose", 0.7) end
	for _, q in ipairs(s.race.humans) do if q ~= k and not q.out then tell(q, "gone", k.driver, k.pn) end end
end

function M.event(s, e)
	local f = H[e.id == "break" and "break_" or e.id]
	if f then f(s, e, e.k and s.views[e.k.n], e.k and e.k.human) end
end

return M
