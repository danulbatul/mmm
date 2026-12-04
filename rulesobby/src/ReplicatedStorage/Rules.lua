-- ModuleScript "Rules" in ReplicatedStorage.
-- Each stage is one "rule" from the In This Town reels. Add stages by adding rows.
return {
	-- Set these after you create them on the Creator Hub (0 = turned off).
	SKIP_PRODUCT_ID = 0, -- Developer Product: "Stage Skip Credit" (suggest 15-25 Robux)
	TRAIL_GAMEPASS_ID = 0, -- Game Pass: "Ghost trail" (suggest 49-99 Robux)

	stages = {
		{ kind = "forget", count = 8, text = "In this town, the floor forgets you if you stop moving." },
		{ kind = "colors", count = 8, text = "In this town, red is safe. Follow the SAFE tiles." },
		{ kind = "blink", count = 7, text = "Start on blue. Move on when your tile says JUMP." },
		{ kind = "invisible", count = 7, text = "In this town, only the hidden path holds you. Follow the faint marks." },
		{ kind = "lowgrav", count = 6, text = "In this town, on your last day, you weigh almost nothing." },
		{ kind = "sweep", count = 6, text = "In this town, the walls sweep away anyone who lingers." },
		{ kind = "shrink", count = 8, text = "In this town, every step you take makes the next one smaller." },
		{ kind = "conveyor", count = 6, text = "In this town, the road always tries to walk you home." },
		{ kind = "spin", count = 4, text = "Follow the rim, or jump the clock hand for a shortcut." },
		{ kind = "climb", count = 8, text = "In this town, the only way out is up." },
		{ kind = "fake", count = 7, text = "The floor is pretending. Look for the seam on each solid tile." },
		{ kind = "beam", count = 6, text = "In this town, the last steps are always the narrowest." },
	},
}
