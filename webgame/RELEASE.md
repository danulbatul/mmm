# In This Town for itch.io

## Store copy

**Title** · In This Town

**Short description** · A sunset platformer with 12 strange rules and one way out.

**Description**

> In this town, the floor forgets you if you stop moving. Red is safe. Green is trouble. Some bridges exist only every other second.
>
> Make your way through 12 platforming challenges, each with its own rule. Pick up where you left off, then start over to set a full-run personal best.
>
> Use the arrow keys or A and D to move. Hold Space to jump higher. On a touchscreen, play in landscape with the on-screen controls.

**Tags** · platformer, puzzle-platformer, precision-platformer, singleplayer, speedrun

**AI Disclosure draft** · Generative AI assisted with programming, game text, and the Canvas code that draws the visuals. The browser game uses local procedural art and synthesizes effects through Web Audio. Use itch.io’s disclosure fields for Code, Graphics, and Text & Dialog. [itch.io disclosure fields](https://itch.io/t/4309690/generative-ai-disclosure-tagging)

## Release files

| Listing | File | Revenue model |
|---|---|---|
| HTML Game | [in-this-town-browser.zip](dist/in-this-town-browser.zip) | Play in the browser with optional donations |
| Downloadable | [in-this-town-offline.zip](dist/in-this-town-offline.zip) | Minimum price set by the seller. Players extract it and open `index.html`. |

**Store images** · [630×500 cover](store/cover-630x500.jpg) · [Rule 1](store/rule-01.jpg) · [Rule 2](store/rule-02.jpg) · [Rule 3](store/rule-03.jpg)

Start with the browser version and a $3 suggested donation as a pricing experiment. A fixed-price download is a separate offer to test once there is demand for it. itch.io currently handles HTML5 games played in the browser as donation-based. [HTML5 upload and payment guide](https://itch.io/docs/creators/html5) · [Pricing options](https://itch.io/docs/creators/pricing)

Use a 960×540 embed, enable the fullscreen button, and set up the payout option in the publisher dashboard. Preview the actual listing before making it public. Local progress on the downloaded game and progress in the embedded game may be stored separately by the browser.

## Local verification

`node webgame/check_levels.js` checks jump geometry and hazard windows across the 12 courses. `node webgame/check_game.js` checks respawn with a deliberate fall, then clears all 12 rules using regular keyboard inputs at the game's fixed physics tick. The run includes timed bridges, the sweep walls, and the vertical climb. It also checks the ending and saved best time. The browser, offline, and CrazyGames ZIPs pass the same replay. Chrome checks covered title, start, pause and resume with keyboard input and run and jump with touch emulation at 844×390. Verify the embedded build and test on a physical phone before release.

## CrazyGames Basic Launch

CrazyGames can test the same game with its own audience. Ads are disabled during Basic Launch, and the portal tracks engagement automatically. Treat the test as evidence for whether to spend time on Full Launch. If invited, integrate the SDK and use CrazyGames' ads for revenue share. [Launch process](https://docs.crazygames.com/) · [Multiplatform FAQ](https://docs.crazygames.com/faq/)

- **Build** · [in-this-town-crazygames.zip](dist/in-this-town-crazygames.zip). The portal controls fullscreen. The ZIP contains one self-contained `index.html` with no SDK or external game assets. Rebuild with `python webgame/build_crazygames.py`.
- **Covers** · [1920×1080 landscape](store/crazygames/landscape.jpg) · [800×1200 portrait](store/crazygames/portrait.jpg) · [800×800 square](store/crazygames/square.jpg). Each uses the game's skyline artwork and title.
- **Gameplay previews** · [1920×1080 landscape](store/crazygames/preview-landscape.mp4) · [1080×1620 portrait](store/crazygames/preview-portrait.mp4). Both are silent 17-second gameplay captures with their matching cover as the opening frame. The portrait version follows the player and fits the rule text to the narrower frame.
- **Listing** · Use the description and controls above. Select landscape as the supported game orientation. Check the portal preview and test on a physical phone. [Technical requirements](https://docs.crazygames.com/requirements/technical/) · [Game cover and preview requirements](https://docs.crazygames.com/requirements/game-covers/)

After QA approval, Basic Launch runs for at least seven days and reaches a decision after 500 plays, or ends by day 21. Use the dashboard's average play time, day-one retention, conversion to a play of at least one minute, and cover click-through rate. Read all four metrics together before changing the game. [Basic Launch guide](https://docs.crazygames.com/resources/basic-launch-metrics/)

The developer portal may require Tipalti onboarding before submission. Account → Billing accepts the seller's personal or company details and offers a hold-payments option before a payment method is added. CrazyGames pays out from €100 in accumulated earnings after a payment method is in place. [CrazyGames payout setup](https://docs.crazygames.com/payouts/)

## Poki non-exclusive license

Poki may offer a flat fee for a non-exclusive license, with no ongoing revenue share. Its preferred exclusive agreement typically covers the web for five years and includes ad revenue sharing. The actual offer sets the fee, scope and term. The non-exclusive route fits the planned itch.io and CrazyGames releases. [Poki deal types](https://developers.poki.com/guide/revenue-deal-types)

**Game description** · In This Town is a single-player platformer where each of 12 short stages changes one rule. Keep moving on crumbling ground, time bridges that disappear, and climb a tower of one-way platforms. Checkpoints preserve progress, and a full clear records your best time.

**Audience fit** · The first stage teaches the rule through play. The later stages each change what the player needs to watch, from moving walls to a vertical climb. Players can resume a run and return for a faster clear. The HTML5 game uses vanilla JavaScript and Canvas with keyboard and touchscreen controls.

**Review materials** · Use the [17-second gameplay preview](store/crazygames/preview-landscape.mp4) and the [three gameplay screenshots](#release-files). The form needs a reviewer-accessible link to a build or video, three static gameplay screenshots under 5 MiB each, and the owner's contact and studio details. Use one of the owner's existing share links when available. [Poki submission form](https://developers.poki.com/guide/share)

## GameDistribution ad revenue share

GameDistribution can host the game, distribute it to a network of partner sites, serve ads and report performance through its required SDK. The standalone developer agreement lists a 33% share of defined net revenue and a €100 payment threshold. A separate FAQ lists €50 for PayPal and €100 for bank transfer, so confirm the threshold in the offered agreement. The developer agreement also requires ongoing updates and player support. [Developer agreement, sections 2–3](https://static.gamedistribution.com/terms/developer.html) · [Payout FAQ](https://gamedistribution.com/developers/faq/general-questions/when-will-i-get-paid/)

Only build a GameDistribution variant once actual portal play data justifies maintaining it. The integration would use a separate portal ZIP and pause play, timing, and audio during ads. Compare reported earnings per 1,000 plays and support time with the CrazyGames results if both channels reach ad monetization. [GameDistribution HTML5 SDK](https://github.com/GameDistribution/GD-HTML5)
