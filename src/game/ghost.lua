-- Time trial: the best run is written down and drives along as a ghost. 10 places a second, whole numbers.
local M = {}
local STEP = 6 -- steps of the race between two marks
local pi = math.pi
local function wrap(a) return (a + pi) % (2 * pi) - pi end

function M.path(track, mirror) return sys.get_save_file("turbo_paws", "ghost_" .. track .. (mirror and "_m" or "")) end

function M.recorder() return { n = 0, d = {} } end
function M.mark(rec, k)
	rec.n = rec.n + 1
	if rec.n % STEP ~= 1 then return end
	local d = rec.d
	local i = #d
	d[i + 1], d[i + 2], d[i + 3], d[i + 4] = math.floor(k.x * 50 + 0.5), math.floor(k.y * 50 + 0.5), math.floor(k.z * 50 + 0.5), math.floor((k.yaw - k.slip) * 1000 + 0.5)
end

--- look: driver, kart, paint… The time belongs to the file so that an old ghost is never mixed with a new record.
function M.save(track, mirror, rec, time, look)
	local s = { time = time, driver = look.driver, kart = look.kart, levels = look.levels, paint = look.paint, build = look.build, d = table.concat(rec.d, ",") }
	return pcall(function() return sys.save(M.path(track, mirror), s) end)
end

function M.load(track, mirror)
	local ok, s = pcall(function() return sys.load(M.path(track, mirror)) end)
	if not ok or type(s) ~= "table" or type(s.d) ~= "string" or not s.time then return nil end
	local d = {}
	for v in s.d:gmatch("-?%d+") do d[#d + 1] = tonumber(v) end
	if #d < 40 then return nil end
	s.d = d
	return s
end

--- Place at a time of the race: x, y, z, yaw or nil when the run is over.
function M.at(s, t)
	local f = t * 60 / STEP
	local i = math.floor(f)
	f = f - i
	local a, b = i * 4, i * 4 + 4
	local d = s.d
	if not d[b + 4] then return nil end
	local y0, y1 = d[a + 4] / 1000, d[b + 4] / 1000
	return (d[a + 1] + (d[b + 1] - d[a + 1]) * f) / 50, (d[a + 2] + (d[b + 2] - d[a + 2]) * f) / 50, (d[a + 3] + (d[b + 3] - d[a + 3]) * f) / 50, y0 + wrap(y1 - y0) * f
end

return M
