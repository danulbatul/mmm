"""
Final assembly: shots + voice/music mix + captions/HUD/overlays -> a ready-to-post 9:16 video.

Usage:
  python make_video.py                       # every story with out/voice/<id>.mix.mp3 but no out/video/<id>.mp4
  python make_video.py 002-borrowed-days     # one or more stories (re-renders)

Per shot it uses your render if one exists, otherwise a storyboard card:
  renders/<id>/shot_05.mp4 | .mov | .webm   video: cropped to fill 1080x1920, trimmed/looped to the shot length
  renders/<id>/shot_05.png | .jpg           still: cropped to fill, slow zoom-in
  (nothing)                                 storyboard card per ~2 s cut: tint by time of day, SET, characters, camera
Also writes out/video/<id>.nomusic.mp4 (voice only) -> post it with a trending sound added inside the app.
Shot numbers and lengths come from out/voice/<id>.timings.json, so render each shot to the "seconds" listed there
(any length works - longer clips are trimmed, shorter ones loop).

Output: out/video/<id>.mp4  (1080x1920, 30 fps, H.264 + AAC, same length as the mix)
"""
import json, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE / "out"
VOICE_DIR = OUT / "voice"
VIDEO_DIR = OUT / "video"
RENDERS = HERE / "renders"
FPS, W, H = 30, 1080, 1920
VIDEO_EXT = (".mp4", ".mov", ".webm", ".mkv")
IMAGE_EXT = (".png", ".jpg", ".jpeg")
TINT = {  # card background (sky, ground) as RGB per time of day
    "morning": ((160, 108, 60), (110, 74, 40)),
    "day": ((70, 130, 180), (49, 91, 126)),
    "sunset": ((196, 88, 60), (137, 62, 42)),
    "night": ((28, 34, 70), (18, 22, 46)),
    "dawn": ((120, 96, 150), (84, 67, 105)),
}

CARD_HEADER = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Card,Arial,36,&H00FFFFFF,&H00FFFFFF,&H00101010,&H80000000,0,0,0,0,100,100,0,0,1,3,2,7,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def ass_color(rgb):
    r, g, b = rgb
    return f"&H{b:02X}{g:02X}{r:02X}&"


def ts(cs):
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def clean(s):
    return str(s).replace("{", "(").replace("}", ")").replace("\\", "/").replace("_", " ")


def find_render(story_id, n):
    folder = RENDERS / story_id
    for ext in VIDEO_EXT + IMAGE_EXT:
        p = folder / f"shot_{n:02d}{ext}"
        if p.exists():
            return p
    return None


def mix_duration(mp3):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(mp3)],
                         capture_output=True, text=True, check=True).stdout
    return float(out.strip())


def card_events(i, n_shots, shot, cs0, cs1, seconds, beat=(0, 1)):
    sky, ground = TINT.get(shot.get("time", "day"), TINT["day"])
    if beat[0] % 2:                                         # alternate cuts look slightly different
        sky = tuple(int(c * 0.86) for c in sky)
    rect = "m 0 0 l {w} 0 l {w} {h} l 0 {h}"
    chars = ", ".join(clean(c) for c in shot.get("characters", [])) or "no characters"
    letter = "abcdefghijklmnop"[beat[0]] if beat[1] > 1 else ""
    text = (f"{{\\an7\\pos(70,660)\\alpha&H30&\\fs34}}SHOT {i + 1:02d}{letter}/{n_shots:02d}  ·  {seconds:.1f} s\\N"
            f"{{\\alpha&H00&\\fs60\\b1}}{clean(shot.get('set', ''))}\\N"
            f"{{\\fs38\\b0}}{chars}  —  {clean(shot.get('expression', ''))}\\N"
            f"camera: {clean(shot.get('camera', ''))}  ·  {clean(shot.get('time', ''))}")
    return [
        f"Dialogue: 0,{ts(cs0)},{ts(cs1)},Card,,0,0,0,,{{\\an7\\pos(0,0)\\bord0\\shad0\\1c{ass_color(sky)}\\p1}}"
        + rect.format(w=W, h=H) + "{\\p0}\n",
        f"Dialogue: 1,{ts(cs0)},{ts(cs1)},Card,,0,0,0,,{{\\an7\\pos(0,1150)\\bord0\\shad0\\1c{ass_color(ground)}\\p1}}"
        + rect.format(w=W, h=H - 1150) + "{\\p0}\n",
        f"Dialogue: 2,{ts(cs0)},{ts(cs1)},Card,,0,0,0,,{text}\n",
    ]


def render(story_id):
    t0 = time.time()
    timings = json.loads((VOICE_DIR / f"{story_id}.timings.json").read_text(encoding="utf-8"))
    mix = VOICE_DIR / f"{story_id}.mix.mp3"
    shots = timings["shots"]
    n = len(shots)
    total_frames = round(mix_duration(mix) * FPS)

    # frame-exact shot boundaries: shot 1 starts at frame 0, last shot ends with the audio
    bounds = [0] + [round(s["start"] * FPS) for s in shots[1:]] + [total_frames]
    for k in range(1, len(bounds)):
        bounds[k] = max(bounds[k], bounds[k - 1] + 1)
    total_frames = bounds[-1]

    inputs, parts, cards, real = [], [], [CARD_HEADER], 0
    for i, shot in enumerate(shots):
        frames = bounds[i + 1] - bounds[i]
        src = find_render(story_id, i + 1)
        tail = f"trim=end_frame={frames},setpts=PTS-STARTPTS,format=yuv420p,setsar=1[s{i}]"
        if src is None:
            parts.append(f"color=c=black:s={W}x{H}:r={FPS},{tail}")
            beats = shot.get("beats") or [{"start": shot["start"], "camera": shot.get("camera", "")}]
            for j, b in enumerate(beats):                    # one card per ~2 s cut (see timings "beats")
                f0 = bounds[i] if j == 0 else max(bounds[i], round(b["start"] * FPS))
                f1 = bounds[i + 1] if j == len(beats) - 1 else min(bounds[i + 1], round(beats[j + 1]["start"] * FPS))
                if f1 > f0:
                    cards += card_events(i, n, {**shot, "camera": b["camera"]}, round(f0 / FPS * 100),
                                         round(f1 / FPS * 100), (f1 - f0) / FPS, beat=(j, len(beats)))
            continue
        real += 1
        k = inputs.count("-i")                             # ffmpeg input index (not arg count)
        if src.suffix.lower() in VIDEO_EXT:
            inputs += ["-stream_loop", "-1", "-i", str(src)]
            parts.append(f"[{k}:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},{tail}")
        else:
            inputs += ["-i", str(src)]
            parts.append(f"[{k}:v]scale={2 * W}:{2 * H}:force_original_aspect_ratio=increase,crop={2 * W}:{2 * H},"
                         f"zoompan=z='1+0.08*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
                         f"d={frames}:s={W}x{H}:fps={FPS},{tail}")

    VIDEO_DIR.mkdir(parents=True, exist_ok=True)
    card_file = VIDEO_DIR / f"{story_id}.cards.ass"
    card_file.write_text("".join(cards), encoding="utf-8")

    audio_idx = inputs.count("-i")                         # mix is the input after all shot renders
    inputs += ["-i", str(mix)]
    # ffmpeg runs with cwd=out/ so the ass filters get plain relative paths (no Windows drive-letter escaping)
    graph = ";".join(parts) + ";" + "".join(f"[s{i}]" for i in range(n)) + \
        f"concat=n={n}:v=1:a=0,ass=video/{story_id}.cards.ass,ass=voice/{story_id}.ass[v]"
    out_mp4 = VIDEO_DIR / f"{story_id}.mp4"
    cmd = ["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", graph,
           "-map", "[v]", "-map", f"{audio_idx}:a", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
           "-pix_fmt", "yuv420p", "-r", str(FPS), "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
           "-frames:v", str(total_frames), "-t", f"{total_frames / FPS:.3f}", str(out_mp4)]
    subprocess.run(cmd, cwd=OUT, check=True)
    voice_only = VOICE_DIR / f"{story_id}.voice.mp3"      # same video, voice only -> add a trending sound in-app
    if voice_only.exists():
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(out_mp4), "-i", str(voice_only), "-map", "0:v",
                        "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", f"{total_frames / FPS:.3f}",
                        "-movflags", "+faststart", str(VIDEO_DIR / f"{story_id}.nomusic.mp4")], check=True)
    print(f"{story_id}: {total_frames / FPS:.1f}s, {n} shots ({real} rendered, {n - real} cards), "
          f"{time.time() - t0:.0f}s -> out/video/{story_id}.mp4")


def main():
    ids = sys.argv[1:] or [p.name[: -len(".mix.mp3")] for p in sorted(VOICE_DIR.glob("*.mix.mp3"))
                           if not (VIDEO_DIR / f"{p.name[: -len('.mix.mp3')]}.mp4").exists()]
    if not ids:
        print("nothing new (pass story ids to re-render)")
    for sid in ids:
        render(sid)


if __name__ == "__main__":
    main()
