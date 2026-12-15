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

-- Per-biome atmosphere for the render script: sky gradient + square sun + blocky clouds,
-- sun / hemisphere-ambient lighting and distance fog that fades into the sky horizon.
-- fog = { start m, end m, max amount }; cloud = { r, g, b, coverage }; sun = { r, g, b, intensity }
M.ATMOS = {
    atoll = {
        sky_top = { 0.13, 0.47, 0.90 }, sky_horizon = { 0.72, 0.90, 1.00 }, sky_ground = { 0.14, 0.58, 0.78 },
        sun_dir = { -0.40, 0.75, 0.50 }, sun = { 1.00, 0.94, 0.80, 0.80 }, sun_disc = 1.6,
        cloud = { 1.00, 1.00, 1.00, 0.32 }, fog = { 80, 320, 0.90 },
        amb_sky = { 0.56, 0.64, 0.80 }, amb_ground = { 0.50, 0.44, 0.36 },
    },
    canyon = {
        sky_top = { 0.22, 0.42, 0.80 }, sky_horizon = { 1.00, 0.79, 0.55 }, sky_ground = { 0.80, 0.48, 0.32 },
        sun_dir = { 0.55, 0.42, -0.50 }, sun = { 1.00, 0.80, 0.56, 0.86 }, sun_disc = 1.5,
        cloud = { 1.00, 0.88, 0.74, 0.22 }, fog = { 70, 290, 0.85 },
        amb_sky = { 0.54, 0.55, 0.70 }, amb_ground = { 0.62, 0.42, 0.30 },
    },
    peaks = {
        sky_top = { 0.18, 0.43, 0.86 }, sky_horizon = { 0.86, 0.93, 1.00 }, sky_ground = { 0.82, 0.89, 0.97 },
        sun_dir = { 0.30, 0.70, 0.60 }, sun = { 1.00, 0.98, 0.94, 0.70 }, sun_disc = 1.6,
        cloud = { 1.00, 1.00, 1.00, 0.40 }, fog = { 60, 260, 0.92 },
        amb_sky = { 0.52, 0.60, 0.76 }, amb_ground = { 0.54, 0.58, 0.66 },
    },
    caldera = {
        sky_top = { 0.07, 0.04, 0.12 }, sky_horizon = { 0.56, 0.21, 0.14 }, sky_ground = { 0.26, 0.07, 0.04 },
        sun_dir = { -0.20, 0.35, 0.90 }, sun = { 1.00, 0.56, 0.36, 0.66 }, sun_disc = 1.25,
        cloud = { 0.24, 0.15, 0.17, 0.42 }, fog = { 50, 230, 0.90 },
        amb_sky = { 0.46, 0.38, 0.54 }, amb_ground = { 0.60, 0.27, 0.15 },
    },
    derby = {
        sky_top = { 0.15, 0.45, 0.92 }, sky_horizon = { 0.80, 0.92, 1.00 }, sky_ground = { 0.60, 0.78, 0.96 },
        sun_dir = { -0.35, 0.80, 0.45 }, sun = { 1.00, 0.95, 0.84, 0.78 }, sun_disc = 1.6,
        cloud = { 1.00, 1.00, 1.00, 0.34 }, fog = { 90, 300, 0.80 },
        amb_sky = { 0.58, 0.66, 0.82 }, amb_ground = { 0.46, 0.46, 0.50 },
    },
    garage = {
        sky = false,
        sky_horizon = { 0.11, 0.16, 0.24 },
        sun_dir = { -0.50, 0.80, 0.60 }, sun = { 1.00, 0.96, 0.90, 0.70 },
        fog = { 500, 900, 0.0 },
        amb_sky = { 0.62, 0.66, 0.78 }, amb_ground = { 0.38, 0.36, 0.44 },
    },
}

local function v4(t, w)
    return vmath.vector4(t[1], t[2], t[3], t[4] or w or 1)
end

-- Render message for an atmosphere id (track id, "derby" or "garage")
function M.atmosphere(id)
    local a = M.ATMOS[id] or M.ATMOS.atoll
    return {
        sky = a.sky ~= false,
        sky_top = a.sky_top and v4(a.sky_top) or nil,
        sky_horizon = v4(a.sky_horizon),
        sky_ground = a.sky_ground and v4(a.sky_ground) or nil,
        sun_dir = v4(a.sun_dir, 0),
        sun_color = v4(a.sun),
        sun_disc = a.sun_disc or 1.4,
        cloud_color = a.cloud and v4(a.cloud) or nil,
        fog_params = vmath.vector4(a.fog[1], a.fog[2], a.fog[3], 0),
        amb_sky = v4(a.amb_sky),
        amb_ground = v4(a.amb_ground),
    }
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
