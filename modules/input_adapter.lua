-- Unified input adapter for Desktop Keyboard and Mobile Web Touch HUD (with auto-throttle).
local platform = require("modules.platform")

local M = {}

local device = platform.is_mobile() and "touch" or "desktop"

local key_state = {
    left = false,
    right = false,
    throttle = false,
    brake = false,
    drift = false,
}

local touch_state = {
    left = false,
    right = false,
    brake = false,
    drift = false,
}

local edges = {
    drift_pressed = false,
    fire = false,
    fire_back = false,
}

function M.get_device()
    return device
end

function M.set_device(d)
    if d == "touch" or d == "desktop" then
        device = d
    end
end

function M.on_key_input(action_id, action)
    if action.pressed then device = "desktop" end
    if action_id == hash("steer_left") or action_id == hash("gp_left") then
        key_state.left = not action.released
    elseif action_id == hash("steer_right") or action_id == hash("gp_right") then
        key_state.right = not action.released
    elseif action_id == hash("throttle") then
        key_state.throttle = not action.released
    elseif action_id == hash("brake") then
        key_state.brake = not action.released
    elseif action_id == hash("drift") then
        if action.pressed then edges.drift_pressed = true end
        key_state.drift = not action.released
    elseif action_id == hash("fire") and action.pressed then
        if key_state.brake then
            edges.fire_back = true
        else
            edges.fire = true
        end
    elseif action_id == hash("fire_back") and action.pressed then
        edges.fire_back = true
    end
end

function M.set_touch_buttons(left, right, brake, drift)
    if left or right or brake or drift then device = "touch" end
    if drift and not touch_state.drift then
        edges.drift_pressed = true
    end
    touch_state.left = left
    touch_state.right = right
    touch_state.brake = brake
    touch_state.drift = drift
end

function M.trigger_fire(back)
    if back then edges.fire_back = true
    else edges.fire = true end
end

local out = { steer = 0, throttle = 0, drift = false, drift_pressed = false, fire = false, fire_back = false }

function M.sample()
    local left = key_state.left or touch_state.left
    local right = key_state.right or touch_state.right
    out.steer = (right and 1 or 0) - (left and 1 or 0)

    if device == "touch" then
        -- Mobile auto-throttle by default; hold brake button to slow/reverse
        out.throttle = touch_state.brake and -1 or 1
    else
        if key_state.brake then out.throttle = -1
        elseif key_state.throttle then out.throttle = 1
        else out.throttle = 0 end
    end

    out.drift = key_state.drift or touch_state.drift
    out.drift_pressed = edges.drift_pressed
    out.fire = edges.fire
    out.fire_back = edges.fire_back
    return out
end

function M.clear_edges()
    edges.drift_pressed = false
    edges.fire = false
    edges.fire_back = false
end

function M.reset()
    key_state.left, key_state.right, key_state.throttle, key_state.brake, key_state.drift = false, false, false, false, false
    touch_state.left, touch_state.right, touch_state.brake, touch_state.drift = false, false, false, false
    M.clear_edges()
end

return M
