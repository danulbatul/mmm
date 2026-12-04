# Fiverr gig: animated story reels (draft, ready to paste)

**Why this one:** of everything in MONEY_PLAN.md, it pays fastest. Clients pay per video, and your `inthistown` pipeline already does about 90% of the work: script → voice → captions → shots → music.

**Before you post it**
- Fiverr sellers must be **18+**. If you aren't, a parent or guardian has to run the account. The same goes for PayPal and Payoneer payouts.
- Don't use the word "Roblox" in the gig. Sell it as "3D blocky / low-poly animated story". Roblox's own name is trademarked, and "faceless 3D story" is also what buyers search for.
- Use your 4 finished reels from `inthistown/out/video/` as the gig video and portfolio. That's your proof.

---

## Media (ready to upload)
- **Gig video:** `media/gig_video_30s.mp4`. It's 30 s, 1920×1080, and plays three finished reels side by side under the title "YOUR STORY > A 3D ANIMATED REEL". The audio comes from Borrowed Days. Fiverr allows videos up to 75 s.
- **Gallery image:** `media/gig_gallery_1280x769.png`
- Upload 001, 002 and 004 from `inthistown/out/video/` as portfolio samples too.

## Gig title (max 80 chars)
**I will create a 3D animated story reel for TikTok, Reels and Shorts**

## Category
Video & Animation → Animated explainers (or Short video ads / Social media videos)

## Search tags (5)
`story animation`, `faceless video`, `tiktok video`, `youtube shorts`, `3d animation`

## Description
> Your story, turned into a **60–90 second 3D animated reel** built to hold attention to the end.
>
> The story reel includes:
> - **2-second hook** with a weird rule that stops the scroll
> - A **new shot every ~2 seconds**, with word-by-word captions
> - Natural AI voiceover, music under the voice
> - An ending people rewatch and comment on
>
> **You send:** a story idea, a script, or just a topic ("a kid who can see how many days people have left").
> **You get:** a vertical 1080×1920 MP4, ready to post, plus a no-music version so you can add a trending sound in the app.
>
> Good for faceless channels, storytellers, authors promoting books, brands that want story-style ads, and Roblox/game creators promoting their game.
>
> Message me before ordering if you need a specific style or a longer series.

## Packages
| | Basic | Standard | Premium |
|---|---|---|---|
| Name | One reel | Story pack | Channel starter |
| Reels | 1 | 3 | 7 |
| Length | up to 60 s | up to 90 s | up to 90 s |
| Script written for you | from your script | ✓ | ✓ + series hero/format |
| Voice options | 1 | 3 to pick from | 3 to pick from |
| Revisions | 1 | 2 | 3 |
| Delivery | 3 days | 5 days | 7 days |
| **Price** | **$15** | **$40** | **$85** |

Start low to get your first reviews, then raise prices about 30% after 5 five-star reviews.

**Gig extras:** fast delivery +$10, extra 30 s +$10, custom thumbnail/cover +$5, source project files +$20.

## FAQ
- **Is the voice AI?** Yes, natural neural voices. You can send your own voice recording instead.
- **Can I monetize the videos?** The delivery includes a voice-only version so you can choose music cleared for your use. Monetization eligibility depends on your account, rights and the platform's review.
- **Do you post them for me?** No, you get the files. (Posting could be a paid extra later.)

## Requirements to ask the buyer
1. Story/script or topic
2. Tone: sad / creepy / funny / wholesome
3. Platform and any captions/hashtags they want
4. Any characters' names or a recurring hero

---

## Delivery workflow (how the pipeline does each order)
1. Put the buyer's story in `inthistown/out/<id>.json`, following FORMAT.md (hook → name and stakes by 15 s → clues → a costly ending).
2. `python make_voice.py <id>`, then `python make_video.py <id>`.
3. Render real shots for the Standard and Premium tiers (`render_roblox.py`). Basic can use the storyboard look.
4. Deliver both `<id>.mp4` and `<id>.nomusic.mp4`.

Time per reel once it's running: about 20–40 min, mostly reviewing.

## Same offer elsewhere (free)
- **Reddit:** r/forhire, r/slavelabour (cheap first jobs for reviews)
- **Discord:** Roblox dev servers (HiddenDevs, Roblox Dev Talk). "I'll make a story reel ad for your game" is a natural fit there.
- **Upwork** has the same packages but needs paid "connects" to apply. Skip it until you have money.
