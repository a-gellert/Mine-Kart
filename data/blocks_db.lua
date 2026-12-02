-- 7 voxel block materials + core material metadata and palette UV coordinates.
local M = {}

-- Cell coordinates (col, row) in assets/textures/palette_256.png (16x16 grid)
M.MATERIALS = {
    wood = {
        id = "wood",
        name_key = "mat_wood",
        icon = "mat_wood",
        weight = 0.4,
        hp = 15,
        col = 0, row = 1,
        top_col = 1, top_row = 1,
        flammable = true,
        order = 1,
    },
    stone = {
        id = "stone",
        name_key = "mat_stone",
        icon = "mat_stone",
        weight = 1.0,
        hp = 40,
        col = 2, row = 1,
        top_col = 3, top_row = 1,
        breaks_wood = true,
        order = 2,
    },
    obsidian = {
        id = "obsidian",
        name_key = "mat_obsidian",
        icon = "mat_obsidian",
        weight = 2.2,
        hp = 120,
        col = 4, row = 1,
        top_col = 5, top_row = 1,
        breaks_wood = true,
        breaks_stone = true,
        blast_resist = 0.65,
        order = 3,
    },
    slime = {
        id = "slime",
        name_key = "mat_slime",
        icon = "mat_slime",
        weight = 0.6,
        hp = 30,
        col = 6, row = 1,
        top_col = 7, top_row = 1,
        knockback_mult = 2.0,
        order = 4,
    },
    tnt = {
        id = "tnt",
        name_key = "mat_tnt",
        icon = "mat_tnt",
        weight = 0.9,
        hp = 10,
        col = 8, row = 1,
        top_col = 9, top_row = 1,
        explosive = true,
        order = 5,
    },
    ice = {
        id = "ice",
        name_key = "mat_ice",
        icon = "mat_ice",
        weight = 0.5,
        hp = 20,
        col = 10, row = 1,
        top_col = 11, top_row = 1,
        drift_bonus = 0.12, -- +12% per block, max 4
        order = 6,
    },
    redstone = {
        id = "redstone",
        name_key = "mat_redstone",
        icon = "mat_redstone",
        weight = 0.7,
        hp = 25,
        col = 4, row = 14, -- emissive redstone glow
        top_col = 12, top_row = 1,
        gadget_bonus = 0.10, -- +10% per block, max 4
        order = 7,
    },
}

M.ORDER = { "wood", "stone", "obsidian", "slime", "tnt", "ice", "redstone" }

-- Core cell UV presets (non-destructible base chassis + driver)
M.CORE_UV = {
    chassis = { 2, 0 },
    seat    = { 3, 0 },
    suit    = { 4, 0 },
    helmet  = { 5, 0 },
    visor   = { 6, 0 },
    engine  = { 7, 0 },
    exhaust = { 8, 0 },
    steer   = { 9, 0 },
    trim    = { 1, 0 },
    spoiler = { 4, 0 },  -- team colour (player blue by default)
    fender  = { 4, 0 },  -- team colour
    cage    = { 1, 0 },  -- silver roll bars
    lamp    = { 9, 14 }, -- emissive warm headlight
}

function M.get(id)
    return M.MATERIALS[id]
end

return M
