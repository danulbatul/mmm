"""
Break down a reference reel: frame contact sheet + transcript + pacing/music stats (all local, free).

Usage:
  python analyze_reel.py path/to/reel.mp4 [more.mp4 ...]
  python analyze_reel.py https://www.instagram.com/reel/XXXX/   # downloads with yt-dlp first (public reels only)

Output next to each video:
  <name>.sheet.jpg    20 evenly spaced frames in a 5x4 grid
  <name>.txt          transcript
  <name>.stats.json   duration, words/min, pauses, shot cuts, music level vs voice
"""
import json, subprocess, sys, wave
from pathlib import Path
import numpy as np

_model = None


def whisper():
    global _model
    if _model is None:
        from faster_whisper import WhisperModel
        _model = WhisperModel("small", device="cpu", compute_type="int8")
    return _model


def run(*cmd):
    return subprocess.run(cmd, capture_output=True, text=True, check=True).stdout


def cuts(video):
    """count hard shot changes with ffmpeg scene detection"""
    out = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(video), "-vf", "select='gt(scene,0.3)',showinfo",
                          "-an", "-f", "null", "-"], capture_output=True, text=True).stderr
    return [float(l.split("pts_time:")[1].split()[0]) for l in out.splitlines() if "pts_time:" in l]


def analyze(video):
    video = Path(video)
    dur = float(run("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)))
    base = video.with_suffix("")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-vf",
                    f"fps=20/{dur},scale=216:-1,tile=5x4", "-frames:v", "1", f"{base}.sheet.jpg"], check=True)
    wav = f"{base}.tmp.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-vn", "-ac", "1", "-ar", "16000", wav], check=True)
    w = wave.open(wav)
    a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    w.close()
    Path(wav).unlink()

    segs, _ = whisper().transcribe(a, word_timestamps=True)
    words = [(x.word.strip(), x.start, x.end) for s in segs for x in s.words]
    text = " ".join(x[0] for x in words)
    Path(f"{base}.txt").write_text(text, encoding="utf-8")

    def rms(x):
        return float(20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)) if len(x) else None
    gaps = [(words[i + 1][1] - words[i][2], words[i][0]) for i in range(len(words) - 1)]
    sent = [g for g, wd in gaps if wd[-1:] in '.?!"'] or [0]
    sp = np.zeros(len(a), bool)
    for _, s, e in words:
        sp[int(s * 16000):int(e * 16000)] = True
    c = cuts(video)
    first_words = " ".join(x[0] for x in words if x[1] < 3.0)
    stats = {
        "duration_s": round(dur, 1), "words": len(words),
        "wpm_overall": round(len(words) / dur * 60) if dur else 0,
        "sentence_pause_median_s": round(float(np.median(sent)), 2),
        "longest_pause_s": round(max(g for g, _ in gaps), 2) if gaps else 0,
        "shot_cuts": len(c), "avg_shot_s": round(dur / (len(c) + 1), 1),
        "music_under_voice_db": round(rms(a[sp]) - rms(a[~sp]), 1) if words and (~sp).any() else None,
        "first_3s": first_words,
    }
    Path(f"{base}.stats.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    print(f"== {video.name}: {json.dumps(stats)}")
    print("   " + text)


def main():
    for arg in sys.argv[1:]:
        if arg.startswith("http"):
            out = subprocess.run([sys.executable, "-m", "yt_dlp", "-q", "--print", "after_move:filepath",
                                  "-o", "%(id)s.%(ext)s", arg], capture_output=True, text=True)
            if out.returncode:
                print("download failed (private reel? save it manually):", arg)
                continue
            arg = out.stdout.strip().splitlines()[-1]
        analyze(arg)


if __name__ == "__main__":
    main()
