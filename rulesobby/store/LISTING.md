# Roblox listing + publish checklist (for obb)

## Title (max 50 chars)
**In This Town [12 RULES] Obby**

Brackets with a count are a common convention for obby titles in search. Once there's an update, try `🌇 In This Town Obby [UPDATE]`.

## Description
> In this town, the floor forgets you if you stop moving.
> In this town, red is safe. Green is not.
> In this town, parts of the floor are only pretending.
>
> 12 rules. 12 stages. Nobody has ever made it out.
>
> ⭐ Checkpoints save your progress
> ⏱️ Speedrun timer + best-times board: can you beat the town?
>
> From the "In This Town" story series. Every stage is a rule from a story.
>
> Like ⭐ the game to get the next town.

## Genre / settings
- Genre: **Obby & Platformer**
- Max players: 12–20 (obbies feel alive with people around; small servers also fill up faster)
- Avatar: **R15 only** (Game Settings → Avatar). This keeps the game eligible for the 18+ DevEx rate.
- Devices: computer, phone, tablet, console. The jumps are sized so they're doable on mobile.

## Launch checklist
1. ☐ Game Settings → Avatar → R15
2. ☐ Game Settings → Security → *Enable Studio Access to API Services* (for testing saves in Studio)
3. ☐ Upload `thumbnail_1920x1080.png` and `icon_512.png`.
4. ☐ In a private test, confirm joining, checkpoint respawns, stage advancement, completing all 12 stages, and returning to an earlier checkpoint after leaving and rejoining. Test the controls and early jumps from a phone.
5. ☐ Complete the **Maturity & Compliance questionnaire** based on the actual release build.
6. ☐ After the private checks pass, use **Manage Audience** to set the approved public audience.

## Audience and launch cost

Use a separate private experience for staging with the paid product IDs disabled. For a first public test, review Roblox's 16+ release option and its age-check and account-standing requirements. All-ages reach adds verification, 2FA, full content ratings, Kids and Select evaluation, and either two consecutive months of Plus or Premium or a one-time 1,000 Robux publishing fee. Roblox's refund has engagement and moderation conditions. Treat the private staging test, audience expansion, and any Robux spend as separate decisions. [Roblox publishing and release requirements](https://create.roblox.com/docs/production/publishing/publish-games-and-places#release-requirements)

## First monetization test

Test **Ghost Trail** first. The local scripts show **Get Ghost Trail** at the finish to players without the pass. Roblox supplies the checkout prompt and price. The server independently verifies access before adding one trail and checks it again on respawn. Use **49 Robux** as a starting price experiment after testing fulfillment. [Roblox passes](https://create.roblox.com/docs/production/monetization/passes)

**Pass description** · Leave a pale blue trail behind you as you run through town. The trail is cosmetic and appears when you spawn with the pass.

### Verify Ghost Trail in a private test

1. Create the pass for this experience in Creator Hub and set `TRAIL_GAMEPASS_ID` to that pass ID in the test place.
2. On an account that lacks the pass, check that the offer appears at the finish and that closing the Roblox prompt returns the button to its normal state.
3. With a verified owner, check for exactly one trail after joining and after respawning. On the account used for the process test, verify the transition from the platform prompt to the visible effect.
4. Keep a clean run timing comparison with the pass enabled and disabled. The trail should change appearance only.

All five local Luau scripts compile. `python rulesobby/check_ghost_trail.py <path-to-luau>` tests the server and client code with simulated Roblox services. It covers purchase cancellation, duplicate clicks, later respawns, a first spawn during progress loading, and responses that arrive out of order. A connected Roblox Studio and live Marketplace verification are still required to verify the pass on-platform.

### Verify checkpoint saving in a private test

1. Use a separate test experience with API services enabled. Reach a checkpoint, stay connected for one autosave interval, then leave and rejoin. Check stage, wins, and best time.
2. Try leaving and rejoining immediately while the first server is still saving. If a profile cannot load after retries, the game shows **Checkpoint saves unavailable** and keeps that session's changes out of persistent storage. A subsequent rejoin should load the last successful save.
3. After starting from a finish checkpoint, use **Play again**, leave and reconnect. Confirm the saved stage resets to 1 while the previous wins and best time are preserved.
4. When deploying, restart servers running the old scripts. Old servers save without checking the new session lease and can overwrite the updated record.

`luau rulesobby/check_progress.luau` covers simulated DataStore failures, legacy records, new accounts, autosave, competing servers, and replay resets. The lease expires 150 seconds after its last refresh if a server cannot close cleanly. [Roblox session locking guide](https://create.roblox.com/docs/cloud-services/data-stores/player-data-purchasing)

### Verify Stage Skip Credit in a private test

**Product description** · Adds one skip credit to your account. Use it during a run to move to the next checkpoint. Credits carry across sessions. The last section is played normally.

The public configuration has `SKIP_PRODUCT_ID` set to `0`. Set the ID for the corresponding private test experience. Keep Ghost Trail as the first paid feature to validate, then try **19 Robux** for one credit if the live tests below pass.

1. Buy one credit before the final section. Confirm that the checkpoint stays the same at checkout and the button reads **Use skip (1 left)** after fulfillment.
2. Use one credit and confirm exactly one stage advance, no extra win, and cancellation of the current speedrun timer.
3. Buy one credit and reconnect before using it. Confirm that the balance carries over. Reach the final section holding a credit and confirm that the credit remains in the balance but the skip button is unavailable.
4. Check the private experience during a brief DataStore failure. Receipts with an unconfirmed grant remain pending. If redemption cannot be confirmed, the player sees the checkpoint save notice and rejoining restores the last durable balance and stage.
5. Keep the same developer product ID when changing price. Receipt retries are routed by the configured product ID.

`luau rulesobby/check_progress.luau` and `python rulesobby/check_skip_credits.py <path-to-luau>` cover duplicate delivery, lost responses, account rejoin, concurrent redemption attempts, and the last-stage rule with simulated Roblox services. The real purchase and receipt lifecycle still needs a live Marketplace test. [Roblox developer products](https://create.roblox.com/docs/production/monetization/developer-products) · [Roblox player data and purchasing](https://create.roblox.com/docs/cloud-services/data-stores/player-data-purchasing)

## After launch: what to watch (Creator Hub → Analytics)
| Metric | What it can tell you | What to test |
|---|---|---|
| Funnels → **Unassisted Obby Run** | Which rule loses the most sessions that start at Rule 1 | Test one instruction or jump change and compare the same device and date cohorts |
| D1 retention | Whether players return after their first session | Try clearer checkpoint feedback or a stronger early goal |
| Average session time | How long players stay | Compare it with stage completions to distinguish quick finishes from early exits |
| Custom → **Ghost Trail Offer Eligible** and **Ghost Trail Access Confirmed** | How often a player reaches the offer state and how often a successful prompt results in verified access | Verify the route in a private release. Use Creator Hub sales for billed purchases, since active access may include trials. |
| Custom → **Skip Credit Used**, grouped by **CustomField01** | Which rule players choose to spend a credit on | Compare with that rule's unassisted clear rate to find a difficult section |
| Thumbnail CTR | Whether the listing attracts a click | Compare thumbnails over similar traffic sources |

The funnel starts when the player spawns at Rule 1 and logs sequential rule clears. A replay from Rule 1 starts a new funnel session. Resuming above Rule 1 stays outside this funnel, and using a paid skip ends the funnel for that run. Review the skip report alongside drop-off when testing with credits enabled. Roblox can infer unreported in-between steps, so the code stops logging that run when a step is missing. Verify delivery in Creator Hub after a live private test. [Roblox funnel behavior](https://create.roblox.com/docs/production/analytics/funnel-events) · [Roblox custom fields](https://create.roblox.com/docs/production/analytics/custom-fields)

**Local verification** · Studio logged 13 funnel calls from the initial spawn through finish, then a new start after **Play again**. The [local test place](in-this-town-playtest.rbxlx) uses disabled product IDs and guest progress. Creator Hub ingestion and paid events still require a private published test.

**Rule 1 check** · An R15 character could stop on a tile without it collapsing immediately. A longer stop made it fall and the tile restored. Moving and jumping through the updated course reached Rule 2 with no additional collapses.

**Rule 2 check** · Every row has a text-marked **SAFE** tile and an **X** hazard. A Studio test forced the safe side to alternate across all eight rows and used normal Humanoid movement and jumps to reach Rule 3. Landing on an **X** killed the test character while retaining its checkpoint. The release build randomizes the safe side.

**Rules 3 and 4 checks** · A Studio R15 character cleared the blinking bridge using the **JUMP** cue and cleared the hidden path by following the faint marks. Every marked hidden tile was solid, and the character fell through a bright decoy while retaining the checkpoint.

**Rule 5 check** · A Studio R15 character landed on all six rising platforms and reached checkpoint 6. The client applied 60 gravity for Rule 5 and restored normal gravity at checkpoint 6.

**Rules 6–8 checks** · A Studio R15 character crossed six sweepers using visible openings, jumped across all eight shrinking platforms down to the 2.5-stud landing, and cleared the conveyor in about 16.5 seconds. Standing on the belt moved the character backwards at approximately 11 studs per second. Deliberate contact with a sweeper and a spinner each caused a death while preserving checkpoint 9.

**Rules 9–12 checks** · A Studio R15 character moved from checkpoint 9 to the finish in one run, earning one win. It crossed four clocks, climbed eight steps, followed the seams through seven alternating fake-floor rows, and crossed six one-stud beams. The fourth clock rim was safe through a full rotation, and an unmarked fake tile let the character fall without removing the finish checkpoint.

**Start-to-finish check** · The randomized build advanced through all 12 rules in one Studio session using Humanoid movement and jumps, with three natural checkpoint respawns and no character repositioning. The finish awarded one win and stopped the timer. The bridge now brings in the next tiles roughly 0.42 seconds before the current group disappears, and the clock hint points out the rim route.

A physical phone test and live save, checkout, and analytics tests still remain release checks.
