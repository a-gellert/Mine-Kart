-- Cups, speed classes, points, tracks. A race of a cup: { track, mirror }.
local M = {}
M.tracks = { "beach", "jungle", "candy", "snow", "mine", "neon", "desert", "farm", "castle", "sky" }
M.track_n = {}
for i, id in ipairs(M.tracks) do M.track_n[id] = i end
M.laps = 3
M.points = { 15, 12, 10, 8, 6, 4, 2, 1 }

-- base: metres per second, level: how hard the leaders push, skill: from the weakest to the best rival,
-- up: upgrades of the rivals, coins: multiplier of the rewards
M.classes = {
	{ base = 25.5, level = 0.15, skill = { 0.05, 0.55 }, up = { 0, 1 }, coins = 1.0 },
	{ base = 29.0, level = 0.50, skill = { 0.25, 0.80 }, up = { 1, 3 }, coins = 1.5 },
	{ base = 32.5, level = 0.70, skill = { 0.35, 0.90 }, up = { 2, 4 }, coins = 2.2 },
}
M.cups = {
	{ races = { { "beach" }, { "jungle" }, { "candy" } } },
	{ races = { { "snow" }, { "mine" }, { "neon" } } },
	{ races = { { "desert" }, { "farm" }, { "castle" }, { "sky" } } },
	{ races = { { "beach", true }, { "candy", true }, { "snow", true } } },
	{ races = { { "jungle", true }, { "neon", true }, { "mine", true } } },
	{ races = { { "farm", true }, { "sky", true }, { "desert", true }, { "castle", true } } },
	{ races = { { "sky" }, { "mine", true }, { "castle" }, { "neon", true } } },
}

-- Time trial: seconds of the medals for three laps at the middle class, bronze, silver, gold.
-- Tuned by tools/kart/medals.lua: bronze is for anybody, gold needs clean drifts and some upgrades.
M.medals = {
	beach = { 96, 90, 85 }, jungle = { 94, 89, 85 }, candy = { 95, 90, 85 }, snow = { 95, 89, 84 }, mine = { 100, 93, 87 }, neon = { 96, 91, 86 },
	desert = { 98, 92, 88 }, farm = { 95, 90, 86 }, castle = { 95, 89, 86 }, sky = { 91, 86, 80 },
}
M.medal_coins = { 150, 300, 600 }

return M
