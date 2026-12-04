"""Build the self-contained CrazyGames Basic Launch upload."""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


root = Path(__file__).resolve().parent
source = (root / "index.html").read_text(encoding="utf-8")
local_setting = "const HOST_MANAGES_FULLSCREEN = false;"
if source.count(local_setting) != 1:
    raise SystemExit("Expected one standalone fullscreen setting in index.html")

portal_source = source.replace(local_setting, "const HOST_MANAGES_FULLSCREEN = true;")
if len(portal_source.encode("utf-8")) > 20_000_000:
    raise SystemExit("Game exceeds CrazyGames' mobile-homepage download limit")

archive = root / "dist" / "in-this-town-crazygames.zip"
archive.parent.mkdir(exist_ok=True)
with ZipFile(archive, "w", ZIP_DEFLATED) as output:
    output.writestr("index.html", portal_source)

with ZipFile(archive) as output:
    if output.namelist() != ["index.html"] or output.read("index.html").decode("utf-8") != portal_source:
        raise SystemExit("Could not verify portal build")
print(archive)
