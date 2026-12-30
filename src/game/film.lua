-- Cameras for the trailer (tools/kart/trailer/capture.js). Test builds only, called from test_commands.lua.
local cam = require("src.view.camera")
local stage = require("src.game.stage")
local W = require("src.game.workshop")
local frames = require("src.data.frames_db")
local audio = require("src.platform.audio")
local M = {}
local sin, cos, atan2, sqrt, exp, max, min = math.sin, math.cos, math.atan2, math.sqrt, math.exp, math.max, math.min
local f

local function wrap(a) return (a + math.pi) % (2 * math.pi) - math.pi end
local function aim(x, y, z, tx, ty, tz, fov)
	local dx, dy, dz = tx - x, ty - y, tz - z
	cam.place(x, y, z, atan2(dx, dz), atan2(dy, sqrt(dx * dx + dz * dz)), fov)
end

-- every sound that the game plays goes to the page with its time: the sound of the trailer is put together from them
local function listen()
	if M.on or not html5 then return end
	M.on = true
	local play = audio.play
	audio.play = function(name, gain, speed)
		html5.run(("(window.__snd=window.__snd||[]).push([performance.now(),'%s',%.2f,%.2f])"):format(name, gain or 1, speed or 1))
		return play(name, gain, speed)
	end
end

--- film <mode> [kart] [a] [b] [c]; film off
function M.start(c, a)
	listen()
	if a[2] == "off" then f, M.list = nil, nil return end
	f = { mode = a[2], n = a[3], a = a[4], b = a[5], c = a[6], t = 0, app = c.app, scene = c.scene }
	local s = c.scene.current()
	if a[2] == "fly" and s then
		local k = s.race.karts[f.n]
		local road = k.road
		f.x, f.y, f.z = s.track:point(road, k.s + (f.a or 16), f.b or 4)
		f.y = f.y + (f.c or 0.8)
	end
end

--- craft <kart> <seconds>: the kart grows block by block on the page of the workshop.
function M.craft(kart, secs)
	W.open(kart)
	local list = {}
	for slot, id in pairs(W.at) do list[#list + 1] = { slot, id } end
	table.sort(list, function(p, q)
		local x1, y1, z1 = frames.at(p[1])
		local x2, y2, z2 = frames.at(q[1])
		if y1 ~= y2 then return y1 < y2 end
		if z1 ~= z2 then return z1 > z2 end
		if x1 ~= x2 then return math.abs(x1 - 5) + x1 * 0.01 < math.abs(x2 - 5) + x2 * 0.01 end
		return p[1] < q[1]
	end)
	W.at = {}
	M.job = { list = list, at = 0, t = 0, secs = secs }
	stage.rebuild()
end

--- later <seconds> <order>: something happens in the middle of a clip.
function M.later(sec, line, c, run) M.list = M.list or {} M.list[#M.list + 1] = { sec, line, c, run } end

function M.update(dt)
	for i = #(M.list or {}), 1, -1 do
		local q = M.list[i]
		q[1] = q[1] - dt
		if q[1] <= 0 then table.remove(M.list, i) q[4](q[2], q[3]) end
	end
	local j = M.job
	if j then
		j.t = j.t + dt
		local want = min(#j.list, math.floor(#j.list * (j.t / j.secs)))
		if want > j.at then
			local new = {}
			for i = j.at + 1, want do W.at[j.list[i][1]] = j.list[i][2] new[#new + 1] = { j.list[i][1], j.list[i][2] } end
			j.at = want
			stage.rebuild("put", { new[1], new[#new] })
			audio.play("place_down", 0.8, 0.9 + 0.5 * want / #j.list)
		end
		if j.at == #j.list then M.job = nil stage.pop() end
	end
	if not f then return end
	f.t = f.t + dt
	if f.mode == "turn" then -- the kart on the stage: speed of the turn, change of the distance
		stage.drag(dt * (f.n or 0.6))
		if f.a then stage.zoom(1 + dt * f.a) end
		return
	end
	if f.mode == "podium" then -- the three winners from the front, slowly closer
		local x, y, z, yaw = stage.where()
		local r, h = (f.n or 9) - f.t * 0.7, f.a or 2.0
		local a = yaw + (f.b or 0) + f.t * 0.10
		return aim(x + sin(a) * r, y + h, z + cos(a) * r, x, y + 1.0, z, f.c or 0.8)
	end
	local s = f.scene.current()
	if not s then return end
	local n = f.n == "me" and s.me.n or f.n or s.me.n
	local k, v = s.race.karts[n], s.views[n]
	local yaw = k.yaw - k.slip * 0.3
	f.yaw = f.yaw and wrap(f.yaw + wrap(yaw - f.yaw) * (1 - exp(-dt * 7))) or yaw
	f.h = f.h and f.h + (v.y - f.h) * (1 - exp(-dt * 12)) or v.y
	local fx, fz = sin(f.yaw), cos(f.yaw)
	local rx, rz = -fz, fx
	local shake = 0.03 * min(1, k.v / 30)
	local wx, wy = sin(f.t * 47) * shake, sin(f.t * 61 + 1) * shake
	local function at(ahead, side, h) return v.x + fx * ahead + rx * side + wx, f.h + h + wy, v.z + fz * ahead + rz * side end
	local x, y, z, tx, ty, tz, fov
	if f.mode == "low" then
		x, y, z = at(-(f.a or 4.2), f.b or 0, 0.95) tx, ty, tz = at(4, 0, 0.95) fov = f.c or 1.12
	elseif f.mode == "front" then
		x, y, z = at(f.a or 4.8, f.b or 0.8, 1.0) tx, ty, tz = at(0, 0, 0.85) fov = f.c or 0.85
	elseif f.mode == "side" then
		x, y, z = at((f.b or 0.8) + f.t * 0.5, f.a or 4.4, 0.85) tx, ty, tz = at(0.5, 0, 0.75) fov = f.c or 0.85
	elseif f.mode == "wheel" then
		x, y, z = at(-(f.b or 2.6), f.a or 1.9, 0.6) tx, ty, tz = at(3, 0, 0.6) fov = f.c or 1.0
	elseif f.mode == "orbit" then
		local a = f.yaw + (f.a or 1) * f.t + (f.b or 0)
		local r = f.c or 5
		x, y, z = v.x + sin(a) * r, f.h + 1.5, v.z + cos(a) * r tx, ty, tz = v.x, f.h + 0.8, v.z fov = 0.85
	elseif f.mode == "top" then
		x, y, z = at(-(f.a or 7.5), 0, f.b or 5.5) tx, ty, tz = at(6, 0, 0) fov = f.c or 1.0
	elseif f.mode == "fly" then
		x, y, z = f.x, f.y, f.z tx, ty, tz = v.x, v.y + 0.8, v.z
		local d = sqrt((tx - x) ^ 2 + (tz - z) ^ 2)
		fov = max(0.45, min(1.1, 0.35 + 6 / max(d, 3)))
	else return end
	aim(x, y, z, tx, ty, tz, fov)
end

return M
