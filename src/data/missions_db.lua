-- Missions: key of the counter, goals from easy to hard, coins for each.
-- The counters come from the race: see src/meta/missions.lua.
return {
	{ id = "race", goal = { 2, 4, 7 }, coins = { 120, 200, 320 } },
	{ id = "podium", goal = { 1, 3, 5 }, coins = { 120, 220, 340 } },
	{ id = "win", goal = { 1, 2, 4 }, coins = { 160, 280, 450 } },
	{ id = "drift", goal = { 10, 25, 50 }, coins = { 120, 200, 320 } },
	{ id = "pink", goal = { 2, 6, 14 }, coins = { 160, 260, 420 } },
	{ id = "hit", goal = { 4, 10, 20 }, coins = { 120, 220, 340 } },
	{ id = "coin", goal = { 25, 60, 120 }, coins = { 120, 200, 320 } },
	{ id = "trick", goal = { 3, 8, 16 }, coins = { 120, 200, 320 } },
	{ id = "start", goal = { 1, 3, 6 }, coins = { 140, 240, 360 } },
	{ id = "special", goal = { 2, 5, 10 }, coins = { 120, 200, 320 } },
	{ id = "clean", goal = { 1, 2, 4 }, coins = { 200, 320, 480 } },
	{ id = "loot", goal = { 3, 8, 16 }, coins = { 120, 200, 320 } },
	{ id = "outlast", goal = { 5, 15, 30 }, coins = { 140, 240, 380 } },
	{ id = "draft", goal = { 2, 5, 10 }, coins = { 140, 240, 360 } },
}
