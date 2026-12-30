-- Camera behind the kart: swings behind it, backs off and widens with speed, shakes.
-- Two players on one screen have a camera each: the last argument n of the functions, 1 when left out.
local M = {}
local v3 = vmath.vector3
local rot_x, rot_y, rot_z = vmath.quat_rotation_x, vmath.quat_rotation_y, vmath.quat_rotation_z
local sin, cos, exp, max, min, pi, atan2, sqrt = math.sin, math.cos, math.exp, math.max, math.min, math.pi, math.atan2, math.sqrt
local CAM, URL = { "/camera", "/camera2" }, { "/camera#camera", "/camera2#camera" }
local function wrap(a) return (a + pi) % (2 * pi) - pi end

local function new() return { yaw = 0, fov = 1.0, trauma = 0, t = 0, y = 0, kick = 0, roll = 0 } end
M.states = { new(), new() }
M.state = M.states[1]
M.count = 1
M.shake_on = true

function M.reset(k, n)
	local s = M.states[n or 1]
	s.yaw, s.y, s.trauma, s.fov, s.back, s.kick, s.roll = k.yaw, k.y, 0, 1.0, false, 0, 0
end
function M.shake(v, n) local s = M.states[n or 1] s.trauma = min(1, s.trauma + v) end
function M.punch(v, n) local s = M.states[n or 1] s.kick = max(s.kick, v) end

--- One picture or two halves side by side.
function M.split(on)
	M.count = on and 2 or 1
	msg.post(URL[2], on and "enable" or "disable")
	msg.post("@render:", "split", { on = on or false })
end
--- Is it close to somebody's eyes.
function M.near(x, z, r2)
	for n = 1, M.count do
		local s = M.states[n]
		if (x - (s.x or 0)) ^ 2 + (z - (s.z or 0)) ^ 2 < r2 then return true end
	end
	return false
end

local function set_fov(f, n)
	-- on a narrow window the horizontal angle is what matters
	local w, h = window.get_size()
	local a = w / max(h, 1)
	if M.count == 2 then -- half of a wide window: not so wide, or the karts get tiny
		f = 2 * math.atan(math.tan(f / 2) * max(1, min(1.12 / (a / 2), 1.6)))
	elseif a < 1.5 then f = 2 * math.atan(math.tan(f / 2) * min(1.5 / a, 2.0)) end
	go.set(URL[n], "fov", f)
end

function M.place(x, y, z, yaw, pitch, fov, n)
	n = n or 1
	local s = M.states[n]
	go.set_position(v3(x, y, z), CAM[n])
	go.set_rotation(rot_y(yaw + pi) * rot_x(pitch), CAM[n])
	set_fov(fov or 1.0, n)
	s.x, s.yy, s.z, s.look = x, y, z, yaw
end

--- vk: view of the kart (x, y, z, yaw), k: its state
function M.follow(vk, k, dt, back, n)
	n = n or 1
	local s = M.states[n]
	s.t = s.t + dt
	local target = k.yaw - k.slip * 0.30
	if k.stun > 0 then target = s.yaw end
	s.yaw = wrap(s.yaw + wrap(target - s.yaw) * (1 - exp(-dt * (k.drift ~= 0 and 5.0 or 7.5))))
	s.y = s.y + (vk.y - s.y) * (1 - exp(-dt * (k.ground and 14 or 7)))
	local fast = max(0, min(1.25, k.v / k.ph.vmax))
	local boost = (k.boost > 0 or k.rocket > 0) and 1 or 0
	s.kick = max(0, s.kick - dt * 2.2)
	local fov = 0.92 + 0.10 * fast + 0.17 * boost + s.kick * 0.10
	s.fov = s.fov + (fov - s.fov) * (1 - exp(-dt * (boost > 0 and 9 or 3.5)))
	local d, h = 5.7 - 0.5 * boost, 2.55
	local yaw = s.yaw
	if back then yaw = yaw + pi end
	local x, z = vk.x - sin(yaw) * d, vk.z - cos(yaw) * d
	local y = s.y + h - vk.pitch * d * 0.75 * (back and -1 or 1)
	local tr = M.shake_on and s.trauma ^ 2 or 0
	s.trauma = max(0, s.trauma - dt * 1.7)
	x, y = x + sin(s.t * 71) * 0.32 * tr, y + sin(s.t * 83 + 2) * 0.30 * tr
	s.roll = s.roll + ((-k.st * 0.018 - k.drift * 0.022) - s.roll) * (1 - exp(-dt * 6))
	local tx, ty, tz = vk.x + sin(yaw) * 3.2, s.y + 1.15 + vk.pitch * 2.0 * (back and -1 or 1), vk.z + cos(yaw) * 3.2
	local dx, dy, dz = tx - x, ty - y, tz - z
	go.set_position(v3(x, y, z), CAM[n])
	go.set_rotation(rot_y(atan2(dx, dz) + pi) * rot_x(atan2(dy, sqrt(dx * dx + dz * dz))) * rot_z(s.roll + sin(s.t * 60 + 1) * 0.03 * tr), CAM[n])
	set_fov(s.fov, n)
	s.x, s.yy, s.z, s.look = x, y, z, yaw
end

return M
