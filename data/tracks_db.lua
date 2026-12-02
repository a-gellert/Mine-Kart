-- Track metadata, biome definitions, derby arena layout, and race progression order.
local gen = require("data.tracks_generated")

local M = {}

M.BIOMES = {
    atoll = {
        id = "atoll",
        name_key = "track_atoll",
        laps = 3,
        intro_laps = 2,
        geom = gen.TRACKS.atoll,
    },
    canyon = {
        id = "canyon",
        name_key = "track_canyon",
        laps = 3,
        geom = gen.TRACKS.canyon,
    },
    peaks = {
        id = "peaks",
        name_key = "track_peaks",
        laps = 3,
        geom = gen.TRACKS.peaks,
    },
    caldera = {
        id = "caldera",
        name_key = "track_caldera",
        laps = 3,
        geom = gen.TRACKS.caldera,
    },
}

-- Voxel Derby Arena: 5x5 independent static floor tiles (25 tiles) + 6 item boxes
M.DERBY = {
    id = "derby",
    name_key = "mode_derby",
    min_y = -10.0,
    clear_color = { 0.30, 0.72, 0.96 },
    fog_params = { 75, 240, 0.85 },
    grid_n = 5,
    tile_step = 9.0,
    tiles = {},
    item_boxes = {},
    spawns = {},
}

do
    local n = M.DERBY.grid_n
    local step = M.DERBY.tile_step
    local half = (n - 1) * 0.5 * step
    for gz = 1, n do
        for gx = 1, n do
            local x = (gx - 1) * step - half
            local z = (gz - 1) * step - half
            M.DERBY.tiles[#M.DERBY.tiles + 1] = { id = #M.DERBY.tiles + 1, x = x, y = 0, z = z }
        end
    end
    local r = 13.5
    for i = 0, 5 do
        local a = (i / 6) * math.pi * 2
        M.DERBY.item_boxes[i + 1] = { x = math.cos(a) * r, y = 1.1, z = math.sin(a) * r }
    end
    local sr = 16.5
    for i = 0, 5 do
        local a = (i / 6) * math.pi * 2 + 0.3
        M.DERBY.spawns[i + 1] = {
            x = math.cos(a) * sr,
            y = 0.6,
            z = math.sin(a) * sr,
            yaw = math.atan2(-math.cos(a), -math.sin(a)),
        }
    end
end

M.TOUR_ORDER = { "atoll", "canyon", "peaks", "caldera" }

function M.get_event_for_race(race_num)
    -- Race 1: Atoll intro (2 laps)
    -- Every 4th race: Boss Duel on Caldera / Canyon!
    if race_num <= 1 then
        return { mode = "cup", track = "atoll", laps = 2, is_intro = true }
    elseif race_num % 4 == 0 then
        local t = (race_num % 8 == 0) and "caldera" or "canyon"
        return { mode = "boss", track = t, laps = 2, boss_id = "obsidian_bulldozer" }
    elseif race_num % 3 == 0 then
        return { mode = "derby", track = "derby", laps = 1 }
    else
        local idx = ((race_num - 1) % #M.TOUR_ORDER) + 1
        local tid = M.TOUR_ORDER[idx]
        return { mode = "cup", track = tid, laps = 3 }
    end
end

return M
