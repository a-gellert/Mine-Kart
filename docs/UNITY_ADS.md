# Unity Ads (Android / iOS)

Native Android and iOS builds use the community Defold extension
[DefVideoAds](https://github.com/AGulev/defold-extension-unity-ads) (Unity Ads SDK 4.21.0).
It is an independent plugin and is not endorsed or sponsored by Unity Technologies.

HTML5 builds are unaffected: Poki and Playgama Bridge keep handling web ads, and the
web release scripts remove the native dependency from the bundle.

## What is wired up

| File | Purpose |
| --- | --- |
| `game.project` | `dependencies#4` points at DefVideoAds `4.21.1`; the `[unityads]` section holds the setup |
| `modules/unity_ads.lua` | Adapter: init, preload, interstitial, rewarded video, banners, timeouts, retries |
| `modules/platform.lua` | Routes `try_commercial_break()` / `rewarded_break()` to Unity Ads on native builds |

`platform.init()` (called from `main/main.script`) initializes the SDK automatically.

## Configuration

All keys live in `game.project` under `[unityads]`:

| Key | Default | Meaning |
| --- | --- | --- |
| `enabled` | `1` | Master switch for the Unity Ads adapter |
| `android_game_id` | `5445343` | Unity Ads Game ID for Android |
| `ios_game_id` | empty | Unity Ads Game ID for iOS |
| `interstitial_placement` | `Interstitial_Android` | Placement ID used for interstitials |
| `rewarded_placement` | `Rewarded_Android` | Placement ID used for rewarded video |
| `banner_placement` | empty | Placement ID used for banners; empty disables banners |
| `test_mode` | `1` | Enables Unity test mode and verbose SDK logging |
| `request_idfa_on_start` | `0` | iOS only: request App Tracking Transparency permission during init |
| `banner_width` | `320` | Banner width passed to Unity Ads |
| `banner_height` | `50` | Banner height passed to Unity Ads |
| `banner_position` | `top_center` | `top_left`, `top_center`, `top_right`, `bottom_left`, `bottom_center`, `bottom_right`, `center` |
| `tracking_usage_description` | game copy | iOS `NSUserTrackingUsageDescription` text (declared by the extension) |

### Getting the Game IDs

1. Open the [Unity Ads dashboard](https://dashboard.unity.com/) and select your project.
2. Copy the **Game ID** for Android and iOS into `android_game_id` / `ios_game_id`.
3. Create placements with the IDs above (or change the placement keys in `game.project`).
4. For a production build set `test_mode = 0` and make sure both Game IDs are filled in.

When a Game ID is empty **and** `test_mode = 1`, the adapter falls back to Unity's
public test projects (`1401815` on Android, `1425385` on iOS) so integration can be
tested immediately. With `test_mode = 0` and an empty Game ID the SDK is not
initialized and ads fail closed.

Android is already configured with Game ID `5445343` and the
`Interstitial_Android` / `Rewarded_Android` placements. `test_mode` is still `1`
(test ads); set it to `0` for production once the placements are verified.

## Runtime API

`modules/unity_ads.lua` can be used directly from game code:

```lua
local unity_ads = require("modules.unity_ads")

-- Optional explicit init; platform.init() already does this.
unity_ads.init(function(ok)
    print("Unity Ads ready:", ok, unity_ads.get_version())
end)

-- Interstitial: callback fires when the ad is over (or immediately with false).
unity_ads.show_interstitial(function(shown)
    print("interstitial finished:", shown)
end)

-- Rewarded video: true only when the user watched the ad to completion.
unity_ads.show_rewarded(function(granted)
    if granted then
        -- grant the reward
    end
end)

-- Banners (optional).
unity_ads.set_banner_position("bottom_center")
unity_ads.show_banner()
unity_ads.hide_banner()      -- keeps the loaded banner for later
unity_ads.unload_banner()    -- releases it completely

-- iOS ATT prompt (optional).
unity_ads.request_idfa(function(status)
    print("IDFA status:", status)
end)
```

The adapter serializes fullscreen ads: a second request while one is showing returns
`false` immediately. Placements are preloaded on init and refilled after each ad.
Load and show operations have watchdogs, so a stuck ad cannot freeze the game flow.
Interstitial requests never block a race transition: if no interstitial is preloaded,
the transition continues and the placement is refilled for next time.

## Build notes

- Android: the extension adds `com.unity3d.ads:unity-ads:4.21.0` from Maven Central and
  merges the required activities and the `AD_ID` permission. The Defold build server
  compiles it automatically.
- iOS: `4.21.1` uses Unity's Swift package instead of CocoaPods, so the build server
  must support Swift Package Manager. Minimum iOS version is 13.0.
- Web: `tools/build_release.js` replaces the dependency list and therefore does not
  bundle the native extension. A debug HTML5 build still resolves it, but only the
  stub (unsupported-platform) code is compiled.
- The extension mutes the `master` sound group while a fullscreen ad is visible;
  `modules/platform.lua` additionally pauses game audio and gameplay around ads.

## Release checklist

- [ ] Fill `android_game_id` and `ios_game_id`.
- [ ] Create the placements referenced by `interstitial_placement`, `rewarded_placement`
      (and `banner_placement` if banners are used).
- [ ] Set `test_mode = 0`.
- [ ] Verify the ads on a real device with a release build.
- [ ] Add your own consent flow if the target stores require one; the extension does
      not provide a consent dialog.
