"""
Runs INSIDE Blender (called by render_shots.py):  blender -b --factory-startup -P blender_voxel.py -- job.json
Builds the voxel / blocky style procedurally (box characters, drawn 2D faces, primitive sets, time-of-day light,
a camera move per ~2 s beat) and renders every shot as a PNG sequence into job["frames_dir"]/shot_NN/.
"""
import bpy, json, math, sys, time
import numpy as np

job = json.load(open(sys.argv[sys.argv.index("--") + 1], encoding="utf-8"))
FPS, W, H = job["fps"], job["width"], job["height"]


# ------------------------------------------------------------------ helpers
def mat(name, rgb, rough=0.85, emit=0.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*rgb, 1)
    p.inputs["Roughness"].default_value = rough
    if emit:
        p.inputs["Emission Color"].default_value = (*rgb, 1)
        p.inputs["Emission Strength"].default_value = emit
    m.diffuse_color = (*rgb, 1)                              # workbench uses this
    return m


def hexrgb(h):
    h = h.lstrip("#")
    return tuple((int(h[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4))   # sRGB -> linear


def box(name, size, loc, material, parent=None, rot=(0, 0, 0)):
    sx, sy, sz = (s / 2 for s in size)
    v = [(-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz),
         (-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz)]
    f = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    me.materials.append(material)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.location, ob.rotation_euler = loc, rot
    if parent:
        ob.parent = parent
    return ob


def empty(name, loc=(0, 0, 0), parent=None):
    ob = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    if parent:
        ob.parent = parent
    return ob


# ------------------------------------------------------------------ faces (drawn with numpy)
FACE_PX = 256


def face_image(key, skin, expr, extra=""):
    name = f"face_{key}_{expr}"
    if name in bpy.data.images:
        return bpy.data.images[name]
    S = FACE_PX
    img = np.ones((S, S, 4), np.float32)
    img[..., :3] = skin
    yy, xx = np.mgrid[0:S, 0:S]                               # row 0 = bottom in Blender images
    ink, white, blue, red = (0.02, 0.02, 0.03), (1, 1, 1), (0.25, 0.6, 1.0), (0.45, 0.05, 0.08)

    def disk(cx, cy, r, c, m=None):
        k = (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r
        img[k if m is None else (k & m), :3] = c

    def ring(cx, cy, r, t, c, m=None):
        d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
        k = np.abs(d - r) <= t
        img[k if m is None else (k & m), :3] = c

    def rect(x0, y0, x1, y1, c):
        img[int(y0):int(y1), int(x0):int(x1), :3] = c

    ex, ey = (86, 170), 150
    eye_r = 22 if expr in ("shocked", "scared") else 16
    if expr == "laughing":
        for x in ex:
            ring(x, ey - 6, 16, 4, ink, yy > ey - 6)                # ^ ^ closed happy eyes
    else:
        for x in ex:
            disk(x, ey, eye_r, ink)
            disk(x + 6, ey + 7, 5, white)
    if expr in ("sad", "crying", "scared"):                       # worried brows
        for x, s in ((ex[0], 1), (ex[1], -1)):
            for i in range(-18, 19):
                rect(x + i - 2, ey + 34 + s * i * 0.35, x + i + 2, ey + 40 + s * i * 0.35, ink)
    if expr == "angry":
        for x, s in ((ex[0], -1), (ex[1], 1)):
            for i in range(-18, 19):
                rect(x + i - 2, ey + 34 + s * i * 0.45, x + i + 2, ey + 41 + s * i * 0.45, ink)
    mx, my = 128, 78
    if expr in ("smile",):
        ring(mx, my + 34, 34, 4, ink, yy < my + 30)
    elif expr == "laughing":
        disk(mx, my + 22, 34, red, yy < my + 22)
    elif expr in ("sad", "crying"):
        ring(mx, my - 22, 26, 4, ink, yy > my - 16)
    elif expr in ("shocked", "scared"):
        ring(mx, my, 14 if expr == "shocked" else 9, 4, ink)
    else:
        rect(mx - 22, my - 3, mx + 22, my + 3, ink)
    if expr == "crying":
        for x in ex:
            rect(x - 7, 20, x + 7, ey - eye_r + 2, blue)
    if extra == "glasses":
        for x in ex:
            ring(x, ey, 27, 3, (0.15, 0.15, 0.15))
        rect(ex[0] + 27, ey - 2, ex[1] - 27, ey + 2, (0.15, 0.15, 0.15))
    if extra == "beard":
        disk(mx, my - 30, 70, (0.35, 0.22, 0.12), yy < my + 6)
        rect(mx - 22, my - 3, mx + 22, my + 3, ink)
    im = bpy.data.images.new(name, S, S, alpha=True)
    im.pixels.foreach_set(img.ravel())
    im.pack()
    return im


def face_material(key, skin, expr, extra):
    name = f"facemat_{key}_{expr}"
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes.get("Principled BSDF")
    p.inputs["Roughness"].default_value = 0.9
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = face_image(key, skin, expr, extra)
    t.interpolation = "Closest"
    nt.links.new(t.outputs["Color"], p.inputs["Base Color"])
    m.diffuse_color = (*skin, 1)
    return m


def face_plane(name, size, loc, material, parent):
    s = size / 2
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-s, 0, -s), (s, 0, -s), (s, 0, s), (-s, 0, s)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for i, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv.data[i].uv = c
    me.materials.append(material)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.location, ob.parent = loc, parent
    return ob


# ------------------------------------------------------------------ characters
LOOKS = {   # skin, hair, shirt, pants, scale, hair style, face extra
    "DAD": ("#f1c9a5", "#3b2a20", "#3f6fb5", "#2f3440", 1.15, "short", "beard"),
    "MOM": ("#f3cfae", "#6b4226", "#a98bd6", "#3a3f4f", 1.08, "bob", ""),
    "GRANDPA": ("#efc8a6", "#e8e8e8", "#8a8f98", "#454a55", 1.08, "short", "glasses"),
    "GRANDMA": ("#f2cdb0", "#ededed", "#9a6fc2", "#4a4458", 1.0, "bun", "glasses"),
    "SIBLING_KID": ("#f4d2b3", "#e2c25a", "#d9483b", "#3d4d78", 0.72, "short", ""),
    "STRANGER_KID": ("#e0b48f", "#2b2b2b", "#47a3d9", "#4a4a4a", 0.72, "cap", ""),
    "TOWNSPERSON": ("#e7bf9c", "#5a3a26", "#5aa36e", "#3f3f46", 1.1, "short", ""),
    "VILLAIN": ("#e6c09b", "#222222", "#2f2f3a", "#1f1f26", 1.15, "short", "beard"),
    "CROWD": ("#e7bf9c", "#4a3020", "#c98d4a", "#3f3f46", 1.05, "short", ""),
}


def character(role, hero, x, face_y, expr):
    if role == "DOG":
        return dog(x)
    if role.startswith("NARRATOR"):
        look = hero
    else:
        look = LOOKS.get(role, LOOKS["TOWNSPERSON"])
    skin, hair, shirt, pants, sc, style, extra = look
    skin, hair, shirt, pants = map(hexrgb, (skin, hair, shirt, pants))
    root = empty(f"{role}_root", (x, 0, 0))
    root.scale = (sc, sc, sc)
    ms = mat(f"skin_{role}", skin), mat(f"hair_{role}", hair), mat(f"shirt_{role}", shirt), mat(f"pants_{role}", pants)
    for lx in (-0.11, 0.11):
        box(f"{role}_leg", (0.18, 0.2, 0.42), (lx, 0, 0.21), ms[3], root)
    box(f"{role}_torso", (0.44, 0.26, 0.46), (0, 0, 0.65), ms[2], root)
    arms = []
    for ax in (-0.3, 0.3):
        pivot = empty(f"{role}_shoulder", (ax, 0, 0.86), root)
        box(f"{role}_arm", (0.15, 0.15, 0.42), (0, 0, -0.2), ms[0] if False else ms[2], pivot)
        box(f"{role}_hand", (0.13, 0.13, 0.1), (0, 0, -0.44), ms[0], pivot)
        arms.append(pivot)
    neck = empty(f"{role}_neck", (0, 0, 0.88), root)
    box(f"{role}_head", (0.52, 0.5, 0.5), (0, 0, 0.27), ms[0], neck)
    face_plane(f"{role}_face", 0.5, (0, -0.255, 0.26), face_material(role, skin, expr, extra), neck)
    box(f"{role}_hairtop", (0.56, 0.54, 0.12), (0, 0, 0.55), ms[1], neck)
    box(f"{role}_hairback", (0.56, 0.12, 0.42), (0, 0.22, 0.34), ms[1], neck)
    if style == "bob":
        for sx in (-0.27, 0.27):
            box(f"{role}_hairside", (0.07, 0.5, 0.42), (sx, 0.02, 0.33), ms[1], neck)
        box(f"{role}_fringe", (0.56, 0.06, 0.1), (0, -0.25, 0.48), ms[1], neck)
    elif style == "bun":
        box(f"{role}_bun", (0.22, 0.22, 0.18), (0, 0.05, 0.68), ms[1], neck)
    elif style == "cap":
        box(f"{role}_cap", (0.58, 0.56, 0.14), (0, 0, 0.57), ms[2], neck)
        box(f"{role}_brim", (0.4, 0.2, 0.04), (0, -0.33, 0.52), ms[2], neck)
    else:
        box(f"{role}_fringe", (0.56, 0.06, 0.08), (0, -0.25, 0.5), ms[1], neck)
    return {"root": root, "neck": neck, "arms": arms, "height": 1.42 * sc, "expr": expr}


def dog(x):
    root = empty("DOG_root", (x, -0.1, 0))
    fur, dark = mat("dog_fur", hexrgb("#9a6a3e")), mat("dog_dark", hexrgb("#5a3a22"))
    box("dog_body", (0.3, 0.55, 0.26), (0, 0, 0.32), fur, root)
    for lx, ly in ((-0.1, -0.2), (0.1, -0.2), (-0.1, 0.2), (0.1, 0.2)):
        box("dog_leg", (0.08, 0.08, 0.2), (lx, ly, 0.1), dark, root)
    neck = empty("dog_neck", (0, -0.3, 0.45), root)
    box("dog_head", (0.28, 0.26, 0.24), (0, 0, 0.05), fur, neck)
    face_plane("dog_face", 0.24, (0, -0.135, 0.05), face_material("DOG", hexrgb("#9a6a3e"), "neutral", ""), neck)
    for ex in (-0.12, 0.12):
        box("dog_ear", (0.06, 0.08, 0.14), (ex, 0.02, 0.15), dark, neck)
    return {"root": root, "neck": neck, "arms": [], "height": 0.6, "expr": "neutral"}


# ------------------------------------------------------------------ sets
PASTEL = {k: hexrgb(v) for k, v in {
    "floor": "#d9c7a7", "wall": "#f4efe6", "wall2": "#cfe3ef", "wood": "#b07a4a", "darkwood": "#7a5232",
    "grass": "#7cc46a", "road": "#8d929b", "walk": "#c9c9c9", "water": "#4aa3d8", "tile": "#e9f3f7",
    "white": "#f7f7f7", "red": "#d65a4a", "blue": "#4f86c6", "yellow": "#f2c94c", "leaf": "#5fae4e",
    "trunk": "#8a5a34", "roof": "#c4553f", "glass": "#bfe3f2", "metal": "#a7adb5", "pink": "#f2b8c6"}.items()}


def room(wall="wall", floor="floor"):
    box("floor", (8, 6, 0.1), (0, 1, -0.05), mat(floor, PASTEL[floor]))
    box("backwall", (8, 0.1, 3.2), (0, 2.2, 1.6), mat(wall, PASTEL[wall]))
    box("sidewall", (0.1, 6, 3.2), (-2.6, 0.5, 1.6), mat("wall2", PASTEL["wall2"]))


def tree(x, y, s=1.0):
    box("trunk", (0.22 * s, 0.22 * s, 0.9 * s), (x, y, 0.45 * s), mat("trunk", PASTEL["trunk"]))
    box("leaves", (0.9 * s, 0.9 * s, 0.8 * s), (x, y, 1.2 * s), mat("leaf", PASTEL["leaf"]))
    box("leaves2", (0.6 * s, 0.6 * s, 0.4 * s), (x, y, 1.75 * s), mat("leaf", PASTEL["leaf"]))


def house(x, y, col):
    box("house", (2.2, 1.8, 1.6), (x, y, 0.8), mat(f"house_{col}", hexrgb(col)))
    box("roof", (2.4, 2.0, 0.5), (x, y, 1.85), mat("roof", PASTEL["roof"]))
    box("window", (0.5, 0.05, 0.5), (x - 0.5, y - 0.92, 1.0), mat("glass", PASTEL["glass"]))
    box("door", (0.45, 0.05, 0.85), (x + 0.4, y - 0.92, 0.43), mat("wood", PASTEL["wood"]))


def build_set(name):
    P = lambda k: mat(k, PASTEL[k])
    if name in ("STREET", "TOWN_SQUARE"):
        box("grass", (30, 30, 0.1), (0, 5, -0.06), P("grass"))
        box("walk", (30, 1.6, 0.06), (0, 0, -0.02), P("walk"))
        box("road", (30, 2.6, 0.04), (0, -2.2, -0.03), P("road"))
        for i, c in enumerate(["#f2d7a0", "#cde3f2", "#f2c2c2", "#d6efc8"]):
            house(-4.5 + i * 3, 3.0, c)
        tree(-2.8, 1.4); tree(2.6, 1.6, 1.2)
    elif name == "HOUSE_PORCH":
        box("grass", (30, 30, 0.1), (0, 5, -0.36), P("grass"))
        box("porch", (6, 3, 0.3), (0, 0.6, -0.15), P("wood"))
        box("housewall", (6, 0.2, 3), (0, 2.1, 1.5), mat("house_wall", hexrgb("#f2e3c6")))
        box("door", (0.9, 0.06, 1.9), (1.2, 1.98, 0.95), P("darkwood"))
        box("window", (1.0, 0.06, 0.8), (-1.3, 1.98, 1.4), P("glass"))
        for px in (-2.8, 2.8):
            box("post", (0.15, 0.15, 2.6), (px, 1.9, 1.3), P("white"))
            box("rail", (0.08, 2.6, 0.08), (px, 0.6, 0.8), P("white"))
        box("plant", (0.4, 0.4, 0.5), (2.3, 1.6, 0.25), P("leaf"))
        box("bench", (1.6, 0.5, 0.42), (-0.2, 1.3, 0.21), P("darkwood"))
    elif name == "LAKE_DOCK":
        box("water", (40, 40, 0.05), (0, 8, -0.4), mat("water", PASTEL["water"], rough=0.25))
        box("dock", (2.2, 9, 0.18), (0, 1.5, -0.09), P("wood"))
        for py in range(-2, 6, 2):
            for px in (-1.0, 1.0):
                box("piling", (0.18, 0.18, 0.8), (px, py, -0.4), P("darkwood"))
        box("shore", (40, 6, 0.4), (0, -6, -0.3), P("grass"))
        for tx in (-6, -4.5, 5, 6.5):
            tree(tx, 9, 1.4)
    elif name == "FIELD_SUNSET":
        box("grass", (40, 40, 0.1), (0, 10, -0.06), P("grass"))
        box("hill", (14, 6, 2), (-6, 12, 0.5), P("leaf"))
        for tx, ty in ((-3, 3), (3.5, 4), (6, 7)):
            tree(tx, ty, 1.3)
    elif name == "SHOP":
        room("wall2")
        box("counter", (2.4, 0.6, 1.0), (0.8, 1.2, 0.5), P("wood"))
        for i, c in enumerate(["red", "blue", "yellow"]):
            box("shelf", (1.6, 0.4, 0.06), (-1.4, 2.0, 0.7 + i * 0.6), P("darkwood"))
            box("goods", (1.4, 0.3, 0.35), (-1.4, 2.0, 0.9 + i * 0.6), P(c))
        box("sign", (1.6, 0.05, 0.4), (0.8, 2.12, 2.3), P("red"))
    elif name in ("HOUSE_KITCHEN",):
        room()
        box("counter", (3.0, 0.6, 0.95), (0.6, 1.85, 0.47), P("white"))
        box("fridge", (0.8, 0.7, 2.0), (-1.9, 1.8, 1.0), P("metal"))
        box("table", (1.4, 0.9, 0.08), (1.4, 0.4, 0.75), P("wood"))
        for lx in (0.8, 2.0):
            box("tleg", (0.08, 0.08, 0.75), (lx, 0.4, 0.37), P("darkwood"))
        box("window", (1.0, 0.05, 0.7), (0.6, 2.14, 1.7), P("glass"))
    elif name in ("HOUSE_BEDROOM", "HOSPITAL_ROOM"):
        room("wall2" if name == "HOSPITAL_ROOM" else "wall", "tile" if name == "HOSPITAL_ROOM" else "floor")
        box("bed", (1.4, 2.2, 0.5), (1.4, 1.0, 0.25), P("white"))
        box("blanket", (1.42, 1.4, 0.08), (1.4, 0.6, 0.52), P("blue" if name == "HOUSE_BEDROOM" else "white"))
        box("pillow", (1.0, 0.4, 0.14), (1.4, 1.85, 0.57), P("white"))
        box("window", (1.1, 0.05, 0.9), (-0.8, 2.14, 1.6), P("glass"))
        if name == "HOSPITAL_ROOM":
            box("curtain", (0.05, 2.0, 2.4), (2.4, 0.8, 1.2), mat("curtain", hexrgb("#bfe0d8")))
    elif name in ("HOUSE_LIVING_ROOM",):
        room()
        box("sofa", (2.0, 0.8, 0.5), (1.4, 1.6, 0.25), P("blue"))
        box("sofaback", (2.0, 0.2, 0.5), (1.4, 1.95, 0.6), P("blue"))
        box("piano", (1.6, 0.6, 1.2), (-1.4, 1.85, 0.6), P("darkwood"))
        box("keys", (1.4, 0.25, 0.04), (-1.4, 1.45, 0.82), P("white"))
        box("rug", (2.6, 1.8, 0.02), (0, 0.4, 0.01), P("red"))
    elif name == "BATHROOM":
        room("tile", "tile")
        box("mirror", (1.2, 0.05, 1.0), (0, 2.13, 1.7), mat("mirror", PASTEL["glass"], rough=0.05))
        box("sink", (1.0, 0.5, 0.85), (0, 1.9, 0.42), P("white"))
    elif name in ("SCHOOL_HALL", "SCHOOL_CLASSROOM"):
        room("wall2")
        for i in range(6):
            box("locker", (0.5, 0.4, 1.8), (-2.2 + i * 0.55, 2.0, 0.9), P("blue" if i % 2 else "metal"))
    elif name == "NIGHT_SKY":
        box("ground", (40, 40, 0.1), (0, 10, -0.06), mat("nightgrass", hexrgb("#2d4a3a")))
        rng = np.random.default_rng(3)
        star = mat("star", (1, 1, 0.9), emit=6.0)
        for _ in range(60):
            box("star", (0.06, 0.06, 0.06), (rng.uniform(-8, 8), 14, rng.uniform(1.5, 9)), star)
    elif name == "LIGHT_STAIRS":
        glow = mat("glowstep", (1, 1, 1), emit=2.0)
        for i in range(14):
            box("step", (2.2, 0.5, 0.25), (0, 1 + i * 0.5, i * 0.25), glow)
    else:
        room()


# ------------------------------------------------------------------ lighting
TIMES = {   # world colour, sun colour, sun strength, sun elevation deg, exposure
    "morning": ("#cfe6f5", "#fff1dc", 3.2, 35, 0.2),
    "day": ("#bfe3fa", "#ffffff", 3.6, 60, 0.0),
    "sunset": ("#f6b58a", "#ffb070", 2.8, 12, 0.1),
    "night": ("#1b2747", "#8fa8e0", 0.6, 40, 0.6),
    "dawn": ("#f3c9d6", "#ffd9e0", 2.4, 15, 0.3),
}


def lighting(t):
    wc, sc, ss, el, exp = TIMES.get(t, TIMES["day"])
    sc_ = bpy.context.scene
    w = sc_.world or bpy.data.worlds.new("World")
    sc_.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (*hexrgb(wc), 1)
    bg.inputs["Strength"].default_value = 1.0 if t != "night" else 0.6
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sc_.collection.objects.link(sun)
    sun.data.color, sun.data.energy, sun.data.angle = hexrgb(sc), ss, math.radians(8)
    sun.rotation_euler = (math.radians(90 - el), 0, math.radians(-35))
    if t == "night":
        lamp = bpy.data.objects.new("lamp", bpy.data.lights.new("lamp", "POINT"))
        sc_.collection.objects.link(lamp)
        lamp.data.color, lamp.data.energy, lamp.location = hexrgb("#ffc27a"), 250, (1.5, -1.5, 2.5)
    sc_.view_settings.exposure = exp


# ------------------------------------------------------------------ camera
def cam_pose(kind, target, n_chars, side, progress):
    tx, ty, tz = target
    yaw = math.radians(18 * side)
    dist, h = {"close_up": (1.35, 0.05), "static": (2.7, 0.15), "slow_push_in": (3.2 - 1.1 * progress, 0.1),
               "wide_establishing": (6.0, 1.3), "slow_pan": (3.0, 0.2)}.get(kind, (2.7, 0.15))
    if n_chars > 1 and kind != "close_up":
        dist += 0.5 * (n_chars - 1)
    if kind == "slow_pan":
        yaw += math.radians(-14 + 28 * progress) * (1 if side >= 0 else -1)
    x, y = tx + math.sin(yaw) * dist, ty - math.cos(yaw) * dist
    return (x, y, tz + h), target


def look_at(cam, loc, target):
    import mathutils
    cam.location = loc
    d = mathutils.Vector(target) - mathutils.Vector(loc)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


# ------------------------------------------------------------------ render setup
def setup_render():
    sc = bpy.context.scene
    engine = job["engine"]
    if engine == "eevee":
        for ident in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
            try:
                sc.render.engine = ident
                break
            except TypeError:
                continue
        sc.eevee.taa_render_samples = job.get("samples", 8)
        for attr, val in (("use_gtao", True), ("use_shadows", True), ("use_raytracing", False)):
            if hasattr(sc.eevee, attr):
                setattr(sc.eevee, attr, val)
    else:
        sc.render.engine = "BLENDER_WORKBENCH"
        sh = sc.display.shading
        sh.light, sh.color_type = "STUDIO", "TEXTURE"
        sh.show_shadows, sh.show_cavity = True, True
        sc.display.shadow_focus = 0.6
        if hasattr(sh, "show_ambient_occlusion"):
            pass
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
    sc.render.fps = FPS
    sc.render.image_settings.file_format = "PNG"
    sc.render.film_transparent = False
    try:
        sc.view_settings.view_transform = "Standard"
    except TypeError:
        pass


def clear():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.lights, bpy.data.cameras):
        for d in list(coll):
            if d.users == 0:
                coll.remove(d)


# ------------------------------------------------------------------ shot
def render_shot(shot):
    clear()
    build_set(shot["set"])
    lighting(shot.get("time", "day"))
    roles = [c for c in shot.get("characters", [])][:4]
    hero = tuple(job["hero"])
    chars = []
    n = len(roles)
    for i, r in enumerate(roles):
        x = (i - (n - 1) / 2) * 0.95
        chars.append(character(r, hero, x, 0, shot.get("expression", "neutral")))
    for i, c in enumerate(chars):                               # turn slightly toward each other
        c["root"].rotation_euler[2] = math.radians(12 * (1 if c["root"].location.x < 0 else -1)) if n > 1 else 0
    frames = max(1, round(shot["seconds"] * FPS))
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, frames
    # idle motion: bob, head tilt, arm sway; crying/sad heads drop
    for k, c in enumerate(chars):
        sad = shot.get("expression") in ("sad", "crying")
        for f in range(1, frames + 1, max(1, FPS // 3)):
            t = f / FPS + k * 0.7
            c["root"].location.z = 0.015 * math.sin(t * 2.6)
            c["root"].keyframe_insert("location", index=2, frame=f)
            c["neck"].rotation_euler = (math.radians((-10 if sad else 0) + 3 * math.sin(t * 1.3)), 0,
                                        math.radians(6 * math.sin(t * 0.7)))
            c["neck"].keyframe_insert("rotation_euler", frame=f)
            for j, a in enumerate(c["arms"]):
                a.rotation_euler = (math.radians(4 * math.sin(t * 1.9 + j)), 0, 0)
                a.keyframe_insert("rotation_euler", frame=f)
    # camera: one pose per beat, hard cut between beats
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.lens = 30
    aim = empty("camtarget")
    con = cam.constraints.new("TRACK_TO")
    con.target, con.track_axis, con.up_axis = aim, "TRACK_NEGATIVE_Z", "UP_Y"
    if chars:
        tz = chars[0]["height"] * (0.9 if shot["camera"] == "close_up" else 0.62)
        cx = chars[0]["root"].location.x if shot["camera"] == "close_up" else 0
        target = (cx, 0, tz)
    else:
        target = (0, 1.5, 1.0)
    beats = shot.get("beats") or [{"start": shot["start"], "end": shot["end"], "camera": shot["camera"]}]
    for j, b in enumerate(beats):
        f0 = 1 + round((b["start"] - shot["start"]) * FPS)
        f1 = max(f0, round((b["end"] - shot["start"]) * FPS))
        kind = b.get("camera", shot["camera"])
        side = (-1, 1, 0, -1, 1)[j % 5]
        bt = target
        if kind == "close_up" and chars:
            ch = chars[j % len(chars)]
            bt = (ch["root"].location.x, 0, ch["height"] * 0.9)
        for f, prog in ((f0, 0.0), (f1, 1.0)):
            loc, tgt = cam_pose(kind, bt, len(chars), side, prog)
            cam.location, aim.location = loc, tgt
            cam.keyframe_insert("location", frame=f)
            aim.keyframe_insert("location", frame=f)
    for ob in (cam, aim):                                      # linear moves inside a beat, hard cut between beats
        ad = ob.animation_data
        try:
            curves = ad.action.fcurves if hasattr(ad.action, "fcurves") else [c for l in ad.action.layers for s in l.strips for cb in s.channelbags for c in cb.fcurves]
            for fc in curves:
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"
        except AttributeError:
            pass
    sc.render.filepath = f"{job['frames_dir']}/shot_{shot['shot']:02d}/f_"
    t0 = time.time()
    bpy.ops.render.render(animation=True)
    print(f"[voxel] shot {shot['shot']:02d}: {frames} frames in {time.time() - t0:.1f}s "
          f"({(time.time() - t0) / frames:.2f}s/frame)", flush=True)


setup_render()
for s in job["shots"]:
    render_shot(s)
print("[voxel] done", flush=True)
