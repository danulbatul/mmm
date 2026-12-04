# In this town: free story-video pipeline

Everything runs on your PC for free. The only service involved is the free Microsoft voice that edge-tts uses. The format itself is described in [FORMAT.md](FORMAT.md).

## Quick start
```
pip install -r requirements.txt
python run.py --check     # what's missing
python run.py             # voice + video for new stories, then schedule finished ones (SETUP.md)
```

## Run order (what run.py does)
| Step | Command | Output |
|---|---|---|
| 1. Stories | write them yourself, ask Claude, or `python generate_stories.py -n 5 --account in-this-town -m <ollama model>` | `out/<id>.json` with the story and shot list |
| 2. Music (once) | drop royalty-free tracks into `music/` (YouTube Audio Library, Pixabay Music), or `python make_music.py` for generated placeholders | `music/*.mp3/.wav` |
| 3. Voice | `python make_voice.py` (only stories that have no audio yet) | `out/voice/<id>.mix.mp3`, `.ass` captions, `.timings.json` |
| 4. Video | `python make_video.py` | `out/video/<id>.mp4` (with music) + `<id>.nomusic.mp4` (voice only, add a trending sound in-app) |
| 5. Real visuals | render each shot as `renders/<id>/shot_NN.mp4` (or `.png`) using the start/end times in `out/voice/<id>.timings.json`, then `python make_video.py <id>` | shots without a render keep their storyboard card |
| 6. Publish | `python publish.py schedule` (Postiz, see [SETUP.md](SETUP.md)) | scheduled on every account's TikTok / Instagram / YouTube |

## Music: trending sounds vs. baked-in
Popular sounds such as the sped-up "Numbers" by Temporex are copyrighted. Don't bake them into the file, or YouTube Content ID claims it and IG/TikTok may mute it. Instead, post `<id>.nomusic.mp4` and pick the sound from the app's own library when you post. The app licenses it, and a trending sound also helps reach. Keep the `.mp4` with music for platforms or uploads where you can't add a sound, and use only royalty-free tracks in `music/` for that.

## Reference reels
`python analyze_reel.py <reel.mp4 or public reel URL>` gives you a frame sheet, a transcript and pacing/music stats.

## Choosing a voice
Each account has its own voice in `accounts.json`. Listen to `out/voice/samples/`. Each file is the opening of story 1 in a different voice. Then re-voice with your pick:
```
python make_voice.py --voice en-US-BrianMultilingualNeural 001-the-quiet 002-borrowed-days
python make_video.py 001-the-quiet 002-borrowed-days
```
Other options: `--music none`, `--music music/x.mp3`, `--music-db -6`, `--cap-words 1`, `--cap-style yellow|outline|pill`. These override the account settings.

## Story JSON extras (per shot)
- `"pause_before": 1.4`: silence before the line. Use it before the twist.
- `"delivery": "slow"`: slower and lower. The last two lines are slow automatically.
- `"hud": "DAD: 9/10"`: a red counter badge at the top. It stays until a later shot changes it; `""` hides it.
- `"overlay": "CHANCE OF HUGS: 100%"`: big yellow text, shown during that shot only.
- Top level: `"account"` (uses accounts.json) and `"end_card": "Rewatch it.\nWatch the dog."`, shown over the last 3 s.
- `out/voice/<id>.timings.json` also lists **beats**, a cut about every 2 s with an alternating camera, which is the cut rhythm of the reference reels.

## Tracking
`out/stories.csv` has one row per story. Fill in account, posted, views_48h, views_7d and avg_watch%, then compare formats by **median** views after 20–30 posts per account.
