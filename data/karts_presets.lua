-- 9x7x13 voxel kart blueprints: core chassis, 6 presets (starter, auto-builds, bots, boss).
local M = {}

-- Coordinate key helper: x=1..9 (center 5), y=1..7 (bottom 1), z=1..13 (rear 1 -> front 13)
function M.key(x, y, z)
    return y * 1000 + z * 10 + x
end

function M.decode(k)
    local y = math.floor(k / 1000)
    local rem = k - y * 1000
    local z = math.floor(rem / 10)
    local x = rem - z * 10
    return x, y, z
end

-- Indestructible central core inside the 9x7x13 voxel space (represents 1/3-block detailed chassis + driver)
-- Built once into a fast lookup table: CORE_MAP[key] = uv_kind
M.CORE_MAP = {}

local function set_core_box(x0, x1, y0, y1, z0, z1, kind)
    for y = y0, y1 do
        for z = z0, z1 do
            for x = x0, x1 do
                M.CORE_MAP[M.key(x, y, z)] = kind
            end
        end
    end
end

-- Lower steel frame
set_core_box(4, 6, 1, 1, 3, 10, "chassis")
-- Front & rear axles
set_core_box(3, 7, 1, 1, 4, 4, "trim")
set_core_box(3, 7, 1, 1, 9, 9, "trim")
-- Seat & steering column
set_core_box(4, 6, 2, 2, 5, 6, "seat")
set_core_box(5, 5, 2, 3, 8, 8, "steer")
-- Rear engine block + twin exhaust pipes
set_core_box(4, 6, 2, 3, 3, 4, "engine")
set_core_box(4, 4, 3, 3, 2, 2, "exhaust")
set_core_box(6, 6, 3, 3, 2, 2, "exhaust")
-- Voxel driver torso, helmet & visor
set_core_box(4, 6, 3, 3, 6, 6, "suit")
set_core_box(5, 5, 4, 5, 6, 7, "helmet")
set_core_box(5, 5, 5, 5, 7, 7, "visor")

function M.is_core(x, y, z)
    return M.CORE_MAP[M.key(x, y, z)] ~= nil
end

local function make_preset(fn)
    local t = {}
    local function put(x, y, z, mat)
        if x >= 1 and x <= 9 and y >= 1 and y <= 7 and z >= 1 and z <= 13 then
            local k = M.key(x, y, z)
            if not M.CORE_MAP[k] then t[k] = mat end
        end
    end
    local function sym(x, y, z, mat)
        put(x, y, z, mat)
        put(10 - x, y, z, mat)
    end
    fn(put, sym)
    return t
end

M.PRESETS = {
    -- 1. Starter Buggy: light wood chassis + 2 obsidian nose blocks (GDD §1)
    starter = make_preset(function(put, sym)
        put(5, 1, 11, "obsidian")
        put(5, 2, 11, "obsidian")
        sym(4, 1, 11, "wood")
        sym(4, 1, 12, "wood")
        put(5, 1, 12, "wood")
        sym(3, 1, 5, "wood")
        sym(3, 1, 6, "wood")
        sym(3, 1, 7, "wood")
        sym(3, 1, 8, "wood")
        sym(4, 2, 2, "wood")
        put(5, 2, 2, "wood")
    end),

    -- 2. Speedster (Auto-build): ultra-light wood + blue ice + redstone turbo core
    speedster = make_preset(function(put, sym)
        put(5, 1, 12, "wood")
        put(5, 1, 13, "wood")
        sym(4, 1, 11, "wood")
        sym(4, 1, 12, "wood")
        sym(3, 1, 6, "ice")
        sym(3, 1, 7, "ice")
        sym(4, 2, 2, "ice")
        sym(6, 2, 2, "ice")
        put(5, 4, 3, "redstone")
        sym(4, 4, 3, "redstone")
        put(5, 2, 10, "wood")
    end),

    -- 3. Tank (Auto-build): obsidian prow ram + stone armor + TNT bumper
    tank = make_preset(function(put, sym)
        for x = 3, 7 do
            put(x, 1, 11, "obsidian")
            put(x, 2, 11, "obsidian")
        end
        put(5, 1, 12, "obsidian")
        put(5, 2, 12, "tnt")
        sym(3, 1, 5, "stone")
        sym(3, 1, 6, "stone")
        sym(3, 1, 7, "stone")
        sym(3, 1, 8, "stone")
        sym(3, 2, 5, "stone")
        sym(3, 2, 6, "stone")
        sym(3, 2, 7, "stone")
        sym(4, 2, 10, "stone")
    end),

    -- 4. Drifter (Auto-build): 4 blue ice blocks + slime side bumpers + light wood frame
    drifter = make_preset(function(put, sym)
        sym(3, 1, 6, "slime")
        sym(3, 1, 7, "slime")
        sym(3, 2, 6, "slime")
        sym(4, 1, 11, "wood")
        put(5, 1, 11, "wood")
        put(5, 1, 12, "wood")
        sym(4, 3, 3, "ice")
        sym(3, 3, 3, "ice")
        sym(4, 1, 2, "wood")
        put(5, 2, 10, "redstone")
    end),

    -- 5. Bot Sniper: redstone-boosted wood/stone rig
    sniper = make_preset(function(put, sym)
        sym(4, 1, 11, "stone")
        put(5, 1, 11, "stone")
        sym(3, 1, 6, "wood")
        sym(3, 1, 7, "wood")
        sym(4, 3, 3, "redstone")
        sym(4, 4, 3, "redstone")
        put(5, 2, 10, "wood")
    end),

    -- 6. Boss: Obsidian Bulldozer (massive multi-layer obsidian + TNT + redstone beast)
    boss_bulldozer = make_preset(function(put, sym)
        for x = 2, 8 do
            put(x, 1, 12, "obsidian")
            put(x, 2, 12, "obsidian")
            put(x, 3, 11, "obsidian")
        end
        put(5, 1, 13, "tnt")
        put(5, 2, 13, "tnt")
        for z = 4, 10 do
            sym(2, 1, z, "stone")
            sym(2, 2, z, "obsidian")
        end
        sym(3, 3, 3, "redstone")
        sym(4, 3, 3, "redstone")
        put(5, 4, 3, "redstone")
    end),
}

function M.clone_layout(src)
    local out = {}
    for k, v in pairs(src or M.PRESETS.starter) do
        out[k] = v
    end
    return out
end

return M
