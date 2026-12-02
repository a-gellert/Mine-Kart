-- 3 AI bot archetypes (Speedster, Rammer, Sniper) + Boss controller + soft rubber-banding.
local M = {}

local out_input = { steer = 0, throttle = 1, drift = false, drift_pressed = false, fire = false, fire_back = false }

local function wrap_angle(a)
    while a > math.pi do a = a - math.pi * 2 end
    while a < -math.pi do a = a + math.pi * 2 end
    return a
end

function M.compute_input(kart, all_karts, player_kart, ctx)
    out_input.steer = 0
    out_input.throttle = 1
    out_input.drift = false
    out_input.drift_pressed = false
    out_input.fire = false
    out_input.fire_back = false

    if kart.eliminated or kart.respawn_timer > 0 then
        out_input.throttle = 0
        return out_input
    end

    -- Target waypoint
    local tx, tz = 0, 0
    if ctx.is_derby then
        -- In Voxel Derby, orbit inside safe radius & hunt nearest rival
        local rad2 = kart.pos.x * kart.pos.x + kart.pos.z * kart.pos.z
        if rad2 > 220 then
            tx, tz = 0, 0
        else
            local best, bd2 = nil, 9999
            for i = 1, #all_karts do
                local o = all_karts[i]
                if o ~= kart and not o.eliminated then
                    local dx, dz = o.pos.x - kart.pos.x, o.pos.z - kart.pos.z
                    local d2 = dx * dx + dz * dz
                    if d2 < bd2 then bd2 = d2; best = o end
                end
            end
            if best then
                tx, tz = best.pos.x, best.pos.z
            else
                tx, tz = math.sin(socket.gettime() + kart.slot) * 8, math.cos(socket.gettime() + kart.slot) * 8
            end
        end
    else
        local cps = ctx.checkpoints
        local nxt = (kart.cp_idx % #cps) + 1
        local cp = cps[nxt]
        -- Right perpendicular vector to checkpoint forward
        local rx, rz = -cp.fz, cp.fx
        local lat = kart.ai_offset or 0

        -- Archetype steering tweaks
        if kart.ai_role == "rammer" and player_kart and not player_kart.eliminated then
            local dx = player_kart.pos.x - kart.pos.x
            local dz = player_kart.pos.z - kart.pos.z
            if (dx * dx + dz * dz) < 180 then
                tx, tz = player_kart.pos.x, player_kart.pos.z
            else
                tx, tz = cp.x + rx * lat, cp.z + rz * lat
            end
        elseif kart.ai_role == "sniper" and ctx.item_boxes then
            local best_box, bd2 = nil, 280
            for i = 1, #ctx.item_boxes do
                local b = ctx.item_boxes[i]
                if b.active then
                    local dx, dz = b.x - kart.pos.x, b.z - kart.pos.z
                    local dot = dx * math.sin(kart.yaw) + dz * math.cos(kart.yaw)
                    local d2 = dx * dx + dz * dz
                    if dot > 0 and d2 < bd2 then bd2 = d2; best_box = b end
                end
            end
            if best_box and not kart.weapon then
                tx, tz = best_box.x, best_box.z
            else
                tx, tz = cp.x + rx * lat, cp.z + rz * lat
            end
        else
            tx, tz = cp.x + rx * lat, cp.z + rz * lat
        end
    end

    local desired_yaw = math.atan2(tx - kart.pos.x, tz - kart.pos.z)
    local err = wrap_angle(desired_yaw - kart.yaw)

    -- Inverted sign matches kart_raycast steer (+1 = right = -yaw)
    local steer = math.max(-1, math.min(1, -err * 1.85))
    out_input.steer = steer

    -- Speedster drifts around tight turns
    if kart.ai_role == "speedster" and math.abs(err) > 0.45 and kart.speed > 18.0 then
        out_input.drift = true
    end

    -- Soft Rubber-Banding relative to player
    local throttle = 0.94
    if kart.is_player then
        throttle = 1.0 -- QA autopilot / Pickaxe-Drill autopilot drive the player flat out
    elseif ctx.is_intro then
        throttle = 0.72 -- gentle pace for first 60s onboarding race!
    elseif kart.ai_role == "boss" then
        throttle = 0.98
    elseif player_kart and not ctx.is_derby then
        local diff = kart.progress - player_kart.progress
        if diff > 150 then -- > ~60m ahead
            throttle = 0.88 -- -5% pace
        elseif diff < -180 then
            throttle = 1.06 -- +6% catchup
        end
    end
    out_input.throttle = math.min(1.0, throttle)

    -- Fire held gadget after a short natural delay
    if kart.weapon then
        kart.ai_fire_delay = (kart.ai_fire_delay or (0.8 + math.random() * 1.4)) - (ctx.dt or 0.016)
        if kart.ai_fire_delay <= 0 then
            out_input.fire = true
            kart.ai_fire_delay = nil
        end
    end

    return out_input
end

return M
