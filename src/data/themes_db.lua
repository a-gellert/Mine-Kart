-- Air of the places: haze, sky, water, light on the karts. The light of the scenery is baked in Blender
-- (tools/kart/blender/tracks/<id>.py), sun_dir must match the one there. amb_sky[4]: how much karts are lit from the camera.
return {
	beach = {
		sun_dir = { -0.55, 0.62, 0.46 }, sun_color = { 1.0, 0.92, 0.74 }, amb_sky = { 0.62, 0.78, 1.0, 0.10 }, amb_ground = { 0.66, 0.56, 0.42 },
		fog_color = { 0.66, 0.89, 1.0 }, fog_sun = { 1.0, 0.95, 0.82 }, fog_params = { 70, 760, 0.86, 0.9 },
		sky_mid = { 0.33, 0.72, 1.0 }, sky_top = { 0.05, 0.38, 0.93 }, sky_extra = { 0, 0, 0.9982, 1 },
		water_deep = { 0.0, 0.42, 0.74 }, water_shallow = { 0.16, 0.90, 0.86 },
	},
	jungle = {
		sun_dir = { -0.62, 0.50, 0.40 }, sun_color = { 1.0, 0.78, 0.45 }, amb_sky = { 0.55, 0.78, 0.74, 0.24 }, amb_ground = { 0.52, 0.50, 0.26 },
		fog_color = { 0.56, 0.80, 0.66 }, fog_sun = { 1.0, 0.86, 0.48 }, fog_params = { 45, 560, 0.90, 0.85 },
		sky_mid = { 0.42, 0.74, 0.70 }, sky_top = { 0.10, 0.40, 0.56 }, sky_extra = { 0, 0, 0.9975, 1 }, air = "air_leaf",
		water_deep = { 0.0, 0.36, 0.40 }, water_shallow = { 0.12, 0.84, 0.70 },
	},
	candy = {
		sun_dir = { -0.48, 0.72, 0.42 }, sun_color = { 1.0, 0.95, 0.86 }, amb_sky = { 0.74, 0.72, 1.0, 0.24 }, amb_ground = { 0.78, 0.55, 0.55 },
		fog_color = { 1.0, 0.82, 0.92 }, fog_sun = { 1.0, 0.92, 0.82 }, fog_params = { 90, 760, 0.80, 0.95 },
		sky_mid = { 0.66, 0.76, 1.0 }, sky_top = { 0.30, 0.46, 0.96 }, sky_extra = { 0, 0, 0.9982, 0.7 }, air = "air_sugar",
		water_deep = { 0.30, 0.13, 0.05 }, water_shallow = { 0.52, 0.27, 0.11 },
	},
	snow = {
		sun_dir = { -0.62, 0.42, 0.48 }, sun_color = { 1.0, 0.76, 0.66 }, amb_sky = { 0.66, 0.68, 1.0, 0.46 }, amb_ground = { 0.66, 0.62, 0.92 },
		fog_color = { 0.50, 0.42, 0.76 }, fog_sun = { 1.0, 0.58, 0.55 }, fog_params = { 70, 640, 0.88, 0.95 },
		sky_mid = { 0.27, 0.24, 0.62 }, sky_top = { 0.05, 0.06, 0.24 }, sky_extra = { 0.9, 0.85, 2, 0.35 }, air = "air_snow",
		water_deep = { 0.18, 0.34, 0.72 }, water_shallow = { 0.52, 0.80, 0.98 },
	},
	mine = {
		sun_dir = { 0.35, 0.78, 0.42 }, sun_color = { 1.0, 0.62, 0.55 }, amb_sky = { 0.66, 0.56, 0.98, 0.34 }, amb_ground = { 1.0, 0.52, 0.28 },
		fog_color = { 0.56, 0.16, 0.24 }, fog_sun = { 0.92, 0.34, 0.24 }, fog_params = { 80, 620, 0.80, 1.0 },
		sky_mid = { 0.42, 0.09, 0.34 }, sky_top = { 0.11, 0.04, 0.20 }, sky_extra = { 0.8, 0, 2, 0 }, air = "air_ember",
		water_deep = { 0.24, 0.025, 0.05 }, water_shallow = { 0.90, 0.16, 0.01 },
	},
	neon = {
		sun_dir = { 0.56, 0.27, -0.78 }, sun_color = { 0.86, 0.88, 1.0 }, amb_sky = { 0.70, 0.66, 1.0, 0.56 }, amb_ground = { 0.92, 0.42, 0.90 },
		fog_color = { 0.34, 0.16, 0.56 }, fog_sun = { 0.50, 0.28, 0.72 }, fog_params = { 110, 760, 0.80, 1.1 },
		sky_mid = { 0.15, 0.07, 0.40 }, sky_top = { 0.02, 0.02, 0.14 }, sky_extra = { 1, -1, 0.9976, 0 },
		water_deep = { 0.03, 0.03, 0.14 }, water_shallow = { 0.09, 0.07, 0.30 },
	},
	desert = {
		sun_dir = { -0.58, 0.46, 0.42 }, sun_color = { 1.0, 0.82, 0.54 }, amb_sky = { 0.62, 0.72, 0.96, 0.14 }, amb_ground = { 0.80, 0.56, 0.32 },
		fog_color = { 0.98, 0.82, 0.60 }, fog_sun = { 1.0, 0.86, 0.52 }, fog_params = { 80, 780, 0.86, 0.8 },
		sky_mid = { 0.34, 0.74, 0.88 }, sky_top = { 0.05, 0.36, 0.76 }, sky_extra = { 0, 0, 0.9968, 0.35 }, air = "air_sand",
		water_deep = { 0.0, 0.40, 0.52 }, water_shallow = { 0.16, 0.86, 0.76 },
	},
	farm = {
		sun_dir = { -0.52, 0.52, 0.50 }, sun_color = { 1.0, 0.86, 0.60 }, amb_sky = { 0.64, 0.76, 1.0, 0.14 }, amb_ground = { 0.70, 0.56, 0.32 },
		fog_color = { 0.80, 0.88, 0.94 }, fog_sun = { 1.0, 0.86, 0.60 }, fog_params = { 80, 760, 0.84, 0.9 },
		sky_mid = { 0.40, 0.72, 0.98 }, sky_top = { 0.09, 0.40, 0.90 }, sky_extra = { 0, 0, 0.9976, 1 }, air = "air_autumn",
		water_deep = { 0.02, 0.30, 0.52 }, water_shallow = { 0.18, 0.66, 0.80 },
	},
	castle = {
		sun_dir = { -0.50, 0.50, 0.60 }, sun_color = { 0.80, 0.86, 1.0 }, amb_sky = { 0.62, 0.62, 1.0, 0.50 }, amb_ground = { 0.52, 0.46, 0.72 },
		fog_color = { 0.22, 0.36, 0.44 }, fog_sun = { 0.52, 0.66, 0.74 }, fog_params = { 50, 520, 0.88, 1.0 },
		sky_mid = { 0.17, 0.14, 0.38 }, sky_top = { 0.03, 0.03, 0.14 }, sky_extra = { 1, 0, 0.9950, 0.3 }, air = "air_wisp",
		water_deep = { 0.02, 0.10, 0.12 }, water_shallow = { 0.12, 0.46, 0.34 },
	},
	sky = {
		sun_dir = { -0.60, 0.40, 0.50 }, sun_color = { 1.0, 0.84, 0.70 }, amb_sky = { 0.76, 0.78, 1.0, 0.22 }, amb_ground = { 0.86, 0.74, 0.90 },
		fog_color = { 1.0, 0.84, 0.84 }, fog_sun = { 1.0, 0.90, 0.70 }, fog_params = { 120, 820, 0.80, 0.9 },
		sky_mid = { 0.46, 0.76, 0.98 }, sky_top = { 0.14, 0.40, 0.90 }, sky_extra = { 0, 0, 0.9968, 0.6 }, air = "air_petal",
		water_deep = { 0.84, 0.78, 0.96 }, water_shallow = { 1.0, 0.96, 0.99 },
	},
}
