-- 7 voxel gadgets and position-weighted roulette probability table (ranks 1..8).
local M = {}

M.WEAPONS = {
    wall = {
        id = "wall",
        name_key = "wpn_wall",
        icon = "wpn_wall",
        duration = 12.0,
    },
    lava = {
        id = "lava",
        name_key = "wpn_lava",
        icon = "wpn_lava",
        duration = 10.0,
    },
    piston = {
        id = "piston",
        name_key = "wpn_piston",
        icon = "wpn_piston",
        radius = 6.5,
        impulse = 26.0,
    },
    torpedo = {
        id = "torpedo",
        name_key = "wpn_torpedo",
        icon = "wpn_torpedo",
        speed = 62.0,
        damage = 55,
    },
    ender = {
        id = "ender",
        name_key = "wpn_ender",
        icon = "wpn_ender",
        distance = 28.0,
    },
    drill = {
        id = "drill",
        name_key = "wpn_drill",
        icon = "wpn_drill",
        duration = 5.0,
        speed_mult = 1.48,
    },
    meteor = {
        id = "meteor",
        name_key = "wpn_meteor",
        icon = "wpn_meteor",
        warn_time = 1.5,
        damage = 90,
    },
}

-- Position-based drop weights matching GDD §4
M.DROP_TABLES = {
    top = { -- ranks 1-2
        { id = "wall",   w = 40 },
        { id = "lava",   w = 35 },
        { id = "piston", w = 25 },
    },
    mid = { -- ranks 3-5
        { id = "torpedo", w = 35 },
        { id = "piston",  w = 20 },
        { id = "ender",   w = 20 },
        { id = "lava",    w = 15 },
        { id = "wall",    w = 10 },
    },
    back = { -- ranks 6-8
        { id = "drill",   w = 35 },
        { id = "meteor",  w = 25 },
        { id = "ender",   w = 20 },
        { id = "torpedo", w = 20 },
    },
}

function M.roll_for_rank(rank, total_racers)
    local r = rank or 1
    local tbl
    if total_racers and total_racers <= 2 then
        tbl = (r == 1) and M.DROP_TABLES.top or M.DROP_TABLES.mid
    elseif r <= 2 then
        tbl = M.DROP_TABLES.top
    elseif r <= 5 then
        tbl = M.DROP_TABLES.mid
    else
        tbl = M.DROP_TABLES.back
    end
    local sum = 0
    for i = 1, #tbl do sum = sum + tbl[i].w end
    local roll = math.random() * sum
    local acc = 0
    for i = 1, #tbl do
        acc = acc + tbl[i].w
        if roll <= acc then return tbl[i].id end
    end
    return tbl[1].id
end

return M
