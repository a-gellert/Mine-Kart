-- Arcade kart raycast physics: static mesh terrain, surface groups, 3-tier drift, jumps & wall slide.
local config = require("data.config")
local voxel_mesh = require("modules.voxel_mesh")

local M = {}

local GRP_ROAD  = hash("road")
local GRP_SAND  = hash("sand")
local GRP_ICE   = hash("ice")
local GRP_BOOST = hash("boost")
local GRP_LAVA  = hash("lava")
local GRP_WALL  = hash("wall")
local GRP_DESTR = hash("destructible")

local FLOOR_GROUPS = { GRP_ROAD, GRP_SAND, GRP_ICE, GRP_BOOST, GRP_LAVA }
local WALL_GROUPS  = { GRP_WALL, GRP_DESTR }

-- Preallocated vectors for Zero-GC per-frame updates
local v_from = vmath.vector3()
local v_to   = vmath.vector3()
local v_up   = vmath.vector3(0, 1, 0)
local v_fwd  = vmath.vector3()
local v_rgt  = vmath.vector3()

local RAYS_PLAYER = { 0, -0.45, 0.45 }
local RAYS_BOT = { 0 }

local function clamp(x, a, b)
    return x < a and a or (x > b and b or x)
end

local function surface_from_group(g)
    if g == GRP_SAND then return "sand"
    elseif g == GRP_ICE then return "ice"
    elseif g == GRP_BOOST then return "boost"
    elseif g == GRP_LAVA then return "lava"
    end
    return "road"
end

function M.new_kart_state(opts)
    local stats = voxel_mesh.compute_stats(opts.grid, opts.engine_tier, opts.wheel_id, true)
    return {
        id = opts.id,
        slot = opts.slot,
        is_player = opts.is_player or false,
        ai_role = opts.ai_role, -- speedster | rammer | sniper | boss
        ai_offset = opts.ai_offset or 0,
        go_id = opts.go_id,
        mesh_url = opts.mesh_url,
        shadow_url = opts.shadow_url,
        wheel_urls = opts.wheel_urls,
        drill_url = opts.drill_url,

        pos = vmath.vector3(opts.x or 0, opts.y or 0.6, opts.z or 0),
        vel = vmath.vector3(0, 0, 0),
        yaw = opts.yaw or 0,
        pitch = 0,
        roll = 0,
        speed = 0,
        steer_visual = 0,
        wheel_spin = 0,

        grounded = true,
        ground_y = opts.y or 0,
        ground_vy = 0,
        ground_normal = vmath.vector3(0, 1, 0),
        surface = "road",
        just_landed = false,
        air_time = 0,
        trick_rot = 0,
        trick_armed = false,

        -- Drift & turbo
        drifting = false,
        drift_dir = 0,
        drift_time = 0,
        drift_tier = 0, -- 0..3
        boost_timer = 0,
        boost_mult = 1.0,
        fire_shield_timer = 0,

        -- Combat & gadgets
        grid = opts.grid,
        blueprint = opts.blueprint,
        engine_tier = opts.engine_tier or 1,
        wheel_id = opts.wheel_id or "slicks",
        stats = stats,
        weapon = nil,
        roulette_timer = 0,
        roulette_item = nil,
        drill_timer = 0,
        invuln_timer = 0,
        lava_burn_timer = 0,
        hit_flash = 0,
        squash_timer = 0,

        -- Race tracking
        lap = 1,
        cp_idx = 1,
        progress = 0,
        rank = 1,
        finished = false,
        eliminated = false,
        respawn_timer = 0,
        last_cp_pos = vmath.vector3(opts.x or 0, opts.y or 0.6, opts.z or 0),
        last_cp_yaw = opts.yaw or 0,
        boss_hits = 0,
    }
end

local function trigger_drift_release(k)
    if k.drift_tier > 0 then
        local tier = config.DRIFT_TIERS[k.drift_tier]
        if tier then
            k.boost_timer = math.max(k.boost_timer, tier.dur)
            k.boost_mult = math.max(k.boost_mult, tier.mult)
            k.boost_tier = math.max(k.boost_tier or 0, k.drift_tier) -- flame colour
            if tier.shield then
                k.fire_shield_timer = math.max(k.fire_shield_timer, 2.5)
            end
        end
    end
    k.drifting = false
    k.drift_dir = 0
    k.drift_time = 0
    k.drift_tier = 0
end

-- Update 1 kart step; returns events { landed, trick_boost, boost_pad, lava_burn, wall_hit_id, destructible_hit_id }
function M.step(k, input, dt, events)
    events.respawned = false
    events.wall_pos = nil
    events.destructible_hit_pos = nil
    if k.eliminated then
        events.landed, events.trick_boost, events.boost_pad, events.lava_burn = false, false, false, false
        events.destructible_hit_id, events.wall_hit, events.floor_id = nil, false, nil
        return
    end
    events.landed = false
    events.trick_boost = false
    events.boost_pad = false
    events.lava_burn = false
    events.destructible_hit_id = nil
    events.wall_hit = false
    events.floor_id = nil

    if k.invuln_timer > 0 then k.invuln_timer = math.max(0, k.invuln_timer - dt) end
    if k.hit_flash > 0 then k.hit_flash = math.max(0, k.hit_flash - dt) end
    if k.squash_timer > 0 then k.squash_timer = math.max(0, k.squash_timer - dt) end
    if k.fire_shield_timer > 0 then k.fire_shield_timer = math.max(0, k.fire_shield_timer - dt) end
    if k.drill_timer > 0 then k.drill_timer = math.max(0, k.drill_timer - dt) end
    if k.boost_timer > 0 then
        k.boost_timer = math.max(0, k.boost_timer - dt)
        if k.boost_timer == 0 then k.boost_mult = 1.0; k.boost_tier = 0 end
    end

    -- Respawn countdown
    if k.respawn_timer > 0 then
        k.respawn_timer = k.respawn_timer - dt
        if k.respawn_timer <= 0 then
            k.pos.x, k.pos.y, k.pos.z = k.last_cp_pos.x, k.last_cp_pos.y + 0.8, k.last_cp_pos.z
            k.yaw = k.last_cp_yaw
            k.vel.x, k.vel.y, k.vel.z = 0, 0, 0
            k.speed = 0
            k.ground_vy = 0
            k.invuln_timer = config.INVULN_AFTER_RESPAWN
            k.drifting = false
            k.drift_tier = 0
            events.respawned = true
        end
        return
    end

    -- 1. Downward floor raycast
    v_from.x, v_from.y, v_from.z = k.pos.x, k.pos.y + 1.3, k.pos.z
    v_to.x,   v_to.y,   v_to.z   = k.pos.x, k.pos.y - 2.0, k.pos.z
    local floor_hit = physics.raycast(v_from, v_to, FLOOR_GROUPS)

    local was_grounded = k.grounded
    if floor_hit and k.vel.y <= 3.5 then
        local dist_to_floor = k.pos.y - floor_hit.position.y
        if dist_to_floor <= 0.75 then
            k.grounded = true
            events.floor_id = floor_hit.id
            -- Vertical rate of the terrain under the kart: kept as launch speed when the
            -- ground falls away (ramps / kicker before jump gaps), otherwise karts left ramps flat.
            if was_grounded and dt > 0 then
                k.ground_vy = clamp((floor_hit.position.y - k.ground_y) / dt, -15.0, 15.0)
            else
                k.ground_vy = 0
            end
            k.ground_y = floor_hit.position.y
            k.pos.y = floor_hit.position.y
            k.ground_normal.x = floor_hit.normal.x
            k.ground_normal.y = floor_hit.normal.y
            k.ground_normal.z = floor_hit.normal.z
            k.surface = surface_from_group(floor_hit.group)

            if not was_grounded and k.air_time > 0.25 then
                events.landed = true
                k.squash_timer = 0.09
                if k.trick_armed then
                    k.trick_armed = false
                    k.boost_timer = math.max(k.boost_timer, 0.85)
                    k.boost_mult = math.max(k.boost_mult, 1.24)
                    events.trick_boost = true
                end
            end
            k.vel.y = 0
            k.air_time = 0
            k.trick_rot = 0
        else
            k.grounded = false
        end
    else
        k.grounded = false
    end

    if not k.grounded then
        if was_grounded and (k.ground_vy or 0) > 0 then
            k.vel.y = math.max(k.vel.y, k.ground_vy)
            k.ground_vy = 0
        end
        k.air_time = k.air_time + dt
        k.vel.y = k.vel.y - config.GRAVITY * dt
        k.pos.y = k.pos.y + k.vel.y * dt
        -- Air trick on Drift press after leaving ramp
        if was_grounded and input.drift_pressed and k.speed > 14.0 then
            k.trick_armed = true
        elseif not was_grounded and k.air_time < 0.35 and input.drift_pressed and k.speed > 14.0 then
            k.trick_armed = true
        end
        if k.trick_armed then
            k.trick_rot = k.trick_rot + dt * 11.0
        end
        -- Level pitch smoothly in midair
        k.pitch = k.pitch * (1.0 - math.min(1.0, dt * 5.0))
    end

    -- 2. Surface properties & special floor effects
    local surf = config.SURFACES[k.surface] or config.SURFACES.road
    local speed_mult = surf.speed
    local grip = surf.grip
    if k.surface == "sand" then
        local pen = 1.0 - surf.speed
        speed_mult = 1.0 - pen * k.stats.wheels.offroad_pen
    elseif k.surface == "ice" then
        grip = grip * k.stats.wheels.ice_grip
    elseif k.surface == "boost" and k.grounded then
        if k.boost_timer < 0.45 then events.boost_pad = true end
        k.boost_timer = math.max(k.boost_timer, config.BOOST_PAD_DUR)
        k.boost_mult = math.max(k.boost_mult, 1.35)
    elseif k.surface == "lava" and k.grounded then
        k.lava_burn_timer = k.lava_burn_timer + dt
        if k.lava_burn_timer >= 0.5 then
            k.lava_burn_timer = 0
            events.lava_burn = true
        end
    else
        k.lava_burn_timer = 0
    end

    -- 3. Steering & 3-tier Drift
    -- k.pace: bot skill x catch-up band set by the race manager (nil for the player = 1)
    local v_max = k.stats.v_max * speed_mult * (k.pace or 1.0) * (k.drill_timer > 0 and 1.48 or k.boost_mult)
    local accel = k.stats.accel * (k.drill_timer > 0 and 1.8 or 1.0)
    local steer_in = clamp(input.steer or 0, -1, 1)

    if k.grounded and input.drift and k.speed > k.stats.v_max * config.DRIFT_MIN_RATIO then
        if not k.drifting and math.abs(steer_in) > 0.15 then
            k.drifting = true
            k.drift_dir = steer_in > 0 and 1 or -1
            k.drift_time = 0
            k.drift_tier = 0
        end
    elseif k.drifting then
        trigger_drift_release(k)
    end

    local turn_rate = k.stats.handling
    if k.drifting then
        -- Counter-steer / inner-steer while drifting
        local effective_steer = k.drift_dir * 0.72 + steer_in * 0.52
        k.yaw = k.yaw + effective_steer * turn_rate * 1.18 * dt
        local ice_bonus = (k.surface == "ice") and 1.35 or 1.0
        k.drift_time = k.drift_time + dt * k.stats.drift_charge_mult * ice_bonus
        for t = 3, 1, -1 do
            if k.drift_time >= config.DRIFT_TIERS[t].time then
                k.drift_tier = t
                break
            end
        end
    else
        local spd_factor = clamp(math.abs(k.speed) / 8.0, 0.25, 1.0)
        local rev_sign = k.speed < -0.5 and -1 or 1
        k.yaw = k.yaw + steer_in * turn_rate * spd_factor * rev_sign * dt
    end

    -- 4. Acceleration & Braking
    local th = clamp(input.throttle or 0, -1, 1)
    if k.drill_timer > 0 then th = 1.0 end
    if th > 0.05 then
        local boost_acc = (k.boost_timer > 0 or k.drill_timer > 0) and 1.7 or 1.0
        k.speed = k.speed + accel * boost_acc * th * dt
    elseif th < -0.05 then
        if k.speed > 1.0 then
            k.speed = k.speed - accel * 2.1 * dt
        else
            k.speed = k.speed + accel * 0.6 * th * dt
        end
    else
        k.speed = k.speed * math.max(0, 1.0 - dt * 1.8)
    end

    local max_rev = -12.0
    if k.speed > v_max then
        k.speed = k.speed - (k.speed - v_max) * math.min(1, dt * 4.5)
    elseif k.speed < max_rev then
        k.speed = max_rev
    end

    -- Forward & Right vectors (Note: in our yaw convention, yaw=0 faces +Z; turning left increases yaw or decreases?
    -- Check Defold Y-up right-hand rotation: quat_rotation_y(yaw) rotates +Z=(0,0,1) to (sin(yaw), 0, cos(yaw))!
    -- Wait: steering RIGHT (+1) should turn clockwise from top-down, which decreases yaw in RH Y-up!
    -- Let's make yaw positive = turn left (+X? Wait: sin(+yaw) > 0 is +X, wait: top-down looking down -Y, +Z is up, +X is LEFT if looking from -Z! Actually looking along +Z: right is -X! Let's check!)
    -- Standard RH coordinates: X right when facing -Z, X left when facing +Z! Let's verify:
    -- Let forward = (sin(yaw), 0, cos(yaw)). Up = (0, 1, 0).
    -- Right = forward x up = (-cos(yaw), 0, sin(yaw))! Wait: at yaw=0, fwd=(0,0,1), up=(0,1,0), fwd x up = (-1, 0, 0)!
    -- So steering RIGHT (+1) decreases yaw (yaw = yaw - steer*dt -> sin(-d)<0 -> -X which is RIGHT when camera is behind at -Z looking toward +Z)!
    -- Wait: let's correct line 193/202 to use `k.yaw = k.yaw - ...` so steer=+1 (D / Right Arrow) moves toward screen RIGHT!
    -- Let's keep `fwd = (sin(yaw), 0, cos(yaw))` and check camera: camera at `pos - fwd*dist`, looking at `pos`, up = `(0,1,0)`:
    -- View right = normalize(cross(fwd, up)) = (-cos(yaw), 0, sin(yaw)). At yaw=0: view right = (-1, 0, 0)!
    -- Wait: if steer = +1 moves toward view right (-1, 0, 0), then `sin(yaw)` must become negative, so `yaw` MUST DECREASE on right steer!
    -- Let's make sure we invert steer sign on yaw right below!

    local sy = math.sin(k.yaw)
    local cy = math.cos(k.yaw)
    v_fwd.x, v_fwd.y, v_fwd.z = sy, 0, cy
    v_rgt.x, v_rgt.y, v_rgt.z = -cy, 0, sy

    -- Blend horizontal velocity toward forward direction using surface grip
    local target_vx = v_fwd.x * k.speed
    local target_vz = v_fwd.z * k.speed
    local lat_blend = clamp(grip * dt * (k.drifting and 0.52 or 1.0), 0, 1)
    k.vel.x = k.vel.x + (target_vx - k.vel.x) * lat_blend
    k.vel.z = k.vel.z + (target_vz - k.vel.z) * lat_blend

    -- 5. Front whisker raycasts (player gets 3 rays, bots get 1-2 rays) for wall slide & destructibles
    local ray_angles = k.is_player and RAYS_PLAYER or RAYS_BOT
    local ray_len = 1.95
    v_from.x, v_from.y, v_from.z = k.pos.x, k.pos.y + 0.75, k.pos.z

    for i = 1, #ray_angles do
        local a = k.yaw + ray_angles[i]
        local rx, rz = math.sin(a), math.cos(a)
        v_to.x = v_from.x + rx * ray_len
        v_to.y = v_from.y
        v_to.z = v_from.z + rz * ray_len
        local w_hit = physics.raycast(v_from, v_to, WALL_GROUPS)
        if w_hit then
            if w_hit.group == GRP_DESTR then
                events.destructible_hit_id = w_hit.id
                events.destructible_hit_pos = w_hit.position
                -- If we don't smash through, KartCombat or caller handles bounce; if smashed, don't block!
            elseif w_hit.group == GRP_WALL then
                events.wall_hit = true
                events.wall_pos = w_hit.position
                local nx, nz = w_hit.normal.x, w_hit.normal.z
                local nlen = math.sqrt(nx * nx + nz * nz)
                if nlen > 0.01 then
                    nx, nz = nx / nlen, nz / nlen
                    -- Push out of wall
                    local push = (1.0 - w_hit.fraction) * ray_len * 0.65
                    k.pos.x = k.pos.x + nx * push
                    k.pos.z = k.pos.z + nz * push
                    -- Project velocity onto wall tangent for smooth sliding
                    local vn = k.vel.x * nx + k.vel.z * nz
                    if vn < 0 then
                        k.vel.x = (k.vel.x - vn * nx) * config.WALL_SLIDE_DAMP
                        k.vel.z = (k.vel.z - vn * nz) * config.WALL_SLIDE_DAMP
                        k.speed = k.speed * 0.94
                    end
                end
            end
        end
    end

    -- Integrate XZ
    k.pos.x = k.pos.x + k.vel.x * dt
    k.pos.z = k.pos.z + k.vel.z * dt

    -- Visual slope pitch & steering angle
    if k.grounded then
        local slope = -(k.ground_normal.x * v_fwd.x + k.ground_normal.z * v_fwd.z)
        local target_pitch = clamp(math.asin(clamp(slope, -0.7, 0.7)), -0.5, 0.5)
        k.pitch = k.pitch + (target_pitch - k.pitch) * math.min(1, dt * 12.0)
    end

    local target_vis_steer = steer_in * 0.42
    k.steer_visual = k.steer_visual + (target_vis_steer - k.steer_visual) * math.min(1, dt * 12.0)
    k.wheel_spin = k.wheel_spin + k.speed * dt * 2.2
end

-- Fix steering sign cleanly in step_with_steer: wrap yaw turn so steer=+1 turns right (-yaw)
local raw_step = M.step
function M.step(k, input, dt, events)
    -- Invert steer for RH Y-up forward=(sin yaw, 0, cos yaw) while keeping drift_dir consistent
    local orig_steer = input.steer or 0
    input.steer = -orig_steer
    raw_step(k, input, dt, events)
    input.steer = orig_steer
    -- Visual drift angle aligns with actual turn direction
    k.visual_yaw = k.yaw + (k.drifting and (-k.drift_dir * config.DRIFT_VISUAL_ANGLE) or 0)
end

return M
