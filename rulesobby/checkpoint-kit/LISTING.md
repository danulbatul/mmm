# Checkpoint Race Kit listing draft

**Title** · Checkpoint Race Kit for Roblox Studio

**Short description** · Add ordered checkpoints, respawns, and a personal-best timer to a Roblox obstacle course.

> Turn an obstacle course into a timed race. Players can respawn at their last checkpoint, see the live timer and their own best, and start a fresh run from the HUD. Open the example place to try the flow, then move the same kit into your own course.
>
> Includes a local demo place, an editable Studio model, the Luau source, and setup instructions. The example runs locally with session progress. For cross-visit checkpoints and best times, the buyer can configure a Roblox DataStore in their own experience.

**Tags** · Roblox Studio, obby, checkpoints, speedrun, Luau, developer tools

**AI Disclosure draft** · A generative AI coding assistant helped write the Luau scripts, create the demo course from standard Roblox parts, and draft the instructions. The screenshots show the actual demo in Studio. Use itch.io’s disclosure fields for Code and describe the programmatically constructed demo geometry. [itch.io disclosure fields](https://itch.io/t/4309690/generative-ai-disclosure-tagging)

**Price test** · $5 on itch.io, where checkout and delivery can handle repeat orders. A comparable obby kit asks $4.99. That is an asking price. Observe sales and support time before changing the price. [Comparable listing](https://assetsfactory.itch.io/roblox-obby-kit-skip-stage) · [itch.io pricing](https://itch.io/docs/creators/pricing)

**Seller decisions** · Approve the usage terms, set up the payout account and confirm the tax details before listing. A proposed license would let buyers modify and use the source in Roblox games, including games they monetize, and prohibit redistributing the kit as a standalone product. The archive does not include an approved license.

[Buyer ZIP](../store/checkpoint-race-kit.zip) · [Setup and test instructions](README.md)

**Store media** · [630×500 cover](../store/checkpoint-race-media/cover-630x500.jpg) · [Demo course](../store/checkpoint-race-media/demo-course.jpg) · [Timer and checkpoint HUD](../store/checkpoint-race-media/hud-mobile.jpg) · [Personal best at the finish](../store/checkpoint-race-media/personal-best.jpg). The last two images were captured in the iPhone 17 Pro landscape preset using the included course. [itch.io cover and screenshot guidance](https://itch.io/docs/creators/getting-started)

**Local verification** · The bundled demo opened in Studio. A playtest rejected checkpoint 3 before checkpoint 2, respawned at checkpoint 2 with the timer still running, recorded a personal best, and restarted through the HUD. Studio also loaded the XML model from the buyer ZIP into a separate blank place. After adding checkpoint 4 and moving the finish, the HUD showed four checkpoints and a normal eight-jump run recorded a personal best. The shipped demo leaves saving disabled. Live DataStore still needs a private published test. [Studio serialization API](https://create.roblox.com/docs/reference/engine/classes/SerializationService)

**Mobile layout** · The HUD and all text fit inside the simulated landscape viewport with Roblox's core UI safe insets. Desktop activation of **New run** passed in the original playtest. Automated input in the phone preset did not activate the button, so touch activation still needs a physical-device check. The demo Studio window was returned to its default viewport. [Roblox Studio testing modes](https://create.roblox.com/docs/studio/testing-modes)

## Roblox Creator Store model

[Studio-exported model](../store/checkpoint-race-kit.rbxm) · Proposed price $5 USD. This file contains the race logic, HUD, and short sample course in one model. Studio exported and reloaded it with all 17 child instances and three editable scripts. The scripts match those in the itch.io ZIP. The model uses built-in parts and UI. The server requires the bundled Race module, and saving is off by default. [Studio serialization](https://create.roblox.com/docs/reference/engine/classes/SerializationService)

**Toolbox description** · Insert the model into Workspace and press Play to try three numbered checkpoints and a timed finish. Reset your character to respawn at your latest checkpoint. Select New run in the HUD to race from the beginning. Edit the course and duplicate numbered pads to add checkpoints. Configure a DataStore key in your own published experience if you want progress and best times to persist between visits.

The owner can check [Seller Onboarding](https://create.roblox.com/settings/eligibility/priced-assets) and use an individual account with two-step verification and a supported Stripe payout country. Import the model into Studio, use **Save to Roblox** for the owned asset, then set the distribution and price under **Development Items**. Use the demo-course, HUD, and finish screenshots above. Buyers receive the model through Toolbox. Roblox handles checkout and pays net proceeds monthly after 30-day escrow, subject to payout minimums. Seller eligibility and the live buyer flow remain unverified. [Publishing a model](https://create.roblox.com/docs/parts/models) · [Creator Store requirements and payments](https://create.roblox.com/docs/production/creator-store)
