-- Sound. Silent when the player, the portal, an ad or a hidden tab says so: the reasons are counted apart.
local M = {}
local reasons = {}
local last, users = {}, { sound = true, music = true }
local track, vol = nil, 0
local tempo
local MUSIC = 0.42

-- name = { loudness, spread of the pitch, the shortest pause }
local SFX = {
	boost = { 0.55, 0.06 }, boost_big = { 0.65, 0.04 }, spark1 = { 0.45, 0.04 }, spark2 = { 0.5, 0.04 }, spark3 = { 0.55, 0.04 }, hop = { 0.35, 0.1 }, land = { 0.45, 0.1 },
	bump = { 0.6, 0.12 }, crash = { 0.8, 0.08 }, spinout = { 0.5, 0.05 }, splash = { 0.7, 0.06 }, respawn = { 0.5, 0.03 }, coin = { 0.42, 0.02, 0.03 }, box = { 0.6, 0.05 }, tick = { 0.3, 0.02, 0.03 },
	item = { 0.6, 0.02 }, throw = { 0.55, 0.08 }, bonk = { 0.6, 0.08 }, explosion = { 0.8, 0.08 }, shield = { 0.55, 0.03 }, pop = { 0.6, 0.05 }, freeze = { 0.6, 0.04 }, thunder = { 0.8, 0.05 },
	slime = { 0.6, 0.08 }, gull = { 0.4, 0.05 }, magnet = { 0.5, 0.03 }, trick = { 0.6, 0.04 }, count = { 0.7, 0 }, go = { 0.8, 0 }, lap = { 0.6, 0 }, final_lap = { 0.7, 0 }, win = { 0.8, 0 },
	lose = { 0.6, 0 }, place_up = { 0.35, 0.02, 0.4 }, place_down = { 0.3, 0.02, 0.4 }, cheer = { 0.55, 0.04 }, click = { 0.8, 0.03 }, back = { 0.8, 0.03 }, deny = { 0.55, 0.02 }, buy = { 0.7, 0.02 },
	upgrade = { 0.7, 0.02 }, unlock = { 0.8, 0 }, star = { 0.6, 0 }, whoosh = { 0.45, 0.06 }, boo = { 0.6, 0.05 }, shot = { 0.6, 0.06 }, sheep = { 0.6, 0.08 },
}

local function silent() return next(reasons) ~= nil end
local function apply()
	if not sound then return end
	pcall(sound.set_group_gain, hash("master"), silent() and 0 or 1)
	pcall(sound.set_group_gain, hash("music"), silent() and 0 or 1)
end
local function set(why, on) reasons[why] = on or nil apply() end
function M.set_host_paused(v) set("host", v) end
function M.set_host_muted(v) set("muted", v) end
function M.set_ad_paused(v) set("ad", v) end
function M.set_hidden(v) set("hidden", v) end
function M.configure(s) users.sound, users.music = s.sound ~= false, s.music ~= false end

local urls = {}
local function url(name)
	local u = urls[name]
	if not u then
		-- the music of a track lives together with the track
		local place = name:match("^music_(.+)")
		u = place and place ~= "menu" and msg.url("track_" .. place, "/track", "music") or msg.url("main", "/audio", name)
		urls[name] = u
	end
	return u
end

--- gain: louder or quieter than usual, speed: higher or lower.
function M.play(name, gain, speed)
	local d = SFX[name]
	if not d or not users.sound or silent() then return end
	local now = socket.gettime()
	if last[name] and now - last[name] < (d[3] or 0.05) then return end
	last[name] = now
	pcall(sound.play, url(name), { gain = d[1] * (gain or 1), speed = (speed or 1) * (1 + (math.random() * 2 - 1) * d[2]) })
end

-- ---- sounds that last: every frame the race says how loud and how high they are
local loops = {}
function M.loop(name, gain, speed)
	local q = loops[name] or { g = 0, s = 1 }
	loops[name] = q
	q.want, q.speed = gain, speed or 1
end
function M.quiet() for _, q in pairs(loops) do q.want = 0 end end

local function loops_update(dt)
	for name, q in pairs(loops) do
		local want = users.sound and q.want or 0
		q.g = q.g + (want - q.g) * (1 - math.exp(-14 * dt))
		local on = q.g > 0.012 or want > 0
		if on ~= (q.on or false) then
			q.on = on
			pcall(on and sound.play or sound.stop, url(name), on and { gain = 0.001 } or nil)
		end
		if on then
			pcall(sound.set_gain, url(name), math.max(q.g, 0.001))
			pcall(go.set, url(name), "speed", q.speed)
		end
	end
end

--- Music by the name after "music_"; the old one fades out, the new one fades in. speed: faster on the last lap.
function M.music(name, speed) M.want, M.speed = name, speed or 1 end

--- The place goes away together with its music.
function M.forget(name)
	if track == name then pcall(sound.stop, url("music_" .. name)) track, vol = nil, 0 end
end

function M.update(dt)
	loops_update(dt)
	local want = users.music and M.want or nil
	if track ~= want then
		vol = vol - dt * 1.8
		if vol <= 0 or not track then
			if track then pcall(sound.stop, url("music_" .. track)) end
			track, vol, tempo = want, 0, nil
			if track then pcall(sound.play, url("music_" .. track), { gain = 0.001 }) end
		end
	elseif vol < 1 then vol = math.min(1, vol + dt * 0.9) end
	if track then
		pcall(sound.set_gain, url("music_" .. track), math.max(0.001, MUSIC * vol * vol * (M.duck or 1)))
		if M.speed ~= tempo then
			tempo = M.speed
			if track == "menu" then pcall(go.set, url("music_menu"), "speed", tempo) else msg.post(msg.url("track_" .. track, "/track", "ready"), "speed", { v = tempo }) end
		end
	end
end

return M
