-- Centralized object pools: 150 voxel shards/loot blocks, 24 projectiles, 30 decals, 8 race karts + garage kart.
local config = require("data.config")
local fx = require("modules.fx")

local M = {}

local HIDDEN_POS = vmath.vector3(0, -500, 0)
local ZERO_VEC   = vmath.vector3(0, 0, 0)
local ONE_SCALE  = vmath.vector3(1, 1, 1)

local shards = {}
local sparks = {}
local SPARK_COUNT = 120
local next_spark = 1
local spark_scale = vmath.vector3(1, 1, 1)
local rings = {}
local ghosts = {}
local blasts = {}
local next_blast = 1
local blast_scale = vmath.vector3(1, 1, 1)
local projectiles = {}
local decals = {}
local kart_slots = {}

local next_shard = 1
local next_proj = 1
local next_decal = 1

local MAT_CELLS = {
    wood     = { 0, 1 },
    stone    = { 2, 1 },
    obsidian = { 4, 1 },
    slime    = { 6, 1 },
    tnt      = { 8, 1 },
    ice      = { 10, 1 },
    redstone = { 4, 14 },
}

local KART_PARTS = { "wheel_fl", "wheel_fr", "wheel_rl", "wheel_rr", "shadow", "drill", "flame", "shield", "fx_rl", "fx_rr", "fx_tail" }
-- Parts shown on demand only (gadget / boost / tier-3 drift); hidden whenever a kart is (re)enabled
local ON_DEMAND = { drill = true, flame = true, shield = true }

-- Enable/disable a kart and all of its child part objects (children are separate game objects).
function M.set_kart_enabled(slot, enabled)
    local m = enabled and "enable" or "disable"
    msg.post(slot.id, m)
    for name, pid in pairs(slot.parts) do
        msg.post(pid, (ON_DEMAND[name] and "disable") or m)
    end
    slot.fx_flame, slot.fx_shield = false, false
    if not enabled then fx.kart_stop_all(slot) end
end

-- On-demand part visibility with change tracking (no message spam every frame)
function M.set_kart_part(slot, name, on)
    local key = "fx_" .. name
    if slot[key] == on then return end
    slot[key] = on
    msg.post(slot.parts[name], on and "enable" or "disable")
end

function M.init()
    -- 1. 8 race kart slots + 1 garage kart (slots 1..9 using kart_0..kart_8 collections).
    -- Each kart is a collection: root (voxel mesh) + child GOs for wheels / shadow / drill.
    for i = 1, 9 do
        local fid = "/factories#kart_" .. (i - 1)
        local ids = collectionfactory.create(fid, HIDDEN_POS)
        local root = ids[hash("/root")]
        local part = {}
        local part_ids = {}
        for _, name in ipairs(KART_PARTS) do
            part[name] = ids[hash("/" .. name)]
            part_ids[#part_ids + 1] = part[name]
        end
        local slot = {
            index = i,
            id = root,
            part_ids = part_ids,
            parts = part,
            flame_url = msg.url(nil, part.flame, "model"),
            shield_url = msg.url(nil, part.shield, "model"),
            mesh_url = msg.url(nil, root, "mesh"),
            shadow_url = part.shadow,
            drill_url = part.drill,
            drill_id = part.drill,
            wheel_urls = {
                fl = part.wheel_fl,
                fr = part.wheel_fr,
                rl = part.wheel_rl,
                rr = part.wheel_rr,
            },
            active = false,
            -- particle loops (modules/fx.lua): drift smoke / tier sparks / surface dust, boost trail
            fx_urls = { boost = msg.url(nil, part.fx_tail, "boost") },
            fx_state = {},
        }
        for _, key in ipairs(fx.WHEEL_FX) do
            slot.fx_urls[key] = { msg.url(nil, part.fx_rl, key), msg.url(nil, part.fx_rr, key) }
        end
        M.set_kart_enabled(slot, false)
        kart_slots[i] = slot
    end

    fx.init()

    -- 2. 150 voxel shards / magnetizable loot mini-blocks
    for i = 1, 150 do
        local id = factory.create("/factories#shard", HIDDEN_POS)
        msg.post(id, "disable")
        shards[i] = {
            id = id,
            mesh_url = msg.url(nil, id, "mesh"),
            active = false,
            pos = vmath.vector3(HIDDEN_POS),
            vel = vmath.vector3(ZERO_VEC),
            rot = 0,
            ttl = 0,
            is_loot = false,
            loot_mat = nil,
        }
    end

    -- 2b. Emissive drift sparks / turbo embers
    for i = 1, SPARK_COUNT do
        local id = factory.create("/factories#spark", HIDDEN_POS)
        msg.post(id, "disable")
        sparks[i] = {
            id = id,
            url = msg.url(nil, id, "mesh"),
            active = false,
            pos = vmath.vector3(HIDDEN_POS),
            vel = vmath.vector3(ZERO_VEC),
            col = vmath.vector4(1, 1, 1, 1),
            ttl = 0, life = 1, size = 1,
        }
    end

    -- 2b'. Explosion balls
    for i = 1, 6 do
        local id = factory.create("/factories#blast", HIDDEN_POS)
        msg.post(id, "disable")
        blasts[i] = { id = id, url = msg.url(nil, id, "mesh"), active = false, t = 0, dur = 0.3, rad = 1,
            col = vmath.vector4(1, 1, 1, 1) }
    end

    -- 2b''. Garage placement ghosts (main + Mirror-X pair)
    for i = 1, 2 do
        local id = factory.create("/factories#ghost", HIDDEN_POS)
        msg.post(id, "disable")
        ghosts[i] = { id = id, url = msg.url(nil, id, "mesh"), on = false }
    end

    -- 2c. Meteor impact warning rings
    for i = 1, 4 do
        local id = factory.create("/factories#warn_ring", HIDDEN_POS)
        msg.post(id, "disable")
        rings[i] = { id = id, url = msg.url(nil, id, "mesh"), on = false }
    end

    -- 3. 24 projectiles / gadget visuals
    for i = 1, 24 do
        local id = factory.create("/factories#projectile", HIDDEN_POS)
        msg.post(id, "disable")
        projectiles[i] = {
            id = id,
            torpedo_url = msg.url(nil, id, "torpedo"),
            meteor_url = msg.url(nil, id, "meteor"),
            piston_url = msg.url(nil, id, "piston"),
            active = false,
            kind = nil,
            pos = vmath.vector3(HIDDEN_POS),
            vel = vmath.vector3(ZERO_VEC),
            yaw = 0,
            ttl = 0,
            owner = nil,
            target = nil,
            warn_timer = 0,
            power = 1.0,
        }
    end

    -- 4. 30 crater / lava decals
    for i = 1, 30 do
        local id = factory.create("/factories#decal", HIDDEN_POS)
        msg.post(id, "disable")
        decals[i] = {
            id = id,
            crater_url = msg.url(nil, id, "crater"),
            lava_url = msg.url(nil, id, "lava"),
            active = false,
            kind = nil,
            pos = vmath.vector3(HIDDEN_POS),
            ttl = 0,
            radius = 2.4,
            owner = nil,
        }
    end
end

function M.get_kart_slot(idx)
    return kart_slots[idx]
end

function M.hide_all_karts()
    for i = 1, #kart_slots do
        local s = kart_slots[i]
        s.active = false
        go.set_position(HIDDEN_POS, s.id)
        M.set_kart_enabled(s, false)
    end
end

function M.clear_race_pools()
    for i = 1, #shards do
        shards[i].active = false
        msg.post(shards[i].id, "disable")
    end
    for i = 1, #projectiles do
        projectiles[i].active = false
        msg.post(projectiles[i].id, "disable")
    end
    for i = 1, #decals do
        decals[i].active = false
        msg.post(decals[i].id, "disable")
    end
    for i = 1, #sparks do
        sparks[i].active = false
        msg.post(sparks[i].id, "disable")
    end
    for i = 1, #rings do
        rings[i].on = false
        msg.post(rings[i].id, "disable")
    end
    for i = 1, #blasts do
        blasts[i].active = false
        msg.post(blasts[i].id, "disable")
    end
end

function M.get_rings() return rings end

-- Garage ghost voxel i (1 = target cell, 2 = Mirror-X pair); pos = local kart space (kart at origin)
function M.set_ghost(i, show, pos, tint)
    local g = ghosts[i]
    if not g then return end
    if show ~= g.on then
        g.on = show
        msg.post(g.id, show and "enable" or "disable")
    end
    if show then
        go.set_position(pos, g.id)
        go.set(g.url, "tint", tint)
    end
end

-- Expanding, fading voxel explosion ball (radius grows to `rad` over `dur`)
function M.spawn_blast(x, y, z, rad, r, g, b, dur)
    local bl = blasts[next_blast]
    next_blast = (next_blast % #blasts) + 1
    if not bl.active then msg.post(bl.id, "enable") end
    bl.active = true
    bl.t = 0
    bl.dur = dur or 0.32
    bl.rad = rad or 3
    bl.col.x, bl.col.y, bl.col.z, bl.col.w = r or 1.6, g or 0.9, b or 0.35, 1
    go.set_position(vmath.vector3(x, y + 0.8, z), bl.id)
    blast_scale.x, blast_scale.y, blast_scale.z = 0.3, 0.3, 0.3
    go.set_scale(blast_scale, bl.id)
end

function M.update_blasts(dt)
    for i = 1, #blasts do
        local bl = blasts[i]
        if bl.active then
            bl.t = bl.t + dt
            local k = bl.t / bl.dur
            if k >= 1 then
                bl.active = false
                msg.post(bl.id, "disable")
            else
                local s = bl.rad * (0.25 + 0.75 * (1 - (1 - k) * (1 - k)))
                blast_scale.x, blast_scale.y, blast_scale.z = s, s * 0.8, s
                go.set_scale(blast_scale, bl.id)
                bl.col.w = (1 - k) * (1 - k)
                go.set(bl.url, "tint", bl.col)
            end
        end
    end
end

-- Emissive spark: colour (r,g,b) fades out over ttl, shrinks, falls with light gravity
function M.spawn_spark(x, y, z, vx, vy, vz, r, g, b, ttl, size)
    local s = sparks[next_spark]
    next_spark = (next_spark % #sparks) + 1
    if not s.active then msg.post(s.id, "enable") end
    s.active = true
    s.pos.x, s.pos.y, s.pos.z = x, y, z
    s.vel.x, s.vel.y, s.vel.z = vx, vy, vz
    s.col.x, s.col.y, s.col.z, s.col.w = r, g, b, 1
    s.ttl = ttl or 0.35
    s.life = s.ttl
    s.size = size or 1
    go.set_position(s.pos, s.id)
    return s
end

function M.update_sparks(dt)
    for i = 1, #sparks do
        local s = sparks[i]
        if s.active then
            s.ttl = s.ttl - dt
            if s.ttl <= 0 then
                s.active = false
                msg.post(s.id, "disable")
            else
                s.vel.y = s.vel.y - 9.0 * dt
                s.pos.x = s.pos.x + s.vel.x * dt
                s.pos.y = s.pos.y + s.vel.y * dt
                s.pos.z = s.pos.z + s.vel.z * dt
                local k = s.ttl / s.life
                s.col.w = k
                local sc = s.size * (0.35 + 0.65 * k)
                spark_scale.x, spark_scale.y, spark_scale.z = sc, sc, sc
                go.set_position(s.pos, s.id)
                go.set_scale(spark_scale, s.id)
                go.set(s.url, "tint", s.col)
            end
        end
    end
end

function M.spawn_shard(wx, wy, wz, col, row, is_loot, loot_mat)
    local s = shards[next_shard]
    next_shard = (next_shard % #shards) + 1
    s.active = true
    s.is_loot = is_loot and true or false
    s.loot_mat = loot_mat
    s.pos.x, s.pos.y, s.pos.z = wx, wy + 0.3, wz
    local ang = math.random() * math.pi * 2
    local spd = is_loot and (4.0 + math.random() * 4.0) or (6.0 + math.random() * 10.0)
    s.vel.x = math.cos(ang) * spd
    s.vel.y = 6.0 + math.random() * 7.0
    s.vel.z = math.sin(ang) * spd
    s.rot = math.random() * 6.28
    s.ttl = is_loot and 12.0 or 1.35

    msg.post(s.id, "enable")
    go.set_position(s.pos, s.id)
    local sc = is_loot and 1.35 or 0.9
    go.set_scale(vmath.vector3(sc, sc, sc), s.id)
    if loot_mat and MAT_CELLS[loot_mat] then
        local mc = MAT_CELLS[loot_mat]
        -- Tint subtly to help distinguish loot shards
        local tints = {
            wood = vmath.vector4(0.85, 0.58, 0.32, 1),
            stone = vmath.vector4(0.68, 0.72, 0.78, 1),
            slime = vmath.vector4(0.40, 0.95, 0.35, 1),
            obsidian = vmath.vector4(0.45, 0.30, 0.65, 1),
            tnt = vmath.vector4(0.95, 0.25, 0.25, 1),
            ice = vmath.vector4(0.40, 0.90, 1.00, 1),
            redstone = vmath.vector4(1.00, 0.25, 0.30, 1),
        }
        go.set(s.mesh_url, "tint", tints[loot_mat] or vmath.vector4(1, 1, 1, 1))
    else
        go.set(s.mesh_url, "tint", vmath.vector4(1, 0.92, 0.78, 1))
    end
    return s
end

function M.spawn_projectile(kind, pos, yaw, owner, target, power)
    local p = projectiles[next_proj]
    next_proj = (next_proj % #projectiles) + 1
    p.active = true
    p.kind = kind
    p.pos.x, p.pos.y, p.pos.z = pos.x, pos.y, pos.z
    p.yaw = yaw or 0
    p.owner = owner
    p.target = target
    p.target_only = nil -- QA torpedo: collides with its target only
    p.power = power or 1.0
    p.warn_timer = 0
    p.ttl = (kind == "piston") and 0.45 or 5.0

    msg.post(p.id, "enable")
    msg.post(p.torpedo_url, kind == "torpedo" and "enable" or "disable")
    msg.post(p.meteor_url, kind == "meteor" and "enable" or "disable")
    msg.post(p.piston_url, kind == "piston" and "enable" or "disable")
    go.set_position(p.pos, p.id)
    go.set_scale(ONE_SCALE, p.id)
    return p
end

function M.spawn_decal(kind, pos, ttl, radius, owner)
    local d = decals[next_decal]
    next_decal = (next_decal % #decals) + 1
    d.active = true
    d.kind = kind
    d.pos.x, d.pos.y, d.pos.z = pos.x, pos.y + 0.05, pos.z
    d.ttl = ttl or 10.0
    d.radius = radius or 2.4
    d.owner = owner
    msg.post(d.id, "enable")
    msg.post(d.crater_url, kind == "crater" and "enable" or "disable")
    msg.post(d.lava_url, kind == "lava" and "enable" or "disable")
    go.set_position(d.pos, d.id)
    return d
end

function M.get_shards() return shards end
function M.get_projectiles() return projectiles end
function M.get_decals() return decals end

function M.update_shards(dt, player_kart, on_loot)
    for i = 1, #shards do
        local s = shards[i]
        if s.active then
            s.ttl = s.ttl - dt
            if s.ttl <= 0 then
                s.active = false
                msg.post(s.id, "disable")
            else
                if s.is_loot and player_kart and not player_kart.eliminated then
                    local dx = player_kart.pos.x - s.pos.x
                    local dy = (player_kart.pos.y + 0.6) - s.pos.y
                    local dz = player_kart.pos.z - s.pos.z
                    local d2 = dx * dx + dy * dy + dz * dz
                    if d2 < 2.5 then
                        s.active = false
                        msg.post(s.id, "disable")
                        if on_loot then on_loot(s.loot_mat or "wood") end
                    elseif d2 < 85.0 then
                        -- Magnetize toward player kart!
                        local dist = math.sqrt(math.max(0.01, d2))
                        s.pos.x = s.pos.x + (dx / dist) * 28.0 * dt
                        s.pos.y = s.pos.y + (dy / dist) * 28.0 * dt
                        s.pos.z = s.pos.z + (dz / dist) * 28.0 * dt
                    else
                        s.vel.y = s.vel.y - config.GRAVITY * 0.7 * dt
                        s.pos.x = s.pos.x + s.vel.x * dt
                        s.pos.y = math.max(0.25, s.pos.y + s.vel.y * dt)
                        s.pos.z = s.pos.z + s.vel.z * dt
                        if s.pos.y <= 0.26 then
                            s.vel.x = s.vel.x * 0.85
                            s.vel.z = s.vel.z * 0.85
                            s.vel.y = 0
                        end
                    end
                else
                    s.vel.y = s.vel.y - config.GRAVITY * dt
                    s.pos.x = s.pos.x + s.vel.x * dt
                    s.pos.y = s.pos.y + s.vel.y * dt
                    s.pos.z = s.pos.z + s.vel.z * dt
                end
                s.rot = s.rot + dt * 7.0
                go.set_position(s.pos, s.id)
                go.set_rotation(vmath.quat_rotation_y(s.rot) * vmath.quat_rotation_x(s.rot * 0.7), s.id)
            end
        end
    end
end

return M
