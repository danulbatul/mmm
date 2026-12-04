# Accounts and content-type test plan

Settings for each account live in `accounts.json` (hero, shape, voice, caption style, music level). Stories made with `--account` inherit them.

**Idea:** one pipeline, 4 accounts, and each account is **one recurring hero + one story shape + one look**, so every account gets its own name people remember. Same posting rhythm on all four, then keep whatever wins.

| Account | Hero (same every episode) | Shape | Look | Length | Ending |
|---|---|---|---|---|---|
| **1. In This Town** | Mia, 16 (voice: Ava) | A. Secret last day | Low-poly, warm sunsets, yellow-keyword captions | 60–90 s | Tragic and tender |
| **2. In This World** | Leo, 10 (voice: Andrew) | B. Rule + loophole | Roblox-style avatars, red counter badge | 90 s–2 min | Partial win that costs something |
| **3. Rewatch It** | Noah, 12 (voice: Brian) | C. "It was me all along" + hidden clues | Voxel, pastel colours, pill captions, "Rewatch it." end card | 45–75 s | Dark flip |
| **4. The Dome** (or any world) | "Blue", 13, with a little sibling to protect (voice: William) | D. Serial cliffhanger | Round-head cartoon people, big counters and signs | 2–3 min per part | Cliffhanger plus a comment poll |

- **Same rhythm on every account:** 1 post a day, same time of day, for 3–4 weeks.
- **Post the same video to TikTok, Reels and Shorts** for that account. That's fine. Never post one video on two *different* accounts.
- **Track** `out/stories.csv` (add the account column per post). Judge each account by its **median** views after 20–30 posts, plus average watch %. Then move the losers' slots to the winner's format.
- **The creator's data says dark endings win by about 30×.** Test that inside an account: alternate costly and soft endings and compare.

## Do you need endpoints on your server?
**Not to start.** Making videos is all local, and posting can be done by hand or with each platform's built-in scheduler (free).

Once you post more than about 4 videos a day, a small API on danulbatul.com helps. It holds the accounts' **official** platform sign-ins (OAuth) so they never sit on this PC:

| Endpoint | What it does |
|---|---|
| `GET /api/reels/stats?account=&since=` | Per post: platform, url, story_id, posted_at, views, likes, comments, shares, avg_watch_pct. Pulled server-side from the YouTube Analytics API, Instagram Graph insights and TikTok's API. **Most useful: it closes the "what goes most" loop automatically.** |
| `POST /api/reels/posts` | Multipart: video file, caption, hashtags, account, platform, publish_at. Queues the post and publishes it through the official APIs. |
| `GET /api/reels/posts?status=` | Queued, published or failed posts, with platform post ids. |

Auth: `Authorization: Bearer <token>`. I'd keep the token in a git-ignored `.env` file and never print it.

Platform limits:
- **YouTube** uploads work with the Data API.
- **Instagram** needs Professional accounts linked to a Facebook Page.
- **TikTok** only publishes publicly after its app review, so keep TikTok on manual or scheduled posting until then.
