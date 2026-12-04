"""
Free AI visuals: one 1080x1920 image per shot via Pollinations (Flux), so every story gets real visuals
without Blender/Roblox. make_video.py then animates each image with a slow zoom.

Usage:
  python make_images.py                    # every story that has timings but no renders yet
  python make_images.py 004-the-echo       # one story (re-generates its missing shots)
  python make_images.py 004-the-echo --force

Needs POLLINATIONS_TOKEN in .env for production (free account at https://enter.pollinations.ai).
Without a token Pollinations adds a watermark -> the images are saved as PREVIEW only and
publish.py refuses to post that story. Re-run with a token (and --force) to replace them.

Looks: accounts.json -> <account> -> "style" (art style) and "hero_look"; side characters are below.
Your own renders always win: this never overwrites a shot_NN.mp4/.mov/.png you made yourself.
"""
import argparse, json, os, sys, time, urllib.parse, urllib.request
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE / "out"
RENDERS = HERE / "renders"
DEFAULT_STYLE = ("stylized low-poly 3D animation still, blocky toy-like characters with simple cute 2D faces, "
                 "soft global illumination, warm cinematic colours")
CAST = {
    "DAD": "a tall dad with short dark hair and a plaid shirt",
    "MOM": "a mom with a brown ponytail and a green sweater",
    "GRANDPA": "a grandpa with white hair, glasses and a grey cardigan",
    "GRANDMA": "a grandma with a white bun and a purple cardigan",
    "SIBLING_KID": "a small boy with messy blond hair and a red t-shirt",
    "STRANGER_KID": "a little kid in a blue cap",
    "TOWNSPERSON": "a friendly townsperson",
    "DOG": "a scruffy brown dog",
    "VILLAIN": "a smug man in a dark uniform with a moustache",
    "CROWD": "a crowd of townspeople",
}
CAMERA = {"static": "medium shot", "slow_push_in": "medium close-up", "slow_pan": "wide shot",
          "wide_establishing": "wide establishing shot", "close_up": "close-up"}
TIME = {"morning": "soft morning light", "day": "bright daylight", "sunset": "golden sunset light",
        "night": "moonlit night, warm lamps", "dawn": "pale pink dawn light"}


def env():
    p = HERE / ".env"
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
    return os.environ.get("POLLINATIONS_TOKEN", "")


def prompt(shot, acc):
    style = acc.get("style") or DEFAULT_STYLE
    hero = acc.get("hero_look") or "a teenager with brown hair and a blue hoodie"
    who = []
    for c in shot.get("characters", []):
        who.append(hero if c.startswith("NARRATOR") else CAST.get(c, c.lower().replace("_", " ")))
    people = (", ".join(who) + f", {shot.get('expression', 'neutral')} expression") if who else "no people, empty scene"
    place = shot.get("set", "street").lower().replace("_", " ")
    return (f"{style}. {CAMERA.get(shot.get('camera'), 'medium shot')} of {people}, in a {place}, "
            f"{TIME.get(shot.get('time'), 'soft light')}. Scene: {shot['line'][:160]}. "
            "Wholesome family animation, fully clothed characters, vertical 9:16 frame, no text, no letters, no watermark")


def fetch(p, seed, token):
    q = {"width": 1080, "height": 1920, "seed": seed, "model": "flux", "nologo": "true", "enhance": "false"}
    url = "https://image.pollinations.ai/prompt/" + urllib.parse.quote(p) + "?" + urllib.parse.urlencode(q)
    headers = {"User-Agent": "inthistown-images/1.0"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    for attempt in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=180) as r:
                data = r.read()
                if r.headers.get("Content-Type", "").startswith("image/") and len(data) > 10000:
                    return data
        except Exception as e:
            err = e
        time.sleep(20 * (attempt + 1))                      # anonymous tier: about 1 request / 15 s
    raise SystemExit(f"Pollinations failed 5 times ({err if 'err' in dir() else 'bad response'})")


def run(story_id, force, token, accs):
    story = json.loads((OUT / f"{story_id}.json").read_text(encoding="utf-8"))
    acc = accs.get(story.get("account", ""), {})
    folder = RENDERS / story_id
    folder.mkdir(parents=True, exist_ok=True)
    seed = abs(hash(story_id)) % 100000 if False else sum(map(ord, story_id)) * 97 % 100000   # stable per story
    made = 0
    for i, shot in enumerate(story["shots"], 1):
        mine = [p for p in folder.glob(f"shot_{i:02d}.*") if p.suffix.lower() in (".mp4", ".mov", ".webm", ".png")]
        target = folder / f"shot_{i:02d}.jpg"
        if mine or (target.exists() and not force):
            continue
        target.write_bytes(fetch(prompt(shot, acc), seed, token))
        made += 1
        print(f"  {story_id} shot {i:02d}/{len(story['shots'])}")
        if not token:
            time.sleep(15)
    marker = folder / "PREVIEW_WATERMARKED"
    if token and made:
        marker.unlink(missing_ok=True)
    elif not token and made:
        marker.write_text("made without POLLINATIONS_TOKEN - has a watermark, publish.py will not post this\n")
    print(f"{story_id}: {made} new image(s){'' if token else ' (PREVIEW - watermarked, no token)'}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--force", action="store_true", help="re-generate images (keeps your own renders)")
    a = ap.parse_args()
    token = env()
    accs = json.loads((HERE / "accounts.json").read_text(encoding="utf-8"))
    ids = a.ids or [p.stem for p in sorted(OUT.glob("*.json")) if not (RENDERS / p.stem).exists()]
    if not token:
        print("no POLLINATIONS_TOKEN in .env -> watermarked PREVIEW images (won't be published)")
    for sid in ids:
        run(sid, a.force, token, accs)


if __name__ == "__main__":
    main()
