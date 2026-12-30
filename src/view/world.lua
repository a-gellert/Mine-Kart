-- The track on the screen: one collection per place, loaded when needed, the previous one is freed.
-- The baked light of the ground is a JPEG in custom resources: ten times smaller than a texture in the archive.
local M = {}
local themes = require("src.data.themes_db")
local seen = require("src.data.vis")
local packs = require("src.view.packs")
local audio = require("src.platform.audio")
local cur, wanted, light, sky
local LIT = { "land", "road0", "road1", "road2", "road3", "marks" }

-- ------------------------------------------------------------------ what is hidden from here
-- tools/kart/cull.js knows which pieces can be seen from every 20 m of the road; the others are not even sent to the video card.
-- Only the script of the track may touch its models (app/track.script), it gets the row and does the rest.
local vis
local function open_vis(name)
	local d = seen[name]
	if not d then vis = nil return end -- a new track before tools/kart/cull.js
	vis = { name = name, step = d.step, rows = #d.rows, at = 0, url = msg.url("track_" .. name, "/track", "ready") }
end
--- s: metres along the main road, nil: everything is shown (the menu looks from anywhere).
-- s2: the place of the second player.
function M.look(s, s2)
	if not vis then return end
	local row = s and math.floor(s / vis.step) % vis.rows + 1 or 0
	local row2 = s2 and math.floor(s2 / vis.step) % vis.rows + 1 or row
	if row == vis.at and row2 == vis.at2 then return end
	vis.at, vis.at2 = row, row2
	msg.post(vis.url, "look", { name = vis.name, row = row, row2 = row2 })
end

local function drop()
	vis = nil
	if cur then
		audio.forget(cur)
		msg.post("main:/tracks#" .. cur, "unload")
	end
	if light then pcall(resource.release, light) end
	light, cur = nil, nil
end

local function load_light(name)
	local data = sys.load_resource("/art/light/" .. name .. ".jpg")
	local img = data and image.load_buffer(data)
	if not img then print("ERROR: no light map " .. name) return end
	light = resource.create_texture("/light_" .. name .. ".texturec", {
		type = graphics.TEXTURE_TYPE_2D, width = img.width, height = img.height,
		format = img.type == image.TYPE_RGBA and graphics.TEXTURE_FORMAT_RGBA or graphics.TEXTURE_FORMAT_RGB,
	}, img.buffer)
end

--- done(ok) runs when the place is on the screen; not ok: it could not be downloaded, the old one stays.
function M.show(name, box, water, done)
	done = done or function() end
	if cur == name then return done(true) end
	local job = { name = name, box = box, water = water, done = done }
	wanted = job
	packs.need(name, function(ok)
		if wanted ~= job then return end
		if not ok then wanted = nil return done(false) end
		drop()
		job.going = true
		msg.post("main:/tracks#" .. name, "async_load")
	end)
end

local function ready(job)
	local name = job.name
	wanted, cur = nil, name
	open_vis(name)
	sky = sky or factory.create("main:/tracks#dome")
	load_light(name)
	if light then msg.post(msg.url("track_" .. name, "/track", "ready"), "light", { light = light, parts = M.parts or LIT }) end
	local t = themes[name]
	t.light_box = { job.box[1], job.box[2], 1 / job.box[3], 0.2 }
	t.water = { job.water or 0, 0, 0, 0 }
	msg.post("@render:", "theme", { id = name })
	job.done(true)
end

local LOADED, READY = hash("proxy_loaded"), hash("track_ready")
--- Messages of the main script.
function M.message(id, sender)
	if id == LOADED then msg.post(sender, "enable")
	elseif id == READY and wanted and wanted.going then ready(wanted) end
end

return M
