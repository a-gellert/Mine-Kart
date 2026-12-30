-- What the boxes give. w: chances by the place in the race, from the leader to the last one (interpolated).
return {
	list = {
		{ id = "nitro", w = { 10, 22, 30, 22 } },
		{ id = "nitro3", w = { 0, 6, 16, 26 } },
		{ id = "slime", w = { 34, 16, 6, 0 } },
		{ id = "bubble", w = { 26, 14, 8, 4 } },
		{ id = "coconut", w = { 20, 24, 16, 6 } },
		{ id = "crab", w = { 0, 18, 20, 12 } },
		{ id = "bomb", w = { 4, 14, 14, 8 } },
		{ id = "storm", w = { 0, 0, 5, 12 } },
		{ id = "rocket", w = { 0, 0, 3, 18 } },
		{ id = "gull", w = { 0, 2, 7, 10 } },
		{ id = "special", w = { 14, 18, 18, 14 } },
	},
	count = { nitro3 = 3 },
	-- seconds, metres, metres per second
	nitro = { time = 1.25, power = 1.34 },
	bubble = { time = 9 },
	coconut = { speed = 24, life = 5.5, r = 1.0 },
	crab = { speed = 17, life = 8, r = 1.0 },
	bomb = { range = 24, fuse = 0.75, r = 7.0 },
	slime = { life = 60, r = 1.35 },
	storm = { time = 4.2, slow = 0.72 },
	rocket = { time = 4.6, power = 1.42 },
	gull = { speed = 46 },
	ball = { speed = 34, life = 1.8, r = 0.6, range = 46, slow = 8, fast = 3 }, -- of the cannon block: seconds between shots
	special = {
		fox = { time = 2.6, power = 1.28 }, panda = { time = 4.5, power = 1.18 }, frog = { up = 12.5, push = 7, r = 9 },
		penguin = { r = 15, time = 2.0 }, shark = { speed = 26, life = 2.6, w = 6.5 }, cat = { time = 6.0, r = 26 },
		bull = { time = 3.2, power = 1.30 }, robot = { range = 90, time = 2.4 },
		ghost = { time = 4.5 }, mummy = { range = 65, time = 2.2, tie = 2.6 }, sheep = { speed = 13, life = 3.4, r = 0.9, wide = 3.2 }, unicorn = { time = 2.2, power = 1.62 },
	},
}
