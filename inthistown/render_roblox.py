"""
Real Roblox-look shots rendered inside Roblox Studio (via its MCP server) from a story's shot list + timings.
Writes renders/<id>/shot_NN.mp4 (720x1280), which make_video.py then uses.

Usage (Roblox Studio open with a place, MCP server enabled):
  python render_roblox.py 006-meet-in-the-middle               # all shots, 15 fps
  python render_roblox.py 006-meet-in-the-middle --shots 1,5   # some shots
  python render_roblox.py 006-meet-in-the-middle --fps 12
While rendering it switches Studio to full screen with side panels closed (bigger capture), then restores them.
Builds everything from parts (no Creator Store models) inside workspace.StoryScene of the open place.
"""
import argparse, json, math, queue, shutil, subprocess, sys, time
from pathlib import Path
from roblox_mcp import Client

HERE = Path(__file__).parent
LIB = (HERE / "roblox" / "scene_lib.lua").read_text(encoding="utf-8")
HEROES = {   # skin, hair, shirt, pants, scale, hair style, extra
    "in-this-world": ["#f1c9a5", "#1e1e1e", "#d9483b", "#2f3440", 0.8, "short", ""],
    "in-this-town": ["#f3cfae", "#6b4226", "#f2c94c", "#3d4d78", 0.9, "long", ""],
    "rewatch-it": ["#f1c9a5", "#7a4a2a", "#4f86c6", "#2f3440", 0.85, "short", ""],
    "the-dome": ["#f1c9a5", "#5a3a22", "#4a78b8", "#3a3a3a", 0.88, "short", ""],
}
PANELS = ["Explorer", "Properties", "Output", "CommandBar", "ViewSelector", "Toolbox"]


class Studio:
    def __init__(self):
        self.c = Client()
        if not self.c.studio:
            sys.exit("No Roblox Studio connected: open Studio with a place and enable the MCP server (Assistant settings)")
        self.closed = []

    def lua(self, code):
        r = self.c.call("execute_luau", {"code": code, "studio_id": self.c.studio, "datamodel_type": "Edit"})
        if "error" in r.lower()[:200] and "lib loaded" not in r:
            raise RuntimeError(r[:600])
        return r

    def toggle(self, pid, item, on):
        return self.c.call("open_plugin", {"studio_id": self.c.studio, "data_model": "Standalone",
                                           "plugin_type": "Feature", "plugin_id": pid, "item_id": item, "open": on})

    def render_layout(self):
        for p in PANELS:
            if self.toggle(p, "Toggle", False).startswith("Closed"):
                self.closed.append(p)
        self.toggle("WindowManagement", "FullScreen", True)
        time.sleep(3)

    def restore_layout(self):
        self.toggle("WindowManagement", "FullScreen", False)
        for p in self.closed:
            self.toggle(p, "Toggle", True)

    def capture(self, i, cam, look, tries=4):
        for k in range(tries):                       # Studio occasionally times out a capture: retry, don't abort the run
            try:
                self.c.call("screen_capture", {"studio_id": self.c.studio, "capture_id": f"ScreenCapture_{i}_{k}",
                                               "camera_position": list(cam), "look_at_position": list(look)}, timeout=90)
                if self.c.images:
                    return self.c.images[0]
            except (RuntimeError, queue.Empty) as e:
                if k == tries - 1:
                    raise
                print(f"[roblox] capture {i} failed ({e}), retrying", flush=True)
            time.sleep(2 + 3 * k)
        raise RuntimeError(f"capture {i} returned no image")


def png_size(path):
    """width, height of a JPEG (Studio captures are JPEG): read the SOF marker"""
    b = Path(path).read_bytes()
    i = 2
    while i < len(b) - 9:
        if b[i] != 0xFF:
            i += 1
            continue
        marker, seglen = b[i + 1], int.from_bytes(b[i + 2:i + 4], "big")
        if marker in (0xC0, 0xC1, 0xC2):
            return int.from_bytes(b[i + 7:i + 9], "big"), int.from_bytes(b[i + 5:i + 7], "big")
        i += 2 + seglen
    raise ValueError(f"no JPEG size in {path}")


def cam_pose(kind, target, n, side, prog):
    tx, ty, tz = target
    yaw = math.radians(18 * side)
    dist, lift = {"close_up": (9, 0.7), "static": (14, 1.2), "slow_push_in": (17 - 6 * prog, 0.8),
                  "wide_establishing": (28, 7), "slow_pan": (15, 1.5)}.get(kind, (14, 1.2))
    if n > 1 and kind != "close_up":
        dist += 3 * (n - 1)
    if kind == "slow_pan":
        yaw += math.radians(-14 + 28 * prog) * (1 if side >= 0 else -1)
    return (tx + math.sin(yaw) * dist, ty + lift, tz - math.cos(yaw) * dist), target


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("story")
    ap.add_argument("--shots", default="")
    ap.add_argument("--fps", type=int, default=30)
    a = ap.parse_args()
    sid = a.story
    story = json.loads((HERE / "out" / f"{sid}.json").read_text(encoding="utf-8"))
    timings = json.loads((HERE / "out" / "voice" / f"{sid}.timings.json").read_text(encoding="utf-8"))
    want = {int(x) for x in a.shots.split(",") if x.strip()}
    shots = [s for s in timings["shots"] if not want or s["shot"] in want]
    hero = HEROES.get(story.get("account", ""), HEROES["in-this-world"])
    out = HERE / "renders" / sid
    tmp = out / "_rbx"
    out.mkdir(parents=True, exist_ok=True)

    st = Studio()
    t_all, cap_n = time.time(), 0
    st.render_layout()
    try:
        for s in shots:
            t0 = time.time()
            shot = {k: s.get(k) for k in ("set", "time", "characters", "expression")}
            info = json.loads(st.lua(LIB.replace('return "lib loaded"', "") +
                                     f"\nreturn _G.StoryBuild(game:GetService('HttpService'):JSONDecode([==[{json.dumps(shot)}]==]), "
                                     f"game:GetService('HttpService'):JSONDecode([==[{json.dumps(hero)}]==]))"))
            n = len(info)
            frames = max(1, round(s["seconds"] * a.fps))
            fdir = tmp / f"shot_{s['shot']:02d}"
            fdir.mkdir(parents=True, exist_ok=True)
            beats = s.get("beats") or [{"start": s["start"], "end": s["end"], "camera": s.get("camera", "static")}]
            for f in range(frames):
                t = s["start"] + f / a.fps
                j = max(k for k, b in enumerate(beats) if b["start"] <= t + 1e-6) if t >= beats[0]["start"] else 0
                b = beats[j]
                prog = min(1.0, max(0.0, (t - b["start"]) / max(0.01, b["end"] - b["start"])))
                kind = b.get("camera", "static")
                if info:
                    c = info[j % n] if kind == "close_up" else None
                    target = (c["x"], c["h"] * 0.86, 0) if c else (0, info[0]["h"] * 0.6, 0)
                else:
                    target = (0, 4, 6)
                cam, look = cam_pose(kind, target, n, (-1, 1, 0, -1, 1)[j % 5], prog)
                if f % 2 == 0:
                    st.lua(f"return _G.StoryPose({t:.3f})")
                cap_n += 1
                (fdir / f"f_{f + 1:04d}.jpg").write_bytes(st.capture(cap_n, cam, look))
            sizes = {png_size(x) for x in fdir.glob("f_*.jpg")}
            if len(sizes) > 1:                                  # window was resized mid-shot: normalise each frame
                for x in sorted(fdir.glob("f_*.jpg")):
                    fw, fh = png_size(x)
                    cw = (fh * 9 // 16) // 2 * 2
                    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(x), "-vf",
                                    f"crop={cw}:{fh}:{(fw - cw) // 2}:0,scale=720:1280:flags=lanczos", str(x)], check=True)
                vf, (w, h) = "null", (720, 1280)
            else:
                w, h = sizes.pop()
                cw = (h * 9 // 16) // 2 * 2
                vf = f"crop={cw}:{h}:{(w - cw) // 2}:0,scale=720:1280:flags=lanczos"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(a.fps), "-i", str(fdir / "f_%04d.jpg"),
                            "-vf", vf, "-r", "30", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p",
                            str(out / f"shot_{s['shot']:02d}.mp4")], check=True)
            print(f"[roblox] shot {s['shot']:02d}: {frames} frames in {time.time() - t0:.0f}s "
                  f"({(time.time() - t0) / frames:.2f}s/frame, capture {w}x{h})", flush=True)
    finally:
        st.restore_layout()
        st.c.close()
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"{sid}: {len(shots)} shot(s) in {time.time() - t_all:.0f}s -> {out}")


if __name__ == "__main__":
    main()
