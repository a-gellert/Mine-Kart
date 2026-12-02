-- Global constants for physics, voxel grid, drift, economy, and progression.
local M = {}

-- Voxel grid: 9 x 7 x 13 voxels; 1 Minecraft block ~ 3x3 = 9 voxels per face (VOXEL_SIZE = 0.34 m)
M.GRID_W = 9
M.GRID_H = 7
M.GRID_L = 13
M.VOXEL_SIZE = 0.34
M.MAX_CUSTOM_BLOCKS = 36

-- Core & mass balance
M.M_CORE = 10.0
M.M_MIN = 10.0
M.M_MAX = 46.0

-- Engine tiers T1..T4
M.ENGINES = {
    { tier = 1, name_key = "eng_t1", v_max = 31.0, accel = 26.0, cost = 0 },
    { tier = 2, name_key = "eng_t2", v_max = 34.0, accel = 30.0, cost = 180 },
    { tier = 3, name_key = "eng_t3", v_max = 37.5, accel = 34.0, cost = 420 },
    { tier = 4, name_key = "eng_t4", v_max = 41.0, accel = 38.0, cost = 780 },
}

-- Wheel types
M.WHEELS = {
    slicks  = { id = "slicks",  name_key = "whl_slicks",  dv = 2.0, handling = 2.9, offroad_pen = 1.0, ice_grip = 1.0, cost = 0 },
    offroad = { id = "offroad", name_key = "whl_offroad", dv = 0.5, handling = 2.6, offroad_pen = 0.5, ice_grip = 1.1, cost = 220 },
    spiked  = { id = "spiked",  name_key = "whl_spiked",  dv = 1.2, handling = 3.1, offroad_pen = 0.75, ice_grip = 2.0, cost = 450 },
}

-- Surface multipliers via Defold 3D collision groups
M.SURFACES = {
    road  = { speed = 1.00, grip = 10.0 },
    sand  = { speed = 0.72, grip = 7.5 },
    ice   = { speed = 1.05, grip = 2.2 },
    boost = { speed = 1.35, grip = 11.0 },
    lava  = { speed = 0.65, grip = 6.0 },
}

-- Drift & Jump physics
M.GRAVITY = 32.0
M.DRIFT_MIN_RATIO = 0.45
M.DRIFT_VISUAL_ANGLE = math.rad(26)
M.DRIFT_TIERS = {
    { time = 1.0, mult = 1.20, dur = 1.2, color = "blue" },
    { time = 2.2, mult = 1.32, dur = 1.8, color = "orange" },
    { time = 3.5, mult = 1.45, dur = 2.5, color = "purple", shield = true },
}

-- Race & Respawn
M.RESPAWN_DELAY = 0.8
M.INVULN_AFTER_RESPAWN = 1.6
M.WALL_SLIDE_DAMP = 0.92
M.BOOST_PAD_DUR = 0.9

-- Economy
M.FINISH_COINS = { 120, 90, 70, 50, 35, 25, 15, 10 }
M.DERBY_COINS = { 140, 95, 65, 45, 30, 20 }
M.BOSS_COINS = 220

return M
