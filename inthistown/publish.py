"""
Schedule finished videos on Postiz (free, open source, self-hosted) for every account in accounts.json.

Setup once: see SETUP.md, then put POSTIZ_URL and POSTIZ_API_KEY in .env (copy .env.example).

Usage:
  python publish.py channels                     # list connected channels -> copy their ids into accounts.json
  python publish.py schedule --dry-run           # show what would be scheduled, no API calls
  python publish.py schedule                     # upload + schedule every finished, unscheduled story
  python publish.py schedule 004-the-echo        # only these stories
  python publish.py schedule --allow-cards       # also post videos that still use storyboard cards (testing only)

Per platform (defaults below, override per account in accounts.json -> "platforms"):
  tiktok     nomusic video, content_posting_method UPLOAD -> lands in the TikTok app inbox at the scheduled time,
             you add the trending sound (e.g. sped-up "Numbers") and publish within 24 h
  instagram  video with royalty-free music, posted as a Reel at the scheduled time
  youtube    video with royalty-free music, public Short at the scheduled time
Scheduled slots: accounts.json -> "post_times" (local PC time), one story per slot, never two per slot.
Log: out/publish_log.json (what was scheduled where); also fills account + posted in out/stories.csv.
"""
import argparse, csv, json, mimetypes, os, sys, time, urllib.error, urllib.request, uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from make_video import find_render

HERE = Path(__file__).parent
OUT = HERE / "out"
VIDEO_DIR = OUT / "video"
RENDERS = HERE / "renders"
LOG = OUT / "publish_log.json"

PLATFORM_DEFAULTS = {
    "tiktok": {"video": "nomusic", "settings": {
        "__type": "tiktok", "privacy_level": "PUBLIC_TO_EVERYONE", "duet": False, "stitch": True, "comment": True,
        "autoAddMusic": "no", "brand_content_toggle": False, "brand_organic_toggle": False,
        "content_posting_method": "UPLOAD", "video_made_with_ai": True}},
    "instagram": {"video": "mix", "settings": {"__type": "instagram", "post_type": "post", "made_with_ai": True}},
    "instagram-standalone": {"video": "mix", "settings": {"__type": "instagram-standalone", "post_type": "post",
                                                           "made_with_ai": True}},
    "youtube": {"video": "mix", "settings": {"__type": "youtube", "type": "public", "selfDeclaredMadeForKids": "no",
                                              "made_with_ai": True}},
}


# ---------- config ----------
def load_env():
    env = HERE / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
    url, key = os.environ.get("POSTIZ_URL", "").rstrip("/"), os.environ.get("POSTIZ_API_KEY", "")
    return url, key


def accounts():
    return json.loads((HERE / "accounts.json").read_text(encoding="utf-8"))


def read_log():
    return json.loads(LOG.read_text(encoding="utf-8")) if LOG.exists() else []


# ---------- api ----------
class Postiz:
    def __init__(self, url, key):
        if not url or not key:
            sys.exit("POSTIZ_URL / POSTIZ_API_KEY missing - copy .env.example to .env and fill it in (see SETUP.md)")
        self.base, self.key = f"{url}/api/public/v1" if "/public/v1" not in url else url, key

    def call(self, method, path, body=None, ctype="application/json"):
        data = body if isinstance(body, (bytes, type(None))) else json.dumps(body).encode()
        for attempt in range(6):
            req = urllib.request.Request(self.base + path, data=data, method=method,
                                         headers={"Authorization": self.key, "Content-Type": ctype,
                                                  "Accept": "application/json",
                                                  # Cloudflare blocks the default "Python-urllib" signature
                                                  "User-Agent": "inthistown-publisher/1.0 (+https://danulbatul.com)"})
            try:
                with urllib.request.urlopen(req, timeout=600) as r:
                    raw = r.read()
                    return json.loads(raw) if raw else None
            except urllib.error.HTTPError as e:
                msg = e.read().decode(errors="replace")[:500]
                if e.code == 429 and attempt < 5:             # Postiz default: 30 requests / hour
                    wait = 120 * (attempt + 1)
                    print(f"  rate limited, waiting {wait}s ...")
                    time.sleep(wait)
                    continue
                raise SystemExit(f"Postiz {method} {path} -> HTTP {e.code}: {msg}")
            except urllib.error.URLError as e:
                if attempt < 2:
                    time.sleep(10)
                    continue
                raise SystemExit(f"cannot reach Postiz at {self.base}: {e.reason}")

    def upload(self, path):
        b = uuid.uuid4().hex
        mime = mimetypes.guess_type(path.name)[0] or "video/mp4"
        body = (f"--{b}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{path.name}\"\r\n"
                f"Content-Type: {mime}\r\n\r\n").encode() + path.read_bytes() + f"\r\n--{b}--\r\n".encode()
        r = self.call("POST", "/upload", body, f"multipart/form-data; boundary={b}")
        return {"id": r["id"], "path": r["path"]}


# ---------- scheduling ----------
def finished(story_id, allow_cards):
    """video exists and (unless allowed) every shot has a real render instead of a storyboard card"""
    video = VIDEO_DIR / f"{story_id}.mp4"
    if not video.is_file() or video.stat().st_size == 0:
        return False, "no video yet (run make_video.py)"
    if (RENDERS / story_id / "PREVIEW_WATERMARKED").exists() and not allow_cards:
        return False, "images are watermarked previews (add POLLINATIONS_TOKEN, run make_images.py --force)"
    if allow_cards:
        return True, ""
    timing = OUT / "voice" / f"{story_id}.timings.json"
    if not timing.is_file():
        return False, "missing shot timings (run make_voice.py and make_video.py)"
    t = json.loads(timing.read_text(encoding="utf-8"))
    shots = [find_render(story_id, i) for i in range(1, len(t["shots"]) + 1)]
    missing = sum(shot is None or not shot.is_file() or shot.stat().st_size == 0 for shot in shots)
    if missing:
        return False, f"{missing}/{len(shots)} shots still storyboard cards (renders/{story_id}/shot_NN.mp4)"
    cards = VIDEO_DIR / f"{story_id}.cards.ass"
    if any(src.stat().st_mtime_ns > video.stat().st_mtime_ns for src in [timing, *shots]) or (
        cards.is_file() and any(line.startswith("Dialogue:") for line in cards.read_text(encoding="utf-8").splitlines())
    ):
        return False, f"assemble the updated shots first (python make_video.py {story_id})"
    return True, ""


def next_slots(acc_key, cfg, log):
    """yield free local datetimes at the account's post_times, after now+30min and after its last scheduled post"""
    times = sorted(cfg.get("post_times") or ["18:00"])
    taken = [datetime.fromisoformat(e["local_time"]) for e in log if e["account"] == acc_key]
    t = max([datetime.now() + timedelta(minutes=30)] + [x + timedelta(minutes=1) for x in taken])
    day = t.date()
    while True:
        for hm in times:
            h, m = map(int, hm.split(":"))
            slot = datetime(day.year, day.month, day.day, h, m)
            if slot >= t:
                yield slot
        day += timedelta(days=1)


def caption(story):
    tags = " ".join("#" + h.lstrip("#") for h in story.get("hashtags", []))
    return f"{story.get('caption', '').strip()}\n\n{tags}".strip()


def build_post(story, cfg, media, slot):
    posts = []
    for platform, integration in (cfg.get("channels") or {}).items():
        if not integration:
            continue
        p = {**PLATFORM_DEFAULTS[platform], **(cfg.get("platforms", {}).get(platform, {}))}
        settings = dict(p["settings"])
        if platform == "tiktok":
            settings["title"] = story["title"][:90]
        if platform == "youtube":
            settings["title"] = f"{story['title']} #shorts"[:100]
            settings["tags"] = [{"value": h, "label": h} for h in story.get("hashtags", [])][:15]
        posts.append({"integration": {"id": integration},
                      "value": [{"content": caption(story), "image": [media[p["video"]]]}],
                      "settings": settings})
    utc = slot.astimezone().astimezone(timezone.utc)      # naive slot = local PC time
    return {"type": "schedule", "date": utc.strftime("%Y-%m-%dT%H:%M:%S.000Z"), "shortLink": False,
            "tags": [], "posts": posts}


def update_csv(story_id, account, when):
    p = OUT / "stories.csv"
    if not p.exists():
        return
    rows = list(csv.DictReader(open(p, newline="", encoding="utf-8")))
    cols = list(rows[0].keys()) if rows else []
    for r in rows:
        if r["id"] == story_id:
            r["account"], r["posted"] = account, when
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(rows)


def cmd_schedule(a):
    accs, log = accounts(), read_log()
    done = {e["story_id"] for e in log}
    ids = a.ids or [p.stem for p in sorted(OUT.glob("*.json")) if p.stem not in done]
    api = None if a.dry_run else Postiz(*load_env())
    slots = {}
    for sid in ids:
        if sid in done and not a.ids:
            continue
        story = json.loads((OUT / f"{sid}.json").read_text(encoding="utf-8"))
        acc_key = story.get("account")
        cfg = accs.get(acc_key or "", {})
        ok, why = finished(sid, a.allow_cards)
        if not acc_key or not cfg:
            print(f"skip {sid}: no account in story JSON"); continue
        if not any((cfg.get("channels") or {}).values()):
            print(f"skip {sid}: account '{acc_key}' has no channel ids in accounts.json (run: publish.py channels)"); continue
        if not ok:
            print(f"skip {sid}: {why}"); continue
        variants = {PLATFORM_DEFAULTS[pl]["video"] if "video" not in cfg.get("platforms", {}).get(pl, {})
                    else cfg["platforms"][pl]["video"] for pl, i in cfg["channels"].items() if i}
        files = {v: VIDEO_DIR / (f"{sid}.mp4" if v == "mix" else f"{sid}.nomusic.mp4") for v in variants}
        mix = VIDEO_DIR / f"{sid}.mp4"
        stale = [f.name for f in files.values()
                 if not f.is_file() or f.stat().st_size == 0 or f.stat().st_mtime_ns < mix.stat().st_mtime_ns]
        if stale:
            print(f"skip {sid}: missing or stale export {', '.join(stale)} (run make_video.py)"); continue
        slot = next(slots.setdefault(acc_key, next_slots(acc_key, cfg, log)))
        if a.dry_run:
            media = {v: {"id": f"<upload {f.name}>", "path": f"<url of {f.name}>"} for v, f in files.items()}
            print(f"\n[dry-run] {sid} -> {acc_key} at {slot:%Y-%m-%d %H:%M} local")
            print(json.dumps(build_post(story, cfg, media, slot), indent=2)[:1500])
            continue
        media = {v: api.upload(f) for v, f in files.items()}
        res = api.call("POST", "/posts", build_post(story, cfg, media, slot))
        entry = {"story_id": sid, "account": acc_key, "local_time": slot.isoformat(timespec="minutes"),
                 "platforms": [pl for pl, i in cfg["channels"].items() if i], "result": res,
                 "scheduled_at": datetime.now().isoformat(timespec="seconds")}
        log.append(entry)
        LOG.write_text(json.dumps(log, indent=2), encoding="utf-8")
        update_csv(sid, acc_key, entry["local_time"])
        print(f"scheduled {sid} -> {acc_key} {', '.join(entry['platforms'])} at {slot:%Y-%m-%d %H:%M}")


def cmd_channels(a):
    api = Postiz(*load_env())
    rows = api.call("GET", "/integrations") or []
    print(f"{'id':<28} {'platform':<22} {'name':<28} disabled")
    for r in rows:
        print(f"{r['id']:<28} {r.get('identifier', ''):<22} {r.get('name', '')[:28]:<28} {r.get('disabled')}")
    print("\nPaste ids into accounts.json -> <account> -> channels {\"tiktok\": id, \"instagram\": id, \"youtube\": id}")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("channels")
    s = sub.add_parser("schedule")
    s.add_argument("ids", nargs="*")
    s.add_argument("--dry-run", action="store_true")
    s.add_argument("--allow-cards", action="store_true", help="post even if shots are still storyboard cards")
    a = ap.parse_args()
    {"channels": cmd_channels, "schedule": cmd_schedule}[a.cmd](a)


if __name__ == "__main__":
    main()
