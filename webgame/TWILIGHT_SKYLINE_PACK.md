# Twilight Skyline

## Listing draft

**Title** · Twilight Skyline — Sunset City Parallax

**Short description** · A sunset town with three scrolling skyline layers, a utility-line overlay, and an interactive preview.

**Description**

Build a sunset town with three independent parallax layers. The buildings, roofs, trees and lit windows come from the original artwork in *In This Town*. Place the sky behind the skyline and scroll each row at a different speed to add depth. Open the included preview to scrub the camera or inspect each layer separately.

**Included**

- One opaque 960×540 sky PNG, with the sun and clouds baked in.
- Three transparent 540-pixel-tall skyline strips. Each strip can wrap independently on the horizontal axis.
- One repeating 340×540 utility-line overlay for the foreground.
- One 960×540 example composite, an offline parallax preview, an editable Godot example, and a short setup guide.

**Test price** · $3. List as downloadable 2D game assets after the seller approves the usage license. The purchase and file delivery can run through itch.io's checkout. [itch.io pricing](https://itch.io/docs/creators/pricing)

**Tags** · 2D, background, city, Godot, parallax, platformer, side-scroller

**AI Disclosure draft** · A generative AI coding assistant helped write the Canvas code that draws the skyline, the JavaScript for the offline demo, and the Godot example. The PNGs are renders of those procedural Canvas layers. The included previews run locally. In itch.io’s disclosure form, identify the use of AI assistance for Code and Graphics. [itch.io disclosure fields](https://itch.io/t/4309690/generative-ai-disclosure-tagging)

[Download the pack](dist/twilight-skyline-pack.zip)

## itch.io draft settings

| Field | Value |
|---|---|
| Classification | Game assets |
| Kind of project | Downloadable |
| Suggested URL slug | `twilight-skyline` if available |
| Upload | `twilight-skyline-pack.zip`, Graphical Assets |
| Minimum price for the sales test | $3 USD |
| AI disclosure | Code and Graphics, with the description above |
| Visibility for staging | Draft |

In the draft preview, check the cover crop, the gallery, the price, and the listed ZIP. A Draft is available from the owner’s dashboard. Anyone given the secret preview link can also see that draft page, so keep the link private. Public release and the license require the seller's decision. [itch.io project fields](https://itch.io/docs/creators/getting-started) · [Draft visibility](https://itch.io/docs/creators/access-control) · [File type guidance](https://itch.io/docs/creators/quality-guidelines)

## Store media

Use the [630×500 cover](store/twilight-skyline-cover.jpg) for discovery. Add the [six-second parallax loop](store/twilight-skyline-motion.gif), [layer breakdown](store/twilight-skyline-layers.jpg), [assembled scene](store/skyline-pack-preview.png), and [Godot demo screenshot](store/twilight-skyline-godot.png) to the listing gallery. They show the layers, their motion, and how the scene looks in the engine. [itch.io image guidance](https://itch.io/docs/creators/quality-guidelines)

Rebuild the cover, layer breakdown, and GIF from the actual buyer ZIP with `pwsh -NoProfile -File webgame/build_skyline_store.ps1` on Windows with FFmpeg.

## Free browser preview

The [web preview ZIP](dist/twilight-skyline-web-preview.zip) is about 78 KiB. It includes a camera scrubber, play and pause, and five layer toggles. It uses 270-pixel-tall WebP previews. The $3 download includes the original 540-pixel-tall PNG layers and editable Godot scene. Rebuild the preview with `python webgame/build_skyline_preview.py` and FFmpeg.

For a second test, put the preview on a separate free itch.io page with the kind set to HTML Game. Add one link in the description to the paid downloadable listing once its URL is verified. Start with a 960×760 desktop embed with scrollbars enabled and preview at mobile width. The original preview ZIP was checked in Chrome at desktop and emulated mobile sizes. The itch.io embed still needs a check in the owner’s draft. [HTML5 embed settings](https://itch.io/docs/creators/html5)

**Preview page copy** · Try Twilight Skyline in your browser. Move the camera and switch layers on and off to see how a sunset city gains depth as it scrolls. Get the $3 asset pack for the original PNG layers, Godot scene, and setup guide.

Capture the paid listing’s baseline before linking the preview. After linking it, use the paid listing’s referrer report to check for visits from the preview page. Compare paid views and purchase counts over similar windows with the price and gallery held steady. Check the purchase referrer when itch.io records one. [Traffic referrers](https://itch.io/updates/referrers-and-share-buttons) · [Purchase referrers](https://itch.io/updates/view-where-purchases-come-from)

## Godot Asset Store discovery test

Godot’s official Asset Store currently accepts free assets. Paid listings are on its roadmap. A standalone sample could reach developers in the Godot Project Manager, with the $3 full pack available separately on itch.io. The store records listing visits and downloads for publishers. [Godot roadmap](https://store.godotengine.org/roadmap/) · [Store submission and analytics](https://docs.godotengine.org/en/stable/community/asset_store/submitting_to_asset_store.html)

The [local Godot sample](dist/twilight-skyline-godot-sample.zip) includes the original fixed sky, one original looping foreground strip, and an editable camera demo. The paid pack adds the far and middle layers, the utility overlay, and both previews. For a Store submission, use the Full Project type, include the AI disclosure, and have the owner approve and include the sample’s license. Add the paid pack link to the store description only after verifying the listing URL and submission rules. The sample runs without sales prompts. [Godot store FAQ](https://docs.godotengine.org/en/latest/community/asset_store/faq.html) · [Store asset types](https://docs.godotengine.org/en/stable/community/asset_store/what_is_asset_store.html)

The ZIP and resource references passed local checks. Godot 4.7.2 loaded the sample scene and both original PNG textures in a headless runtime test. The foreground repeat width, keyboard scrolling, play, pause, and reset all passed. The test used a temporary PNG loader. The normal editor import still needs verification because headless editor import timed out for both the sample and a minimal control project.

## Launch announcement draft

**Title** · Twilight Skyline · A layered sunset city for 2D games

> Twilight Skyline is a $3 backdrop pack for side-scrollers and 2D scenes set at dusk. It includes a fixed sunset sky, three transparent skyline strips, and a repeating utility-line overlay. The skyline strips wrap independently, so nearer rooftops can move faster than distant buildings.
>
> The ZIP includes a sample composition, a browser preview where you can toggle layers, and a Godot project where you can inspect the editable `Parallax2D` scene. The PNGs were rendered from AI-assisted procedural Canvas art.
>
> [Open Twilight Skyline on itch.io]

Replace the bracketed line with the verified public listing link. Embed the [motion GIF](store/twilight-skyline-motion.gif) if the editor previews the animation correctly, or use the [assembled scene](store/skyline-pack-preview.png). Use this once on the itch.io Release Announcements board after the owner approves public release and the page is available. A devlog can cover a substantive update such as a new lighting variant or engine demo. [Release Announcements rules](https://itch.io/board/10022/release-announcements) · [itch.io devlog types](https://itch.io/updates/devlogs-post-types-enhanced-browsing-and-more)

## Buyer setup

Extract the ZIP and open `demo.html` in a browser. Move the camera slider or choose **Play motion**. Toggle individual layers to inspect how they repeat.

For Godot, import `godot/project.godot` and press **F5**. Use **← / →** to move the camera, **Space** to play or pause, and **Home** to reset. Open `skyline.tscn` to edit layer speeds and repeat widths independently of the demo scene. The utility layer repeats three copies of its 340-pixel image inside a 1,020-pixel region to cover the 960-pixel viewport. Tested in Godot 4.6.3. [Godot Parallax2D guide](https://docs.godotengine.org/en/4.6/tutorials/2d/2d_parallax.html)

To add the background to an existing Godot project, copy `skyline.tscn` and the five layer PNGs from `godot/` into the same folder inside your project. Drag in `skyline.tscn` from the FileSystem dock. The scene uses your project’s active `Camera2D`. Its textures resolve relative to the scene, so it can live inside your art folder. Start with a 960×540 logical viewport. [Godot scene resource paths](https://docs.godotengine.org/en/4.5/engine_details/file_formats/tscn.html)

Use the same scale for every layer and align their bottom edges. Stack the sky, then far, middle, foreground, and utility lines. For camera-linked motion, start with speeds of 0.10, 0.28 and 0.52 times the camera's horizontal movement and match the utility lines to the foreground speed. Repeat each strip at its own image width. Position the sky behind the scene as a fixed plate. The example composite shows how the original game combines the layers.

To inspect a repeat in the browser preview, leave Sky and Front selected and move the camera from about 3,500 to 4,500 px. The front strip reaches its first full wrap at 4,375 px. The roofline changes height across the join while the solid base continues across it. The paid ZIP’s Godot textures match the five standalone PNGs byte for byte. Checks on the shipped assets verified matching opaque base pixels at the left and right edge of all three skyline strips and visually verified the utility lines through the repeating pole.

| File | Dimensions | Horizontal movement |
|---|---:|---|
| `sky-sunset.png` | 960×540 | Fixed |
| `skyline-far.png` | 2275×540 | Repeat at 0.10× camera speed |
| `skyline-mid.png` | 2326×540 | Repeat at 0.28× |
| `skyline-front.png` | 2275×540 | Repeat at 0.52× |
| `utility-lines.png` | 340×540 | Repeat at 0.52× |
| `sample-composite.png` | 960×540 | Assembled preview |

## Seller decisions

**License proposal** · Buyers may edit the supplied assets and include them in commercial or non-commercial projects. Attribution is optional. The original assets and edited versions may be distributed as part of a finished project, with standalone redistribution or resale of the assets excluded. This wording is a proposal for the owner's approval.

**Price context** · A single city skyline lists at $2.50. A $5.95 night city scene includes ten layers and animated elements. Several broader packs list at $4–$5, and one $4 pack also offers a live HTML preview. Start at $3 for this one sunset scene. The pack’s visual fit and transparent, repeating layers are the features to show upfront. These are advertised prices. Compare purchases with listing views before adjusting the price. [Single skyline](https://sabs546.itch.io/city-skyline) · [Animated night city](https://dlou-saiyan.itch.io/animated-night-city-parallax-background-2d-pixel-art-urban-skyline) · [Three cyberpunk scenes](https://pazhilabarracuda.itch.io/pixel-parallax-backgrounds) · [Forge parallax collection](https://ericx00.itch.io/forge-parallax-backgrounds) · [City, forest and alien packs](https://orioncf.itch.io/parallax-backgrounds-city-forest-alien-planet)

At itch.io’s default 10% share and example processing fees of 2.9% + $0.30, estimated proceeds are $2.31 at $3 and $4.06 at $5. The $3 price would need about 75% more purchases per view to match $5 on net proceeds per view. For future pricing decisions, compare net proceeds per 100 views on similar traffic alongside the sales count. [itch.io payment examples](https://itch.io/docs/creators/payments)

**Other asset marketplaces** · GameDev Market has $3 city comparables and a $5 multi-scene pack, but its seller policy excludes assets created with generative AI. The existing pack has AI-assisted code and programmatically drawn graphics, so use itch.io’s disclosure process for this version. Fab lists engine-specific formats for 2D assets, and Unity Asset Store requires a 2D demo scene. Consider engine packaging after a buyer asks for it or the current format sells. [GameDev Market AI policy](https://www.gamedevmarket.net/news/an-important-update-on-generative-ai-assets-on-gdm) · [City parallax comparable](https://www.gamedevmarket.net/asset/city-parallax-background) · [Multi-scene comparable](https://www.gamedevmarket.net/asset/parallax-background-pack) · [Fab accepted formats](https://dev.epicgames.com/documentation/fab/asset-file-format-and-structure-requirements-in-fab) · [Unity submission requirements](https://assetstore.unity.com/publishing/submission-guidelines)
