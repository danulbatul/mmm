"""Build the local Studio demo and importable race kit from the Luau sources."""

from itertools import count
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile


root = Path(__file__).resolve().parent
output = root.parent / "store"
ids = count(1)


def property(node, kind, name, value):
    prop = ET.SubElement(node, kind, name=name)
    if isinstance(value, dict):
        for axis, scalar in value.items():
            ET.SubElement(prop, axis).text = str(scalar)
    else:
        prop.text = str(value)


def item(parent, kind, name, properties=()):
    node = ET.SubElement(parent, "Item", {"class": kind, "referent": f"RBX{next(ids)}"})
    props = ET.SubElement(node, "Properties")
    property(props, "string", "Name", name)
    for definition in properties:
        property(props, *definition)
    return node


def vector(x, y, z):
    return dict(X=x, Y=y, Z=z)


def part(parent, kind, name, position, size, rgb, extra=()):
    frame = vector(*position)
    frame.update({f"R{row}{col}": int(row == col) for row in range(3) for col in range(3)})
    color = (255 << 24) | (rgb[0] << 16) | (rgb[1] << 8) | rgb[2]
    return item(parent, kind, name, [
        ("bool", "Anchored", "true"), ("bool", "CanTouch", "true"), ("bool", "CanCollide", "true"),
        ("CoordinateFrame", "CFrame", frame), ("Vector3", "size", vector(*size)),
        ("Color3uint8", "Color3uint8", color), *extra,
    ])


def script(parent, kind, name, source):
    return item(parent, kind, name, [("ProtectedString", "Source", (root / source).read_text(encoding="utf-8"))])


def make_kit(parent):
    kit = item(parent, "Model", "Checkpoint Race")
    settings = item(kit, "Configuration", "Settings")
    item(settings, "StringValue", "SaveKey", [("string", "Value", "")])
    item(settings, "NumberValue", "MinRunSeconds", [("double", "Value", 3)])
    checkpoints = item(kit, "Folder", "Checkpoints")
    for stage, z in enumerate((0, -24, -48), 1):
        part(checkpoints, "SpawnLocation", str(stage), (0, 24, z), (13, 1, 12), (40, 141, 140), [
            ("bool", "Neutral", "true"), ("float", "Duration", 0),
        ])
    obstacles = item(kit, "Folder", "Demo Course")
    for section, z in enumerate((-12, -36, -60), 1):
        part(obstacles, "Part", f"Bridge {section}", (0, 24, z), (5, 1, 8), (82, 103, 133))
    part(kit, "Part", "Finish", (0, 24, -72), (13, 1, 12), (212, 164, 73))
    item(kit, "RemoteEvent", "RestartRace")
    gui = item(kit, "ScreenGui", "RaceHud", [("bool", "ResetOnSpawn", "false")])
    script(gui, "LocalScript", "Hud", "Hud.client.lua")
    server = script(kit, "Script", "Server", "Server.server.lua")
    script(server, "ModuleScript", "Race", "Race.lua")


def document(embedded):
    top = ET.Element("roblox", version="4")
    ET.SubElement(top, "External").text = "null"
    ET.SubElement(top, "External").text = "nil"
    make_kit(item(top, "Workspace", "Workspace") if embedded else top)
    ET.indent(top)
    return ET.tostring(top, encoding="utf-8", xml_declaration=True)


output.mkdir(exist_ok=True)
place = output / "checkpoint-race-demo.rbxlx"
model = output / "checkpoint-race-kit.rbxmx"
place.write_bytes(document(embedded=True))
model.write_bytes(document(embedded=False))

archive = output / "checkpoint-race-kit.zip"
with ZipFile(archive, "w", ZIP_DEFLATED) as bundle:
    for file in (place, model, root / "README.md"):
        bundle.write(file, file.name)
    for name in ("Race.lua", "Server.server.lua", "Hud.client.lua"):
        bundle.write(root / name, f"source/{name}")
with ZipFile(archive) as bundle:
    if bundle.testzip() or len(bundle.namelist()) != 6:
        raise SystemExit("Could not verify the download")
print(archive)
