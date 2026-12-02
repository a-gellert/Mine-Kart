-- Dynamic 9x7x13 voxel mesh builder with Face Culling, live stats, and armor break/restore.
local config = require("data.config")
local blocks_db = require("data.blocks_db")
local presets = require("data.karts_presets")

local M = {}

local W = config.GRID_W
local H = config.GRID_H
local L = config.GRID_L
local VS = config.VOXEL_SIZE

-- Center grid in local kart space: X in [-4..4]*VS, Y starts at 0.25m, Z in [-6..6]*VS (+Z is front nose)
local OFF_X = (W + 1) * 0.5
local OFF_Y = 0.25
local OFF_Z = (L + 1) * 0.5

function M.cell_to_local(x, y, z)
    return (x - OFF_X) * VS, OFF_Y + (y - 0.5) * VS, (z - OFF_Z) * VS
end

function M.local_to_cell(lx, ly, lz)
    local x = math.floor(lx / VS + OFF_X + 0.5)
    local y = math.floor((ly - OFF_Y) / VS + 1.0)
    local z = math.floor(lz / VS + OFF_Z + 0.5)
    return x, y, z
end

-- Build runtime voxel table from blueprint + driver palette color index
function M.create_runtime_grid(blueprint, helmet_col)
    local grid = {}
    for k, kind in pairs(presets.CORE_MAP) do
        local uv = blocks_db.CORE_UV[kind] or { 2, 0 }
        local col, row = uv[1], uv[2]
        if helmet_col and presets.TEAM_KINDS[kind] then col, row = helmet_col, 0 end
        grid[k] = {
            is_core = true,
            kind = kind,
            col = col, row = row,
            top_col = col, top_row = row,
            hp = 9999, max_hp = 9999,
        }
    end
    for k, mat_id in pairs(blueprint or {}) do
        local mat = blocks_db.get(mat_id)
        if mat and not grid[k] then
            grid[k] = {
                is_core = false,
                mat = mat_id,
                col = mat.col, row = mat.row,
                top_col = mat.top_col or mat.col, top_row = mat.top_row or mat.row,
                hp = mat.hp, max_hp = mat.hp,
            }
        end
    end
    return grid
end

function M.count_custom_blocks(blueprint)
    local n = 0
    for _ in pairs(blueprint or {}) do n = n + 1 end
    return n
end

-- Compute live stats using GDD §2 formulas
function M.compute_stats(grid_or_bp, engine_tier, wheel_id, is_runtime)
    local eng = config.ENGINES[engine_tier or 1] or config.ENGINES[1]
    local whl = config.WHEELS[wheel_id or "slicks"] or config.WHEELS.slicks

    local mass_blocks = 0.0
    local armor_hp = 0
    local max_armor_hp = 0
    local ice_count = 0
    local redstone_count = 0
    local obsidian_nose = 0
    local slime_sides = 0
    local tnt_count = 0
    local wood_count = 0
    local block_count = 0

    for k, v in pairs(grid_or_bp or {}) do
        local mat_id = is_runtime and v.mat or v
        if mat_id then
            local mat = blocks_db.get(mat_id)
            if mat then
                block_count = block_count + 1
                mass_blocks = mass_blocks + mat.weight
                local hp = is_runtime and (v.hp or mat.hp) or mat.hp
                armor_hp = armor_hp + hp
                max_armor_hp = max_armor_hp + mat.hp
                local x, _, z = presets.decode(k)
                if mat_id == "ice" then ice_count = ice_count + 1
                elseif mat_id == "redstone" then redstone_count = redstone_count + 1
                elseif mat_id == "obsidian" and z >= 10 then obsidian_nose = obsidian_nose + 1
                elseif mat_id == "slime" and (x <= 3 or x >= 7) then slime_sides = slime_sides + 1
                elseif mat_id == "tnt" then tnt_count = tnt_count + 1
                elseif mat_id == "wood" then wood_count = wood_count + 1
                end
            end
        end
    end

    local m_core = config.M_CORE
    local m_total = m_core + mass_blocks
    local mass_ratio = math.max(0, math.min(1, (m_total - config.M_MIN) / (config.M_MAX - config.M_MIN)))
    local v_max = eng.v_max * (1.0 - 0.20 * mass_ratio) + whl.dv
    local accel = eng.accel / (1.0 + 0.45 * (m_total / m_core - 1.0))
    local handling = whl.handling / (1.0 + 0.30 * (m_total / m_core - 1.0))

    local ice_capped = math.min(4, ice_count)
    local red_capped = math.min(4, redstone_count)

    return {
        mass = m_total,
        v_max = v_max,
        accel = accel,
        handling = handling,
        wheels = whl,
        armor_hp = armor_hp,
        max_armor_hp = math.max(1, max_armor_hp),
        block_count = block_count,
        drift_charge_mult = 1.0 + ice_capped * 0.12,
        gadget_power_mult = 1.0 + red_capped * 0.10,
        roulette_delay = math.max(0.55, 1.2 * (1.0 - red_capped * 0.10)),
        has_obsidian_ram = obsidian_nose >= 1,
        has_slime_bumpers = slime_sides >= 1,
        tnt_count = tnt_count,
        wood_count = wood_count,
    }
end

-- Face definitions: normal, 4 CCW quad vertices in unit cube [-0.5..0.5]
local FACES = {
    { dx =  1, dy =  0, dz =  0, n = { 1, 0, 0}, v = { {0.5,-0.5,0.5}, {0.5,-0.5,-0.5}, {0.5,0.5,-0.5}, {0.5,0.5,0.5} } },
    { dx = -1, dy =  0, dz =  0, n = {-1, 0, 0}, v = { {-0.5,-0.5,-0.5}, {-0.5,-0.5,0.5}, {-0.5,0.5,0.5}, {-0.5,0.5,-0.5} } },
    { dx =  0, dy =  1, dz =  0, n = { 0, 1, 0}, v = { {-0.5,0.5,0.5}, {0.5,0.5,0.5}, {0.5,0.5,-0.5}, {-0.5,0.5,-0.5} }, top = true },
    { dx =  0, dy = -1, dz =  0, n = { 0,-1, 0}, v = { {-0.5,-0.5,-0.5}, {0.5,-0.5,-0.5}, {0.5,-0.5,0.5}, {-0.5,-0.5,0.5} } },
    { dx =  0, dy =  0, dz =  1, n = { 0, 0, 1}, v = { {-0.5,-0.5,0.5}, {0.5,-0.5,0.5}, {0.5,0.5,0.5}, {-0.5,0.5,0.5} } },
    { dx =  0, dy =  0, dz = -1, n = { 0, 0,-1}, v = { {0.5,-0.5,-0.5}, {-0.5,-0.5,-0.5}, {-0.5,0.5,-0.5}, {0.5,0.5,-0.5} } },
}

-- Build Defold buffer with Face Culling and apply to mesh_url
function M.rebuild_mesh(mesh_url, grid, is_blueprint, helmet_col)
    local active = is_blueprint and M.create_runtime_grid(grid, helmet_col) or grid

    -- Count exposed faces first
    local face_count = 0
    for k, _ in pairs(active) do
        local x, y, z = presets.decode(k)
        for f = 1, 6 do
            local fd = FACES[f]
            local nk = presets.key(x + fd.dx, y + fd.dy, z + fd.dz)
            if not active[nk] then
                face_count = face_count + 1
            end
        end
    end

    if face_count == 0 then face_count = 1 end
    local vcount = face_count * 6
    local buf = buffer.create(vcount, {
        { name = hash("position"),  type = buffer.VALUE_TYPE_FLOAT32, count = 3 },
        { name = hash("normal"),    type = buffer.VALUE_TYPE_FLOAT32, count = 3 },
        { name = hash("texcoord0"), type = buffer.VALUE_TYPE_FLOAT32, count = 2 },
    })

    local pos = buffer.get_stream(buf, hash("position"))
    local nrm = buffer.get_stream(buf, hash("normal"))
    local uv  = buffer.get_stream(buf, hash("texcoord0"))

    local vi = 0
    for k, cell in pairs(active) do
        local x, y, z = presets.decode(k)
        local cx, cy, cz = M.cell_to_local(x, y, z)
        for f = 1, 6 do
            local fd = FACES[f]
            local nk = presets.key(x + fd.dx, y + fd.dy, z + fd.dz)
            if not active[nk] then
                local c = fd.top and (cell.top_col or cell.col) or cell.col
                local r = fd.top and (cell.top_row or cell.row) or cell.row
                local u0 = (c + 0.5) / 16.0
                -- OpenGL texture V=1 is top of PNG (row 0)
                local v0 = 1.0 - (r + 0.5) / 16.0
                local fv = fd.v
                local fn = fd.n
                -- Tri 1: 1,2,3 and Tri 2: 1,3,4
                local order = { 1, 2, 3, 1, 3, 4 }
                for t = 1, 6 do
                    local pt = fv[order[t]]
                    local p3 = vi * 3
                    local p2 = vi * 2
                    pos[p3 + 1] = cx + pt[1] * VS
                    pos[p3 + 2] = cy + pt[2] * VS
                    pos[p3 + 3] = cz + pt[3] * VS
                    nrm[p3 + 1] = fn[1]
                    nrm[p3 + 2] = fn[2]
                    nrm[p3 + 3] = fn[3]
                    uv[p2 + 1]  = u0
                    uv[p2 + 2]  = v0
                    vi = vi + 1
                end
            end
        end
    end

    if mesh_url then
        local res = go.get(mesh_url, "vertices")
        resource.set_buffer(res, buf)
    end
    return buf, active
end

-- Break voxels in local hit radius; returns count broken + whether TNT detonated
function M.apply_damage_at(kart, local_pos, radius, dmg, on_shard_broken)
    local broken = 0
    local tnt_triggered = false
    local to_remove = {}
    local r2 = radius * radius

    for k, cell in pairs(kart.grid) do
        if not cell.is_core then
            local x, y, z = presets.decode(k)
            local cx, cy, cz = M.cell_to_local(x, y, z)
            local dx = cx - local_pos.x
            local dy = cy - local_pos.y
            local dz = cz - local_pos.z
            local d2 = dx * dx + dy * dy + dz * dz
            if d2 <= r2 then
                local mat = blocks_db.get(cell.mat)
                local mult = (mat and mat.blast_resist) or 1.0
                cell.hp = cell.hp - dmg * mult
                if cell.hp <= 0 then
                    to_remove[#to_remove + 1] = { k = k, cx = cx, cy = cy, cz = cz, cell = cell }
                    if cell.mat == "tnt" then tnt_triggered = true end
                end
            end
        end
    end

    for i = 1, #to_remove do
        local item = to_remove[i]
        kart.grid[item.k] = nil
        broken = broken + 1
        if on_shard_broken then
            on_shard_broken(item.cx, item.cy, item.cz, item.cell)
        end
    end

    -- If TNT exploded, also pop adjacent own blocks
    if tnt_triggered then
        local extra = {}
        for k, cell in pairs(kart.grid) do
            if not cell.is_core then
                local x, y, z = presets.decode(k)
                local cx, cy, cz = M.cell_to_local(x, y, z)
                local dx, dy, dz = cx - local_pos.x, cy - local_pos.y, cz - local_pos.z
                if (dx * dx + dy * dy + dz * dz) <= (radius + 0.6) * (radius + 0.6) then
                    extra[#extra + 1] = { k = k, cx = cx, cy = cy, cz = cz, cell = cell }
                end
            end
        end
        for i = 1, #extra do
            if i <= 4 then
                local item = extra[i]
                kart.grid[item.k] = nil
                broken = broken + 1
                if on_shard_broken then
                    on_shard_broken(item.cx, item.cy, item.cz, item.cell)
                end
            end
        end
    end

    if broken > 0 then
        M.rebuild_mesh(kart.mesh_url, kart.grid, false)
        kart.stats = M.compute_stats(kart.grid, kart.engine_tier, kart.wheel_id, true)
    end
    return broken, tnt_triggered
end

-- Burn 1 flammable (wood) voxel when driving on lava
function M.burn_one_wood(kart, on_shard_broken)
    for k, cell in pairs(kart.grid) do
        if not cell.is_core and cell.mat == "wood" then
            local x, y, z = presets.decode(k)
            local cx, cy, cz = M.cell_to_local(x, y, z)
            kart.grid[k] = nil
            if on_shard_broken then on_shard_broken(cx, cy, cz, cell) end
            M.rebuild_mesh(kart.mesh_url, kart.grid, false)
            kart.stats = M.compute_stats(kart.grid, kart.engine_tier, kart.wheel_id, true)
            return true
        end
    end
    return false
end

-- Restore all lost voxels from kart's blueprint (pit arch / green repair kit)
function M.restore_from_blueprint(kart)
    local restored = 0
    for k, mat_id in pairs(kart.blueprint or {}) do
        if not kart.grid[k] then
            local mat = blocks_db.get(mat_id)
            if mat then
                kart.grid[k] = {
                    is_core = false,
                    mat = mat_id,
                    col = mat.col, row = mat.row,
                    top_col = mat.top_col or mat.col, top_row = mat.top_row or mat.row,
                    hp = mat.hp, max_hp = mat.hp,
                }
                restored = restored + 1
            end
        else
            kart.grid[k].hp = kart.grid[k].max_hp
        end
    end
    if restored > 0 then
        M.rebuild_mesh(kart.mesh_url, kart.grid, false)
        kart.stats = M.compute_stats(kart.grid, kart.engine_tier, kart.wheel_id, true)
    end
    return restored
end

return M
