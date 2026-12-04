# In This Town: The Obby

A Roblox story obby where every stage is a "rule" from the In This Town reels. The reels advertise the game, and the game gives the reels a place to send viewers. See `../MONEY_PLAN.md` (#2).

## Files → where they go in Studio
| File | Studio object |
|---|---|
| `src/ReplicatedStorage/Rules.lua` | ModuleScript `Rules` in ReplicatedStorage |
| `src/ServerScriptService/Main.server.lua` | Script `Main` in ServerScriptService |
| `src/ServerScriptService/ProgressStore.lua` | ModuleScript `ProgressStore` in ServerScriptService |
| `src/ServerScriptService/ObbyAnalytics.lua` | ModuleScript `ObbyAnalytics` in ServerScriptService |
| `src/StarterPlayerScripts/RuleUI.client.lua` | LocalScript `RuleUI` in StarterPlayer → StarterPlayerScripts |

Or open a **new Baseplate place** in Studio and ask Claude to install it through the Studio MCP. Use a new place, not `Place1`: that one holds the reel renderer's `StoryScene`.

The [Roblox update ZIP](store/roblox-ghost-trail-update.zip) contains the five source files and the private test checklist. Apply it to a test copy first, then configure product IDs for that experience. The existing town scenery comes from the Studio place.

Open the [local playtest place](store/in-this-town-playtest.rbxlx) in Studio to try the current course and HUD. It contains the five scripts and a spawn pad. Test live DataStore, Marketplace, and Analytics behavior in a separate private published experience.

The local Studio check exercised every checkpoint by moving the test character onto each pad. It also checked rejection of an out-of-order pad, respawn at checkpoint 2, the Rule 5 low-gravity client setting, and **Play again** after finishing. This checks the checkpoint and UI behavior. A normal end-to-end controller, keyboard, or touch clear is a separate playtest.

Rule 1 was also cleared with normal Humanoid movement and jumps in Studio. Its tiles stay solid on contact, collapse after 1.25 seconds of standing still, and restore after three seconds. The stationary and restore behavior was checked with an R15 character.

Rule 2 was cleared with normal Humanoid movement and jumps on an alternating safe-lane layout. Each row has a `SAFE` tile and an `X` hazard, and touching an `X` was checked in the engine. The release selects the safe lane randomly per row.

Rules 3 and 4 were cleared with normal Humanoid movement and jumps. The blinking bridge shows `JUMP` shortly before the current row disappears. Faint marks identify the solid platforms on the hidden path.

Rule 5 was cleared at the intended low gravity, landing on all six rising platforms and reaching checkpoint 6. Studio also confirmed the client returned to normal gravity at that checkpoint.

Rules 6–8 were cleared with normal Humanoid movement and jumps. The test character crossed all six sweepers, landed on all eight shrinking platforms, and walked against the conveyor to checkpoint 9. Separate contact tests confirmed both sweeper and spinner deaths preserved checkpoint 9.

Rules 9–12 were cleared in one movement run starting at checkpoint 9. The test character used the safe clock rims, climbed the eight steps, followed the seams across an alternating fake-floor layout, and crossed all six final beams to earn one win. A separate check held the character on the fourth clock rim through a full rotation, then confirmed an unmarked fake tile let the character fall. The release randomizes the fake-floor route.

A later randomized Studio session verified all checkpoints in order from Rule 1 through the finish using Humanoid movement and jumps. The same run recorded three natural checkpoint respawns and one win, with no character repositioning. The clock rims provided a clear route after two failed shortcut attempts. The blinking bridge now gives incoming tiles a short collision overlap before the outgoing tiles disappear.

## What it does
- 12 rule stages, then a finish pad and "Play again".
- Checkpoints, a Stage/Wins leaderboard, and a 45-second DataStore autosave timer. A failed initial load leaves that session playable with checkpoint saves disabled. Enable Studio access to API services only in a separate test experience.
- A void kill plane under the course.
- Optional paid items with IDs in `Rules.lua`: a **Stage Skip Credit** Developer Product and a **Ghost Trail** Game Pass. Buying a skip adds one saved credit. Using a credit advances one checkpoint, and the last section remains a required clear.

## Before publishing
1. Game Settings → Avatar → **R15 only**. This keeps the game eligible for the higher 18+ DevEx rate.
2. Follow the [launch and monetization checklist](store/LISTING.md) before configuring paid items in `Rules.lua`.
3. Fill in the maturity questionnaire, then publish. **Publishing is up to you.**

## Adding a stage
Add a row to `Rules.stages`. If the stage needs a new mechanic, add a `builders.<kind>` function in `Main.server.lua` that takes `(x, count)` and returns the x where the stage ends.
