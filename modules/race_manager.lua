-- Race orchestrator: 3 modes (Cup 8 karts, Voxel Derby 6 karts, Boss Duel 1v1), checkpoints, track evolution, looting.
local config = require("data.config")
local tracks_db = require("data.tracks_db")
local presets = require("data.karts_presets")
local blocks_db = require("data.blocks_db")
local voxel_mesh = require("modules.voxel_mesh")
local kart_raycast = require("modules.kart_raycast")
local kart_combat = require("modules.kart_combat")
local weapon_system = require("modules.weapon_system")
local ai_controller = require("modules.ai_controller")
local pool_manager = require("modules.pool_manager")
local camera_rig = require("modules.camera_rig")
local input_adapter = require("modules.input_adapter")
local progress = require("modules.progress")
local audio = require("modules.audio")
local poki = require("modules.poki")
local harness = require("modules.harness")
local analytics = require("modules.analytics")
local fx = require("modules.fx")
local weapons_db = require("data.weapons_db")

local M = {}

local karts = {}
local player_kart = nil
local boss_kart = nil
local track_objects = {}
local item_boxes = {}
local destructibles = {}
local bridges = {}
local derby_tiles = {}
local solid_props = {}    -- go id -> destructible / bridge / tile entry (QA ghost-hit check)
local ghost_reported = {}
local frame_no = 0        -- rendered frames (see M.on_frame)
local arrows = {}         -- shortcut marker arrows { id, x, y, z, entry, phase }
local broken_bridges = {} -- collapsed bridge entries (AI eases off before the ravine)
local loot_props = {}     -- roadside crates / ore veins { id, x, y, z, kind, active, timer }

-- Roadside loot (T3.1): any kart driving into a crate / ore vein bursts it into magnetic
-- mini-blocks (collected by the player); it regrows after LOOT_RESPAWN seconds.
local LOOT_RESPAWN = 25.0
local LOOT_MATS = {
    loot_crate = { "wood", "wood", "stone", "slime", "tnt" },
    ore_vein = { "obsidian", "ice", "redstone", "stone" },
}
local active_event = nil

local state = {
    active = false,
    paused = false,
    finished = false,
    countdown = 3.0,
    countdown_step = 3,
    race_time = 0,
    looted_blocks = {},
    coins_earned = 0,
    banner_key = nil,
    banner_timer = 0,
    gameplay_started = false,
}

local events_scratch = {}
local autopilot_in = {}
local GRID_ROW_GAP = 7.0
local STUCK_TIME = 3.0        -- s at near-zero speed (bots, autopilot, or player holding throttle)
local NO_PROGRESS_TIME = 25.0 -- s without reaching the next checkpoint (bots / autopilot)

local BOT_CONFIGS = {
    { role = "speedster", preset = "speedster", helmet = 10, wheel = "slicks",  tier = 1, offset = -2.8 },
    { role = "rammer",    preset = "tank",      helmet = 11, wheel = "offroad", tier = 1, offset =  2.8 },
    { role = "sniper",    preset = "sniper",    helmet = 12, wheel = "slicks",  tier = 2, offset = -1.2 },
    { role = "speedster", preset = "drifter",   helmet = 13, wheel = "spiked",  tier = 2, offset =  1.2 },
    { role = "rammer",    preset = "tank",      helmet = 14, wheel = "offroad", tier = 2, offset = -3.4 },
    { role = "sniper",    preset = "sniper",    helmet = 15, wheel = "slicks",  tier = 1, offset =  3.4 },
    { role = "speedster", preset = "speedster", helmet = 10, wheel = "slicks",  tier = 1, offset =  0.0 },
}
-- Per-bot pace bias on top of the career skill curve, so the pack spreads out a little
local BOT_BIAS = { 0.015, -0.012, 0.004, 0.02, -0.02, -0.006, 0.01 }
local INTRO_PACE = 0.8          -- onboarding race: every bot runs at 80% top speed
local SKILL_RACES = 12          -- career races until bots reach full skill
-- Catch-up band (meters of track between a bot and the player)
local BAND_AHEAD, BAND_AHEAD_SPAN, BAND_AHEAD_CUT = 25.0, 150.0, 0.08
local BAND_BEHIND, BAND_BEHIND_SPAN, BAND_BEHIND_ADD = 35.0, 150.0, 0.07
-- Slipstream: tuck in 3..14 m behind a rival for SLIP_CHARGE s -> short turbo
local SLIP_MIN, SLIP_MAX, SLIP_LAT, SLIP_CHARGE, SLIP_CD = 3.0, 14.0, 2.2, 0.9, 2.0
local ROCKET_WINDOW = 0.9       -- s before GO: throttle (or drift tap) pressed here = rocket start
local WRONG_WAY_TIME = 1.2
local OUTRO_TIME = 2.4          -- s the race keeps running after the player crossed the line
local OUTRO_TIME_OUT = 1.4      -- shorter outro when the player was knocked out of the derby

-- Meter-based race progress: cumulative checkpoint distances along the lap
local track_m = nil

local function build_track_metrics(cps)
    local n = #cps
    if n < 2 then return nil end
    local cum, seg, acc = {}, {}, 0
    for i = 1, n do
        local a, b = cps[i], cps[(i % n) + 1]
        local dx, dz = b.x - a.x, b.z - a.z
        local len = math.max(0.001, math.sqrt(dx * dx + dz * dz))
        cum[i] = acc
        seg[i] = { len = len, dx = dx / len, dz = dz / len }
        acc = acc + len
    end
    return { cum = cum, seg = seg, total = acc }
end

-- Distance driven since the start line: whole laps + checkpoints passed + projection on the
-- current segment (clamped, so a missed checkpoint never counts as progress)
local function kart_progress(k, cps)
    local c = k.cp_idx
    local a, sg = cps[c], track_m.seg[c]
    local along = (k.pos.x - a.x) * sg.dx + (k.pos.z - a.z) * sg.dz
    if along < -60 then along = -60 elseif along > sg.len then along = sg.len end
    return (k.lap - 1) * track_m.total + track_m.cum[c] + along
end

local function fmt_time(t)
    t = math.max(0, t or 0)
    local m = math.floor(t / 60)
    return string.format("%d:%05.2f", m, t - m * 60)
end
M.fmt_time = fmt_time

local function cleanup_track()
    for i = 1, #track_objects do
        if track_objects[i] then go.delete(track_objects[i]) end
    end
    track_objects = {}
    item_boxes = {}
    destructibles = {}
    bridges = {}
    derby_tiles = {}
    solid_props = {}
    ghost_reported = {}
    arrows = {}
    broken_bridges = {}
    loot_props = {}
    fx.stop_weather()
    weapon_system.reset()
    pool_manager.clear_race_pools()
    pool_manager.hide_all_karts()
end

local function spawn_track_prop(factory_name, pos, yaw, scale, pitch)
    local rot = yaw and vmath.quat_rotation_y(yaw) or vmath.quat()
    if pitch and pitch ~= 0 then rot = rot * vmath.quat_rotation_x(pitch) end
    local id = factory.create("/factories#" .. factory_name, pos, rot, nil, scale)
    track_objects[#track_objects + 1] = id
    return id
end

-- Solid track props (destructible walls, bridges, derby tiles) carry "mesh" + "col".
-- Disabling the collision object explicitly guarantees raycasts stop hitting a broken prop
-- from the next physics step, independent of how the game object itself is toggled.
local function set_prop_solid(id, solid)
    local e = solid_props[id]
    if e and not solid then e.broken_frame = frame_no end
    local m = solid and "enable" or "disable"
    msg.post(msg.url(nil, id, "col"), m)
    msg.post(msg.url(nil, id, "mesh"), m)
end

local function burst_at(x, y, z, count, col, row, spread)
    for _ = 1, count do
        pool_manager.spawn_shard(x + (math.random() - 0.5) * spread, y, z + (math.random() - 0.5) * spread, col, row, false)
    end
end

-- QA: a raycast that still hits a prop after it was broken means its collider stayed active
-- Called once per rendered frame (before fast-forward substeps): disable messages are only
-- processed at the end of a frame, so a hit in the same frame as the break is legitimate.
function M.on_frame()
    frame_no = frame_no + 1
end

local function check_ghost_hit(id, k, what)
    local e = id and solid_props[id]
    if e and (e.broken or e.active == false) and not ghost_reported[id]
        and frame_no > (e.broken_frame or 0) + 1 then
        ghost_reported[id] = true
        harness.beacon("ghost_hit", { prop = what, kind = e.kind or "", player = k.is_player })
    end
end

local function collapse_bridge(br)
    if br.broken then return end
    br.broken = true
    broken_bridges[#broken_bridges + 1] = br
    set_prop_solid(br.id, false)
    local ice = (br.kind == "bridge_ice")
    burst_at(br.x, br.y + 0.4, br.z, 18, ice and 10 or 8, ice and 1 or 2, 9.0)
    local sy, cy = math.sin(br.yaw or 0), math.cos(br.yaw or 0)
    for _, along in ipairs({ -9, 0, 9 }) do
        fx.burst("debris", br.x + sy * along, br.y + 0.6, br.z + cy * along)
    end
    audio.play("crate_break", 0.9)
    harness.beacon("prop_broken", { prop = "bridge", kind = br.kind })
end

local function drop_derby_tile(t)
    if not t.active then return end
    t.active = false
    t.warn = nil
    set_prop_solid(t.id, false)
    burst_at(t.x, t.y + 0.2, t.z, 10, 5, 3, 7.0)
    fx.burst("debris", t.x, t.y + 0.4, t.z)
    harness.beacon("prop_broken", { prop = "tile" })
end

-- Voxel Derby arena shrink: from DERBY_SHRINK_START the outermost live tile blinks red for
-- DERBY_WARN seconds and collapses; the interval shrinks so every derby ends in ~2 minutes.
local DERBY_SHRINK_START = 20.0
local DERBY_WARN = 1.5
local TINT_WHITE = vmath.vector4(1, 1, 1, 1)
local TINT_WARN = vmath.vector4(2.2, 0.55, 0.45, 1)

local function update_derby_shrink(dt)
    state.derby_time = (state.derby_time or 0) + dt
    if state.derby_time < DERBY_SHRINK_START then return end
    -- blink & collapse warned tiles
    local live = 0
    for _, t in ipairs(derby_tiles) do
        if t.active then
            live = live + 1
            if t.warn then
                t.warn = t.warn - dt
                local on = (math.floor(t.warn * 8) % 2) == 0
                go.set(msg.url(nil, t.id, "mesh"), "tint", on and TINT_WARN or TINT_WHITE)
                if t.warn <= 0 then
                    drop_derby_tile(t)
                    live = live - 1
                    audio.play("crate_break", 0.6)
                end
            end
        end
    end
    state.shrink_timer = (state.shrink_timer or 0) - dt
    if state.shrink_timer > 0 or live <= 0 then return end
    local elapsed = state.derby_time - DERBY_SHRINK_START
    state.shrink_timer = math.max(2.5, 5.0 - elapsed * 0.04)
    -- pick the outermost live tile that is not already warned (the last one goes too: sudden death)
    local best, best_d = nil, -1
    for _, t in ipairs(derby_tiles) do
        if t.active and not t.warn then
            local d = t.x * t.x + t.z * t.z + math.random() * 0.5
            if d > best_d then best, best_d = t, d end
        end
    end
    if best then
        best.warn = DERBY_WARN
        if live <= 2 then state.banner_key = "derby_sudden"; state.banner_timer = 1.2 end
    end
end

local function spawn_kart(slot_idx, opts)
    local slot = pool_manager.get_kart_slot(slot_idx)
    slot.active = true
    pool_manager.set_kart_enabled(slot, true)
    go.set_scale(vmath.vector3(1, 1, 1), slot.id)

    local grid = voxel_mesh.create_runtime_grid(opts.blueprint, opts.helmet_col)
    voxel_mesh.rebuild_mesh(slot.mesh_url, grid, false)

    local k = kart_raycast.new_kart_state({
        id = slot_idx,
        slot = slot_idx,
        is_player = opts.is_player,
        ai_role = opts.ai_role,
        ai_offset = opts.ai_offset,
        go_id = slot.id,
        mesh_url = slot.mesh_url,
        shadow_url = slot.shadow_url,
        wheel_urls = slot.wheel_urls,
        drill_url = slot.drill_url,
        x = opts.x, y = opts.y, z = opts.z,
        yaw = opts.yaw,
        grid = grid,
        blueprint = opts.blueprint,
        engine_tier = opts.engine_tier,
        wheel_id = opts.wheel_id,
    })
    go.set_position(k.pos, slot.id)
    go.set_rotation(vmath.quat_rotation_y(k.yaw), slot.id)
    go.set(slot.mesh_url, "tint", vmath.vector4(1, 1, 1, 1))
    k.slot_ref = slot
    k.spark_acc = 0
    k.last_drift_tier = 0
    return k
end

-- ---------------------------------------------------------------------------------------------
-- Drive FX (T2.2): drift sparks per tier, exhaust flame on boost, tier-3 fire shield
-- ---------------------------------------------------------------------------------------------
local TIER_RGB = {
    [0] = { 0.92, 0.88, 0.80 }, -- tyre dust
    [1] = { 0.22, 0.74, 0.98 }, -- blue
    [2] = { 1.00, 0.56, 0.05 }, -- orange
    [3] = { 0.78, 0.28, 1.00 }, -- purple
}
local FLAME_BASE = { 1.0, 0.62, 0.15 }
local FX_RANGE2 = 70 * 70
-- Surface -> wheel dust emitter (sand cloud, snow spray, lava soot)
local DUST_FX = { sand = "dust_sand", ice = "dust_ice", lava = "dust_lava" }
local flame_tint = vmath.vector4(1, 1, 1, 1)
local flame_scale = vmath.vector3(1, 1, 1)
local shield_tint = vmath.vector4(1, 1, 1, 0.5)
local shield_scale = vmath.vector3(1, 1, 1)

local function emit_wheel_sparks(k, count, rgb, speed_mul, size)
    local sy, cy = math.sin(k.visual_yaw or k.yaw), math.cos(k.visual_yaw or k.yaw)
    for n = 1, count do
        local side = ((k.spark_side or 0) % 2 == 0) and -1.05 or 1.05
        k.spark_side = (k.spark_side or 0) + 1
        local lx, lz = side, -1.45
        local wx = k.pos.x + lx * cy + lz * sy
        local wz = k.pos.z - lx * sy + lz * cy
        local back = 3.0 + math.random() * 5.0 * speed_mul
        local lat = (math.random() - 0.5) * 4.0
        pool_manager.spawn_spark(wx, k.pos.y + 0.12, wz,
            -sy * back + cy * lat, 1.5 + math.random() * 3.5, -cy * back - sy * lat,
            rgb[1], rgb[2], rgb[3], 0.22 + math.random() * 0.22, size)
    end
end

local function update_kart_fx(k, dt)
    local slot = k.slot_ref
    if not slot or k.eliminated then return end
    local near = true
    if player_kart and k ~= player_kart then
        local dx, dz = k.pos.x - player_kart.pos.x, k.pos.z - player_kart.pos.z
        near = (dx * dx + dz * dz) < FX_RANGE2
    end

    pool_manager.set_kart_part(slot, "drill", k.drill_timer > 0)

    -- Exhaust flame: any boost (drift turbo, pads, tricks, drill); colour = turbo tier
    local boosting = (k.boost_timer > 0 or k.drill_timer > 0) and k.respawn_timer <= 0
    pool_manager.set_kart_part(slot, "flame", boosting and near)
    if boosting and near then
        local rgb = (k.boost_tier and k.boost_tier > 0) and TIER_RGB[k.boost_tier] or FLAME_BASE
        local flick = 0.75 + math.random() * 0.55
        flame_tint.x, flame_tint.y, flame_tint.z, flame_tint.w = rgb[1] * 1.6, rgb[2] * 1.6, rgb[3] * 1.6, 1
        flame_scale.x, flame_scale.y = 0.85 + math.random() * 0.3, 0.85 + math.random() * 0.3
        flame_scale.z = flick * (0.9 + (k.boost_mult - 1.0) * 1.6)
        go.set_scale(flame_scale, slot.parts.flame)
        go.set(slot.flame_url, "tint", flame_tint)
    end

    -- Particle loops: drift smoke + tier sparks from the rear wheels, dust / snow spray on loose
    -- surfaces, flame trail from the exhaust on any boost
    local fx_ok = near and k.respawn_timer <= 0
    local drifting = fx_ok and k.drifting and k.grounded
    fx.kart_set(slot, "smoke", drifting)
    local tier = drifting and (k.drift_tier or 0) or 0
    fx.kart_set(slot, "spark1", tier == 1)
    fx.kart_set(slot, "spark2", tier == 2)
    fx.kart_set(slot, "spark3", tier == 3)
    local dust = (fx_ok and k.grounded and not drifting and math.abs(k.speed) > 10) and DUST_FX[k.surface] or nil
    fx.kart_set(slot, "dust_sand", dust == "dust_sand")
    fx.kart_set(slot, "dust_ice", dust == "dust_ice")
    fx.kart_set(slot, "dust_lava", dust == "dust_lava")
    fx.kart_set(slot, "boost", boosting and near)
    if fx.kart_any(slot) then fx.kart_orient(slot, k.visual_yaw or k.yaw) end

    -- Tier-3 fire shield: pulsing cage, blinks out in its last half second
    local shield = k.fire_shield_timer > 0 and k.respawn_timer <= 0
    pool_manager.set_kart_part(slot, "shield", shield)
    if shield then
        local t = state.race_time * 16 + k.slot
        local a = 0.42 + 0.22 * math.sin(t)
        if k.fire_shield_timer < 0.5 and (math.floor(k.fire_shield_timer * 12) % 2 == 0) then a = 0.12 end
        shield_tint.x, shield_tint.y, shield_tint.z, shield_tint.w = 1.25, 0.45, 1.6, a
        local s = 1.0 + 0.03 * math.sin(t * 0.7)
        shield_scale.x, shield_scale.y, shield_scale.z = s, s, s
        go.set(slot.shield_url, "tint", shield_tint)
        go.set_scale(shield_scale, slot.parts.shield)
    end

    -- Voxel spark burst when the drift reaches a new tier (continuous sparks are particles)
    if drifting then
        local t2 = k.drift_tier or 0
        if t2 > (k.last_drift_tier or 0) then
            emit_wheel_sparks(k, 12, TIER_RGB[t2], 1.6, 1.4)
            if k.is_player then audio.play("pickup", 0.35) end
        end
        k.last_drift_tier = t2
    else
        k.last_drift_tier = 0
    end
end

-- ---------------------------------------------------------------------------------------------
-- Track markers (T2.3): shortcut arrows bob & spin; meteor warning rings track their target,
-- shrink and pulse faster as the impact approaches.
-- ---------------------------------------------------------------------------------------------
-- ---------------------------------------------------------------------------------------------
-- Boss Duel (T3.3): phases by armour hits. 1: drops lava / Instant Wall traps when the player
-- tails it; 2+: telegraphed ram dash (red wind-up, then turbo charge at the player); 3: faster.
-- ---------------------------------------------------------------------------------------------
local function update_boss(dt, ctx)
    local b, p = boss_kart, player_kart
    if not b or b.eliminated or not p or b.respawn_timer > 0 then return end
    local phase = math.min(3, (b.boss_hits or 0) + 1)
    if phase ~= state.boss_phase then
        state.boss_phase = phase
        if phase > 1 then
            state.banner_key = "boss_hit"
            state.banner_timer = 1.2
        end
        harness.beacon("boss_phase", { phase = phase })
    end
    b.dash_cd = (b.dash_cd or 2.5) - dt
    b.trap_cd = (b.trap_cd or 1.5) - dt
    local dx, dz = p.pos.x - b.pos.x, p.pos.z - b.pos.z
    local d = math.sqrt(dx * dx + dz * dz)
    local ahead = dx * math.sin(b.yaw) + dz * math.cos(b.yaw) -- > 0: player in front of the boss

    if b.windup_t then
        b.windup_t = b.windup_t - dt
        if b.windup_t <= 0 then
            b.windup_t = nil
            b.dash_t = 0.9
            b.boost_timer = math.max(b.boost_timer, 0.9)
            b.boost_mult = math.max(b.boost_mult, 1.6)
            if d < 40 then audio.play("boost", 0.8) end
            harness.beacon("boss_dash", { dist = d })
        end
    elseif phase >= 2 and b.dash_cd <= 0 and d < 30 and ahead > -4 then
        -- catch-up charge: the 0.9 s turbo closes ~20 m on a player that pulled ahead
        b.windup_t = 0.6
        b.dash_cd = (phase >= 3) and 4.5 or 7.0
        state.banner_key = "boss_ram"
        state.banner_timer = 0.9
        audio.play("alarm", 0.6)
    end
    if b.dash_t then
        b.dash_t = b.dash_t - dt
        if b.dash_t <= 0 then b.dash_t = nil end
    end

    if b.trap_cd <= 0 and ahead < -2 and d < 45 and not b.windup_t and not b.dash_t then
        b.trap_cd = (phase >= 3) and 3.5 or 6.0
        b.weapon = (phase == 1 or math.random() < 0.5) and "lava" or "wall"
        local w = b.weapon
        weapon_system.fire(b, false, karts, ctx)
        harness.beacon("boss_trap", { sub = w, phase = phase })
    end
end

local function update_loot(dt, ctx)
    for i = 1, #loot_props do
        local l = loot_props[i]
        if l.active then
            for j = 1, #karts do
                local k = karts[j]
                if not k.eliminated and k.respawn_timer <= 0 then
                    local dx, dz = k.pos.x - l.x, k.pos.z - l.z
                    if dx * dx + dz * dz < 5.8 and math.abs(k.pos.y - l.y) < 2.2 and l.kind == "tnt_barrel" then
                        -- Explosive barrel (T5.1): blast hits everyone close, leaves one TNT block
                        l.active = false
                        l.timer = LOOT_RESPAWN
                        msg.post(l.id, "disable")
                        weapon_system.explode(l.x, l.y, l.z, 4.5, 40, nil, karts, ctx, "barrel")
                        pool_manager.spawn_shard(l.x, l.y + 0.8, l.z, 0, 1, true, "tnt")
                        harness.beacon("loot_break", { sub = l.kind, by_player = k.is_player })
                        break
                    elseif dx * dx + dz * dz < 5.8 and math.abs(k.pos.y - l.y) < 2.2 then
                        l.active = false
                        l.timer = LOOT_RESPAWN
                        msg.post(l.id, "disable")
                        local mats = LOOT_MATS[l.kind] or LOOT_MATS.loot_crate
                        local n = (l.kind == "ore_vein") and 3 or 5
                        for _ = 1, n do
                            local m = mats[math.random(#mats)]
                            pool_manager.spawn_shard(l.x, l.y + 0.6, l.z, 0, 1, true, m)
                        end
                        burst_at(l.x, l.y + 0.6, l.z, 6, l.kind == "ore_vein" and 2 or 0, 1, 1.2)
                        fx.burst("impact", l.x, l.y + 0.8, l.z)
                        local near = player_kart and ((player_kart.pos.x - l.x) ^ 2 + (player_kart.pos.z - l.z) ^ 2) < 900
                        if near then audio.play("crate_break", 0.7) end
                        harness.beacon("loot_break", { sub = l.kind, by_player = k.is_player })
                        break
                    end
                end
            end
        else
            l.timer = l.timer - dt
            if l.timer <= 0 then
                l.active = true
                msg.post(l.id, "enable")
            end
        end
    end
end

local marker_pos = vmath.vector3()
local ring_tint = vmath.vector4(1, 1, 1, 1)
local ring_scale = vmath.vector3(1, 1, 1)
local METEOR_WARN = weapons_db.WEAPONS.meteor.warn_time

local function update_markers(dt)
    local t = state.race_time + (3.0 - state.countdown)
    for i = 1, #arrows do
        local a = arrows[i]
        if not a.entry.broken then
            marker_pos.x, marker_pos.y, marker_pos.z = a.x, a.y + math.sin(t * 3.2 + a.phase) * 0.35, a.z
            go.set_position(marker_pos, a.id)
            go.set_rotation(vmath.quat_rotation_y(t * 1.8 + a.phase), a.id)
        end
    end

    local warnings = weapon_system.get_meteor_warnings()
    local rings = pool_manager.get_rings()
    for i = 1, #rings do
        local r = rings[i]
        local w = warnings[i]
        if w then
            if not r.on then
                r.on = true
                msg.post(r.id, "enable")
                harness.beacon("meteor_warning", { target_player = w.target and w.target.is_player or false })
            end
            local left = math.max(0, w.timer) / METEOR_WARN -- 1 -> 0
            marker_pos.x, marker_pos.y, marker_pos.z = w.x, w.y + 0.06, w.z
            go.set_position(marker_pos, r.id)
            local s = 0.82 + 0.3 * left
            ring_scale.x, ring_scale.y, ring_scale.z = s, 1, s
            go.set_scale(ring_scale, r.id)
            local freq = 9 + (1 - left) * 26
            local a = 0.55 + 0.4 * math.sin(t * freq)
            ring_tint.x, ring_tint.y, ring_tint.z, ring_tint.w = 1.5, 1.2, 1.2, a
            go.set(r.url, "tint", ring_tint)
        elseif r.on then
            r.on = false
            msg.post(r.id, "disable")
        end
    end
end

local function sync_kart_visual(k, dt)
    if k.eliminated then
        if not k.hidden then
            k.hidden = true
            pool_manager.set_kart_enabled(pool_manager.get_kart_slot(k.slot), false)
        end
        return
    end
    go.set_position(k.pos, k.go_id)
    local vis_yaw = k.visual_yaw or k.yaw
    local rot = vmath.quat_rotation_y(vis_yaw) * vmath.quat_rotation_x(k.pitch) * vmath.quat_rotation_z(k.trick_rot)
    go.set_rotation(rot, k.go_id)

    -- Squash & Stretch on landing
    if k.squash_timer > 0 then
        local t = k.squash_timer / 0.09
        go.set_scale(vmath.vector3(1 + 0.15 * t, 1 - 0.18 * t, 1 + 0.15 * t), k.go_id)
    else
        go.set_scale(vmath.vector3(1, 1, 1), k.go_id)
    end

    -- Hit flash / boss ram wind-up (pulsing red)
    if k.hit_flash > 0 then
        go.set(k.mesh_url, "tint", vmath.vector4(2.4, 2.4, 2.4, 1.0))
    elseif k.windup_t then
        local on = (math.floor(k.windup_t * 14) % 2) == 0
        go.set(k.mesh_url, "tint", on and vmath.vector4(2.2, 0.5, 0.45, 1.0) or vmath.vector4(1, 1, 1, 1))
    else
        go.set(k.mesh_url, "tint", vmath.vector4(1, 1, 1, 1))
    end

    -- Contact shadow pinned to ground ray hit
    if k.shadow_url then
        local shadow_dy = (k.ground_y - k.pos.y) + 0.05
        go.set_position(vmath.vector3(0, shadow_dy, 0), k.shadow_url)
    end

    -- Spin & steer 4 wheels
    if k.wheel_urls then
        local spin_q = vmath.quat_rotation_x(k.wheel_spin)
        local front_q = vmath.quat_rotation_y(-k.steer_visual) * spin_q
        go.set_rotation(front_q, k.wheel_urls.fl)
        go.set_rotation(front_q, k.wheel_urls.fr)
        go.set_rotation(spin_q, k.wheel_urls.rl)
        go.set_rotation(spin_q, k.wheel_urls.rr)
    end
end

function M.start(event_override)
    cleanup_track()
    local p = progress.get()
    local race_num = p.race_count + 1
    active_event = event_override or tracks_db.get_event_for_race(race_num)
    analytics.progression_start(active_event.mode, active_event.track or "derby", race_num)
    karts = {}
    player_kart = nil
    boss_kart = nil

    state.active = true
    state.paused = false
    state.finished = false
    state.countdown = (race_num == 1) and 2.2 or 3.0
    state.countdown_step = 3
    state.race_time = 0
    state.looted_blocks = {}
    state.coins_earned = 0
    state.banner_key = nil
    state.banner_timer = 0
    state.gameplay_started = false
    state.debug_break = (harness.params.bk_break == "1")
    state.boss_phase = nil
    state.trophy = nil
    state.player_min_y = nil
    state.player_max_air = 0
    state.derby_time = 0
    state.shrink_timer = 0
    state.elim_count = 0
    state.bot_bounces = 0
    state.flash = 0
    state.bot_respawns = 0
    state.bot_why = {}
    state.bot_fall_cp = {}
    state.wall_scrapes = 0
    state.outro_t = nil
    state.finish_banner = nil
    state.finish_count = 0
    state.final_time = nil
    state.best_time = nil
    state.new_record = false
    state.wrong_t = 0
    state.cd_press = nil
    state.cd_drift = nil
    state.cd_prev_th = false
    track_m = nil

    local is_derby = (active_event.mode == "derby")
    if is_derby then
        local derby = tracks_db.DERBY
        msg.post("@render:", "clear_color", { color = vmath.vector4(derby.clear_color[1], derby.clear_color[2], derby.clear_color[3], 1) })
        msg.post("@render:", "atmosphere", tracks_db.atmosphere("derby"))
        for i = 1, #derby.tiles do
            local td = derby.tiles[i]
            local id = spawn_track_prop("arena_tile", vmath.vector3(td.x, td.y, td.z))
            derby_tiles[i] = { id = id, x = td.x, y = td.y, z = td.z, active = true, kind = "arena_tile" }
            solid_props[id] = derby_tiles[i]
        end
        for i = 1, #derby.item_boxes do
            local b = derby.item_boxes[i]
            local id = spawn_track_prop("item_box", vmath.vector3(b.x, b.y, b.z))
            item_boxes[i] = { id = id, x = b.x, y = b.y, z = b.z, active = true, timer = 0, rot = i }
        end
        -- Spawn 6 derby karts
        local sp0 = derby.spawns[1]
        local eng_tier = p.test_drive_engine and 4 or p.engine_tier
        player_kart = spawn_kart(1, {
            is_player = true, x = sp0.x, y = sp0.y, z = sp0.z, yaw = sp0.yaw,
            blueprint = p.blueprint, engine_tier = eng_tier, wheel_id = p.wheel_id,
        })
        karts[1] = player_kart
        for i = 2, 6 do
            local sp = derby.spawns[i]
            local bc = BOT_CONFIGS[i - 1]
            karts[i] = spawn_kart(i, {
                is_player = false, ai_role = bc.role, ai_offset = bc.offset,
                x = sp.x, y = sp.y, z = sp.z, yaw = sp.yaw,
                blueprint = presets.PRESETS[bc.preset], helmet_col = bc.helmet,
                engine_tier = bc.tier, wheel_id = bc.wheel,
            })
        end
    else
        local biome = tracks_db.BIOMES[active_event.track] or tracks_db.BIOMES.atoll
        local geom = biome.geom
        msg.post("@render:", "clear_color", { color = vmath.vector4(geom.clear_color[1], geom.clear_color[2], geom.clear_color[3], 1) })
        msg.post("@render:", "atmosphere", tracks_db.atmosphere(active_event.track or "atoll"))

        -- Spawn static biome track geometry
        spawn_track_prop("track_" .. geom.id, vmath.vector3(0, 0, 0))
        spawn_track_prop("finish_arch", vmath.vector3(geom.start_pos[1], geom.start_pos[2] - 0.6, geom.start_pos[3]), geom.start_yaw)

        for i = 1, #geom.item_boxes do
            local b = geom.item_boxes[i]
            local id = spawn_track_prop("item_box", vmath.vector3(b.x, b.y, b.z))
            item_boxes[i] = { id = id, x = b.x, y = b.y, z = b.z, active = true, timer = 0, rot = i, first_intro = (i == 1 and active_event.is_intro) }
        end
        for i = 1, #geom.destructibles do
            local d = geom.destructibles[i]
            local id = spawn_track_prop(d.kind, vmath.vector3(d.x, d.y, d.z), d.yaw)
            destructibles[id] = { id = id, x = d.x, y = d.y, z = d.z, kind = d.kind, broken = false }
            solid_props[id] = destructibles[id]
            -- Floating arrow: gold = smash at speed (wood), violet = needs obsidian ram / strong turbo
            local arrow = spawn_track_prop("marker_arrow", vmath.vector3(d.x, d.y + 3.6, d.z), nil, 1.8)
            go.set(msg.url(nil, arrow, "mesh"), "tint", d.kind == "destructible_wood"
                and vmath.vector4(1.5, 1.2, 0.3, 0.95) or vmath.vector4(1.1, 0.5, 1.6, 0.95))
            destructibles[id].arrow = arrow
            arrows[#arrows + 1] = { id = arrow, x = d.x, y = d.y + 3.6, z = d.z, entry = destructibles[id], phase = i * 1.7 }
        end
        -- QA (?bk_nohazards=1): no roadside loot / TNT barrels for deterministic FX tests
        local loot_list = (harness.params.bk_nohazards == "1") and {} or (geom.loot or {})
        for i = 1, #loot_list do
            local l = loot_list[i]
            local id = spawn_track_prop(l.kind, vmath.vector3(l.x, l.y, l.z), i * 0.7)
            loot_props[#loot_props + 1] = { id = id, x = l.x, y = l.y, z = l.z, kind = l.kind, active = true, timer = 0 }
        end
        for i = 1, #geom.bridges do
            local br = geom.bridges[i]
            local id = spawn_track_prop(br.kind, vmath.vector3(br.x, br.y, br.z), br.yaw, nil, br.pitch)
            bridges[i] = { id = id, x = br.x, y = br.y, z = br.z, yaw = br.yaw, hp = br.hp, kind = br.kind, broken = false }
            solid_props[id] = bridges[i]
        end
        for i = 1, #geom.decor do
            local dc = geom.decor[i]
            spawn_track_prop(geom.decor_model, vmath.vector3(dc.x, dc.y, dc.z), i * 0.9, dc.s)
        end
        -- Biome scenery from the generator (mesas, mine tunnels, ice spires, lava falls, ramp gate)
        for i = 1, #(geom.scenery or {}) do
            local sc = geom.scenery[i]
            spawn_track_prop(sc.model, vmath.vector3(sc.x, sc.y, sc.z), sc.yaw, sc.s)
        end

        local sy = geom.start_yaw
        local fx, fz = math.sin(sy), math.cos(sy)
        local rx, rz = -fz, fx
        local eng_tier = p.test_drive_engine and 4 or p.engine_tier

        -- Grid row placements: player starts right on row 1 in intro (GDD §1) so first roulette & bot are straight ahead
        local sx, sy0, sz = geom.start_pos[1], geom.start_pos[2], geom.start_pos[3]
        if active_event.mode == "boss" then
            player_kart = spawn_kart(1, {
                is_player = true, x = sx, y = sy0, z = sz, yaw = sy,
                blueprint = p.blueprint, engine_tier = eng_tier, wheel_id = p.wheel_id,
            })
            boss_kart = spawn_kart(2, {
                is_player = false, ai_role = "boss", ai_offset = 0,
                x = sx + fx * 10.0, y = sy0, z = sz + fz * 10.0, yaw = sy,
                blueprint = presets.PRESETS.boss_bulldozer, helmet_col = 10,
                engine_tier = 3, wheel_id = "spiked",
            })
            karts = { player_kart, boss_kart }
        else
            -- Staggered 2-wide grid: slot 0 = pole. Rows are 7 m apart and 3 m off-center so the
            -- row right behind the player stays out of the chase camera's view.
            -- Slots come from the generator (they follow the spline behind the start line);
            -- the straight-line fallback is only for tracks without exported grid data.
            local function grid_pos(slot_n)
                local g = geom.grid and geom.grid[slot_n + 1]
                if g then return g.x, g.z, g.y, g.yaw end
                local row = math.floor(slot_n / 2)
                local lat = ((slot_n % 2 == 0) and -1 or 1) * 3.0
                local fwd = -row * GRID_ROW_GAP
                return sx + fx * fwd + rx * lat, sz + fz * fwd + rz * lat, sy0, sy
            end
            -- Intro: player on pole (centered) with one slow bot straight ahead for the first hit.
            -- Regular cup: player starts mid-pack (slot 4) so there is someone to overtake.
            local player_slot = active_event.is_intro and -1 or 4
            local px, pz, py, pyaw = sx, sz, sy0, sy
            if player_slot >= 0 then px, pz, py, pyaw = grid_pos(player_slot) end
            player_kart = spawn_kart(1, {
                is_player = true, x = px, y = py, z = pz, yaw = pyaw,
                blueprint = p.blueprint, engine_tier = eng_tier, wheel_id = p.wheel_id,
            })
            karts[1] = player_kart
            local next_slot = active_event.is_intro and 2 or 0
            -- QA (?bk_solo=1): player only, for deterministic handling / FX tests
            local last_bot = (harness.params.bk_solo == "1") and 1 or 8
            for i = 2, last_bot do
                local bc = BOT_CONFIGS[i - 1]
                local bx, bz, by, byaw = 0, 0, sy0, sy
                if active_event.is_intro and i == 2 then
                    bx, bz = sx + fx * 13.0, sz + fz * 13.0
                else
                    if next_slot == player_slot then next_slot = next_slot + 1 end
                    bx, bz, by, byaw = grid_pos(next_slot)
                    next_slot = next_slot + 1
                end
                karts[i] = spawn_kart(i, {
                    is_player = false, ai_role = bc.role, ai_offset = bc.offset,
                    x = bx, y = by, z = bz, yaw = byaw,
                    blueprint = presets.PRESETS[bc.preset], helmet_col = bc.helmet,
                    engine_tier = bc.tier, wheel_id = bc.wheel,
                })
            end
        end
    end

    -- Bot pace (top-speed multiplier, see kart_raycast): a career skill curve with a small
    -- per-bot spread; the catch-up band on top of it is applied every frame (update_bot_pace).
    -- Intro bots stay gentle, the boss and derby karts run at full speed.
    if not is_derby then
        track_m = build_track_metrics((tracks_db.BIOMES[active_event.track] or tracks_db.BIOMES.atoll).geom.checkpoints)
        local d = math.max(0, math.min(1, (race_num - 1) / SKILL_RACES))
        for i = 2, #karts do
            local k = karts[i]
            if active_event.is_intro then
                k.pace = INTRO_PACE
            elseif k.ai_role ~= "boss" then
                k.skill = math.max(0.9, math.min(1.03, 0.95 + 0.05 * d + (BOT_BIAS[i - 1] or 0)))
                k.pace = k.skill
            end
        end
    end

    p.test_drive_engine = false
    if harness.autopilot then player_kart.ai_offset = harness.lane or 0 end
    -- QA (?bk_boss_hits=N): start the duel in a later boss phase
    if boss_kart and tonumber(harness.params.bk_boss_hits or "") then
        boss_kart.boss_hits = tonumber(harness.params.bk_boss_hits)
    end
    audio.engine_start()
    audio.engine_pause(false)
    camera_rig.reset_race_camera(player_kart)
    fx.start_weather(is_derby and "derby" or active_event.track)
    input_adapter.reset()
    harness.beacon("race_start", {
        mode = active_event.mode, track = active_event.track or "", laps = active_event.laps or 1,
        intro = active_event.is_intro and true or false, karts = #karts, race = race_num,
        x = player_kart.pos.x, y = player_kart.pos.y, z = player_kart.pos.z,
    })
end

-- Compact live state for the QA harness (window.__bk.state)
function M.snapshot()
    local p = player_kart
    if not p then return { screen = "race" } end
    local armor = 0
    for _, c in pairs(p.grid) do if not c.is_core then armor = armor + 1 end end
    local eng_on, eng_pitch, eng_gain, drift_gain = audio.get_loop_state()
    local inc_kind, inc_dist = weapon_system.get_incoming(p)
    local looted = 0
    for _, n in pairs(state.looted_blocks or {}) do looted = looted + n end
    return {
        incoming = inc_kind or "", incoming_dist = inc_dist or 0, flash = state.flash or 0, looted = looted,
        boss_phase = state.boss_phase or 0, boss_windup = boss_kart and boss_kart.windup_t ~= nil or false,
        boss_hits = boss_kart and boss_kart.boss_hits or 0,
        eng_on = eng_on, eng_pitch = eng_pitch, eng_gain = eng_gain, drift_gain = drift_gain,
        screen = "race",
        mode = active_event and active_event.mode or "",
        track = active_event and active_event.track or "",
        countdown = state.countdown, paused = state.paused, finished = state.finished,
        time = state.race_time, speed = p.speed, lap = p.lap, cp = p.cp_idx, rank = p.rank,
        x = p.pos.x, y = p.pos.y, z = p.pos.z, weapon = p.weapon or "",
        min_y = state.player_min_y or p.pos.y, air = state.player_max_air or 0,
        drifting = p.drifting, drift_tier = p.drift_tier, boost = p.boost_timer,
        boost_tier = p.boost_tier or 0, shield = p.fire_shield_timer,
        respawning = p.respawn_timer > 0, eliminated = p.eliminated,
        armor = armor,
        progress = p.progress or 0, draft = p.drafting or false, outro = state.outro_t ~= nil,
        banner = state.banner_key or "",
    }
end

function M.set_paused(b)
    state.paused = b and true or false
    audio.engine_pause(state.paused or state.finished)
    harness.beacon("pause", { paused = state.paused })
    if state.paused then poki.gameplay_stop()
    elseif state.active and not state.finished then poki.gameplay_start() end
end

function M.stop()
    state.active = false
    audio.engine_stop()
    cleanup_track()
end

-- Player engine / tyre audio from the kart state
local function update_player_audio()
    local p = player_kart
    if not p or p.eliminated then audio.engine_set(0, false, false); return end
    local vmax = (p.stats and p.stats.v_max) or 31
    audio.engine_set(math.abs(p.speed) / vmax, p.drifting and p.grounded, p.boost_timer > 0 or p.drill_timer > 0)
end

function M.get_state()
    return state
end

function M.get_player()
    return player_kart
end

function M.get_boss()
    return boss_kart
end

function M.get_active_event()
    return active_event
end

local function finish_race()
    if state.finished then return end
    state.finished = true
    poki.gameplay_stop()
    local p = progress.get()
    p.race_count = p.race_count + 1

    -- Cup / lap finish: the crossing order is final (bots that crossed earlier stay ahead)
    local rank = player_kart and (player_kart.finish_pos or player_kart.rank) or 1
    if player_kart then player_kart.rank = rank end
    state.final_time = state.race_time

    -- Best time per track & lap count (cup races the player actually drove to the line)
    state.best_time, state.new_record = nil, false
    if active_event.mode == "cup" and player_kart and player_kart.finish_pos then
        local key = (active_event.track or "atoll") .. "_" .. tostring(active_event.laps or 3)
        local prev = p.best_times[key]
        if not prev or state.race_time < prev then
            p.best_times[key] = state.race_time
            state.new_record = prev ~= nil
        end
        state.best_time = p.best_times[key]
    end
    local coins = 20
    if active_event.mode == "derby" then
        coins = config.DERBY_COINS[rank] or 20
        if rank == 1 then p.cups_won = p.cups_won + 1 end
    elseif active_event.mode == "boss" then
        local won = boss_kart and (boss_kart.boss_hits >= 3 or rank == 1)
        coins = won and config.BOSS_COINS or 50
        if won then
            p.bosses_defeated = p.bosses_defeated + 1
            progress.add_block("obsidian", 6)
            if progress.grant_boss_trophy() then
                state.trophy = "obsidian_ram"
                harness.beacon("trophy", { sub = "obsidian_ram" })
            end
        end
    else
        coins = config.FINISH_COINS[rank] or 10
        if rank <= 3 then p.cups_won = p.cups_won + 1 end
    end

    state.coins_earned = coins
    p.coins = p.coins + coins
    for mat_id, cnt in pairs(state.looted_blocks) do
        progress.add_block(mat_id, cnt)
    end
    progress.unlock_race_milestones(p.race_count)
    progress.save()

    analytics.progression_complete(active_event.mode, active_event.track or "derby", p.race_count, rank, coins)
    analytics.resource_source("coins", coins, "race_reward", active_event.mode)

    if rank <= 3 then audio.play("victory", 0.85) else audio.play("defeat", 0.7) end

    -- Finish outro: the race keeps running for a moment (player on autopilot) under a
    -- FINISH / VICTORY banner and confetti, then the results card comes up.
    local knocked_out = player_kart and player_kart.eliminated
    state.outro_t = knocked_out and OUTRO_TIME_OUT or OUTRO_TIME
    state.result_msg = { rank = rank, coins = coins }
    state.finish_banner = knocked_out and "knocked_out" or (rank == 1 and "finish_win" or "finish_line")
    state.banner_key = state.finish_banner
    state.banner_timer = state.outro_t + 1.0
    if player_kart and not knocked_out then
        local k = player_kart
        local fx_, fz_ = math.sin(k.yaw), math.cos(k.yaw)
        fx.burst("confetti", k.pos.x + fx_ * 6, k.pos.y + 2.0, k.pos.z + fz_ * 6)
        if rank <= 3 then fx.burst("confetti", k.pos.x + fx_ * 12 - fz_ * 3, k.pos.y + 3.0, k.pos.z + fz_ * 12 + fx_ * 3) end
        camera_rig.trigger_shake(0.2, 0.12)
    end

    harness.beacon("finish", {
        mode = active_event.mode, track = active_event.track or "", rank = rank, coins = coins,
        best = state.best_time or 0, record = state.new_record,
        time = state.race_time, lap = player_kart and player_kart.lap or 0,
        eliminated = player_kart and player_kart.eliminated or false,
        min_y = state.player_min_y or 0, air = state.player_max_air or 0,
        bot_bounces = state.bot_bounces or 0, bot_respawns = state.bot_respawns or 0,
        wall_scrapes = state.wall_scrapes or 0,
        bot_fall = state.bot_why.fall or 0, bot_stuck = state.bot_why.stuck or 0,
        bot_noprog = state.bot_why.no_progress or 0,
        bot_fall_cp = (function() local t = {} for cp, n in pairs(state.bot_fall_cp) do t[#t + 1] = cp .. ":" .. n end return table.concat(t, " ") end)(),
    })
end

-- Called every simulated step while the finish outro runs
local function update_outro(dt)
    state.outro_t = state.outro_t - dt
    if state.outro_t > 0 then return end
    state.outro_t = nil
    audio.engine_pause(true)
    local m = state.result_msg or { rank = 1, coins = 0 }
    msg.post("/hud#hud_race", "race_finished", m)
end

local function break_destructible(entry, kart)
    if not entry or entry.broken then return end
    entry.broken = true
    -- Collider off right away (temp walls are deleted by weapon_system on its next update)
    set_prop_solid(entry.id, false)
    if entry.arrow then msg.post(entry.arrow, "disable") end
    if entry.temp_ref then entry.temp_ref.broken = true end
    harness.beacon("prop_broken", { prop = "wall", kind = entry.kind, temp = entry.temp_ref ~= nil, by_player = (kart and kart.is_player) or false })
    audio.play("crate_break", 0.85)
    fx.burst("debris", entry.x, entry.y + 1.2, entry.z)
    local mat = (entry.kind == "destructible_wood") and "wood" or "stone"
    for i = 1, 14 do
        local is_loot = (i <= 3)
        pool_manager.spawn_shard(entry.x + (math.random() - 0.5) * 3.0, entry.y + 1.0, entry.z + (math.random() - 0.5) * 3.0, 0, 1, is_loot, mat)
    end
    if kart and kart.is_player then
        camera_rig.trigger_shake(0.45, 0.16)
        camera_rig.trigger_hit_stop(0.03)
        state.banner_key = "shortcut_open"
        state.banner_timer = 1.6
    end
end

local function update_checkpoints_and_ranks(geom, total_laps)
    local cps = geom.checkpoints
    local n_cp = #cps
    for i = 1, #karts do
        local k = karts[i]
        if not k.eliminated then
            local nxt = (k.cp_idx % n_cp) + 1
            local cp = cps[nxt]
            local dx, dz = cp.x - k.pos.x, cp.z - k.pos.z
            local dist = math.sqrt(dx * dx + dz * dz)
            if dist <= cp.r then
                k.cp_idx = nxt
                k.cp_timer = 0
                k.last_cp_pos.x, k.last_cp_pos.y, k.last_cp_pos.z = cp.x, cp.y, cp.z
                k.last_cp_yaw = math.atan2(cp.fx, cp.fz)
                if nxt == 1 then
                    k.lap = k.lap + 1
                    if k.is_player and not k.finished then
                        harness.beacon("lap", { lap = k.lap, total = total_laps, time = state.race_time, rank = k.rank })
                    end
                    -- Pit arch repairs lost voxel armor!
                    local restored = voxel_mesh.restore_from_blueprint(k)
                    if k.is_player and restored > 0 then
                        audio.play("repair", 0.65)
                        fx.burst("repair", k.pos.x, k.pos.y + 0.6, k.pos.z)
                    end
                    if k.lap > total_laps then
                        if not k.finished then
                            k.finished = true
                            state.finish_count = (state.finish_count or 0) + 1
                            k.finish_pos = state.finish_count
                            k.finish_time = state.race_time
                            if k.is_player then finish_race() end
                        end
                    elseif k.is_player then
                        audio.play("lap", 0.8)
                        if k.lap == total_laps and total_laps > 1 then
                            state.banner_key = "final_lap"
                            state.banner_timer = 1.8
                            harness.beacon("final_lap", { lap = k.lap })
                        end
                    end
                end
            end
            k.progress = track_m and kart_progress(k, cps) or (k.lap * 10000 + k.cp_idx * 100 - dist)
        end
    end

    -- Sort ranks 1..#karts: finishers by crossing order, then by distance driven.
    -- The player's place is frozen once they cross the line (the outro keeps simulating).
    local order = {}
    for i = 1, #karts do order[i] = karts[i] end
    table.sort(order, function(a, b)
        if a.eliminated ~= b.eliminated then return not a.eliminated end
        local fa, fb = a.finish_pos, b.finish_pos
        if fa or fb then
            if fa and fb then return fa < fb end
            return fa ~= nil
        end
        return a.progress > b.progress
    end)
    for r = 1, #order do
        local k = order[r]
        if not (k.is_player and state.finished) then k.rank = r end
    end
end

-- Catch-up band: bots far ahead of the player ease off, bots far behind push a little harder
local function update_bot_pace(dt)
    local p = player_kart
    if not p or not track_m then return end
    local blend = math.min(1, dt * 0.7)
    for i = 1, #karts do
        local k = karts[i]
        if k.skill then
            local target = k.skill
            if not state.finished and not p.eliminated then
                local gap = (k.progress or 0) - (p.progress or 0)
                if gap > BAND_AHEAD then
                    target = target * (1 - math.min(1, (gap - BAND_AHEAD) / BAND_AHEAD_SPAN) * BAND_AHEAD_CUT)
                elseif gap < -BAND_BEHIND then
                    target = target * (1 + math.min(1, (-gap - BAND_BEHIND) / BAND_BEHIND_SPAN) * BAND_BEHIND_ADD)
                end
            end
            k.pace = (k.pace or 1) + (target - (k.pace or 1)) * blend
        end
    end
end

-- Slipstream: a kart tucked in close behind a rival charges a short turbo
local function update_slipstream(dt)
    for i = 1, #karts do
        local k = karts[i]
        local drafting = false
        k.draft_cd = math.max(0, (k.draft_cd or 0) - dt)
        if not k.eliminated and k.respawn_timer <= 0 and k.grounded and k.speed > 16 and k.draft_cd <= 0 then
            local fx_, fz_ = math.sin(k.yaw), math.cos(k.yaw)
            for j = 1, #karts do
                local o = karts[j]
                if o ~= k and not o.eliminated and o.respawn_timer <= 0 and o.speed > 12 then
                    local dx, dz = o.pos.x - k.pos.x, o.pos.z - k.pos.z
                    local along = dx * fx_ + dz * fz_
                    if along > SLIP_MIN and along < SLIP_MAX and math.abs(dx * fz_ - dz * fx_) < SLIP_LAT
                        and math.abs(o.pos.y - k.pos.y) < 2.0 then
                        drafting = true
                        break
                    end
                end
            end
        end
        if drafting then
            k.draft_t = (k.draft_t or 0) + dt
            if k.draft_t >= SLIP_CHARGE then
                k.draft_t = 0
                k.draft_cd = SLIP_CD
                k.boost_timer = math.max(k.boost_timer, 1.0)
                k.boost_mult = math.max(k.boost_mult, 1.16)
                if k.is_player then
                    audio.play("boost", 0.45)
                    harness.beacon("slipstream", { speed = k.speed })
                end
            end
        else
            k.draft_t = math.max(0, (k.draft_t or 0) - dt * 2.0)
        end
        k.drafting = drafting
    end
end

-- WRONG WAY: the player drives against the current track segment for a while
local function update_wrong_way(dt, cps)
    local k = player_kart
    if not k or not track_m or state.finished or k.eliminated or k.respawn_timer > 0 then
        state.wrong_t = 0
        return
    end
    local sg = track_m.seg[k.cp_idx]
    local vx, vz = k.vel.x, k.vel.z
    local v = math.sqrt(vx * vx + vz * vz)
    local wrong = sg and v > 5.0 and (vx * sg.dx + vz * sg.dz) / v < -0.45
    if wrong then
        state.wrong_t = (state.wrong_t or 0) + dt
        if state.wrong_t > WRONG_WAY_TIME then
            if state.banner_key ~= "wrong_way" then harness.beacon("wrong_way", { cp = k.cp_idx }) end
            state.banner_key = "wrong_way"
            state.banner_timer = 0.4
        end
    else
        state.wrong_t = 0
    end
end

-- Rocket start: throttle (or a drift tap with throttle held) in the last ROCKET_WINDOW
-- seconds of the countdown. Holding the pedal from the first beep does not count.
local function rocket_boost(k, dur, mult)
    k.boost_timer = math.max(k.boost_timer, dur)
    k.boost_mult = math.max(k.boost_mult, mult)
    k.speed = math.max(k.speed, 6.0)
end

local function sample_countdown_input()
    local pin = input_adapter.sample()
    local held = (pin.throttle or 0) > 0.5
    if held and not state.cd_prev_th then state.cd_press = state.countdown end
    if not held then state.cd_press = nil end
    if pin.drift_pressed then state.cd_drift = state.countdown end
    state.cd_prev_th = held
    return held
end

local function apply_rocket_starts(held)
    local p = player_kart
    if p and not harness.autopilot and held then
        local press_ok = state.cd_press and state.cd_press <= ROCKET_WINDOW
        local tap_ok = state.cd_drift and state.cd_drift <= ROCKET_WINDOW
        if press_ok or tap_ok then
            rocket_boost(p, 1.1, 1.3)
            audio.play("boost", 0.8)
            fx.burst("boostpad", p.pos.x, p.pos.y + 0.3, p.pos.z)
            state.banner_key = "rocket_start"
            state.banner_timer = 1.2
            harness.beacon("rocket_start", {})
        end
    end
    if active_event.is_intro or active_event.mode == "derby" then return end
    for i = 1, #karts do
        local k = karts[i]
        if not k.is_player and k.ai_role ~= "boss" and math.random() < 0.3 then
            rocket_boost(k, 0.8, 1.18)
        end
    end
end

function M.update(dt)
    if not state.active or state.paused then return end
    -- after the finish only the short outro keeps the world running
    if state.finished and not state.outro_t then return end
    if camera_rig.step_hit_stop(dt) then return end

    if state.banner_timer > 0 then
        state.banner_timer = math.max(0, state.banner_timer - dt)
        if state.banner_timer == 0 then state.banner_key = nil end
    end

    -- QA (?bk_break=1): pre-break every shortcut wall and bridge to test the collapsed track
    if state.debug_break then
        state.debug_break = false
        for _, d in pairs(destructibles) do break_destructible(d, nil) end
        for _, br in ipairs(bridges) do collapse_bridge(br) end
    end

    -- Countdown 3-2-1-GO
    if state.countdown > 0 then
        state.countdown = state.countdown - dt
        local held = sample_countdown_input()
        local step = math.ceil(state.countdown)
        if step < state.countdown_step and step >= 1 then
            state.countdown_step = step
            audio.play("countdown", 0.75)
        end
        if state.countdown <= 0 then
            state.countdown = 0
            audio.play("go", 0.9)
            state.banner_key = "go"
            state.banner_timer = 1.0
            harness.beacon("go", { mode = active_event.mode })
            apply_rocket_starts(held)
            -- QA (?bk_give=meteor ...): hand the player a gadget at GO
            if harness.params.bk_give and weapons_db.WEAPONS[harness.params.bk_give] and player_kart then
                player_kart.weapon = harness.params.bk_give
            end
            -- QA (?bk_incoming=torpedo): a homing torpedo launched at the player 4 s after GO
            -- (once the portal loader overlay is gone, so the warning can be screenshotted)
            if harness.params.bk_incoming == "torpedo" then state.debug_incoming_t = 4.0 end
        end
        update_markers(dt)
        update_player_audio()
        for i = 1, #karts do sync_kart_visual(karts[i], dt) end
        camera_rig.update_race(player_kart, dt)
        return
    end

    state.race_time = state.race_time + dt

    if state.debug_incoming_t then
        state.debug_incoming_t = state.debug_incoming_t - dt
        if state.debug_incoming_t <= 0 and player_kart then
            state.debug_incoming_t = nil
            local fx, fz = math.sin(player_kart.yaw), math.cos(player_kart.yaw)
            local shooter = karts[#karts] ~= player_kart and karts[#karts] or nil
            local qa_t = pool_manager.spawn_projectile("torpedo",
                vmath.vector3(player_kart.pos.x - fx * 35, player_kart.pos.y + 0.85, player_kart.pos.z - fz * 35),
                player_kart.yaw, shooter, player_kart, 1.0)
            -- the player starts mid-pack: fly through the grid behind and hit only the player
            qa_t.target_only = true
        end
    end

    local is_derby = (active_event.mode == "derby")
    local geom = is_derby and tracks_db.DERBY or (tracks_db.BIOMES[active_event.track] or tracks_db.BIOMES.atoll).geom
    local ctx = {
        dt = dt,
        is_derby = is_derby,
        is_intro = active_event.is_intro,
        checkpoints = geom.checkpoints,
        item_boxes = item_boxes,
        derby_tiles = is_derby and derby_tiles or nil,
        broken_bridges = (#broken_bridges > 0) and broken_bridges or nil,
        can_smash = function(kk, id)
            local e = destructibles[id]
            if not e or e.broken then return true end
            return kart_combat.can_smash_destructible(kk, e.kind)
        end,
        on_temp_wall = function(id, tw)
            destructibles[id] = { id = id, x = tw.pos.x, y = tw.pos.y, z = tw.pos.z, kind = tw.kind, broken = false, temp_ref = tw }
            solid_props[id] = destructibles[id]
        end,
        on_temp_wall_removed = function(id)
            destructibles[id] = nil
            solid_props[id] = nil
        end,
        -- Screen flash for blasts near the player (read by the HUD)
        on_flash = function(x, y, z, rad)
            if not player_kart then return end
            local dx, dz = player_kart.pos.x - x, player_kart.pos.z - z
            local d = math.sqrt(dx * dx + dz * dz)
            local reach = rad * 2.4
            if d < reach then state.flash = math.max(state.flash or 0, 0.12 + 0.5 * (1 - d / reach)) end
        end,
        on_explosion = function(ex, ey, ez, rad)
            -- Break bridges, destructibles, or derby tiles near explosion!
            for _, br in ipairs(bridges) do
                if not br.broken and math.abs(br.y - ey) < 5.0 then
                    -- Bridge-local axes: the span is 30 m long (along) x 10 m wide (across)
                    local dx, dz = ex - br.x, ez - br.z
                    local sy, cy = math.sin(br.yaw or 0), math.cos(br.yaw or 0)
                    local along = dx * sy + dz * cy
                    local across = dx * cy - dz * sy
                    if math.abs(along) < 15.0 + rad * 0.5 and math.abs(across) < 5.0 + rad * 0.5 then
                        br.hp = br.hp - 60
                        if br.hp <= 0 then collapse_bridge(br) end
                    end
                end
            end
            for _, d in pairs(destructibles) do
                if not d.broken and math.abs(d.x - ex) < rad + 2.5 and math.abs(d.z - ez) < rad + 2.5 then
                    break_destructible(d, nil)
                end
            end
            if is_derby then
                for _, t in ipairs(derby_tiles) do
                    if t.active and math.abs(t.x - ex) < rad + 3.5 and math.abs(t.z - ez) < rad + 3.5 then
                        drop_derby_tile(t)
                    end
                end
            end
        end,
    }

    -- Step all karts
    local player_in = input_adapter.sample()
    if (harness.autopilot or state.finished) and player_kart then
        -- QA autopilot: the AI drives the player kart (copy: AI output table is shared)
        local ai = ai_controller.compute_input(player_kart, karts, player_kart, ctx)
        for k, v in pairs(ai) do autopilot_in[k] = v end
        player_in = autopilot_in
    end
    if not state.gameplay_started and not state.finished and (player_in.steer ~= 0 or player_in.throttle ~= 0 or player_in.drift or player_in.fire) then
        state.gameplay_started = true
        poki.gameplay_start()
    end

    if not is_derby then update_slipstream(dt) end

    for i = 1, #karts do
        local k = karts[i]
        local kin = k.is_player and player_in or ai_controller.compute_input(k, karts, player_kart, ctx)

        -- Pickaxe-Drill autopilot steering for player too!
        if k.drill_timer > 0 and k.is_player and not is_derby then
            local auto_in = ai_controller.compute_input(k, karts, player_kart, ctx)
            kin = auto_in
        end

        -- (the finish-outro autopilot keeps the player's gadget)
        if (kin.fire or kin.fire_back) and not (k.is_player and state.finished) then
            weapon_system.fire(k, kin.fire_back, karts, ctx)
        end

        kart_raycast.step(k, kin, dt, events_scratch)

        -- Particle one-shots from the physics step (distance-culled inside fx.burst)
        if events_scratch.landed then fx.burst("land", k.pos.x, k.pos.y + 0.25, k.pos.z) end
        if events_scratch.boost_pad then fx.burst("boostpad", k.pos.x, k.pos.y + 0.3, k.pos.z) end
        if events_scratch.respawned then fx.burst("respawn", k.pos.x, k.pos.y, k.pos.z) end
        k.scrape_cd = math.max(0, (k.scrape_cd or 0) - dt)
        if events_scratch.wall_hit and math.abs(k.speed) > 9 and k.scrape_cd <= 0 and events_scratch.wall_pos then
            k.scrape_cd = 0.09
            local wp = events_scratch.wall_pos
            fx.burst("scrape", wp.x, wp.y, wp.z)
        end

        check_ghost_hit(events_scratch.floor_id, k, "floor")
        check_ghost_hit(events_scratch.destructible_hit_id, k, "wall")
        -- QA telemetry: bot wall contacts (rising edge)
        if not k.is_player then
            if events_scratch.wall_hit and not k.was_wall then state.wall_scrapes = (state.wall_scrapes or 0) + 1 end
            k.was_wall = events_scratch.wall_hit
        end

        -- Handle destructible wall collision
        if events_scratch.destructible_hit_id then
            local entry = destructibles[events_scratch.destructible_hit_id]
            if entry and not entry.broken then
                if kart_combat.can_smash_destructible(k, entry.kind) then
                    break_destructible(entry, k)
                else
                    -- Bounce back gently if too slow / no obsidian or turbo
                    -- count distinct bumps (the whisker keeps touching for several frames)
                    if not k.was_bounce then
                        if k.is_player then harness.beacon("wall_bounce", { sub = entry.kind, speed = k.speed })
                        else state.bot_bounces = (state.bot_bounces or 0) + 1 end
                        local hp = events_scratch.destructible_hit_pos
                        if hp then fx.burst("impact", hp.x, hp.y, hp.z) end
                    end
                    k.bounced_now = true
                    k.speed = -math.max(6.0, math.abs(k.speed) * 0.4)
                    k.vel.x = -k.vel.x * 0.4
                    k.vel.z = -k.vel.z * 0.4
                end
            end
        end
        k.was_bounce = k.bounced_now or false
        k.bounced_now = false

        if k.is_player then
            -- QA telemetry: lowest point reached (ravine detour) and longest airtime (jumps)
            if k.respawn_timer <= 0 and k.grounded then
                state.player_min_y = math.min(state.player_min_y or k.pos.y, k.pos.y)
            end
            state.player_max_air = math.max(state.player_max_air or 0, k.air_time)
            if events_scratch.landed then audio.play("land", 0.55) end
            if events_scratch.trick_boost or events_scratch.boost_pad then audio.play("boost", 0.7) end
        end

        if events_scratch.lava_burn then
            voxel_mesh.burn_one_wood(k, function(cx, cy, cz, cell)
                pool_manager.spawn_shard(k.pos.x + cx, k.pos.y + cy, k.pos.z + cz, cell.col, cell.row, false)
            end)
            if k.is_player then audio.play("lava", 0.5) end
        end

        -- Stuck / no-progress recovery: bots and autopilot always, a human only while holding
        -- throttle (pinned against a wall or a prop). Respawns on the last checkpoint.
        if not is_derby and k.respawn_timer <= 0 and not k.finished then
            local ai_driven = (not k.is_player) or harness.autopilot
            local pushing = ai_driven or (kin.throttle or 0) > 0.5
            if pushing and math.abs(k.speed) < 2.0 then
                k.stuck_t = (k.stuck_t or 0) + dt
            else
                k.stuck_t = 0
            end
            k.cp_timer = (k.cp_timer or 0) + dt
            if k.stuck_t > STUCK_TIME or (ai_driven and k.cp_timer > NO_PROGRESS_TIME) then
                local reason = (k.stuck_t > STUCK_TIME) and "stuck" or "no_progress"
                k.stuck_t, k.cp_timer = 0, 0
                k.respawn_timer = config.RESPAWN_DELAY
                if not k.is_player then
                    state.bot_respawns = (state.bot_respawns or 0) + 1
                    state.bot_why[reason] = (state.bot_why[reason] or 0) + 1
                end
                if k.is_player then
                    state.banner_key = "respawn"
                    state.banner_timer = 0.8
                    harness.beacon("respawn", { reason = reason, cp = k.cp_idx, x = k.pos.x, z = k.pos.z })
                end
            end
        end

        -- Abyss / below min_y check
        if k.pos.y < geom.min_y and k.respawn_timer <= 0 and not k.eliminated then
            if is_derby then
                k.eliminated = true
                state.elim_count = (state.elim_count or 0) + 1
                k.elim_order = state.elim_count
                k.rank = #karts - k.elim_order + 1 -- first out finishes last
                harness.beacon("eliminated", { player = k.is_player, order = k.elim_order, rank = k.rank })
                if k.is_player then finish_race() end
            else
                k.respawn_timer = config.RESPAWN_DELAY
                if not k.is_player then
                    state.bot_respawns = (state.bot_respawns or 0) + 1
                    state.bot_why.fall = (state.bot_why.fall or 0) + 1
                    state.bot_fall_cp[k.cp_idx] = (state.bot_fall_cp[k.cp_idx] or 0) + 1
                end
                if k.is_player then
                    state.banner_key = "respawn"
                    state.banner_timer = 0.8
                    harness.beacon("respawn", { reason = "fall", cp = k.cp_idx, x = k.pos.x, z = k.pos.z })
                end
            end
        end

        sync_kart_visual(k, dt)
        update_kart_fx(k, dt)
    end

    -- Kart-to-kart impacts
    kart_combat.resolve_kart_collisions(karts, function(spd, a, b)
        fx.burst("impact", (a.pos.x + b.pos.x) * 0.5, (a.pos.y + b.pos.y) * 0.5 + 0.8, (a.pos.z + b.pos.z) * 0.5)
        if a.is_player or b.is_player then
            camera_rig.trigger_shake(math.min(0.5, spd * 0.025), 0.14)
        end
    end)

    -- Item boxes pickup & respawn
    for i = 1, #item_boxes do
        local b = item_boxes[i]
        if b.active then
            b.rot = b.rot + dt * 2.4
            go.set_rotation(vmath.quat_rotation_y(b.rot) * vmath.quat_rotation_x(0.45), b.id)
            for j = 1, #karts do
                local k = karts[j]
                if not k.eliminated and k.respawn_timer <= 0 then
                    local dx, dy, dz = k.pos.x - b.x, (k.pos.y + 0.8) - b.y, k.pos.z - b.z
                    if (dx * dx + dy * dy + dz * dz) < 4.8 then
                        b.active = false
                        b.timer = 4.0
                        msg.post(b.id, "disable")
                        fx.burst("pickup", b.x, b.y, b.z)
                        weapon_system.start_roulette(k, b.first_intro and "torpedo" or nil)
                        break
                    end
                end
            end
        else
            b.timer = b.timer - dt
            if b.timer <= 0 then
                b.active = true
                msg.post(b.id, "enable")
            end
        end
    end

    -- Weapons & shards update
    weapon_system.update(dt, karts, ctx)
    update_markers(dt)
    update_player_audio()
    update_loot(dt, ctx)
    if active_event.mode == "boss" then update_boss(dt, ctx) end
    pool_manager.update_blasts(dt)
    if (state.flash or 0) > 0 then state.flash = math.max(0, state.flash - dt * 3.2) end
    pool_manager.update_sparks(dt)
    pool_manager.update_shards(dt, player_kart, function(mat_id)
        if state.finished then return end -- rewards were already banked at the line
        state.looted_blocks[mat_id] = (state.looted_blocks[mat_id] or 0) + 1
        audio.play("coin", 0.55)
    end)

    -- Mode-specific win conditions
    if is_derby then
        if not state.finished then
            update_derby_shrink(dt)
            local alive = 0
            for i = 1, #karts do if not karts[i].eliminated then alive = alive + 1 end end
            for i = 1, #karts do
                if not karts[i].eliminated then karts[i].rank = 1 end -- survivors share 1st until the end
            end
            if alive <= 1 then finish_race() end
        end
    else
        update_checkpoints_and_ranks(geom, active_event.laps or 3)
        if active_event.mode == "boss" and boss_kart and boss_kart.boss_hits >= 3 and not state.finished then
            player_kart.rank = 1
            player_kart.finish_pos = nil
            finish_race()
        end
        update_bot_pace(dt)
        update_wrong_way(dt, geom.checkpoints)
    end

    camera_rig.update_race(player_kart, dt)
    if state.outro_t then update_outro(dt) end
end

return M
