"""
Voiceover + background music + captions + shot timings for every story in ./out  (all free).

Usage:
  python make_voice.py                          # every story without audio yet
  python make_voice.py 001-the-quiet            # one story (re-generates)
  python make_voice.py --samples                # story 1's opening in several voices -> pick one
  python make_voice.py --voice en-US-BrianMultilingualNeural --music music/track.mp3 --music-db -14
  python make_voice.py --music none             # no music

Optional per shot in the story JSON:
  "pause_before": 0.8      extra silence before this line (use before twists / reveals)
  "delivery": "slow"       slower + lower (last two lines are slow automatically)
  "hud": "DAYS GIVEN: 12"  red counter badge at the top, stays until a later shot changes it ("" hides it)
  "overlay": "EVERY. SINGLE. DOG."   big yellow text during this shot only
Story top level:
  "account": "in-this-town"   voice / caption style / music defaults from accounts.json
  "end_card": "Rewatch it.
Watch Mom."   shown over the last 3 s

Output (./out/voice):
  <id>.mix.mp3        voice + music, ducked + levelled  -> put this in the video
  <id>.voice.mp3      voice only (same length) -> post with an in-app trending sound instead
  <id>.ass / .srt     captions (.ass = styled, burn in with ffmpeg; .srt = CapCut)
  <id>.timings.json   start/end of every shot -> cut your Roblox/Blender shots to this
"""
import argparse, asyncio, json, random, re, subprocess, wave
from pathlib import Path
import numpy as np
import edge_tts

HERE = Path(__file__).parent
OUT = HERE / "out"
VOICE_DIR = OUT / "voice"
MUSIC_DIR = HERE / "music"
SR = 24000          # tts sample rate
MIX_SR = 48000      # final mix sample rate
DELIVERY = {"normal": ("+14%", "-2Hz"), "slow": ("-2%", "-5Hz")}   # refs talk ~200 words/min
DEFAULT_VOICE = "en-US-AndrewMultilingualNeural"
CAM_CYCLE = ["close_up", "wide_establishing", "slow_push_in", "static"]
SAMPLE_VOICES = ["en-US-AndrewMultilingualNeural", "en-US-BrianMultilingualNeural", "en-US-AvaMultilingualNeural",
                 "en-US-EmmaMultilingualNeural",
                 "en-AU-WilliamMultilingualNeural", "en-US-ChristopherNeural", "en-US-GuyNeural",
                 "en-US-EricNeural", "en-GB-RyanNeural"]
YELLOW, WHITE = r"{\c&H00D7FF&}", r"{\c&HFFFFFF&}"
ASS_HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Arial Black,92,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,2,0,1,7,3,2,60,60,560,1
Style: HUD,Arial Black,50,&H00FFFFFF,&H00FFFFFF,&H002D2DD6,&H00000000,-1,0,0,0,100,100,1,0,3,16,0,8,60,60,150,1
Style: Pill,Arial,62,&H00FFFFFF,&H00FFFFFF,&H00302A28,&H00000000,-1,0,0,0,100,100,0,0,3,14,0,2,60,60,600,1
Style: End,Arial Black,84,&H00FFFFFF,&H00FFFFFF,&H60000000,&H00000000,-1,0,0,0,100,100,1,0,3,40,0,5,80,80,0,1
Style: Big,Arial Black,112,&H0000D7FF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,2,0,1,8,3,8,60,60,330,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


# ---------- helpers ----------
def norm(w):
    return re.sub(r"[^a-z0-9']", "", w.lower().replace("’", "'"))


def ffmpeg_decode(src, sr, ch, data=None):
    cmd = ["ffmpeg", "-v", "error", "-i", "pipe:0" if data else str(src), "-f", "f32le", "-ac", str(ch), "-ar", str(sr), "pipe:1"]
    out = subprocess.run(cmd, input=data, capture_output=True, check=True).stdout
    return np.frombuffer(out, np.float32).reshape(-1, ch) if ch > 1 else np.frombuffer(out, np.float32)


def smooth(x, n):
    n = max(1, int(n))
    c = np.cumsum(np.concatenate([[0.0], x]))
    y = (c[n:] - c[:-n]) / n
    return np.concatenate([np.full(n // 2, y[0]), y, np.full(len(x) - len(y) - n // 2, y[-1])])


def db(x):
    return 20 * np.log10(np.sqrt(np.mean(np.square(x))) + 1e-9)


def ts_ass(t):
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def ts_srt(t):
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


# ---------- tts ----------
async def synth(text, voice, delivery, sem):
    rate, pitch = DELIVERY[delivery]
    async with sem:
        for attempt in range(3):
            try:
                com = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch, boundary="WordBoundary")
                mp3, words = bytearray(), []
                async for c in com.stream():
                    if c["type"] == "audio":
                        mp3 += c["data"]
                    elif c["type"] == "WordBoundary":
                        words.append((c["text"], c["offset"] / 1e7, (c["offset"] + c["duration"]) / 1e7))
                break
            except Exception:
                if attempt == 2:
                    raise
                await asyncio.sleep(2)
    a = ffmpeg_decode(None, SR, 1, bytes(mp3))
    loud = np.flatnonzero(np.abs(a) > 0.01)               # trim TTS silence -> we control pauses
    if not len(loud):
        raise RuntimeError(f"TTS returned silence for: {text!r} (voice {voice}) - try again or another voice")
    s, e = max(0, loud[0] - int(0.03 * SR)), min(len(a), loud[-1] + int(0.08 * SR))
    return a[s:e], [(w, st - s / SR, en - s / SR) for w, st, en in words]


def time_tokens(line, words, dur):
    toks = [w for w in line.split() if norm(w)]
    times, j = [None] * len(toks), 0
    for text, st, en in words:
        for k in range(j, min(j + 4, len(toks))):
            if norm(toks[k]) == norm(text):
                times[k], j = (st, en), k + 1
                break
    if not any(times):                                     # voice gave no word timings
        total, acc = sum(len(t) for t in toks), 0
        for k, t in enumerate(toks):
            times[k] = (acc / total * dur, (acc + len(t)) / total * dur)
            acc += len(t)
    last = 0.0
    for k, tm in enumerate(times):
        times[k] = tm or (last, last)
        last = times[k][1]
    return list(zip(toks, times))


def gap_after(i, shots):
    if i == len(shots) - 1:
        return 0.0
    line = shots[i]["line"].rstrip()
    g = 0.12 if line.endswith(",") else 0.26                # measured on the reference reels
    g += 0.7 * shots[i + 1].get("pause_before", 0)        # dramatic pauses, kept short for retention
    if i + 1 == len(shots) - 1:
        g += 0.35                                          # breath before the last line
    return g


# ---------- music ----------
def pick_music(story_id, arg):
    if arg == "none":
        return None
    if arg:
        return Path(arg)
    tracks = sorted(p for p in MUSIC_DIR.glob("*") if p.suffix.lower() in (".mp3", ".wav", ".m4a", ".ogg", ".flac"))
    real = [p for p in tracks if not p.name.startswith("placeholder")]
    pool = real or tracks                                  # your own tracks win over placeholders
    return random.Random(story_id).choice(pool) if pool else None


def mix(voice, music_path, music_db, duck_db, tail=2.0):
    """voice: mono float at SR. returns stereo float at MIX_SR, and voice RMS dB, music dB."""
    v = np.interp(np.arange(int(len(voice) / SR * MIX_SR)) / MIX_SR, np.arange(len(voice)) / SR, voice)
    v = np.concatenate([v, np.zeros(int(tail * MIX_SR))])  # tail for music / end card
    env = smooth(np.abs(v), 0.06 * MIX_SR)
    speaking = env > 0.02
    v_db = db(v[speaking])
    gain = 10 ** ((-18 - v_db) / 20)                       # voice at -18 dBFS RMS while speaking
    v = v * gain
    out = np.stack([v, v], 1)
    if music_path:
        m = ffmpeg_decode(music_path, MIX_SR, 2)
        m = np.tile(m, (int(np.ceil(len(v) / len(m))), 1))[: len(v)]
        mloud = m[np.abs(m).max(1) > 0.01]
        m = m * 10 ** ((-18 + music_db - db(mloud)) / 20)  # music X dB under voice
        duck = np.where(speaking, 10 ** (-duck_db / 20), 1.0)
        duck = smooth(smooth(duck, 0.25 * MIX_SR), 0.25 * MIX_SR)
        fade = np.ones(len(v))
        fi, fo = int(1.5 * MIX_SR), int(3.0 * MIX_SR)
        fade[:fi] = np.linspace(0, 1, fi)
        fade[-fo:] = np.linspace(1, 0, fo)
        out = out + m * (duck * fade)[:, None]
    peak = np.abs(out).max()
    if peak > 0.95:
        out *= 0.95 / peak
    return out.astype(np.float32)


def write_mp3(stereo, path):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(MIX_SR), "-ac", "2", "-i", "pipe:0",
                    "-b:a", "192k", str(path)], input=stereo.tobytes(), check=True)


# ---------- accounts + cut plan ----------
def account_cfg(story):
    p = HERE / "accounts.json"
    accs = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    return accs.get(story.get("account", ""), {})


def beats_for(i, shot, tokens, start, end):
    """Split a shot into ~2 s cuts at phrase boundaries (the reference reels cut every 1.7-2.8 s)."""
    toks = [t for t in tokens if t[0] == i]
    cuts, b0, nw = [start], start, 0
    for k in range(len(toks) - 1):
        nw += 1
        nxt = toks[k + 1][2]
        if (re.search(r'[.,?!:;"]$', toks[k][1]) or nw >= 5) and nxt - b0 >= 1.1 and end - nxt >= 0.8:
            cuts.append(nxt); b0, nw = nxt, 0
    cuts.append(end)
    cams, out = [shot.get("camera", "static")], []
    for j in range(len(cuts) - 1):
        if j:
            cams.append(next(c for c in CAM_CYCLE[j % len(CAM_CYCLE):] + CAM_CYCLE if c != cams[-1]))
        out.append({"start": round(cuts[j], 2), "end": round(cuts[j + 1], 2), "camera": cams[j]})
    return out


# ---------- main build ----------
def build(story_id, voice_name=None, music_arg=None, music_db=None, duck_db=4, shots_limit=None, out_name=None,
          out_dir=VOICE_DIR, cap_words=None, cap_style=None):
    story = json.loads((OUT / f"{story_id}.json").read_text(encoding="utf-8"))
    acc = account_cfg(story)
    voice_name = voice_name or acc.get("voice") or DEFAULT_VOICE
    music_arg = music_arg if music_arg is not None else acc.get("music", "")
    music_db = music_db if music_db is not None else acc.get("music_db", -6)
    cap_words = cap_words or acc.get("cap_words", 2)
    cap_style = cap_style or acc.get("cap_style", "yellow")
    shots = story["shots"][:shots_limit] if shots_limit else story["shots"]
    n = len(shots)

    async def run_all():
        sem = asyncio.Semaphore(4)
        jobs = [synth(sh["line"], voice_name, sh.get("delivery") or ("slow" if i >= n - 2 else "normal"), sem)
                for i, sh in enumerate(shots)]
        return await asyncio.gather(*jobs)
    results = asyncio.run(run_all())

    lead = 0.3
    parts, t, tokens, starts = [np.zeros(int(lead * SR), np.float32)], lead, [], []
    for i, (a, words) in enumerate(results):
        starts.append(t)
        for tok, (st, en) in time_tokens(shots[i]["line"], words, len(a) / SR):
            tokens.append((i, tok, t + st, t + en))
        g = gap_after(i, shots)
        parts += [a, np.zeros(int(g * SR), np.float32)]
        t += len(a) / SR + g
    voice = np.concatenate(parts)
    end_card = "" if shots_limit else story.get("end_card", "")
    tail = 3.5 if end_card else 2.0
    total = len(voice) / SR + tail

    out_dir.mkdir(parents=True, exist_ok=True)
    name = out_name or story_id
    music = pick_music(story_id, music_arg)
    write_mp3(mix(voice, music, music_db, duck_db, tail), out_dir / f"{name}.mix.mp3")
    if out_name:                                           # samples: audio only
        return
    # voice only, same level + length: post this one and add a trending sound inside the app
    write_mp3(mix(voice, None, 0, 0, tail), out_dir / f"{name}.voice.mp3")

    # captions: 1-3 words, break on punctuation, hold until next caption
    style = "Pill" if cap_style == "pill" else "Cap"
    cs, cur = [], []
    for tk in tokens:
        cur.append(tk)
        if len(cur) >= cap_words or (re.search(r'[.,?!"]$', tk[1]) and norm(tk[1]) not in ("mr", "mrs", "ms", "dr")):
            cs.append(cur); cur = []
    if cur:
        cs.append(cur)
    ass, srt = [ASS_HEADER], []
    for k, c in enumerate(cs):
        st, en = c[0][2], max(c[-1][3], c[0][2] + 0.25)
        if k + 1 < len(cs) and cs[k + 1][0][2] - en < 0.8:
            en = cs[k + 1][0][2]
        words = [re.sub(r'["“”]', "", x[1]) for x in c]
        if style == "Cap":
            words = [w.upper() for w in words]
        key = max(range(len(words)), key=lambda i: len(norm(words[i])))
        text = " ".join(YELLOW + w + WHITE if (i == key and cap_style == "yellow" and len(words) > 1) else w
                        for i, w in enumerate(words))
        ass.append(f"Dialogue: 0,{ts_ass(st)},{ts_ass(en)},{style},,0,0,0,,{text}\n")
        srt.append(f"{k + 1}\n{ts_srt(st)} --> {ts_srt(en)}\n{' '.join(words)}\n")

    # "hud": stake counter badge at the top, stays until a later shot changes it ("" hides it)
    # "overlay": big yellow text, only during that shot
    cur, cur_st = None, 0.0
    for i, sh in enumerate(shots + [{"hud": ""}]):
        if "hud" in sh and sh["hud"] != cur:
            st_i = starts[i] if i < n else total
            if cur:
                ass.append(f"Dialogue: 1,{ts_ass(cur_st)},{ts_ass(st_i)},HUD,,0,0,0,,{cur}\n")
            cur, cur_st = sh["hud"] or None, st_i
    for i, sh in enumerate(shots):
        if sh.get("overlay"):
            en = starts[i + 1] if i + 1 < n else total
            ass.append(f"Dialogue: 2,{ts_ass(starts[i])},{ts_ass(en)},Big,,0,0,0,,{{\\fad(120,120)}}{sh['overlay']}\n")
    if end_card:                                          # "Rewatch it." / comment poll over the music tail
        txt = end_card.replace("\n", "\\N").replace("{", "(").replace("}", ")")
        ass.append(f"Dialogue: 3,{ts_ass(total - tail + 0.3)},{ts_ass(total)},End,,0,0,0,,{{\\fad(250,0)}}{txt}\n")
    (out_dir / f"{name}.ass").write_text("".join(ass), encoding="utf-8")
    (out_dir / f"{name}.srt").write_text("\n".join(srt), encoding="utf-8")

    timings = []
    for i, sh in enumerate(shots):
        end = starts[i + 1] if i + 1 < n else total
        timings.append({"shot": i + 1, "start": round(starts[i], 2), "end": round(end, 2),
                        "seconds": round(end - starts[i], 2), **{k: v for k, v in sh.items() if k != "line"},
                        "line": sh["line"], "beats": beats_for(i, sh, tokens, starts[i], end)})
    nbeats = sum(len(s["beats"]) for s in timings)
    (out_dir / f"{name}.timings.json").write_text(json.dumps(
        {"id": story_id, "account": story.get("account"), "voice": voice_name,
         "music": music.name if music else None, "duration": round(total, 2), "cuts": nbeats,
         "avg_cut_s": round(total / nbeats, 2), "shots": timings}, indent=2), encoding="utf-8")
    old = out_dir / f"{name}.voice.wav"
    if old.exists():
        old.unlink()
    print(f"{story_id}: {total:.1f}s, {n} shots -> {nbeats} cuts (avg {total / nbeats:.1f}s), "
          f"voice {voice_name}, music: {music.name if music else 'none'}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--voice", default=None, help="default: the story's account voice in accounts.json")
    ap.add_argument("--music", default=None, help="path, or 'none' (default: account setting / random from ./music)")
    ap.add_argument("--music-db", type=float, default=None, help="music level vs voice in dB (default -6)")
    ap.add_argument("--duck-db", type=float, default=4, help="how much music dips while talking (dB)")
    ap.add_argument("--cap-words", type=int, default=None, help="words per caption (default 2)")
    ap.add_argument("--cap-style", choices=["yellow", "outline", "pill"], default=None)
    ap.add_argument("--samples", action="store_true", help="opening of story 1 in several voices")
    a = ap.parse_args()

    if a.samples:
        first = sorted(OUT.glob("*.json"))[0].stem
        for v in SAMPLE_VOICES:
            build(first, v, a.music, a.music_db, a.duck_db, shots_limit=5, out_name=v, out_dir=VOICE_DIR / "samples")
            print("sample:", v)
        return
    ids = a.ids or [p.stem for p in sorted(OUT.glob("*.json")) if not (VOICE_DIR / f"{p.stem}.mix.mp3").exists()]
    if not ids:
        print("nothing new (pass story ids to re-generate)")
    for i in ids:
        build(i, a.voice, a.music, a.music_db, a.duck_db, cap_words=a.cap_words, cap_style=a.cap_style)


if __name__ == "__main__":
    main()
