-- Tracks that are not in the main archive: packs/<id>.z next to the page, downloaded when needed.
-- The page downloads and unpacks it (kartTrack in webres/web/kart_load.js) and gives the address of the unpacked file.
-- A pack lives in memory until the page is closed; the browser keeps its own copy for the next visit.
local M = { progress = nil }
local state = {}   -- id -> "loading" | "ready"
local wait = {}    -- id -> list of callbacks
local queue = {}
local TRIES = 3

local function split()
	return liveupdate and liveupdate.is_built_with_excluded_files and liveupdate.is_built_with_excluded_files()
end
local separate
function M.have(id)
	if separate == nil then separate = split() and true or false end
	return not separate or id == "beach" or state[id] == "ready"
end

local get
local function finish(id, ok)
	state[id] = ok and "ready" or nil
	if M.current == id then M.current, M.progress = nil, nil end
	local list = wait[id] or {}
	wait[id] = nil
	for _, fn in ipairs(list) do fn(ok) end
	-- the rest of the quiet downloads, one at a time
	while queue[1] and (M.have(queue[1]) or state[queue[1]]) do table.remove(queue, 1) end
	if queue[1] and not M.current then get(table.remove(queue, 1), 1) end
end

-- the unpacked file goes to the engine as one more archive of resources
local function mount(id, url, again)
	local file = "/tmp_" .. id .. ".zip"
	http.request(url, "GET", function(_, _, r)
		if not r.status then return end -- not the end yet
		if r.status ~= 200 or not r.response or #r.response == 0 then return again("status " .. tostring(r.status)) end
		local f = io.open(file, "wb")
		if not f then return again("no place for the file") end
		f:write(r.response)
		f:close()
		html5.run("kartTrackDone('" .. id .. "')")
		liveupdate.add_mount("track_" .. id, "zip:" .. file, 10 + #id, function(_, _, _, result)
			if result == liveupdate.LIVEUPDATE_OK then finish(id, true) else again("mount " .. tostring(result)) end
		end)
	end)
end

get = function(id, try)
	state[id], M.current, M.progress = "loading", id, nil
	local url = sys.get_config_string("packs.url", "packs/") .. id .. ".z?v=" .. sys.get_config_string("packs.version", "1")
	local ask = ("kartTrack('%s','%s')"):format(id, url)
	local was, still = nil, 0
	local function again(why)
		html5.run("kartTrackDone('" .. id .. "')")
		print("WARNING: pack " .. id .. ": " .. why)
		if try >= TRIES then return finish(id, false) end
		timer.delay(try * 1.5, false, function() get(id, try + 1) end)
	end
	html5.run(ask)
	timer.delay(0.1, true, function(_, handle)
		local now = html5.run(ask)
		still = now == was and still + 1 or 0
		was = now
		if now:sub(1, 5) == "blob:" then timer.cancel(handle) mount(id, now, again)
		elseif now == "fail" or still > 400 then timer.cancel(handle) again(now == "fail" and "no answer" or "it stands still")
		elseif M.current == id then M.progress = tonumber(now) end
	end)
end

--- done(ok): the pack is in place, or it is impossible to get it.
function M.need(id, done)
	if M.have(id) then return done(true) end
	wait[id] = wait[id] or {}
	table.insert(wait[id], done)
	if state[id] ~= "loading" then get(id, 1) end
end

--- Quietly, while the player is busy with something else.
function M.prefetch(ids)
	queue = {}
	for _, id in ipairs(ids) do if not M.have(id) then queue[#queue + 1] = id end end
	if not M.current and queue[1] then
		local id = table.remove(queue, 1)
		if state[id] ~= "loading" then get(id, 1) end
	end
end

return M
