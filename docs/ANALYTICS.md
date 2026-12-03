# GameAnalytics

Native and web builds use the official Defold SDK
[GA-SDK-DEFOLD 5.0.0](https://github.com/GameAnalytics/GA-SDK-DEFOLD) (GameAnalytics SDK 5.x).

The SDK starts automatically at boot when the platform has a game key and secret key in
`game.project`. No init call is required.

## What is wired up

| File | Purpose |
| --- | --- |
| `game.project` | `dependencies#5` points at GameAnalytics 5.0.0; the `[gameanalytics]` section holds the keys |
| `modules/analytics.lua` | Safe wrapper: progression, resource, design, error and ad events |
| `modules/race_manager.lua` | Race start/finish progression, rank and coin events |
| `modules/unity_ads.lua` | Unity Ads `Show` / `Clicked` / `RewardReceived` / `FailedShow` events |

## Credentials

The project currently has **Android** credentials:

```ini
[gameanalytics]
game_key_android = 40fa3ea3255b0965611512416e555a2e
secret_key_android = 8c9f4025e5a1ac71331aaaf90d6c870695141856
```

GameAnalytics creates a separate game for every platform, so iOS and HTML5 need their
own key pairs. Add them as:

```ini
game_key_ios = <ios game key>
secret_key_ios = <ios secret key>
game_key_html5 = <html5 game key>
secret_key_html5 = <html5 secret key>
```

Until those keys are added, `analytics.is_available()` returns `false` on those
platforms and every call is a no-op. The SDK itself logs a missing-key error on
startup in that case, which is harmless.

Game keys and secret keys are embedded in the client. Treat them as public build
inputs: do not publish them in a public repository if that is a concern, and rotate
them in the GameAnalytics dashboard if they leak.

## Configuration used

```ini
[gameanalytics]
build_android = 0.2
auto_detect_app_version = 1
enable_info_log = 0
resource_currencies = coins
resource_item_types = race_reward,shop
```

- `auto_detect_app_version = 1` sends the app version as the build. `build_android`
  is the fallback.
- `resource_currencies` declares `coins`; `resource_item_types` declares the
  `race_reward` and `shop` item types. Both are required by `addResourceEvent`.
- Set `enable_info_log = 1` (and optionally `enable_verbose_log = 1`) while
  integrating; turn them off for release builds.

## Events sent automatically

When the platform keys are available:

| Event | When | Fields |
| --- | --- | --- |
| Progression `Start` | Every race start | `progression01` = mode, `progression02` = track, `progression03` = `race_N` |
| Progression `Complete` | Every race finish | Same hierarchy, `score` = coins earned |
| Design `race_rank:<mode>` | Every race finish | `value` = final rank |
| Resource `Source` | Every race finish | `coins`, `itemType = race_reward`, `itemId` = mode |
| Ad `Show` | Unity Ads starts a fullscreen ad | `adType` = `Interstitial` / `RewardedVideo`, placement id |
| Ad `Clicked` | User clicks an ad | Same |
| Ad `RewardReceived` | Rewarded video completed | `RewardedVideo`, placement id |
| Ad `FailedShow` | Show requested but never started | `noAdReason` derived from the Unity Ads error |

Modes are `cup`, `derby` and `boss`; tracks are the track ids such as `atoll`.

## Custom events

`modules/analytics.lua` is safe to call from any script. Every function is a no-op
when the platform has no keys.

```lua
local analytics = require("modules.analytics")

analytics.progression_start("cup", "atoll", 3)
analytics.progression_complete("cup", "atoll", 3, 1, 120)
analytics.resource_source("coins", 25, "race_reward", "cup")
analytics.design("garage:preset_applied", 1)
analytics.error_event("Warning", "Cloud save failed")
analytics.ad_event("Show", "Interstitial", "Interstitial_Android")
```

For virtual currency spends use the raw SDK call (the wrapper only exposes `Source`
for now):

```lua
gameanalytics.addResourceEvent({
    flowType = "Sink",
    currency = "coins",
    amount = 220,
    itemType = "shop",
    itemId = "shop_wheel",
})
```

## Web release builds

`tools/build_release.js` replaces the dependency list for portal builds and currently
keeps only the portal-specific SDKs. GameAnalytics is therefore **not** included in
the Poki/Bridge release bundles. If web analytics is needed:

1. Create an HTML5 game in GameAnalytics and add `game_key_html5` / `secret_key_html5`.
2. Add the SDK URL to `COMMON_DEPS` in `tools/build_release.js`.
3. Add `<script src="GameAnalytics.js"></script>` to both `res/web/engine_template.html`
   and `res/web/poki_template.html` (before `dmloader.js`). The extension's own web
   manifest snippet is not merged into these custom templates, so without the tag the
   native wrapper is present but the JavaScript SDK is never loaded.
4. Rebuild the portal bundles.

Android debug and release builds include the SDK already.
