"""Short Cycles shots for goal-drift-short (b1 chip + rings, b2 rings over a gold floor, b3 server rack, b3dark, cover).
  blender -b --factory-startup -P blender_shots.py -- <outdir> <width> <samples> <name> <frames> [chat.png tests.png]
540x960 sources at 15 fps, upscaled in 2D. Finished frames are skipped, so a stopped render resumes. No readable 3D text
(the cover's two screens are pictures made in cover.py)."""
import json, math, random, sys
from pathlib import Path
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

args = sys.argv[sys.argv.index("--") + 1:]
OUT, W, SAMPLES, NAME, N = Path(args[0]), int(args[1]), int(args[2]), args[3], int(args[4])
SCREENS = args[5:]
DIR = OUT / NAME
DIR.mkdir(parents=True, exist_ok=True)
RINGS = []


def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1.0]


def mat(hexc, metal=0.0, rough=0.4, emit=0.0):
    m = bpy.data.materials.new(hexc)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    for k, v in (("Base Color", (0, 0, 0, 1) if emit else lin(hexc)), ("Metallic", metal), ("Roughness", rough),
                 ("Emission Color", lin(hexc)), ("Emission Strength", emit)):
        if k in b.inputs:
            b.inputs[k].default_value = v
    return m


def screen(path):
    m = mat("#000000", 0.0, 0.15, 1.0)
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(str(Path(path).resolve()))
    nt.links.new(t.outputs["Color"], b.inputs["Emission Color"])
    return m


def done(o, m, bevel=0.0):
    o.data.materials.append(m)
    if bevel:
        md = o.modifiers.new("b", "BEVEL"); md.width, md.segments = bevel, 2
    return o


def box(size, loc, m, bevel=0.03, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.rotation_euler = rot
    return done(o, m, bevel)


def torus(r, t, loc, m, rot):
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=t, major_segments=96, minor_segments=24, location=loc, rotation=rot)
    o = bpy.context.object
    bpy.ops.object.shade_smooth()
    RINGS.append((o, loc[2]))
    return done(o, m)


def light(loc, color, power, size=3.0):
    d = bpy.data.lights.new("l", "AREA")
    d.energy, d.size, d.color = power, size, lin(color)[:3]
    o = bpy.data.objects.new("l", d)
    bpy.context.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (-Vector(loc)).to_track_quat("-Z", "Y").to_euler()


def traces(color, emit, z, n=46, reach=7.0):
    rnd, m = random.Random(5), mat(color, emit=emit)
    for _ in range(n):
        x, y = rnd.uniform(-reach, reach), rnd.uniform(-reach, reach)
        if abs(x) < 1.6 and abs(y) < 1.6:
            continue
        L = rnd.uniform(0.6, 2.4)
        box((L, 0.035, 0.012), (x, y, z), m, 0)
        box((0.035, L * 0.6, 0.012), (x + L / 2, y + L * 0.3, z), m, 0)
        box((0.11, 0.11, 0.03), (x - L / 2, y, z), m, 0)


def chip(rings_z=2.5):
    hot = "#FF3B30"
    box((13, 17, 0.2), (0, 0, -0.2), mat("#07141A", 0.3, 0.3))
    traces(hot, 2.5, -0.09)
    box((2.6, 2.6, 0.22), (0, 0, 0.02), mat("#1A1F2A", 0.8, 0.3))
    box((1.9, 1.9, 0.08), (0, 0, 0.16), mat(hot, emit=4.0))
    fin = mat("#8E99AD", 1.0, 0.25)
    for i in range(9):
        box((1.7, 0.09, 0.55), (0, -0.8 + i * 0.2, 0.47), fin, 0.02)
    gold = mat("#E8B54A", 1.0, 0.18)
    torus(0.72, 0.11, (-0.46, 0.2, rings_z), gold, (math.radians(62), math.radians(18), 0))
    torus(0.72, 0.11, (0.46, 0.2, rings_z), gold, (math.radians(62), math.radians(-18), 0))
    light((-5, -4, 6), "#FF9A45", 420); light((5, 3, 4), "#3D7BFF", 520); light((0, -6, 3), "#FFFFFF", 120)


def b1():
    chip()
    return (0, -11.5, 9.6), (0, 0, 0.9), (0, 0, 0.6), {"chip": (0, 0, 0.3), "rings": (0, 0.2, 2.5)}


def wedding():
    box((14, 18, 0.2), (0, 0, -0.2), mat("#1C1406", 0.6, 0.25))
    traces("#FFC247", 2.2, -0.09, 70, 8.0)
    gold = mat("#F2C45A", 1.0, 0.14)
    torus(1.05, 0.16, (-0.66, 0, 1.6), gold, (math.radians(78), math.radians(14), math.radians(8)))
    torus(1.05, 0.16, (0.66, 0, 1.6), gold, (math.radians(78), math.radians(-14), math.radians(-8)))
    light((-5, -4, 6), "#FFD08A", 620); light((5, 2, 3), "#3D7BFF", 260); light((0, -6, 4), "#FFFFFF", 160)
    return (0, -12.0, 5.6), (0, 0, 1.0), (0, 0, 1.6), {"rings": (0, 0, 1.6)}


def rack(lit):
    box((16, 16, 0.2), (0, 0, -0.1), mat("#0A0C12", 0.7, 0.18))
    body, front = mat("#232936", 0.9, 0.34), mat("#11141C", 0.5, 0.4)
    for x in (-2.3, 0.0, 2.3):
        box((2.0, 1.4, 5.6), (x, 0.4, 2.8), body, 0.06)
        for r in range(11):
            z = 0.45 + r * 0.47
            box((1.8, 0.08, 0.38), (x, -0.34, z), front, 0.02)
            if lit:
                for k, c in enumerate(("#38E08A", "#3D9BFF", "#38E08A")):
                    box((0.09, 0.04, 0.09), (x - 0.7 + k * 0.17, -0.40, z), mat(c, emit=9.0), 0)
    box((0.5, 0.5, 0.3), (0, 0.2, 5.8), mat("#FF2A20", emit=12.0 if lit else 5.0))
    light((-5, -5, 7), "#6FA0FF", 900 if lit else 120); light((4, -3, 6), "#FF3B30", 620 if lit else 200); light((0, -9, 3), "#AFC6FF", 260 if lit else 50, 6.0)
    return (0, -14.0, 4.8), (0, 0, 2.7), (0, -0.4, 2.8), {"top": (0, 0.2, 5.8)}


def cover():
    chip(3.0)
    for path, x, turn in zip(SCREENS, (-1.95, 1.95), (24, -24)):
        rot = (math.radians(90 - 12), 0, math.radians(turn))
        box((1.75, 1.3, 0.08), (x, 1.0, 1.5), mat("#1A1F2A", 0.9, 0.25), 0.03, rot)
        bpy.ops.mesh.primitive_plane_add(size=1, location=(x + 0.03 * math.sin(math.radians(turn)), 0.93, 1.5), rotation=rot)
        o = bpy.context.object
        o.scale = (1.62, 1.18, 1)
        done(o, screen(path))
    return (0, -14.0, 9.6), (0, 0, 2.95), (0, 0, 1.2), {"chip": (0, 0, 0.3), "rings": (0, 0.2, 3.0)}


bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
pos, target, focus, marks = {"b1": b1, "b2": wedding, "b3": lambda: rack(True), "b3dark": lambda: rack(False), "cover": cover}[NAME]()
cam = bpy.data.cameras.new("c")
cam.lens = 58
cam.dof.use_dof = True
cam.dof.focus_distance = (Vector(focus) - Vector(pos)).length
cam.dof.aperture_fstop = 1.2 if NAME == "cover" else 0.45
o = bpy.data.objects.new("c", cam)
scn.collection.objects.link(o)
scn.camera = o
wd = bpy.data.worlds.new("w"); scn.world = wd; wd.use_nodes = True
next(n for n in wd.node_tree.nodes if n.type == "BACKGROUND").inputs["Color"].default_value = lin("#05070D")
scn.render.engine = "CYCLES"
scn.cycles.device, scn.cycles.samples, scn.cycles.use_denoising = "CPU", SAMPLES, True
scn.render.threads_mode, scn.render.threads = "FIXED", 2
scn.render.use_persistent_data = True
scn.render.resolution_x, scn.render.resolution_y = W, W * 16 // 9
for i in range(N):
    k = i / max(1, N - 1)
    ang = math.radians(9.0 * k)                       # slow orbit + push; the 2D side plays it forward and back
    p = Vector(pos) - Vector(target)
    p = Vector((p.x * math.cos(ang) - p.y * math.sin(ang), p.x * math.sin(ang) + p.y * math.cos(ang), p.z)) * (1 - 0.07 * k)
    o.location = Vector(target) + p
    o.rotation_euler = (-p).to_track_quat("-Z", "Y").to_euler()
    for r, (ring, z) in enumerate(RINGS):
        ring.location.z = z + 0.08 * math.sin(k * math.pi * 1.5 + r)
    f = DIR / f"{i:03d}.png"
    if f.exists() and f.stat().st_size > 1000:
        continue
    bpy.context.view_layer.update()
    if i == 0 or not (DIR / "marks.json").exists():
        meta = {}
        for key, pt in marks.items():
            v = world_to_camera_view(scn, o, Vector(pt))
            meta[key] = [round(v.x * 1080), round((1 - v.y) * 1920)]
        (DIR / "marks.json").write_text(json.dumps(meta))
        print("MARKS", NAME, meta, flush=True)
    scn.render.filepath = str(DIR / f"{i:03d}.tmp.png")
    bpy.ops.render.render(write_still=True)
    (DIR / f"{i:03d}.tmp.png").replace(f)
    print("FRAME", NAME, i + 1, N, flush=True)
