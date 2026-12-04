"""Render original 2D explainer Shorts with FFmpeg and local Flite narration."""

import argparse
import json
import subprocess
import tempfile
import time
import wave
from pathlib import Path

import numberline
import puzzles
from draw import AMBER, GRID, INK, MINT, PAPER, RED, Beat

HERE = Path(__file__).resolve().parent
RATE = 48000
HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Text,Arial,54,&H00F2F7FF,&H00000000,&H00120E0B,&H00000000,-1,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1
Style: Mono,Consolas,36,&H00C7B2A0,&H00000000,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def platformer_scene(b, scene, episode):
    """Platform, ledge and hazard demonstrations for the platformer design series."""
    length = b.length
    if scene in {"hazard", "safe"}:
        b.rect(137, 1062, 736, 38, GRID, 3)
        b.rect(419, 1011, 447, 3, RED, 3)
        spawn = 568 if scene == "hazard" else 265
        b.rect(spawn - 10, 1056, 67, 6, MINT, 3)
        b.text(spawn + 23, 1128, "SPAWN", 27, MINT, "Mono", 8)
        b.actor(spawn, 1010, spawn, 1010, 0, length, INK)
        for offset in range(0, length, 220):
            b.actor(419, 1008, 808, 1008, offset, offset + 110, RED)
            if offset + 110 < length:
                b.actor(808, 1008, 419, 1008, offset + 110, offset + 220, RED)
    else:
        b.rect(137, 978, 330, 36, MINT if scene == "grace" else GRID, 3)
        b.rect(617, 1030 if scene in {"early", "buffer", "bounce"} else 978, 250, 36, GRID, 3)
        if scene in {"early", "buffer", "bounce"}:
            b.rect(586, 1014, 276, 4, AMBER, 3)
            b.actor(383, 930, 665, 983, 0, 138, INK)
            if scene == "bounce":
                b.actor(665, 983, 743, 838, 138, 218, MINT)
                b.actor(743, 838, 806, 983, 218, 320, MINT)
                b.actor(806, 983, 806, 983, 320, length, MINT)
            else:
                b.actor(665, 983, 665, 983, 138, length, AMBER)
        else:
            b.rect(467, 975, 124, 5, AMBER if scene in {"jump", "grace"} else RED, 3)
            b.actor(259, 931, 511, 942, 0, 116, INK)
            if scene == "jump":
                b.actor(511, 942, 621, 785, 116, 208, MINT)
                b.actor(621, 785, 745, 931, 208, 325, MINT)
                b.actor(745, 931, 745, 931, 325, length, MINT)
            elif scene == "grace":
                b.actor(511, 942, 511, 942, 116, length, AMBER)
            else:
                b.actor(511, 942, 553, 1147, 116, 225, RED)
                b.actor(553, 1147, 553, 1147, 225, length, RED)


# Each series supplies a kicker, a scene drawer, and optional values computed from
# the episode's own inputs; beat text may reference those values as {name}.
SERIES = {
    "platformer": {"kicker": "PLATFORMER DESIGN", "scene": platformer_scene, "values": None},
    "late-value": {"kicker": "EVERYDAY NUMBERS", "scene": puzzles.late_value_scene,
                   "values": puzzles.late_value_values},
    "move-mean": {"kicker": "EVERYDAY NUMBERS", "scene": numberline.move_mean_scene,
                  "values": numberline.move_mean_values},
    "even-median": {"kicker": "EVERYDAY NUMBERS", "scene": numberline.even_median_scene,
                    "values": numberline.even_median_values},
    "same-mean": {"kicker": "EVERYDAY NUMBERS", "scene": numberline.same_mean_scene,
                  "values": numberline.same_mean_values},
}


def resolve_beats(slug, episode):
    beats = episode["beats"]
    if len(beats) != 4 or any(len(beat) != 6 or not all(beat) for beat in beats):
        raise ValueError(f"{slug}: expected four complete beats")
    series = SERIES[episode.get("series", "platformer")]
    if series["values"] is None:
        return beats
    values = series["values"](episode)
    return [[field.format_map(values) for field in beat] for beat in beats]


def draw_episode_beat(start, end, episode, index, beats=None):
    beats = beats or episode["beats"]
    series = SERIES[episode.get("series", "platformer")]
    chapter, headline, narration, stat, label, scene = beats[index]
    b = Beat(start, end)
    b.top(episode.get("kicker", series["kicker"]), headline, chapter, label)
    series["scene"](b, scene, episode)
    b.bottom(stat, index, len(beats), narration)
    return b.lines


def render(slug, episode):
    began = time.monotonic()
    beats = resolve_beats(slug, episode)
    out = HERE / "out"
    out.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="short-", dir=HERE) as folder:
        work = Path(folder)
        end = 0
        events = []
        with wave.open(str(work / "voice.wav"), "wb") as voice:
            voice.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
            for idx, beat in enumerate(beats):
                (work / "line.txt").write_text(beat[2], encoding="utf-8")
                subprocess.run([
                    "ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "flite=textfile=line.txt:voice=slt",
                    "-ac", "1", "-ar", str(RATE), "-c:a", "pcm_s16le", "line.wav",
                ], cwd=work, check=True)
                with wave.open(str(work / "line.wav"), "rb") as src:
                    assert (src.getnchannels(), src.getsampwidth(), src.getframerate()) == (1, 2, RATE)
                    data = src.readframes(src.getnframes())
                length = max(350, (len(data) + 959) // 960 + 60)
                voice.writeframes(data + bytes(length * 960 - len(data)))
                events.extend(draw_episode_beat(end, end + length, episode, idx, beats))
                end += length
        assert end > 0 and all("Dialogue:" in line for line in events)
        (work / "art.ass").write_text(HEADER + "\n".join(events) + "\n", encoding="utf-8")
        subprocess.run([
            "ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"color=c=0x{PAPER}:s=1080x1920:r=30:d={end / 100}",
            "-i", "voice.wav", "-vf", "ass=art.ass", "-af", "loudnorm=I=-16:TP=-1.5:LRA=7",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-ar", "48000", "-b:a", "128k", "-movflags", "+faststart", "video.mp4",
        ], cwd=work, check=True)
        (work / "video.mp4").replace(out / f"{slug}.mp4")
    print(f"{slug}: {end / 100:.2f}s video rendered in {time.monotonic() - began:.1f}s")


if __name__ == "__main__":
    episodes = json.loads((HERE / "episodes.json").read_text(encoding="utf-8"))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("episode", choices=["all", *episodes])
    selection = parser.parse_args().episode
    for slug in episodes if selection == "all" else [selection]:
        render(slug, episodes[slug])
