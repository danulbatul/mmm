"""
Real 3D shots in the voxel/blocky style, rendered by Blender from the story's shot list + timings.
Writes renders/<id>/shot_NN.mp4, which make_video.py then uses instead of storyboard cards.

Usage:
  python render_shots.py 001-the-quiet                 # all shots (Eevee, 540x960 @15 fps, upscaled to 1080x1920)
  python render_shots.py 001-the-quiet --shots 4,5     # only some shots
  python render_shots.py 001-the-quiet --engine workbench   # fastest, flatter look
  python render_shots.py 001-the-quiet --width 720 --fps 24 --samples 16   # nicer, slower
Needs: tools/blender (portable Blender 5.2), out/voice/<id>.timings.json (run make_voice.py first).
"""
import argparse, json, shutil, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).parent
BLENDER = HERE / "tools" / "blender" / "blender.exe"
RENDERS = HERE / "renders"
# hero look per account: skin, hair, shirt, pants, scale, hair style, face extra
HEROES = {
    "in-this-town": ("#f3cfae", "#6b4226", "#f2c94c", "#3d4d78", 0.95, "bob", ""),
    "in-this-world": ("#f1c9a5", "#1e1e1e", "#d9483b", "#2f3440", 0.8, "short", ""),
    "rewatch-it": ("#f1c9a5", "#7a4a2a", "#4f86c6", "#2f3440", 0.85, "short", ""),
    "the-dome": ("#f1c9a5", "#5a3a22", "#4a78b8", "#3a3a3a", 0.88, "short", ""),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("story")
    ap.add_argument("--engine", choices=["eevee", "workbench"], default="eevee")
    ap.add_argument("--width", type=int, default=540)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--samples", type=int, default=6)
    ap.add_argument("--shots", default="", help="e.g. 1,2,5 (default all)")
    a = ap.parse_args()
    if not BLENDER.exists():
        sys.exit("Blender missing: tools/blender/blender.exe")

    sid = a.story
    story = json.loads((HERE / "out" / f"{sid}.json").read_text(encoding="utf-8"))
    timings = json.loads((HERE / "out" / "voice" / f"{sid}.timings.json").read_text(encoding="utf-8"))
    want = {int(x) for x in a.shots.split(",") if x.strip()}
    shots = [s for s in timings["shots"] if not want or s["shot"] in want]
    out = RENDERS / sid
    frames = out / "_frames"
    frames.mkdir(parents=True, exist_ok=True)
    job = {"engine": a.engine, "fps": a.fps, "width": a.width, "height": a.width * 16 // 9, "samples": a.samples,
           "hero": HEROES.get(story.get("account", ""), HEROES["rewatch-it"]),
           "frames_dir": frames.as_posix(), "shots": shots}
    job_file = out / "job.json"
    job_file.write_text(json.dumps(job, indent=1), encoding="utf-8")

    t0 = time.time()
    proc = subprocess.Popen([str(BLENDER), "-b", "--factory-startup", "-P", str(HERE / "blender_voxel.py"), "--",
                             str(job_file)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                            encoding="utf-8", errors="replace")
    log = []
    for line in proc.stdout:
        log.append(line)
        if line.startswith("[voxel]") or "Error" in line or "Traceback" in line:
            print(line.rstrip(), flush=True)
    if proc.wait():
        (out / "blender.log").write_text("".join(log), encoding="utf-8")
        sys.exit(f"Blender failed - see {out / 'blender.log'}")

    for s in shots:
        src = frames / f"shot_{s['shot']:02d}"
        dst = out / f"shot_{s['shot']:02d}.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(a.fps), "-i", str(src / "f_%04d.png"),
                        "-vf", "scale=1080:1920:flags=lanczos", "-r", "30", "-c:v", "libx264", "-crf", "18",
                        "-pix_fmt", "yuv420p", str(dst)], check=True)
    shutil.rmtree(frames, ignore_errors=True)
    print(f"{sid}: {len(shots)} shot(s) rendered in {time.time() - t0:.0f}s -> {out}")


if __name__ == "__main__":
    main()
