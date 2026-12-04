"""
One command for the whole pipeline.

  python run.py --check                                  # is everything set up? (ffmpeg, voice, Ollama, Postiz, accounts)
  python run.py                                          # voice, 3D shots (Blender), video for new stories, then schedule
  python run.py --new 3 --account in-this-town -m qwen3:8b   # first write 3 new stories with Ollama
  python run.py --no-publish                             # build only

Daily automation on Windows (runs every day at 10:00):
  schtasks /Create /SC DAILY /ST 10:00 /TN "inthistown" /TR "python \"%CD%\\run.py\""
"""
import argparse, importlib.util, json, os, shutil, subprocess, sys, urllib.request
from pathlib import Path

HERE = Path(__file__).parent
PY = sys.executable


def step(*args):
    print(f"\n=== {' '.join(args)}")
    r = subprocess.run([PY, *args], cwd=HERE)
    if r.returncode:
        sys.exit(f"step failed: {' '.join(args)}")


def check():
    ok = True

    def line(good, what, hint=""):
        nonlocal ok
        ok &= bool(good) or what.startswith("(optional)")
        print(f"  [{'ok' if good else '!!'}] {what}" + ("" if good else f"  -> {hint}"))

    print("Pipeline check")
    line(shutil.which("ffmpeg"), "ffmpeg on PATH", "winget install Gyan.FFmpeg")
    line(importlib.util.find_spec("edge_tts"), "edge-tts installed", "pip install -r requirements.txt")
    line(importlib.util.find_spec("numpy"), "numpy installed", "pip install -r requirements.txt")
    try:
        urllib.request.urlopen("http://localhost:11434/api/tags", timeout=3)
        line(True, "(optional) Ollama running (story generator)")
    except Exception:
        line(False, "(optional) Ollama running (story generator)", "start Ollama, or write stories yourself")
    music = [p for p in (HERE / "music").glob("*") if p.suffix.lower() in (".mp3", ".wav", ".m4a")]
    line(any(not p.name.startswith("placeholder") for p in music), "(optional) real royalty-free music in music/",
         "only generated placeholders found")
    accs = json.loads((HERE / "accounts.json").read_text(encoding="utf-8"))
    for k, v in accs.items():
        n = sum(1 for i in (v.get("channels") or {}).values() if i)
        line(n, f"account {k}: {n} channel(s) connected", "python publish.py channels -> paste ids into accounts.json")
    sys.path.insert(0, str(HERE))
    import make_images, publish
    line(make_images.env(), "(optional) POLLINATIONS_TOKEN for AI stills (not used by default)",
         "free account at https://enter.pollinations.ai, then put the token in .env")
    url, key = publish.load_env()
    line(url and key, "POSTIZ_URL + POSTIZ_API_KEY in .env", "copy .env.example to .env (SETUP.md)")
    if url and key:
        try:
            n = len(publish.Postiz(url, key).call("GET", "/integrations") or [])
            line(True, f"Postiz reachable, {n} channel(s) connected there")
        except SystemExit as e:
            line(False, "Postiz reachable", str(e))
    stories = sorted((HERE / "out").glob("*.json"))
    ready = [p.stem for p in stories if publish.finished(p.stem, False)[0]]
    line(True, f"{len(stories)} stories, {len(ready)} fully rendered and ready to post")
    print("\nAll required checks passed." if ok else "\nFix the [!!] items above.")
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--new", type=int, default=0, help="write N new stories with Ollama first")
    ap.add_argument("--account", default="")
    ap.add_argument("-m", "--model", default="")
    ap.add_argument("--no-publish", action="store_true")
    ap.add_argument("--allow-cards", action="store_true", help="also schedule videos that still have storyboard cards")
    a = ap.parse_args()
    if a.check:
        sys.exit(0 if check() else 1)
    if a.new:
        args = ["generate_stories.py", "-n", str(a.new)]
        args += ["--account", a.account] if a.account else []
        args += ["-m", a.model] if a.model else []
        step(*args)
    step("make_voice.py")
    for t in sorted((HERE / "out" / "voice").glob("*.timings.json")):   # real 3D shots (Blender voxel style)
        sid = t.name[: -len(".timings.json")]
        n = len(json.loads(t.read_text(encoding="utf-8"))["shots"])
        if sum(1 for i in range(1, n + 1) if any((HERE / "renders" / sid).glob(f"shot_{i:02d}.*"))) < n:
            step("render_shots.py", sid)
    step("make_video.py")
    if not a.no_publish:
        step("publish.py", "schedule", *(["--allow-cards"] if a.allow_cards else []))


if __name__ == "__main__":
    main()
