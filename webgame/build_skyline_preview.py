"""Build a lightweight storefront preview from the actual paid download."""

import re
import subprocess
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


DIST = Path(__file__).resolve().parent / "dist"
LAYER_FILE = re.compile(r'data-file="([a-z-]+)\.png"')


def build_preview():
    output = DIST / "twilight-skyline-web-preview.zip"
    with ZipFile(DIST / "twilight-skyline-pack.zip") as paid_pack:
        page = paid_pack.read("demo.html").decode("utf-8")
        layers = LAYER_FILE.findall(page)
        if len(layers) != 5 or '<canvas id="scene" width="960" height="540"' not in page:
            raise ValueError("The buyer demo dimensions or layer markup changed.")

        page = LAYER_FILE.sub(r'data-file="\1.webp"', page)
        page = page.replace('width="960" height="540"', 'width="480" height="270"', 1)
        page = page.replace(
            "Move the camera or toggle layers to see how the skyline scrolls.",
            "Move the camera or toggle layers. The full pack includes original PNGs and an editable Godot scene.",
        )
        page = page.replace(
            'Math.round(position * rate)',
            'Math.round(position * rate * canvas.width / 960)',
        )
        page = page.replace(
            '. Extract the ZIP and keep this page next to the PNG files.',
            '. Reload this preview to try again.',
        )
        preview_layers = {}
        for layer in layers:
            preview_layers[layer] = subprocess.run(
                [
                    "ffmpeg", "-v", "error", "-f", "image2pipe", "-c:v", "png", "-i", "pipe:0",
                    "-vf", "scale=-1:270:flags=lanczos", "-frames:v", "1", "-c:v", "libwebp",
                    "-lossless", "1", "-f", "webp", "pipe:1",
                ],
                input=paid_pack.read(layer + ".png"),
                capture_output=True,
                check=True,
            ).stdout

    with ZipFile(output, "w", ZIP_DEFLATED) as preview:
        preview.writestr("index.html", page)
        for name, image in preview_layers.items():
            preview.writestr(name + ".webp", image)
    print(f"{output.name} · {output.stat().st_size:,} bytes")


if __name__ == "__main__":
    build_preview()
