# Styles: how to make real 3D shots for `renders/<id>/shot_NN.mp4`

Goal: each shot in `out/voice/<id>.timings.json` becomes a real 3D clip (no AI images). `make_video.py` already adds voice, captions, HUD and end cards, so renders need **no text, no captions, no counters**.

Machine limits that drive everything: i5-13420H (12 threads), Intel UHD (Xe-LP iGPU, no CUDA/oneAPI), 16 GB RAM.

## 1. The four reference styles

| | Voxel / blocky pastel (Mirror, `new_Df-aimOswbS`) | Roblox (`sheet_roblox`, `new_DfyDmEyBEAO`) | Low-poly (Shadow, `sheet_3d`) | Round-head (Airlock, `new_DgCAe8qB2bn`) |
|---|---|---|---|---|
| Likely tool | Blender (Eevee) or a game engine. Perfect cubes, clean AO and flat face textures mean it's procedural or kit-built, not sculpted | Roblox Studio with R6 avatars, cutscene camera (Moon Animator or scripted tweens), screen-recorded. The dark-room Formula reel is softer, so it's probably Roblox avatars imported into Blender | Blender Eevee (bloom, volumetric sun rays, fog, sunset gradients) | Blender or Unity with a city asset kit |
| Characters | Cube head (~1.1 × torso width), box torso/arms/legs, flat skin and shirt colours, a "hair cap" box | Classic R6: 6 parts, classic 2D faces, catalog clothes | Low-poly boxy people, beards and caps as shapes | White sphere heads, capsule bodies, stick legs |
| Face | **2D texture on the front face**: dot eyes with highlights, brows, mouth arc, blue tear strips. Swapped per expression | Decal "face" on the head, swapped | Same idea: painted eyes/brows on the mesh | Drawn 2D face (C&H-like), sweat/tear sprites |
| Light / colour | Bright, soft sun + strong AO, white or pastel walls, low contrast, slight DOF | Default Roblox lighting, saturated wallpaper and checker floors | Warm sunset, bloom, haze; night with stars | Clear daylight, muted blue/brown |
| Camera | Eye-level mediums and big close-ups on the face, over-the-shoulder, slow push-ins | Close-ups on faces, some low angles, hard cuts | Wides with dolly/pan, close-ups on faces | Medium/wide crowd shots, push-ins on signs |
| Shot length | 2.1 s average (31 cuts in 66 s) | 1.7–2.8 s | ~2.5 s | 1.7 s |

Shared grammar: **a new angle every ~2 s, faces carry the emotion, bodies barely move**, so cheap procedural animation is enough.

## 2. Free asset sources

| Source | Fits | License | Monetized OK? |
|---|---|---|---|
| [Kenney](https://kenney.nl/support): Blocky Characters 2.0 (18 skins, 27 animations), Mini Characters, Furniture Kit, City Kit Suburban | Voxel, low-poly | CC0 ([Blocky Characters](https://kenney.nl/assets/blocky-characters), [OGA mirror](https://opengameart.org/content/blocky-characters)) | Yes, no credit needed |
| [Quaternius](https://quaternius.com) (animated characters, city, nature) | Low-poly, round-head sets | CC0 ([summary](https://licenseorg.com/guide/3d-assets/quaternius), [OGA](https://opengameart.org/content/all-cc0-uploader-quaternius)) | Yes |
| [Poly Pizza](https://poly.pizza) | Props for any style | **Per model**: CC0 or CC-BY | Yes, but CC-BY needs a credit in the description |
| [Mixamo](https://www.mixamo.com) | Walk/idle clips for humanoid rigs | Free with an Adobe ID, royalty-free | Yes |
| Roblox Creator Store free models | Roblox | Meant for use inside experiences; no per-asset license, and some contain backdoor scripts ([docs](https://create.roblox.com/docs/production/creator-store), [forum](https://devforum.roblox.com/t/roblox-toolbox-commercial-use/2058015)) | Grey area. Prefer parts you build yourself |

For the voxel style we can build **everything from boxes** in code, so no assets are strictly needed. Kenney furniture just saves time.

## 3. Path A: Blender headless (bpy)

**Yes, the voxel style is a good fit for full procedural generation.** One script (`make_blender.py`, run as `blender -b -P make_blender.py -- 001-the-quiet`) reads the story JSON and timings and builds:

- **Characters** (`CHARACTERS` list → spec table: skin, hair, shirt and pants colours, height). Each is 6 boxes parented to an empty, with pivots at the shoulders and hips. Kids are scaled 0.8 and grandparents get grey hair.
- **Faces:** 8 expression PNGs (`neutral, smile, sad, crying, shocked, laughing, angry, scared`) plus a `talk` mouth-open variant. Draw them once with numpy inside Blender, which bundles its own Python and numpy (or hand-draw them). Put them on a plane just in front of the head and switch them per shot.
- **Sets** (`SETS`): rooms are a floor, 2–3 walls with one open side for the camera, a window plane and 5–10 furniture boxes (bed, table, sofa, counter, mirror). `STREET`/`TOWN_SQUARE` are a road, pavement, voxel houses, cube trees and a car. Cache each set as `sets/<SET>.blend` and append it.
- **Time of day:** presets for sun angle and colour, world colour and exposure (`morning, day, sunset, dawn, night`).
- **Motion:** idle = sine bob 1 cm plus 2° sway; talk = mouth texture flips at ~8 Hz, plus a head nod on the first character when the line has a quote; walk = ±30° leg/arm swing with forward translation; crying = small shoulder shake.
- **Camera per beat:** `wide_establishing` (24 mm, high, far), `static`, `close_up` (70 mm on the face), `slow_push_in` (dolly 15–20 % with ease-in/out), `slow_pan` (orbit 10–15°). Each beat boundary is a **hard cut** to a new setup, plus a 0.3° noise modifier for a hand-held feel.
- **Output:** each shot gets its own frame range, and Blender writes `renders/<id>/shot_NN.mp4` (FFmpeg H.264) or PNGs that we encode with ffmpeg.

**Version:** Blender **5.2 LTS** (5.2.5, 24 Nov 2026). The portable zip is 387 MiB ([listing](https://download.blender.org/release/Blender5.2/)) and about 1.3 GB unpacked. Blender 5.x needs OpenGL 4.3 and supports Intel iGPUs from Kaby Lake on, so this UHD (Xe) qualifies. Cycles GPU needs an Arc card, so on this machine **Cycles runs on the CPU only** ([summary](https://www.renderahouse.com/blog/blender-system-requirements)). CLI flags: [manual](https://docs.blender.org/manual/en/4.5/advanced/command_line/arguments.html). The engine id is `BLENDER_EEVEE` (check with `-E help`).

**Render time for a 70 s video (2100 frames).** These are estimates; step 2 below benchmarks them.

| Engine and settings | s/frame | 70 s video |
|---|---|---|
| Workbench (Studio light, shadows + cavity), 1080×1920 | 0.15–0.3 | **5–10 min** |
| Eevee, 1080×1920, 16 samples, soft shadows, AO | 1.5–4 | 1–2.5 h |
| **Eevee, 540×960, 8 samples, 15 fps, upscaled** | 0.3–0.7 | **5–12 min** |
| Cycles CPU, 1080×1920, 16 spp + OIDN denoise | 10–25 | 6–15 h (not viable daily) |

Ways to cut render time:

- Render at 540×960 and upscale with `ffmpeg -vf scale=1080:1920:flags=lanczos`. Flat colours upscale cleanly.
- Animate on 15 fps and let `make_video.py` output 30 fps. This reads as a stylistic "on twos" and halves the frames.
- Use 4–8 Eevee samples, turn off raytracing, volumetrics and motion blur, and render all shots in **one** Blender process so shaders compile once (the first frame can take 30–90 s).
- Static shots can be a 1-frame still with zoom, which `make_video.py` already handles.

## 4. Path B: Roblox Studio via its built-in MCP

The built-in server (`%LOCALAPPDATA%\Roblox\mcp.bat` → `StudioMCP.exe`, both present on this PC) exposes these tools ([docs](https://create.roblox.com/docs/studio/mcp)):

- `execute_luau` (Edit, Client or Server datamodel)
- `search_asset` / `insert_asset` (Creator Store)
- `upload_image` / `store_image`
- `generate_avatar`, `generate_animation` (R15, ≤10 s), `generate_mesh`, `generate_procedural_model`
- `start_stop_play`, `get_console_output`
- **`screen_capture`**: screenshots, plus video recording during playtests
- keyboard/mouse input, `save_place`, `list_roblox_studios` (every call needs a `studio_id`)

To enable it: Assistant → … → Manage MCP Servers → *Enable Studio as MCP server*.

Avoid the `generate_*` tools: they are AI-generated, which the user rejects.

**Driving a cutscene from JSON:**

1. Python turns the story and timings into a Luau `ModuleScript` table: shots, start times, set, characters, expression, and the camera for each beat.
2. `execute_luau` (Edit) builds or loads the sets from Parts. It creates R6 characters with `Players:CreateHumanoidModelFromDescription(desc, Enum.HumanoidRigType.R6)`, using body colours plus free catalog shirt and pants.
3. A LocalScript run with `start_stop_play` plays the cutscene:
   - Sets `Camera.CameraType = Scriptable`.
   - Moves the camera with `TweenService:Create(camera, TweenInfo.new(beatLen, Quad, InOut), {CFrame=...})` for each beat.
   - Plays idle, walk and wave animations through `Animator:LoadAnimation`.
   - Swaps the head `Decal.Texture` to one of 8 uploaded face images at each shot.

Moon Animator 2 isn't required. It's paid, and third-party sites quote about $30 ([ref](https://thetoolstrunk.com/how-much-is-moon-animator/)).

**Recording.** Studio has no offline renderer, so the cutscene is captured in real time (about 70 s per video):

- `ffmpeg -f gdigrab -framerate 30 -i title="<Studio window>"` (ffmpeg is already installed), or OBS (about 150 MB).
- **Portrait trick:** roll the scripted camera 90° and record the landscape 1920×1080 window, then `transpose` it in ffmpeg. That gives true 1080×1920 without the Device Emulator's letterboxing.
- Flash one white frame at t=0 as a sync mark, then cut `shot_NN.mp4` files using the timings.
- Use graphics quality 6–8 so the iGPU holds 30 fps.

**Rules.** Roblox's licensed-music help article (via a [secondary source](https://clip.dor.gg/en/blog/roblox-video-copyright-music)) lets players **monetize gameplay videos on YouTube**, and big Roblox story channels are in YPP. Roblox's [Name & Logo guidelines](https://en.help.roblox.com/hc/en-us/articles/115001708126) forbid commercial use of the name and logo without a licence. **I found no explicit blanket licence for monetized machinima**, so the risk is low but real. To keep it low:

- No "Roblox" in account names or logos.
- No Roblox-library audio.
- Our own place and builds.
- Re-check the current [Terms of Use](https://en.help.roblox.com/hc/en-us/articles/115004647846) before monetizing.

## 5. Recommendation

| Account | Path | Why |
|---|---|---|
| **rewatch-it** (voxel) | **A: Blender, build first** | Simplest geometry, the user's favourite, fully procedural, deterministic offline render |
| **in-this-town** (low-poly) | A (same code, Kenney/Quaternius kits + sunset/bloom presets) | Volumetric and sunset looks need Eevee |
| **in-this-world** (Roblox) | **B: Roblox Studio + MCP** | The authentic look comes free and real-time rendering suits the iGPU. Faking R6 in Blender looks "off" |
| **the-dome** (round-head) | A (sphere and capsule rigs, city kit) | Needs custom 2D line faces and crowds, which are easy in bpy |

### Build plan: voxel (rewatch-it)

**Install:**

- Blender 5.2.5 LTS zip, 387 MiB, unpacked to `tools/blender/`. No installer, no admin rights.
- Optional: Kenney Furniture Kit and City Kit Suburban (a few MB each, CC0).
- Nothing in pip. Faces are drawn with Blender's bundled numpy.

**Steps:**

1. Add `BLENDER` to `.env` and write `make_blender.py` (the bpy side) plus `render_shots.py`. `render_shots.py` writes `renders/<id>/scene.json` from the story and timings, then calls Blender.
2. **Benchmark:** one shot of `001-the-quiet` in Workbench and in Eevee at 540×960/8 samples. Pick the engine from the measured s/frame.
3. **Face atlas:** 9 PNGs at 512² (`faces/<expr>.png`) with a pastel skin background, black dot eyes with white glints, brows, mouth and blue tear strips.
4. **Character factory:** `build_character(spec)` returns a rig of boxes with pivots. The face plane carries the expression materials.
5. **Set builders:** one function per `SET`, cached to `.blend`. Start with `HOUSE_PORCH`, `STREET`, `LAKE_DOCK`, `HOUSE_BEDROOM` and `BATHROOM` (mirror = glossy plane). Then add **time-of-day presets**.
6. **Shot assembler:** place the set and characters in a 2–3 character staging layout (facing each other or camera). Set the face for the shot, add idle/talk keys, then keyframe the camera per beat and render the frame range to `shot_NN.mp4`.
7. Run `make_video.py 001-the-quiet`. It picks up the renders automatically. Tune colours against `new_Df-aimOswbS.sheet.jpg`.
8. Later: `--style lowpoly|roundhead` presets (Kenney/Quaternius kits, sunset + bloom; sphere heads + capsules) reuse steps 4–6.
