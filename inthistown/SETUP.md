# Going live: free scheduling with Postiz on your own server

**Why Postiz?** It's free and open source, has no channel limit when you host it yourself, connects TikTok, Instagram and YouTube, and has a public API that `publish.py` uses. Buffer's free plan only allows 3 channels with 10 queued posts each, and you need 12 channels (4 accounts × 3 platforms).

## 1. Install Postiz on danulbatul.com (about 30 min)
1. Point a subdomain, e.g. `social.danulbatul.com`, at your server.
2. Install Docker and Compose on the server, then:
   ```
   git clone https://github.com/gitroomhq/postiz-docker-compose
   cd postiz-docker-compose
   ```
3. In the compose file's environment section, set:
   ```
   MAIN_URL=https://social.danulbatul.com
   FRONTEND_URL=https://social.danulbatul.com
   NEXT_PUBLIC_BACKEND_URL=https://social.danulbatul.com/api
   JWT_SECRET=<long random string>
   STORAGE_PROVIDER=local
   API_LIMIT=60            # public API requests per hour (default 30); each story uses about 3
   ```
   Keep `DATABASE_URL` and `REDIS_URL` as the compose file sets them.
4. Run `docker compose up -d`. Put HTTPS in front of it (Caddy, or nginx + certbot) and proxy to the port the compose file exposes. **TikTok needs HTTPS** and publicly reachable media URLs.
5. Open the site, create your admin user, then go to **Settings → Public API** and copy the API key.

## 2. Developer apps (one per platform, owned by you)
You own every account, so for Meta and YouTube you can add yourself as app admin, tester or test user, and **no public app review is needed**. TikTok is different (see its row).

| Platform | Where | What to set |
|---|---|---|
| **TikTok** | developers.tiktok.com, create an app | Products: Login Kit + Content Posting API. Scopes: `user.info.basic`, `user.info.profile`, `video.upload`, `video.publish`, `video.create`. Redirect: `https://social.danulbatul.com/integrations/social/tiktok`. Env: `TIKTOK_CLIENT_ID`, `TIKTOK_CLIENT_SECRET`. **Until TikTok audits the app, direct posts are forced to private.** That's why `publish.py` uses UPLOAD mode: the video lands in the account's TikTok inbox at the scheduled time, you add the trending sound and publish within 24 h. I haven't confirmed that UPLOAD mode works before the audit; check with your first test post. |
| **Instagram** | developers.facebook.com, create an app (Business type) | Instagram accounts must be Professional and linked to a Facebook Page. Add each account owner as an app role. Redirect: `.../integrations/social/instagram`. Env: `FACEBOOK_APP_ID`, `FACEBOOK_APP_SECRET`. |
| **YouTube** | console.cloud.google.com | Enable YouTube Data API v3. Create an OAuth client (Web). Redirect: `.../integrations/social/youtube`. Env: `YOUTUBE_CLIENT_ID`, `YOUTUBE_CLIENT_SECRET`. Add your Google accounts as test users. Note: in "Testing" mode Google expires the login after 7 days, so switch the consent screen to "In production". It will show an "unverified app" warning, which is fine for your own accounts. |

After adding the env vars, run `docker compose down && docker compose up -d`.

## 3. Connect the accounts
In Postiz, add channels: for each of your 4 accounts, connect its TikTok, Instagram and YouTube. Optionally group them by "customer" = account.

## 4. Connect this pipeline
```
copy .env.example .env               # then fill in POSTIZ_URL + POSTIZ_API_KEY
python publish.py channels           # lists channel ids
```
Paste the ids into `accounts.json` → each account → `"channels": {"tiktok": "...", "instagram": "...", "youtube": "..."}`. Set `"post_times"` (local PC time, e.g. `["19:00"]` or `["12:00", "19:00"]`), then:
```
python run.py --check                # everything should be [ok]
python publish.py schedule --dry-run # preview
python run.py                        # build new videos + schedule everything that's finished
```

## Rules the pipeline enforces
- **Only finished videos get posted.** If any shot is still a storyboard card (no `renders/<id>/shot_NN.mp4`), the story is skipped. Use `--allow-cards` only for test posts.
- **One post per account per time slot.** It never schedules two posts on top of each other.
- **No copyrighted music baked in.** TikTok gets the voice-only version (add the trending sound in the app). Instagram and YouTube get your royalty-free `music/` track. Before going live, replace the placeholder music with real royalty-free tracks.
- **AI disclosure** (`made_with_ai`) is switched on for all platforms.
- **Everything scheduled** is logged to `out/publish_log.json`, and `out/stories.csv` gets the account + post time.

## Daily automation (optional)
```
schtasks /Create /SC DAILY /ST 10:00 /TN "inthistown" /TR "python C:\Users\user\Desktop\!zone\inthistown\run.py"
```
