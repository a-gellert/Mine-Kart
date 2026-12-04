-- GameAnalytics adapter (GameAnalytics/GA-SDK-DEFOLD 5.0.0).
-- The extension starts by itself when keys are present in game.project under [gameanalytics].
-- This module is a safe, no-op wrapper: analytics must never break gameplay.
--
-- Current setup only has Android keys. Add game_key_<platform>/secret_key_<platform>
-- for iOS or HTML5 to enable those builds too.

local M = {}

local SCRIPT_API = "gameanalytics"
local SDK_NAME = "unityads"

local checked = false
local available = false
local platform = nil

local function detect_platform()
    local system_name = (sys.get_sys_info() or {}).system_name or ""
    if system_name == "Android" then
        return "android"
    elseif system_name == "iPhone OS" then
        return "ios"
    elseif system_name == "HTML5" then
        return "html5"
    elseif system_name == "Darwin" then
        return "osx"
    elseif system_name == "Windows" then
        return "windows"
    elseif system_name == "Linux" then
        return "linux"
    end
    return nil
end

local function config_value(key)
    if not platform then
        return nil
    end
    local value = sys.get_config_string("gameanalytics." .. key .. "_" .. platform, "")
    if value == nil or value == "" then
        return nil
    end
    return value
end

local function api()
    return rawget(_G, SCRIPT_API)
end

local function call(method, options)
    local ga = api()
    if not ga or not ga[method] then
        return false
    end
    local ok, err = pcall(ga[method], options)
    if not ok then
        print("[analytics] " .. method .. " failed: " .. tostring(err))
    end
    return ok
end

function M.get_platform()
    if not platform then
        platform = detect_platform()
    end
    return platform
end

-- True only when the extension is present and this platform has both keys.
function M.is_available()
    if checked then
        return available
    end
    checked = true
    M.get_platform()
    available = api() ~= nil
        and config_value("game_key") ~= nil
        and config_value("secret_key") ~= nil
    return available
end

function M.get_sdk_version()
    local ga = api()
    return ga and "GameAnalytics 5.0.0" or nil
end

-- Race progression: progression01 = mode, progression02 = track, progression03 = race number.
function M.progression_start(mode, track, race_num)
    if not M.is_available() then return end
    call("addProgressionEvent", {
        progressionStatus = "Start",
        progression01 = tostring(mode or "race"),
        progression02 = tostring(track or "unknown"),
        progression03 = "race_" .. tostring(race_num or 0),
    })
end

function M.progression_complete(mode, track, race_num, rank, coins)
    if not M.is_available() then return end
    local score = tonumber(coins) or 0
    call("addProgressionEvent", {
        progressionStatus = "Complete",
        progression01 = tostring(mode or "race"),
        progression02 = tostring(track or "unknown"),
        progression03 = "race_" .. tostring(race_num or 0),
        score = score > 0 and score or nil,
    })
    if rank then
        M.design("race_rank:" .. tostring(mode or "race"), rank)
    end
end

-- Coins earned from a race (Source). Sinks can be added later with flowType = "Sink".
function M.resource_source(currency, amount, item_type, item_id)
    if not M.is_available() then return end
    amount = math.floor(tonumber(amount) or 0)
    if amount <= 0 then return end
    call("addResourceEvent", {
        flowType = "Source",
        currency = tostring(currency),
        amount = amount,
        itemType = tostring(item_type),
        itemId = tostring(item_id),
    })
end

function M.design(event_id, value)
    if not M.is_available() then return end
    call("addDesignEvent", {
        eventId = tostring(event_id),
        value = value,
    })
end

function M.error_event(severity, message)
    if not M.is_available() then return end
    call("addErrorEvent", {
        severity = tostring(severity or "Error"),
        message = tostring(message or "Unknown error"),
    })
end

-- adAction: Clicked | Show | FailedShow | RewardReceived
-- adType:   Video | RewardedVideo | Playable | Interstitial | OfferWall | Banner
function M.ad_event(action, ad_type, placement, no_ad_reason)
    if not M.is_available() then return end
    local options = {
        adAction = tostring(action),
        adType = tostring(ad_type),
        adSdkName = SDK_NAME,
        adPlacement = tostring(placement or ""),
    }
    if action == "FailedShow" and no_ad_reason then
        options.noAdReason = tostring(no_ad_reason)
    end
    call("addAdEvent", options)
end

return M
