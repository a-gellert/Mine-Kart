-- Chase 3D camera with dynamic FOV (65 -> 80 deg), Screen Shake, Hit Stop, and Garage Orbit camera.
local fx = require("modules.fx")

local M = {}

local cam_pos = vmath.vector3(0, 6, -12)
local cam_look = vmath.vector3(0, 1, 0)
local shake_timer = 0
local shake_amp = 0
local hit_stop_timer = 0
local current_fov = 65.0

-- Garage orbit state
local orbit_yaw = 0.65
local orbit_pitch = 0.38
local orbit_dist = 7.4

local last_view = vmath.matrix4()
local last_proj = vmath.matrix4()
local UP = vmath.vector3(0, 1, 0)
local msg_cam = { view = last_view, projection = last_proj }

function M.trigger_shake(amp, dur)
    shake_amp = math.max(shake_amp, amp or 0.45)
    shake_timer = math.max(shake_timer, dur or 0.16)
end

function M.trigger_hit_stop(dur)
    hit_stop_timer = math.max(hit_stop_timer, dur or 0.032)
end

function M.step_hit_stop(dt)
    if hit_stop_timer > 0 then
        hit_stop_timer = math.max(0, hit_stop_timer - dt)
        return true
    end
    return false
end

function M.get_pos()
    return cam_pos
end

function M.get_inv_vp()
    return vmath.inv(last_proj * last_view)
end

local function push_camera(fov_deg)
    local w, h = window.get_size()
    w = math.max(1, w or 1280)
    h = math.max(1, h or 720)
    last_view = vmath.matrix4_look_at(cam_pos, cam_look, UP)
    last_proj = vmath.matrix4_perspective(math.rad(fov_deg), w / h, 0.3, 600.0)
    msg_cam.view = last_view
    msg_cam.projection = last_proj
    msg.post("@render:", "set_voxel_camera", msg_cam)
    fx.set_camera(cam_pos.x, cam_pos.y, cam_pos.z, cam_look.x, cam_look.z)
end

-- Chase rig tuned so the player kart sits in the lower third of the frame (center ~69% from top)
-- while the road ahead stays visible: lower & closer camera, look target further down the track.
local CAM_DIST = 8.6
local CAM_DIST_BOOST = 8.0
local CAM_HEIGHT = 3.7
local LOOK_AHEAD = 9.0
local LOOK_HEIGHT = 1.5

function M.reset_race_camera(kart)
    local fx, fz = math.sin(kart.yaw), math.cos(kart.yaw)
    cam_pos.x = kart.pos.x - fx * CAM_DIST
    cam_pos.y = kart.pos.y + CAM_HEIGHT
    cam_pos.z = kart.pos.z - fz * CAM_DIST
    cam_look.x = kart.pos.x + fx * LOOK_AHEAD
    cam_look.y = kart.pos.y + LOOK_HEIGHT
    cam_look.z = kart.pos.z + fz * LOOK_AHEAD
    current_fov = 65.0
    shake_timer = 0
    shake_amp = 0
    push_camera(current_fov)
end

function M.update_race(kart, dt)
    if not kart then return end
    local fx, fz = math.sin(kart.yaw), math.cos(kart.yaw)

    local boosting = (kart.boost_timer > 0 or kart.drill_timer > 0)
    local target_fov = boosting and 80.0 or (65.0 + math.min(6.0, math.max(0, kart.speed - 20.0) * 0.35))
    current_fov = current_fov + (target_fov - current_fov) * math.min(1, dt * 6.0)

    local dist = boosting and CAM_DIST_BOOST or CAM_DIST
    local desired_x = kart.pos.x - fx * dist
    local desired_y = kart.pos.y + CAM_HEIGHT
    local desired_z = kart.pos.z - fz * dist

    local lerp = math.min(1, dt * 10.5)
    cam_pos.x = cam_pos.x + (desired_x - cam_pos.x) * lerp
    cam_pos.y = cam_pos.y + (desired_y - cam_pos.y) * lerp
    cam_pos.z = cam_pos.z + (desired_z - cam_pos.z) * lerp

    local look_x = kart.pos.x + fx * LOOK_AHEAD
    local look_y = kart.pos.y + LOOK_HEIGHT
    local look_z = kart.pos.z + fz * LOOK_AHEAD
    cam_look.x = cam_look.x + (look_x - cam_look.x) * math.min(1, dt * 14.0)
    cam_look.y = cam_look.y + (look_y - cam_look.y) * math.min(1, dt * 14.0)
    cam_look.z = cam_look.z + (look_z - cam_look.z) * math.min(1, dt * 14.0)

    if shake_timer > 0 then
        shake_timer = math.max(0, shake_timer - dt)
        local mag = shake_amp * (shake_timer / 0.16)
        cam_pos.x = cam_pos.x + (math.random() * 2 - 1) * mag
        cam_pos.y = cam_pos.y + (math.random() * 2 - 1) * mag
        if shake_timer == 0 then shake_amp = 0 end
    end

    push_camera(current_fov)
end

function M.orbit_garage(dx, dy, zoom_delta)
    orbit_yaw = orbit_yaw - (dx or 0) * 0.008
    orbit_pitch = math.max(0.12, math.min(1.15, orbit_pitch + (dy or 0) * 0.006))
    if zoom_delta and zoom_delta ~= 0 then
        orbit_dist = math.max(4.8, math.min(11.0, orbit_dist - zoom_delta * 0.6))
    end
end

function M.reset_garage_orbit()
    orbit_yaw = 0.68
    orbit_pitch = 0.36
    orbit_dist = 7.4
end

function M.update_garage(dt)
    local cp = math.cos(orbit_pitch)
    local sp = math.sin(orbit_pitch)
    cam_pos.x = math.sin(orbit_yaw) * cp * orbit_dist
    cam_pos.y = 0.8 + sp * orbit_dist
    cam_pos.z = math.cos(orbit_yaw) * cp * orbit_dist
    cam_look.x, cam_look.y, cam_look.z = 0, 0.95, 0
    push_camera(52.0)
end

return M
