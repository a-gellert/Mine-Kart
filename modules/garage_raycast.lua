-- 3D DDA voxel raycast on the 9x7x13 garage grid with camera matrix unproject (no colliders).
local config = require("data.config")
local presets = require("data.karts_presets")

local M = {}

local W = config.GRID_W
local H = config.GRID_H
local L = config.GRID_L
local VS = config.VOXEL_SIZE
local OFF_X = (W + 1) * 0.5
local OFF_Y = 0.25
local OFF_Z = (L + 1) * 0.5

-- Grid world-space AABB
local MIN_X = (1 - OFF_X - 0.5) * VS
local MAX_X = (W - OFF_X + 0.5) * VS
local MIN_Y = OFF_Y
local MAX_Y = OFF_Y + H * VS
local MIN_Z = (1 - OFF_Z - 0.5) * VS
local MAX_Z = (L - OFF_Z + 0.5) * VS

-- Unproject screen coordinates (0..win_w, 0..win_h) into world ray (origin, dir)
function M.screen_to_ray(sx, sy, win_w, win_h, inv_vp)
    local ndc_x = (sx / math.max(1, win_w)) * 2.0 - 1.0
    local ndc_y = (sy / math.max(1, win_h)) * 2.0 - 1.0
    local p_near = inv_vp * vmath.vector4(ndc_x, ndc_y, -1.0, 1.0)
    local p_far  = inv_vp * vmath.vector4(ndc_x, ndc_y,  1.0, 1.0)
    local inv_wn = 1.0 / (math.abs(p_near.w) > 1e-6 and p_near.w or 1.0)
    local inv_wf = 1.0 / (math.abs(p_far.w) > 1e-6 and p_far.w or 1.0)
    local near3 = vmath.vector3(p_near.x * inv_wn, p_near.y * inv_wn, p_near.z * inv_wn)
    local far3  = vmath.vector3(p_far.x * inv_wf, p_far.y * inv_wf, p_far.z * inv_wf)
    local dir = vmath.normalize(far3 - near3)
    return near3, dir
end

-- Ray-AABB slab test
local function intersect_aabb(ro, rd)
    local tmin, tmax = 0.0, 100.0
    local axes = {
        { ro.x, rd.x, MIN_X, MAX_X },
        { ro.y, rd.y, MIN_Y, MAX_Y },
        { ro.z, rd.z, MIN_Z, MAX_Z },
    }
    local enter_nx, enter_ny, enter_nz = 0, 1, 0
    for a = 1, 3 do
        local o, d, mn, mx = axes[a][1], axes[a][2], axes[a][3], axes[a][4]
        if math.abs(d) < 1e-6 then
            if o < mn or o > mx then return nil end
        else
            local invd = 1.0 / d
            local t1 = (mn - o) * invd
            local t2 = (mx - o) * invd
            local s = -1
            if t1 > t2 then t1, t2 = t2, t1; s = 1 end
            if t1 > tmin then
                tmin = t1
                enter_nx = (a == 1) and s or 0
                enter_ny = (a == 2) and s or 0
                enter_nz = (a == 3) and s or 0
            end
            if t2 < tmax then tmax = t2 end
            if tmin > tmax then return nil end
        end
    end
    return tmin, enter_nx, enter_ny, enter_nz
end

-- Fast 3D DDA traversal across 9x7x13 voxel grid
-- Returns hit = { hx, hy, hz, px, py, pz, is_core } or nil
function M.raycast_grid(ro, rd, blueprint)
    local t_enter, nx, ny, nz = intersect_aabb(ro, rd)
    if not t_enter then return nil end

    local start_t = math.max(0, t_enter + 0.001)
    local p = ro + rd * start_t

    local gx = math.max(1, math.min(W, math.floor((p.x - MIN_X) / VS) + 1))
    local gy = math.max(1, math.min(H, math.floor((p.y - MIN_Y) / VS) + 1))
    local gz = math.max(1, math.min(L, math.floor((p.z - MIN_Z) / VS) + 1))

    local step_x = rd.x >= 0 and 1 or -1
    local step_y = rd.y >= 0 and 1 or -1
    local step_z = rd.z >= 0 and 1 or -1

    local t_delta_x = math.abs(rd.x) > 1e-6 and (VS / math.abs(rd.x)) or 1e9
    local t_delta_y = math.abs(rd.y) > 1e-6 and (VS / math.abs(rd.y)) or 1e9
    local t_delta_z = math.abs(rd.z) > 1e-6 and (VS / math.abs(rd.z)) or 1e9

    local next_bx = MIN_X + (gx - (step_x > 0 and 0 or 1)) * VS
    local next_by = MIN_Y + (gy - (step_y > 0 and 0 or 1)) * VS
    local next_bz = MIN_Z + (gz - (step_z > 0 and 0 or 1)) * VS

    local t_max_x = math.abs(rd.x) > 1e-6 and ((next_bx - p.x) / rd.x) or 1e9
    local t_max_y = math.abs(rd.y) > 1e-6 and ((next_by - p.y) / rd.y) or 1e9
    local t_max_z = math.abs(rd.z) > 1e-6 and ((next_bz - p.z) / rd.z) or 1e9

    local lnx, lny, lnz = nx, ny, nz

    for _ = 1, 40 do
        if gx < 1 or gx > W or gy < 1 or gy > H or gz < 1 or gz > L then break end
        local k = presets.key(gx, gy, gz)
        local is_core = presets.CORE_MAP[k] ~= nil
        local has_block = (blueprint and blueprint[k] ~= nil)
        if is_core or has_block then
            return {
                hx = gx, hy = gy, hz = gz,
                px = gx + lnx, py = gy + lny, pz = gz + lnz,
                is_core = is_core,
            }
        end
        if t_max_x < t_max_y then
            if t_max_x < t_max_z then
                gx = gx + step_x
                t_max_x = t_max_x + t_delta_x
                lnx, lny, lnz = -step_x, 0, 0
            else
                gz = gz + step_z
                t_max_z = t_max_z + t_delta_z
                lnx, lny, lnz = 0, 0, -step_z
            end
        else
            if t_max_y < t_max_z then
                gy = gy + step_y
                t_max_y = t_max_y + t_delta_y
                lnx, lny, lnz = 0, -step_y, 0
            else
                gz = gz + step_z
                t_max_z = t_max_z + t_delta_z
                lnx, lny, lnz = 0, 0, -step_z
            end
        end
    end
    return nil
end

return M
