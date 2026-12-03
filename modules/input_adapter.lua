-- Unified input adapter for Desktop Keyboard, Gamepad and Mobile Touch HUD (with auto-throttle).
local platform = require("modules.platform")

local M = {}

-- Only real keyboard / gamepad bindings may switch the control scheme to desktop.
-- Touch and mouse actions must be ignored here: on Android every finger tap also raises
-- the emulated mouse "touch" action, and treating it as a desktop key used to hide the
-- on-screen touch UI in the middle of a race (the pads would flip back to "desktop").
local DESKTOP_ACTIONS = {
    [hash("steer_left")] = true,
    [hash("steer_right")] = true,
    [hash("throttle")] = true,
    [hash("brake")] = true,
    [hash("drift")] = true,
    [hash("fire")] = true,
    [hash("fire_back")] = true,
    [hash("gp_left")] = true,
    [hash("gp_right")] = true,
    [hash("gp_up")] = true,
    [hash("gp_down")] = true,
}

-- Last actively used scheme. nil means "auto" -> mobile devices start in touch mode.
local device = nil
-- Sticky hint that a real touchscreen is present (mobile web with a desktop UA,
-- touchscreen laptops, emulated QA runs). Native mobile is detected by platform.
local touch_detected = false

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
    if device then return device end
    return platform.is_mobile() and "touch" or "desktop"
end

-- True while the on-screen pads should be visible. This is intentionally independent
-- from `get_device()`: plugging a gamepad into an Android phone switches the driving
-- controls to the pad but must not hide the pads from a player who goes back to touch.
function M.is_touch_ui()
    return touch_detected or platform.is_mobile() or device == "touch"
end

function M.set_device(d)
    if d == "touch" then
        device = "touch"
        touch_detected = true
    elseif d == "desktop" then
        device = "desktop"
        if not platform.is_mobile() then touch_detected = false end
    end
end

-- Called on any TOUCH_MULTI event, even if it misses every pad: a real touchscreen
-- should reveal the touch UI instead of leaving the player without controls.
function M.mark_touch()
    device = "touch"
    touch_detected = true
end

function M.on_key_input(action_id, action)
    if action.pressed and DESKTOP_ACTIONS[action_id] then
        device = "desktop"
        -- On a phone/tablet the pads stay visible even if a keyboard/gamepad is used.
        if not platform.is_mobile() then touch_detected = false end
    end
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
    if left or right or brake or drift then M.mark_touch() end
    if drift and not touch_state.drift then
        edges.drift_pressed = true
    end
    touch_state.left = left
    touch_state.right = right
    touch_state.brake = brake
    touch_state.drift = drift
end

function M.get_touch_state()
    return touch_state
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

    if M.get_device() == "touch" then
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
