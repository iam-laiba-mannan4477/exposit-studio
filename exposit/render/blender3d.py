"""Optional 3D shots rendered by Blender (installed by the user; never downloaded or installed by the studio).

Blender runs headless only: `blender -b --factory-startup --threads 2 -P <generated script> -- <args.json>`, one
process at a time, with a timeout and a clean kill. The generated script builds the scene from primitives and
procedural materials only (no add-ons, no downloaded models or textures; the globe uses our local NASA texture),
renders a transparent RGBA PNG sequence with EEVEE at 16 samples, and writes the projected screen position of named
anchors for every frame (anchors.json). Text is NEVER rendered in Blender: the skia treatment composites the frames
and draws every label and keyword on top, at the anchors, so they stay sharp and readable.

Shots are cached by a hash of their render spec: <shots dir>/<hash>/f_0001.png ..., anchors.json, done.json,
blender.log. If Blender is missing, the brief says "no 3D", or a render fails or times out, the scene falls back to a
2D treatment (fallback_spec) and the reason is logged; a production never fails because of Blender.

Spec (scene): {"treatment": "blender3d", "shot": one of SHOT_TYPES, "params": {...}, "labels": [{"text", "anchor",
"at", "dx", "dy", "size", "progress"}], "frames": optional, "camera": {"orbit": deg, "dolly": m, "dof": bool},
"palette": optional {"bg", "base", "accent", "glow", "rim", "text"}, "fallback": optional 2D spec}.
"""
from __future__ import annotations
import glob, hashlib, json, os, re, shutil, subprocess, threading, time
from pathlib import Path

from .. import config

SHOT_TYPES = ("layers3d", "path3d", "stack3d", "network3d", "device3d", "globe3d", "vmstack3d", "cluster3d")
CAMERA_DEFAULTS = {"layers3d": {"distance": 9.5, "elevation": 28, "target": (0, 0, 1.1)},
                   "path3d": {"distance": 13.0, "elevation": 38, "target": (0, 5, 0)},
                   "stack3d": {"distance": 8.0, "elevation": 26, "target": (0, 0, 0.8)},
                   "network3d": {"distance": 9.0, "elevation": 30},
                   "device3d": {"distance": 8.5, "elevation": 18, "target": (0, 0, 1.4)},
                   "globe3d": {"distance": 9.0, "elevation": 8, "target": (0, 0, 1.2)},
                   "vmstack3d": {"distance": 12.5, "elevation": 22, "target": (0, 0, -2.6)},
                   "cluster3d": {"distance": 7.0, "elevation": 26, "target": (0, 0, -1.4)}}
SCRIPT_VERSION = "1"
SAMPLES = 8
THREADS = int(config.env("EXPOSIT_THREADS", "2") or 2)
MAX_3D_SIDE = 1280                             # the 3D layer renders at most 720x1280 (9:16) and is upscaled when composited
MAX_RSS_MB = (int(float(config.env("EXPOSIT_BLENDER_MEM_GB")) * 1000) if config.env("EXPOSIT_BLENDER_MEM_GB")
              else int(config.env("BLENDER_MAX_MB", "2500")))   # the watchdog: above this, the render is aborted (2D fallback)
SEC_PER_FRAME = {540: 1.0, 1080: 2.2}          # EEVEE on this laptop: ~1 s/frame at 540x960 measured; 720x1280 estimated
MAX_SHOTS_PER_MINUTE = 3
_lock = threading.Lock()                       # one Blender process at a time


# ================================================================== detection
def _version_key(p: str) -> tuple:
    m = re.search(r"Blender\s*([\d.]+)", p)
    return tuple(int(x) for x in m.group(1).split(".") if x.isdigit()) if m else ()


def find_blender() -> str | None:
    """EXPOSIT_BLENDER, else BLENDER_PATH in .env, else the newest C:\\Program Files\\Blender Foundation\\Blender*\\blender.exe, else PATH."""
    explicit = (config.env("EXPOSIT_BLENDER") or config.env("BLENDER_PATH")).strip()
    if explicit:
        return explicit if Path(explicit).is_file() else None
    found = glob.glob(r"C:\Program Files\Blender Foundation\Blender*\blender.exe")
    if found:
        return sorted(found, key=_version_key)[-1]
    return shutil.which("blender")


_info: dict = {}


def info(refresh: bool = False) -> dict:
    """{"path", "version"} or {"path": None}; cached for the process."""
    if _info and not refresh:
        return _info
    _info.clear()
    path = find_blender()
    _info["path"] = path
    _info["version"] = ""
    if path:
        try:
            r = subprocess.run([path, "-b", "--factory-startup", "--version"], capture_output=True, text=True, timeout=60,
                               encoding="utf-8", errors="replace")
            m = re.search(r"Blender\s+([\d.]+)", r.stdout)
            _info["version"] = m.group(1) if m else ""
        except Exception as e:                           # noqa: BLE001
            _info["error"] = f"{type(e).__name__}: {e}"
    return _info


def available() -> bool:
    return bool(info().get("path"))


def wanted(brief: dict | None) -> bool:
    """3D is used only when Blender is present and the brief does not say "no 3D"."""
    return available() and str((brief or {}).get("three_d", "auto")).lower() not in ("off", "no", "none", "false")


# ================================================================== the generated bpy script
HEADER = r'''
import bpy, json, math, sys
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
A = json.load(open(sys.argv[sys.argv.index("--") + 1], encoding="utf-8"))
P = A["palette"]
scn = bpy.context.scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
engines = {i.identifier for i in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
scn.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
CYCLES = A.get("engine") == "cycles"                  # CPU fallback (Docker, when EEVEE cannot start): low samples, denoiser on
if CYCLES:
    scn.render.engine = "CYCLES"
    _c = scn.cycles
    for _k, _v in (("device", "CPU"), ("samples", 24), ("use_denoising", True), ("use_adaptive_sampling", True)):
        try:
            setattr(_c, _k, _v)
        except Exception:
            pass
def _set(obj, **kw):                                  # set what this Blender version has; ignore the rest
    for k, v in kw.items():
        try:
            setattr(obj, k, v)
        except Exception:
            pass


ev = scn.eevee
_set(ev, taa_render_samples=A["samples"], use_raytracing=False, use_volumetric_shadows=False, use_volumetric_lights=False,
     use_ssr=False, use_ssr_refraction=False, use_gtao=False, use_motion_blur=False, use_shadows=True,
     shadow_cube_size="512", shadow_cascade_size="1024", shadow_pool_size="128", shadow_resolution_scale=0.5,
     volumetric_tile_size="16", volumetric_samples=8, use_bloom=bool(A.get("bloom")))
_set(bpy.context.preferences.system, gl_texture_limit="CLAMP_1024")   # cap texture size on the GPU
_set(scn.render, use_simplify=True, simplify_subdivision_render=1)
scn.render.resolution_x, scn.render.resolution_y, scn.render.resolution_percentage = A["w"], A["h"], 100
scn.render.film_transparent = A["transparent"]
scn.render.use_persistent_data = False
scn.render.image_settings.file_format = "PNG"
scn.render.image_settings.color_mode = "RGBA"
scn.render.fps = A["fps"]
try:
    scn.view_settings.view_transform = "Standard"           # the palette's real colours (AgX/Filmic wash them out)
    scn.view_settings.look = "None"
except Exception:
    pass
scn.frame_start, scn.frame_end = 1, A["frames"]
scn.render.filepath = A["out"] + "/f_"
F = A["frames"]


def lin(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)


world = bpy.data.worlds.new("w")
scn.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (*lin(P["bg"]), 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.25


def mat(name, hexc, emit=0.0, alpha=1.0, rough=0.45, noise=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*lin(hexc), 1)
    b.inputs["Roughness"].default_value = rough
    if noise > 0:                                  # a subtle procedural surface variation (no image textures)
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = 6.0
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs[0].default_value = noise
        mix.inputs[6].default_value = (*lin(hexc), 1)
        nt.links.new(n.outputs["Fac"], mix.inputs[7])            # grey, not rainbow
        nt.links.new(mix.outputs[2], b.inputs["Base Color"])
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
        for attr, val in (("surface_render_method", "BLENDED"), ("blend_method", "BLEND")):
            try:
                setattr(m, attr, val)
            except Exception:
                pass
    if emit > 0:
        key = "Emission Color" if "Emission Color" in b.inputs else "Emission"
        b.inputs[key].default_value = (*lin(hexc), 1)
        b.inputs["Emission Strength"].default_value = emit
    return m


def box(name, size, loc, material, bevel=0.06):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = (size[0] / 2, size[1] / 2, size[2] / 2)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)   # real size: anchors are not scaled
    if bevel:
        md = o.modifiers.new("bevel", "BEVEL")
        md.width = bevel
        md.segments = 3
    o.data.materials.append(material)
    return o


def sphere(name, r, loc, material, seg=24):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=seg, ring_count=seg // 2)
    o = bpy.context.active_object
    o.name = name
    bpy.ops.object.shade_smooth()
    o.data.materials.append(material)
    return o


def tube(name, pts, radius, material):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = radius
    cu.bevel_resolution = 3
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(pts) - 1)
    for p, co in zip(sp.bezier_points, pts):
        p.co = co
        p.handle_left_type = p.handle_right_type = "AUTO"
    o = bpy.data.objects.new(name, cu)
    scn.collection.objects.link(o)
    o.data.materials.append(material)
    return o


def key(o, attr, frames_values):
    for f, v in frames_values:
        setattr(o, attr, v)
        o.keyframe_insert(data_path=attr, frame=f)


ANCHORS = {}
OWNER = {}


def anchor(name, loc, parent=None, of=None):
    """A named point for labels. With a parent, loc is in the parent's (real-size) space and follows it. `of` is the
    object whose screen bounds the anchor must stay inside (default: the parent)."""
    e = bpy.data.objects.new("anchor_" + name, None)
    e.location = loc
    scn.collection.objects.link(e)
    if parent is not None:
        e.parent = parent
    ANCHORS[name] = e
    OWNER[name] = of if of is not None else parent
    return e
'''

FOOTER = r'''
# lights: a soft area key and a rim light
for nm, loc, energy, col, size in (("key", (4, -5, 6), 900, "#FFFFFF", 6), ("rim", (-5, 6, 4), 700, P["rim"], 4)):
    ld = bpy.data.lights.new(nm, "AREA")
    ld.energy, ld.size, ld.color = energy, size, lin(col)
    lo = bpy.data.objects.new(nm, ld)
    lo.location = loc
    scn.collection.objects.link(lo)
    tc = lo.constraints.new("TRACK_TO")
    tgt = bpy.data.objects.new(nm + "_t", None)
    scn.collection.objects.link(tgt)
    tc.target = tgt
# camera: a slow orbit + dolly with ease-in-out (Bezier) keys, looking at the target
C = A["camera"]
target = bpy.data.objects.new("cam_target", None)
target.location = C.get("target", (0, 0, 0.6))
scn.collection.objects.link(target)
pivot = bpy.data.objects.new("cam_pivot", None)
pivot.location = target.location
scn.collection.objects.link(pivot)
cd = bpy.data.cameras.new("cam")
cd.lens = C.get("lens", 40)
cd.sensor_fit = "HORIZONTAL" if A["h"] > A["w"] else "AUTO"
cam = bpy.data.objects.new("cam", cd)
scn.collection.objects.link(cam)
cam.parent = pivot
dist, elev = C.get("distance", 9.0), math.radians(C.get("elevation", 24))
d0, d1 = dist, dist - C.get("dolly", 0.8)
key(cam, "location", [(1, (0, -d0 * math.cos(elev), d0 * math.sin(elev))), (F, (0, -d1 * math.cos(elev), d1 * math.sin(elev)))])
o0 = math.radians(C.get("orbit_from", -12)); o1 = o0 + math.radians(C.get("orbit", 24))
key(pivot, "rotation_euler", [(1, (0, 0, o0)), (F, (0, 0, o1))])
tc = cam.constraints.new("TRACK_TO")
tc.target = target
scn.camera = cam
if C.get("dof"):
    cd.dof.use_dof = True
    cd.dof.focus_object = target
    cd.dof.aperture_fstop = C.get("fstop", 4.0)
# anchors: the projected screen position of each named point, every frame (y down, 0..1)
out = {"frames": F, "anchors": {k: [] for k in ANCHORS}, "bounds": {k: [] for k in ANCHORS}, "progress": []}
for f in range(1, F + 1):
    scn.frame_set(f)
    deps = bpy.context.evaluated_depsgraph_get()            # evaluated: follow-path, parents and keys included
    ce = cam.evaluated_get(deps)
    for k, e in ANCHORS.items():
        fn = globals().get("POSITION", {}).get(k)
        wpos = fn(f) if fn else e.evaluated_get(deps).matrix_world.translation
        v = world_to_camera_view(scn, ce, wpos)
        out["anchors"][k].append([round(v.x, 4), round(1 - v.y, 4), round(v.z, 3)])
        ow = OWNER.get(k)
        if fn:                                               # bounds: the block's size around the computed point
            pts2 = [world_to_camera_view(scn, ce, wpos + Vector((dx, dy, dz))) for dx in (-0.3, 0.3) for dy in (-0.3, 0.3) for dz in (-0.3, 0.3)]
            xs, ys = [p.x for p in pts2], [1 - p.y for p in pts2]
            out["bounds"][k].append([round(min(xs), 4), round(min(ys), 4), round(max(xs), 4), round(max(ys), 4)])
        elif ow is not None:
            oe = ow.evaluated_get(deps)
            pts = [world_to_camera_view(scn, ce, oe.matrix_world @ Vector(c)) for c in oe.bound_box]
            xs, ys = [p.x for p in pts], [1 - p.y for p in pts]
            out["bounds"][k].append([round(min(xs), 4), round(min(ys), 4), round(max(xs), 4), round(max(ys), 4)])
    out["progress"].append(round(PROGRESS(f), 4) if "PROGRESS" in globals() else round((f - 1) / max(1, F - 1), 4))
json.dump(out, open(A["out"] + "/anchors.json", "w"))
bpy.ops.render.render(animation=True)
'''

BUILDERS = {
 "test": r'''
box("cube", (1.4, 1.4, 1.4), (0, 0, 0.7), mat("m", P["accent"]))
anchor("cube", (0, 0, 0), parent=bpy.data.objects["cube"])
''',
 "layers3d": r'''
RG = A["params"].get("rings")
if RG:                                                # cloud-keynote "control": translucent rings lock around a glowing core
    core = sphere("core", 0.9, (0, 0, 1.2), mat("core", P["accent"], emit=1.4), seg=32)
    sphere("core_in", 0.6, (0, 0, 1.2), mat("core_in", "#FFE2B0", emit=2.0), seg=24)
    key(core, "scale", [(1, (1, 1, 1)), (F // 2, (1.06, 1.06, 1.06)), (F, (1, 1, 1))])
    anchor("core", (0, 0, 0), parent=core)
    for i, r in enumerate(RG):
        bpy.ops.mesh.primitive_torus_add(major_radius=1.5 + 0.6 * i, minor_radius=0.08 + 0.015 * i, major_segments=96, minor_segments=16,
                                         location=(0, 0, 1.2))
        o = bpy.context.active_object
        o.name = "ring%d" % i
        o.data.materials.append(mat("ring%d" % i, r.get("color", P["glow"]), emit=r.get("emit", 1.6), alpha=0.55))
        f_lock = max(2, min(F - 2, int(r.get("lock_f", F * (0.25 + 0.2 * i)))))
        f0 = max(1, f_lock - 14)
        tilt = (math.radians(70 - 18 * i), math.radians(25 * (1 if i % 2 else -1)), 0)
        key(o, "scale", [(1, (0.001, 0.001, 0.001)), (f0, (1.8, 1.8, 1.8)), (f_lock, (1, 1, 1))])
        key(o, "rotation_euler", [(f0, (tilt[0] + 1.2, tilt[1] - 0.8, 0.0)), (f_lock, tilt), (F, (tilt[0], tilt[1], math.radians(30 + 10 * i)))])
        anchor("ring%d" % i, (1.5 + 0.6 * i, 0, 0), parent=o)
L = [] if RG else A["params"].get("layers", [{"name": "top"}, {"name": "middle", "glow": True}, {"name": "bottom"}])
n = len(L)
for i, l in enumerate(L):
    m = mat("slab%d" % i, l.get("color", P["glow"] if l.get("glow") else P["base"]), emit=1.0 if l.get("glow") else 0.0,
            alpha=0.82, noise=0.08)
    z_end = (n - 1 - i) * 1.15
    o = box("slab_" + l["name"], (5.2, 3.4, 0.22), (0, 0, z_end * 0.45), m, bevel=0.08)
    key(o, "location", [(1, (0, 0, z_end * 0.45)), (int(F * 0.45), (0, 0, z_end))])     # gentle separation
    anchor(l["name"], (2.4, -1.5, 0.0), parent=o)            # inside the slab's front-right corner
bottom = (0, 0, 0)
for j in range(0 if RG else A["params"].get("sink", 7)):   # tangled tool blocks sink into the bottom slab
    ang = j * 2.39996
    loc0 = (math.cos(ang) * 1.6, math.sin(ang) * 1.0, 2.6 + 0.35 * j)
    o = box("tool%d" % j, (0.36, 0.36, 0.36), loc0, mat("tool%d" % j, P["rim"], noise=0.1), bevel=0.04)
    o.rotation_euler = (ang, ang * 0.5, ang * 0.3)
    key(o, "location", [(int(F * 0.2) + j * 3, loc0), (int(F * 0.75) + j * 2, (loc0[0] * 0.7, loc0[1] * 0.7, -0.05))])
    key(o, "scale", [(int(F * 0.7) + j * 2, (1.0, 1.0, 1.0)), (int(F * 0.85) + j * 2, (0.0, 0.0, 0.0))])
''',
 "path3d": r'''
rng = [((i * 7919) % 101) / 101 for i in range(400)]
k = 0
for gx in range(-6, 7):                               # a low-poly landscape of blocks
    for gy in range(-3, 14):
        h = 0.15 + 0.9 * rng[k % 400] ** 2
        k += 1
        if abs(gx - math.sin(gy * 0.45) * 2.2) < 1.3:
            continue                                   # keep the road clear
        box("blk%d_%d" % (gx, gy), (0.9, 0.9, h), (gx, gy, h / 2), mat("blk%d" % (k % 6), P["base"], noise=0.15), bevel=0.03)
pts = [(math.sin(y * 0.45) * 2.2, y, 0.04) for y in range(-3, 14)]
road = tube("road", pts, 0.0, mat("road", P["glow"], emit=1.0))
road.data.extrude = 0.42
road.data.bevel_depth = 0.0
road.data.fill_mode = "FULL"
mover = box("mover", (0.6, 0.6, 0.6), pts[0], mat("mover", P["accent"], emit=0.6), bevel=0.08)
fp = mover.constraints.new("FOLLOW_PATH")
fp.target = road
fp.use_fixed_location = True
fp.use_curve_follow = True
mover.location = (0, 0, 0.36)
fp.offset_factor = 0.0
fp.keyframe_insert("offset_factor", frame=int(F * 0.1))
fp.offset_factor = 1.0
fp.keyframe_insert("offset_factor", frame=int(F * 0.92))


def PROGRESS(f):
    return fp.offset_factor


_seg = [(Vector(a), Vector(b)) for a, b in zip(pts, pts[1:])]
_len = [(b - a).length for a, b in _seg]
_tot = sum(_len)


def MOVER_AT(f):
    """Where the block is: the point at the animated progress along the road (by arc length), at the block's height.
    Follow-path positions are not reliably evaluated while stepping frames in a background script."""
    d = max(0.0, min(1.0, fp.offset_factor)) * _tot
    for (a, b), L in zip(_seg, _len):
        if d <= L or L == _len[-1]:
            return a.lerp(b, min(1.0, d / L if L else 0.0)) + Vector((0, 0, 0.36))
        d -= L
    return Vector(pts[-1]) + Vector((0, 0, 0.36))


POSITION = {"mover": MOVER_AT}


anchor("start", pts[3], of=road)                             # further along: the road's first points are out of frame
anchor("end", pts[-1], of=road)
anchor("mover", (0, 0, 0), parent=mover)
''',
 "stack3d": r'''
TW = A["params"].get("tower")
VA = A["params"].get("vault")
if VA:                                                # lock-noir "harvest now, decrypt later": a dark vault fills with packets
    fd, fq = int(VA.get("door_f", F * 0.45)), int(VA.get("qday_f", F * 0.85))
    dark = mat("vault", P["base"], rough=0.5, noise=0.05)
    box("floor", (4.4, 3.6, 0.16), (0, 0, -0.08), dark, bevel=0.02)
    back = box("back", (4.4, 0.2, 3.4), (0, 1.7, 1.7), dark, bevel=0.03)
    for sx in (-1, 1):
        box("wall%d" % sx, (0.2, 3.6, 3.4), (sx * 2.2, 0, 1.7), dark, bevel=0.03)
    box("roof", (4.4, 3.6, 0.2), (0, 0, 3.4), dark, bevel=0.03)
    shelf = mat("shelf", P["rim"], rough=0.45)
    for s in range(3):
        box("shelf%d" % s, (3.6, 0.9, 0.06), (0, 1.1, 0.6 + s * 0.95), shelf, bevel=0.01)
    pk = mat("packet", P["glow"], emit=2.2, rough=0.3)                       # amber encrypted packets
    n = int(VA.get("packets", 18))
    for i in range(n):
        sx, sz = -1.4 + (i % 6) * 0.56, 0.78 + (i // 6) * 0.95
        f_in = 2 + int((fd - 6) * i / max(1, n - 1))
        o = box("pk%d" % i, (0.36, 0.36, 0.3), (0.3, -7.0, 1.6), pk, bevel=0.04)
        key(o, "location", [(1, (0.3, -7.0, 1.6)), (f_in, (0.3, -7.0, 1.6)), (f_in + 14, (sx, 1.1, sz))])
    hinge = bpy.data.objects.new("hinge", None)                                # the door swings on its left hinge
    hinge.location = (-1.6, -1.85, 0)
    scn.collection.objects.link(hinge)
    door = box("door", (3.2, 0.3, 3.0), (1.6, 0, 1.55), mat("door", P["rim"], rough=0.3, noise=0.04), bevel=0.05)
    door.parent = hinge
    wheel = bpy.ops.mesh.primitive_torus_add(major_radius=0.55, minor_radius=0.07, location=(1.6, -0.2, 1.55), rotation=(math.radians(90), 0, 0))
    wh = bpy.context.active_object
    wh.data.materials.append(mat("wheel", P["accent"], rough=0.3))
    wh.parent = hinge
    key(hinge, "rotation_euler", [(1, (0, 0, math.radians(-100))), (max(2, fd - 10), (0, 0, math.radians(-100))),
                                  (fd, (0, 0, math.radians(2))), (fd + 4, (0, 0, 0)), (fq, (0, 0, 0)), (min(F, fq + 18), (0, 0, math.radians(-14)))])
    key(wh, "rotation_euler", [(fd, (math.radians(90), 0, 0)), (min(F, fd + 20), (math.radians(90), math.radians(180), 0))])
    red = bpy.data.lights.new("redlight", "POINT")                             # red light spills out when it cracks open
    red.color = lin(VA.get("red", "#E5604D"))
    rl = bpy.data.objects.new("redlight", red)
    rl.location = (0, 0.6, 1.6)
    scn.collection.objects.link(rl)
    red.energy = 0.0
    red.keyframe_insert("energy", frame=max(1, fq - 1))
    red.energy = float(VA.get("red_energy", 1600.0))
    red.keyframe_insert("energy", frame=min(F, fq + 18))
    anchor("door", (0, -0.3, 0), parent=door)
    anchor("vault", (0, -1.7, 0), parent=back)
elif TW:                                               # a tall tower of thin code slabs (params.tower = {"slabs": n})
    n = int(TW.get("slabs", 160))
    th, gap = 0.04, 0.058
    mA = mat("slabA", P["base"], noise=0.05)
    mB = mat("slabB", P["glow"], emit=1.6)
    end = int(F * float(TW.get("built", 0.7)))
    base = box("base", (3.6, 2.4, 0.16), (0, 0, -0.08), mat("base", P["rim"], rough=0.4), bevel=0.02)
    for i in range(n):
        z = i * gap + th / 2
        w = 2.7 - 0.3 * ((i * 37) % 11) / 11          # slightly ragged edges: thousands of files, not one block
        o = box("slab%d" % i, (w, 1.7, th), (0, 0, z), mB if i % 9 == 0 else mA, bevel=0.0)
        f0 = 1 if i < n * 0.2 else 1 + int(end * ((i - n * 0.2) / (n * 0.8)) ** 1.15)   # a stub is already standing at frame 1
        if f0 > 1:
            key(o, "location", [(1, (0, 0, z + 60)), (f0 - 5, (0, 0, z + 60)), (f0, (0, 0, z + 4)), (f0 + 5, (0, 0, z))])   # waits far out of shot
    anchor("base", (0, -0.85, 0.0), of=base)
    anchor("top", (0, -0.85, 0.0), parent=o)                 # rides the last slab down to the top of the tower
else:
  cards = A["params"].get("cards", ["a", "b", "c", "d", "e"])
  for i, nm in enumerate(cards):
      z = 0.18 + i * 0.32
      o = box("card%d" % i, (3.2, 2.0, 0.22), (0, 0, z + 6), mat("card%d" % i, P["glow"] if i == len(cards) - 1 else P["base"], noise=0.06), bevel=0.06)
      if i == 0:                                       # the first card is already resting: frame 1 is never empty
          o.location = (0, 0, z)
      else:
          f0 = 1 + int(i * F * 0.12)
          key(o, "location", [(f0, (0, 0, z + 6)), (f0 + 14, (0, 0, z - 0.05)), (f0 + 18, (0, 0, z + 0.06)), (f0 + 21, (0, 0, z))])
      anchor(nm, (1.4, -0.85, 0), parent=o)
''',
 "network3d": r'''
nodes = A["params"].get("nodes", [{"name": "hub", "pos": [0, 0, 1]}, {"name": "a", "pos": [-2.5, 1, 0.6]},
                                  {"name": "b", "pos": [2.5, 1, 0.6]}, {"name": "c", "pos": [0, -2.2, 0.6]}])
links = A["params"].get("links", [["hub", "a"], ["hub", "b"], ["hub", "c"]])
pos = {}
for i, nd in enumerate(nodes):
    p = tuple(nd["pos"])
    pos[nd["name"]] = p
    nobj = sphere("node_" + nd["name"], 0.45 if i == 0 else 0.34, p, mat("node%d" % i, P["accent"] if i == 0 else P["base"], emit=0.8 if i == 0 else 0.0))
    anchor(nd["name"], (0, 0, 0), parent=nobj)
for j, (a, b) in enumerate(links):
    pa, pb = Vector(pos[a]), Vector(pos[b])
    mid = (pa + pb) / 2 + Vector((0, 0, 0.5))
    t = tube("link%d" % j, [tuple(pa), tuple(mid), tuple(pb)], 0.05, mat("link%d" % j, P["rim"], emit=0.5))
    for q in range(2 if not A["params"].get("leaves") else 1):   # pulses travelling along the link
        s = sphere("pulse%d_%d" % (j, q), 0.11, tuple(pa), mat("pulse", P["glow"], emit=4.0), seg=12)
        c = s.constraints.new("FOLLOW_PATH")
        c.target = t
        c.use_fixed_location = True
        s.location = (0, 0, 0)
        for f in range(1 + q * 20, F + 1, 40):
            c.offset_factor = 0.0
            c.keyframe_insert("offset_factor", frame=f)
            c.offset_factor = 1.0
            c.keyframe_insert("offset_factor", frame=min(F, f + 36))
nleaf = A["params"].get("leaves", 0)
hub = nodes[0]["name"]
for nd in nodes[1:]:                                   # players around each edge: short local hops
    p = Vector(pos[nd["name"]])
    out = (p - Vector(pos[hub])).normalized()
    for k in range(nleaf):
        ang = (k - (nleaf - 1) / 2) * 0.5
        d = Vector((out.x * math.cos(ang) - out.y * math.sin(ang), out.x * math.sin(ang) + out.y * math.cos(ang), 0))
        lp = p + d * 1.3 + Vector((0, 0, -0.4))
        sphere("leaf_%s_%d" % (nd["name"], k), 0.12, tuple(lp), mat("leaf", P["rim"], emit=0.6), seg=10)
        t2 = tube("hop_%s_%d" % (nd["name"], k), [tuple(p), tuple((p + lp) / 2 + Vector((0, 0, 0.15))), tuple(lp)], 0.02, mat("hop", P["rim"], emit=0.4))
        s = sphere("hp_%s_%d" % (nd["name"], k), 0.07, tuple(p), mat("pulse", P["glow"], emit=3.0), seg=8)
        c = s.constraints.new("FOLLOW_PATH")
        c.target = t2
        c.use_fixed_location = True
        s.location = (0, 0, 0)
        for f in range(int(F * 0.35) + k * 3, F + 1, 24):
            c.offset_factor = 0.0
            c.keyframe_insert("offset_factor", frame=f)
            c.offset_factor = 1.0
            c.keyframe_insert("offset_factor", frame=min(F, f + 20))
''',
 "device3d": r'''
kind = A["params"].get("device", "phone")
if kind == "phone":
    body = box("phone", (1.6, 0.16, 3.2), (0, 0, 1.6), mat("body", P["base"], rough=0.3), bevel=0.18)
    box("screen", (1.42, 0.02, 2.95), (0, -0.09, 1.6), mat("screen", P["accent"], emit=0.6), bevel=0.05)
    anchor("device", (0, 0, 0), parent=body)
elif kind == "laptop":
    box("base", (3.6, 2.4, 0.14), (0, 0, 0.07), mat("base", P["base"], rough=0.3), bevel=0.06)
    lid = bpy.data.objects.new("hinge", None)
    lid.location = (0, 1.2, 0.14)
    scn.collection.objects.link(lid)
    scr = box("lid", (3.6, 0.1, 2.3), (0, 0, 1.15), mat("lid", P["base"], rough=0.3), bevel=0.06)
    scr.parent = lid
    face = box("screen", (3.3, 0.02, 2.05), (0, -0.06, 1.15), mat("screen", P["accent"], emit=0.6), bevel=0.02)
    face.parent = lid
    key(lid, "rotation_euler", [(1, (math.radians(-95), 0, 0)), (int(F * 0.5), (math.radians(-8), 0, 0))])
    anchor("device", (0, 0, 0), parent=scr)
elif kind == "padlock":                              # lock-noir hybrid lock: two keys slot in, the shackle clicks shut
    PL = A["params"].get("padlock", {})
    fs, fp = int(PL.get("slot_f", F * 0.5)), int(PL.get("pry_f", F * 0.8))
    turn = bpy.data.objects.new("turn", None)
    turn.location = (0, 0, 1.5)
    scn.collection.objects.link(turn)
    key(turn, "rotation_euler", [(1, (0, 0, math.radians(-55))), (int(F * 0.35), (0, 0, math.radians(-8))), (F, (0, 0, math.radians(6)))])
    body = box("body", (2.6, 0.9, 2.1), (0, 0, 0), mat("body", P["base"], rough=0.25, noise=0.03), bevel=0.22)
    body.parent = turn
    bpy.ops.mesh.primitive_torus_add(major_radius=0.85, minor_radius=0.16, major_segments=64, minor_segments=16,
                                     location=(0, 0, 1.05), rotation=(math.radians(90), 0, 0))
    sh = bpy.context.active_object
    sh.data.materials.append(mat("shackle", P["rim"], rough=0.2))
    cut = box("shcut", (2.4, 1.2, 1.1), (0, 0, 0.5), mat("cut", P["bg"]), bevel=0.0)   # hides the lower half of the ring
    cut.hide_render = True
    bo = sh.modifiers.new("half", "BOOLEAN"); bo.operation = "DIFFERENCE"; bo.object = cut
    sh.parent = turn
    if PL.get("keys", True):
        key(sh, "location", [(1, (0, 0, 1.55)), (fs, (0, 0, 1.55)), (fs + 6, (0, 0, 1.0)), (fs + 9, (0, 0, 1.05))])
    else:                                                  # S2: the lock is closed throughout
        sh.location = (0, 0, 1.05)
    XR = PL.get("xray_f")                                # S2: the same lock turns x-ray and shows the key-exchange gear
    if XR:
        XR = int(XR)
        bm = body.data.materials[0]
        bm.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 1.0
        for attr, val in (("surface_render_method", "BLENDED"), ("blend_method", "BLEND")):
            try:
                setattr(bm, attr, val)
            except Exception:
                pass
        al = bm.node_tree.nodes["Principled BSDF"].inputs["Alpha"]
        al.default_value = 1.0; al.keyframe_insert("default_value", frame=max(1, XR - 1))
        al.default_value = 0.22; al.keyframe_insert("default_value", frame=min(F, XR + 14))
        gm = mat("gear", P["glow"], emit=2.4, rough=0.3)
        g = bpy.data.objects.new("gear", None)
        g.location = (0, 0, 0)
        scn.collection.objects.link(g)
        g.parent = turn
        bpy.ops.mesh.primitive_cylinder_add(radius=0.42, depth=0.16, vertices=48, location=(0, 0, 0), rotation=(math.radians(90), 0, 0))
        hub = bpy.context.active_object; hub.data.materials.append(gm); hub.parent = g
        for i in range(10):
            a = i * 2 * math.pi / 10
            tth = box("tooth%d" % i, (0.16, 0.16, 0.2), (math.cos(a) * 0.5, 0, math.sin(a) * 0.5), gm, bevel=0.02)
            tth.rotation_euler = (0, -a, 0)
            tth.parent = g
        g.scale = (0.01, 0.01, 0.01)
        key(g, "scale", [(max(1, XR - 1), (0.01, 0.01, 0.01)), (min(F, XR + 10), (1, 1, 1))])
        g.rotation_euler = (0, 0, 0)
        g.keyframe_insert("rotation_euler", frame=XR)
        g.rotation_euler = (0, math.radians(-200 * max(1, F - XR) / 30), 0)
        g.keyframe_insert("rotation_euler", frame=F)
        act = g.animation_data.action if g.animation_data else None
        curves = list(getattr(act, "fcurves", []) or []) if act else []
        try:                                               # Blender 4.4+/5.x: layered actions keep curves in channel bags
            for lay in act.layers:
                for st in lay.strips:
                    for cb in st.channelbags:
                        curves += list(cb.fcurves)
        except Exception:
            pass
        for fc in curves:
            if fc.data_path == "rotation_euler":
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"
        anchor("gear", (0, 0, 0), parent=hub)
    for side, colr, nm in (((-1, P["glow"], "classical"), (1, P["accent"], "pq")) if PL.get("keys", True) else ()):
        k = box("key_" + nm, (1.3, 0.12, 0.2), (side * 5.5, -0.5, 0.1), mat("key_" + nm, colr, emit=1.4, rough=0.3), bevel=0.04)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.3, minor_radius=0.08, location=(side * 0.85, 0, 0), rotation=(math.radians(90), 0, 0))
        bow = bpy.context.active_object
        bow.data.materials.append(k.data.materials[0])
        bow.parent = k
        k.parent = turn
        f0 = max(2, fs - 24 + (0 if side < 0 else 6))
        key(k, "location", [(1, (side * 5.5, -0.5, 0.1 - 0.35 * side)), (f0, (side * 5.5, -0.5, 0.1 - 0.35 * side)),
                            (fs - 2, (side * 1.6, -0.5, 0.1 - 0.35 * side))])
        anchor("key_" + nm, (0, 0, 0), parent=k)
        if side < 0:                                        # the classical key flickers when the attack pries
            m = k.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
            for j, ff in enumerate(range(fp, F, 4)):
                m.default_value = 0.2 if j % 2 == 0 else 1.4
                m.keyframe_insert("default_value", frame=ff)
    anchor("lock", (0, -0.5, 0), parent=body)
    if PL.get("keys", True):                              # the teal pulse and the prying ghost (S6 only)
        ring = bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.04, location=(0, -0.6, 0), rotation=(math.radians(90), 0, 0))
        pr = bpy.context.active_object
        pr.data.materials.append(mat("pulse", P["accent"], emit=4.0, alpha=0.7))
        pr.parent = turn
        key(pr, "scale", [(1, (0.01, 0.01, 0.01)), (fs + 6, (0.01, 0.01, 0.01)), (fs + 8, (1, 1, 1)), (min(F, fs + 26), (3.2, 3.2, 3.2))])
        key(pr, "location", [(min(F, fs + 26), (0, -0.6, 0)), (min(F, fs + 27), (0, -0.6, -40))])
        ghost = box("ghost", (0.9, 0.12, 0.9), (-3.2, -1.2, 2.0), mat("ghost", P.get("red", "#E5604D"), emit=1.2, alpha=0.4), bevel=0.05)
        key(ghost, "location", [(1, (-6.5, -1.2, 2.4)), (fp - 8, (-6.5, -1.2, 2.4)), (fp, (-2.0, -1.0, 1.4)), (F, (-1.7, -1.0, 1.3))])
        anchor("ghost", (0, 0, 0), parent=ghost)
elif A["params"].get("chips"):                       # cloud-keynote "compute": chip slabs slide into an open rack
    CH = A["params"]["chips"]
    rack = box("rack", (2.4, 1.6, 0.12), (0, 0, 0.06), mat("rack", P["base"], rough=0.35), bevel=0.04)
    for side in (-1, 1):
        box("post%d" % side, (0.12, 1.6, 3.4), (side * 1.2, 0, 1.76), mat("post", P["base"], rough=0.35), bevel=0.03)
    box("top", (2.4, 1.6, 0.12), (0, 0, 3.46), mat("rack", P["base"], rough=0.35), bevel=0.04)
    for i, ch in enumerate(CH):
        z = 2.8 - i * 1.0
        f_in = max(2, min(F - 2, int(ch.get("in_f", F * (0.2 + 0.15 * i)))))
        o = box("chip%d" % i, (2.1, 1.4, 0.34), (0, -4.5, z), mat("chip%d" % i, P["rim"] if i % 2 else P["glow"], emit=0.5, rough=0.3), bevel=0.05)
        for d in range(6):
            sphere("led%d_%d" % (i, d), 0.04, (-0.8 + d * 0.32, -0.72, 0.0), mat("led", P["accent"], emit=6.0), seg=8).parent = o
        key(o, "location", [(1, (0, -4.5, z)), (max(1, f_in - 12), (0, -4.5, z)), (f_in, (0, 0, z))])
        anchor("chip%d" % i, (1.05, -0.7, 0.0), parent=o)
    anchor("device", (0, 0, 1.8), parent=rack)
else:
    rack = box("rack", (1.6, 1.4, 3.6), (0, 0, 1.8), mat("rack", P["base"], rough=0.35), bevel=0.05)
    for u in range(8):
        box("unit%d" % u, (1.4, 0.04, 0.32), (0, -0.72, 0.4 + u * 0.4), mat("unit", P["rim"], rough=0.5), bevel=0.02)
        sphere("led%d" % u, 0.035, (0.55, -0.75, 0.4 + u * 0.4), mat("led", P["glow"], emit=5.0), seg=8)
    anchor("device", (0, 0, 0), parent=rack)
''',
 "globe3d": r'''
M = A["params"].get("midnight")
tex = A["params"].get("texture")
if not M:                                             # a plain turning globe with the day texture
    g = sphere("globe", 2.0, (0, 0, 1.2), mat("globe", P["base"]), seg=64)
    if tex:
        nt = g.data.materials[0].node_tree
        im = nt.nodes.new("ShaderNodeTexImage")
        im.image = bpy.data.images.load(tex)
        nt.links.new(im.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    key(g, "rotation_euler", [(1, (0, 0, 0)), (F, (0, 0, math.radians(A["params"].get("spin", 40))))])
    anchor("globe", (0, 0, 0), parent=g)
else:
    # Rolling midnight. Local midnight is fixed relative to the Sun, so the midnight meridian is fixed (in the "tilt"
    # frame) and the Earth turns eastward under it at a steady speed. The Earth is self-lit (emission only, so no
    # scene light can tint it): the day texture under a warm sun on one side, the night-lights texture on the other,
    # mixed by the angle to a fixed sun direction. The midnight line, its wash, the atmosphere and every label are
    # drawn in skia from the anchors below (sharp, and the land under the wash stays visible).
    _set(bpy.context.preferences.system, gl_texture_limit="CLAMP_2048")
    R = 2.0
    LINE = math.radians(M.get("line_angle", -125.0))  # world angle of the midnight meridian (-90 faces the camera)
    tilt = bpy.data.objects.new("tilt", None)           # the camera's tilt-down: the Earth's axis leans toward it
    tilt.location = (0, 0, 1.2)
    scn.collection.objects.link(tilt)
    key(tilt, "rotation_euler", [(1, (0, 0, 0)), (F, (math.radians(M.get("tilt", 9.0)), 0, 0))])   # Bezier: ease-in-out
    m = bpy.data.materials.new("earth")
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    uv = nt.nodes.new("ShaderNodeTexCoord")
    day = nt.nodes.new("ShaderNodeTexImage")
    day.image = bpy.data.images.load(tex)
    night = nt.nodes.new("ShaderNodeTexImage")
    night.image = bpy.data.images.load(M["night_texture"])
    for im in (day, night):
        nt.links.new(uv.outputs["UV"], im.inputs["Vector"])
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    # The sun is opposite the midnight meridian; "sun_offset" turns it toward the camera a little so the warm dawn side
    # shows on screen (the line itself stays in deep night).
    SUN = LINE + math.pi - math.radians(M.get("sun_offset", 0.0))
    sun = nt.nodes.new("ShaderNodeCombineXYZ")
    sun.inputs[0].default_value = math.cos(SUN)
    sun.inputs[1].default_value = math.sin(SUN)
    sun.inputs[2].default_value = 0.0
    dot = nt.nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    nt.links.new(geo.outputs["Normal"], dot.inputs[0])
    nt.links.new(sun.outputs[0], dot.inputs[1])
    tw = nt.nodes.new("ShaderNodeMapRange")              # a soft terminator
    tw.interpolation_type = "SMOOTHSTEP"
    tw.inputs["From Min"].default_value = -0.10
    tw.inputs["From Max"].default_value = 0.22
    nt.links.new(dot.outputs["Value"], tw.inputs["Value"])


    def rgba_mix(blend, a_socket, b_color):
        n = nt.nodes.new("ShaderNodeMix")
        n.data_type = "RGBA"
        n.blend_type = blend
        n.inputs[0].default_value = 1.0
        nt.links.new(a_socket, n.inputs[6])
        n.inputs[7].default_value = (*b_color, 1)
        return n


    warm = rgba_mix("MULTIPLY", day.outputs["Color"], lin(M.get("sun", "#FFE2BE")))
    lights = rgba_mix("MULTIPLY", night.outputs["Color"], tuple(c * M.get("lights", 2.2) for c in lin("#FFC98A")))
    dark = rgba_mix("ADD", lights.outputs[2], tuple(c * M.get("night_base", 0.2) for c in lin(P["base"])))   # night oceans: deep navy
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    nt.links.new(tw.outputs["Result"], mx.inputs[0])
    nt.links.new(dark.outputs[2], mx.inputs[6])
    nt.links.new(warm.outputs[2], mx.inputs[7])
    nt.links.new(mx.outputs[2], em.inputs["Color"])
    em.inputs["Strength"].default_value = 1.0
    bpy.ops.mesh.primitive_uv_sphere_add(radius=R, location=(0, 0, 0), segments=128, ring_count=64)
    g = bpy.context.active_object
    g.name = "globe"
    bpy.ops.object.shade_smooth()
    g.data.materials.append(m)
    g.parent = tilt
    # Texture longitude L sits at object angle L (UV sphere: u = (angle + 180) / 360). It is under the line when
    # L + rotation = LINE, so the rotation starts at LINE - start_lon and turns eastward (+z) by `turn` degrees.
    r0 = LINE - math.radians(M.get("start_lon", 176.5))
    TURN = math.radians(M.get("turn", 300.0))
    key(g, "rotation_euler", [(1, (0, 0, r0)), (F, (0, 0, r0 + TURN))])
    act = g.animation_data.action
    curves = list(getattr(act, "fcurves", []) or [])
    try:                                                   # Blender 4.4+: layered actions keep the curves in channel bags
        for lay in act.layers:
            for st in lay.strips:
                for cb in st.channelbags:
                    curves += list(cb.fcurves)
    except Exception:
        pass
    for fc in curves:
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"                    # a steady speed
    anchor("globe", (0, 0, 0), parent=tilt, of=g)


    def onglobe(lon, lat, r=R):
        lo, la = math.radians(lon), math.radians(lat)
        return (r * math.cos(la) * math.cos(lo), r * math.cos(la) * math.sin(lo), r * math.sin(la))


    for nm, lon, lat in M.get("cities", []):            # these follow the turning Earth
        anchor("city_" + nm, onglobe(lon, lat), parent=g)
    for nm, lon, lat in M.get("regions", []):
        anchor("region_" + nm, onglobe(lon, lat), parent=g)
    for i, lat in enumerate(range(-84, 85, 6)):         # the midnight meridian: fixed, leans with the tilt
        anchor("line_%02d" % i, onglobe(math.degrees(LINE), lat, R * 1.004), parent=tilt)
    NSIL = 48


    def silhouette(i):                                  # the sphere's outline as the camera sees it this frame
        def fn(f):
            C = ce.matrix_world.translation
            O = Vector((0, 0, 1.2))
            u = O - C
            d = u.length
            u.normalize()
            e1 = u.cross(Vector((0, 0, 1))).normalized()
            e2 = e1.cross(u)
            q = O - u * (R * R / d)
            rr = R * math.sqrt(max(0.0, 1 - (R / d) ** 2))
            a = 2 * math.pi * i / NSIL
            return q + rr * (math.cos(a) * e1 + math.sin(a) * e2)
        return fn


    POSITION = {}
    for i in range(NSIL):
        anchor("sil_%02d" % i, (0, 0, 0), of=g)       # computed per frame (POSITION), on the globe's outline
        POSITION["sil_%02d" % i] = silhouette(i)


    def PROGRESS(f):
        return (g.rotation_euler.z - r0) / TURN         # the evaluated rotation: 0 at the start, 1 after `turn`
''',
}


BUILDERS["vmstack3d"] = r"""
# paper-explainer P1: container stack (left, x<0) vs VM stack (right, x>0); slabs are paper-white with ink-dark edges.
PA = A["params"]
fd, fg = int(PA.get("dissolve_f", F * 0.55)), int(PA.get("glow_f", F * 0.6))
paperm = mat("paper", P["base"], rough=0.6, noise=0.04)
inkm = mat("ink", P["text"], rough=0.5)
red, blue = mat("red", P["accent"], rough=0.45), mat("blue", P["rim"], rough=0.45)


def slab(name, size, loc, m, f_in):
    o = box(name, size, (loc[0], loc[1], loc[2] + 3.0), m, bevel=0.05)
    edge = box(name + "_edge", (size[0] + 0.04, size[1] + 0.04, 0.05), (loc[0], loc[1], loc[2] + 3.0 - size[2] / 2), inkm, bevel=0.0)
    edge.parent = o
    edge.location = (0, 0, -size[2] / 2)
    key(o, "location", [(1, (loc[0], loc[1], loc[2] + 3.0)), (max(1, f_in), (loc[0], loc[1], loc[2] + 3.0)),
                        (f_in + 10, (loc[0], loc[1], loc[2] - 0.04)), (f_in + 14, loc)])
    if f_in <= 1:
        o.location = loc
        for fc in (o.animation_data.action.fcurves if o.animation_data and hasattr(o.animation_data.action, "fcurves") else []):
            pass
    return o


# both stacks are already built at frame 1 (the intro showed them); the camera orbits while the story plays
for i, (lab, z) in enumerate((("hw", 0.16), ("os", 0.56), ("rt", 0.96))):
    m = paperm
    if lab == "os":
        m = mat("kernel", P["base"], rough=0.5)
        b = m.node_tree.nodes.get("Principled BSDF")
        ek = "Emission Color" if "Emission Color" in b.inputs else "Emission"
        b.inputs[ek].default_value = (*lin(P["glow"]), 1)
        b.inputs["Emission Strength"].default_value = 0.0
        b.inputs["Emission Strength"].keyframe_insert("default_value", frame=max(1, fg - 6))
        b.inputs["Emission Strength"].default_value = 2.2
        b.inputs["Emission Strength"].keyframe_insert("default_value", frame=fg + 8)
    o = box("ct_" + lab, (3.2, 2.2, 0.34), (-2.05, 0, z), m, bevel=0.05)
    box("ct_" + lab + "_e", (3.24, 2.24, 0.05), (-2.05, 0, z - 0.17), inkm, bevel=0.0)
    anchor("ct_" + lab, (0, -1.1, 0), parent=o)                # every layer is labelled in skia
    if lab == "os":
        anchor("kernel", (0, -1.1, 0), parent=o)
for j in range(3):
    o = box("ct_app%d" % j, (0.82, 0.82, 0.82), (-2.05 + (j - 1) * 1.04, 0, 1.6), red, bevel=0.08)
    key(o, "location", [(1, (-2.05 + (j - 1) * 1.04, 0, 1.6)), (F, (-2.05 + (j - 1) * 1.04, 0, 1.6 + 0.08 * math.sin(j)))])
    if j == 1:
        anchor("ct_apps", (0, -0.4, 0.5), parent=o)
for i, (lab, z) in enumerate((("hw", 0.16), ("hv", 0.56))):
    o = box("vm_" + lab, (3.2, 2.2, 0.34), (2.05, 0, z), paperm, bevel=0.05)
    box("vm_" + lab + "_e", (3.24, 2.24, 0.05), (2.05, 0, z - 0.17), inkm, bevel=0.0)
    anchor("vm_" + lab, (0, -1.1, 0), parent=o)
    if lab == "hv":
        anchor("hyper", (0, -1.1, 0), parent=o)
for j in range(3):
    x = 2.05 + (j - 1) * 1.04
    gm = mat("guest%d" % j, "#DCE7FD", rough=0.5, alpha=0.999)
    b = gm.node_tree.nodes.get("Principled BSDF")
    b.inputs["Alpha"].default_value = 1.0
    b.inputs["Alpha"].keyframe_insert("default_value", frame=fd)
    b.inputs["Alpha"].default_value = 0.0
    b.inputs["Alpha"].keyframe_insert("default_value", frame=fd + 16)
    g = box("vm_os%d" % j, (0.92, 2.0, 0.5), (x, 0, 1.0), gm, bevel=0.04)
    key(g, "scale", [(fd, (1, 1, 1)), (fd + 16, (0.85, 0.85, 0.2))])
    if j == 1:
        anchor("vm_os", (0, -1.0, 0), parent=g)
    box("vm_app%d" % j, (0.74, 0.74, 0.74), (x, 0, 1.66), blue, bevel=0.08)
"""

BUILDERS["cluster3d"] = r"""
# paper-explainer P2: one machine with containers popping in; a pull-back reveals a 5-node cluster; pods are scheduled,
# scaled 3 -> 5, and one node fails: its pod arcs to another node.
PA = A["params"]
pops = PA.get("pop_f", [int(F * 0.05), int(F * 0.1), int(F * 0.15)])
fpull, fs, fsc, ff = int(PA.get("pull_f", F * 0.25)), int(PA.get("sched_f", F * 0.55)), int(PA.get("scale_f", F * 0.65)), int(PA.get("fail_f", F * 0.75))
root = bpy.data.objects.new("root", None)
scn.collection.objects.link(root)
key(root, "scale", [(1, (1.5, 1.5, 1.5)), (fpull, (1.5, 1.5, 1.5)), (fpull + 30, (1, 1, 1))])     # the pull-back
paperm = mat("paper", P["base"], rough=0.6, noise=0.04)
inkm = mat("ink", P["text"], rough=0.5)
red, blue = mat("red", P["accent"], rough=0.45), mat("blue", P["rim"], rough=0.45)
NODES = [(0, 0), (-2.4, 1.7), (2.4, 1.7), (-2.4, -1.7), (2.4, -1.7)]
nodes = []
for i, (x, y) in enumerate(NODES):
    m = paperm
    if i == 3:                                          # the node that fails turns red
        m = mat("failnode", P["base"], rough=0.6)
        b = m.node_tree.nodes.get("Principled BSDF")
        b.inputs["Base Color"].keyframe_insert("default_value", frame=ff)
        b.inputs["Base Color"].default_value = (*lin(P["accent"]), 1)
        b.inputs["Base Color"].keyframe_insert("default_value", frame=ff + 6)
    n = box("node%d" % i, (1.9, 1.4, 0.36), (x, y, 0.18), m, bevel=0.06)
    e = box("node%d_e" % i, (1.94, 1.44, 0.05), (x, y, 0.0), inkm, bevel=0.0)
    n.parent = root
    e.parent = root
    if i > 0:                                           # the other nodes appear with the pull-back
        f0 = fpull + 8 + 5 * i
        key(n, "scale", [(1, (0.001, 0.001, 0.001)), (f0, (0.001, 0.001, 0.001)), (f0 + 10, (1.08, 1.08, 1.08)), (f0 + 14, (1, 1, 1))])
        key(e, "scale", [(1, (0.001, 0.001, 0.001)), (f0, (0.001, 0.001, 0.001)), (f0 + 10, (1, 1, 1))])
    nodes.append(n)
anchor("machine", (0, -0.7, 0.3), parent=nodes[0])
anchor("cluster", (0, -1.2, 1.4), parent=root)
anchor("counter", (0, 2.4, 1.6), parent=root)
anchor("fail", (0, -0.7, 0.3), parent=nodes[3])
# containers on the one machine (Docker builds and runs)
for j, f0 in enumerate(pops[:3]):
    o = box("ctr%d" % j, (0.42, 0.42, 0.42), ((j - 1) * 0.55, 0, 0.6), red, bevel=0.05)
    o.parent = root
    key(o, "scale", [(1, (0.001, 0.001, 0.001)), (max(1, f0), (0.001, 0.001, 0.001)), (f0 + 6, (1.25, 1.25, 1.25)), (f0 + 10, (1, 1, 1))])
    key(o, "location", [(fpull, ((j - 1) * 0.55, 0, 0.6)), (fpull + 20, ((j - 1) * 0.55, -0.3, 0.6))])
# pods scheduled onto nodes 1..4 (3 at first, 2 more when scaling)
PODS = [(1, fs), (2, fs + 5), (3, fs + 10), (4, fsc + 4), (0, fsc + 10)]
for k, (ni, f0) in enumerate(PODS):
    x, y = NODES[ni]
    xo = 0.45 if ni == 0 else 0.0
    p = box("pod%d" % k, (0.5, 0.5, 0.5), (x + xo, y, 2.4), blue, bevel=0.06)
    p.parent = root
    key(p, "scale", [(1, (0.001, 0.001, 0.001)), (max(1, f0 - 1), (0.001, 0.001, 0.001)), (f0 + 3, (1, 1, 1))])   # hidden until scheduled
    keys = [(1, (x + xo, y, 2.4)), (f0, (x + xo, y, 2.4)), (f0 + 10, (x + xo, y, 0.58)), (f0 + 13, (x + xo, y, 0.66)), (f0 + 15, (x + xo, y, 0.62))]
    if ni == 3:                                         # rescheduled: an arc to node 1 when node 3 fails
        tx, ty = NODES[1]
        mid = ((x + tx) / 2, (y + ty) / 2, 2.6)
        keys += [(ff + 8, (x, y, 0.62)), (ff + 20, mid), (ff + 32, (tx + 0.55, ty, 0.62))]
    key(p, "location", keys)
"""


def palette_for(spec: dict, tpl=None) -> dict:
    """Hex colours for the scene: the spec's own, else the active template's."""
    if tpl is None:
        from . import design
        tpl = design.active()
    T = tpl.T
    base = {"bg": T["bg0"], "base": T.get("panel", T["bg1"]), "accent": tpl.conn.get("active", T["accent"]),
            "glow": T.get("amber", T["accent"]), "rim": T.get("text2", "#8899AA"), "text": T["text"]}
    base.update(spec.get("palette") or {})
    return base


def render_size(w: int, h: int) -> tuple[int, int]:
    """The 3D layer's size for an output of w x h: scaled down so the long side is at most MAX_3D_SIDE."""
    k = min(1.0, MAX_3D_SIDE / max(w, h))
    return int(round(w * k / 2) * 2), int(round(h * k / 2) * 2)


def frames_for(spec: dict, fps: int = 30) -> int:
    return int(spec.get("frames") or max(30, round(float(spec.get("seconds", 3.0)) * fps)))


def script_for(spec: dict) -> str:
    shot = spec.get("shot", "test")
    if shot not in BUILDERS:
        raise ValueError(f"Unknown 3D shot type: {shot}")
    return HEADER + BUILDERS[shot] + FOOTER


def render_args(spec: dict, w: int, h: int, out: Path, fps: int = 30) -> dict:
    cam = {"orbit": 20, "dolly": 0.8, "distance": 9.0, "elevation": 24}
    cam.update(CAMERA_DEFAULTS.get(spec.get("shot"), {}))
    cam.update(spec.get("camera") or {})
    return {"palette": palette_for(spec), "samples": SAMPLES, "w": int(w), "h": int(h), "fps": fps, "bloom": bool(spec.get("bloom")),
            "frames": frames_for(spec, fps), "transparent": bool(spec.get("transparent", True)), "camera": cam,
            "params": spec.get("params") or {}, "out": str(out).replace("\\", "/")}


def shot_hash(spec: dict, w: int, h: int, fps: int = 30) -> str:
    keep = {k: spec.get(k) for k in ("shot", "params", "camera", "frames", "seconds", "transparent")}
    if isinstance(keep["params"], dict) and ("paper" in keep["params"] or "place" in keep["params"]):
        # overlay-only (skia labels, where the layer is placed): changing them must not re-render the 3D frames
        keep["params"] = {k: v for k, v in keep["params"].items() if k not in ("paper", "place")}
    keep["palette"] = palette_for(spec)
    code = hashlib.sha256((HEADER + BUILDERS.get(spec.get("shot", "test"), "") + FOOTER).encode()).hexdigest()[:8]
    blob = json.dumps([keep, w, h, fps, SCRIPT_VERSION, SAMPLES, code], sort_keys=True)   # a builder change re-renders only its shots
    return hashlib.sha256(blob.encode()).hexdigest()[:16]


def estimate_seconds(spec: dict, h: int = 1920, fps: int = 30) -> float:
    per = SEC_PER_FRAME[1080 if h >= 1500 else 540]
    return frames_for(spec, fps) * per + 8.0             # plus Blender's start-up


def timeout_for(spec: dict, h: int, fps: int = 30) -> int:
    return int(min(1800, max(90, estimate_seconds(spec, h, fps) * 4)))


def _frames_ok(d: Path, n: int) -> tuple[bool, str]:
    """Every frame exists and has visible (non-transparent) content."""
    from PIL import Image
    for i in range(1, n + 1):
        f = d / f"f_{i:04d}.png"
        if not f.exists():
            return False, f"frame {i} missing"
        with Image.open(f) as im:
            a = im.getchannel("A") if im.mode == "RGBA" else None
            if a is not None:
                cover = sum(a.point(lambda v: 255 if v > 8 else 0).histogram()[255:]) / (im.width * im.height)
                if cover < 0.01:
                    return False, f"frame {i} is transparent-only"
    return True, ""


def render_shot(spec: dict, base_dir: Path, w: int, h: int, fps: int = 30, log=print) -> Path | None:
    """Renders (or reuses) a shot. Returns its folder, or None when Blender is missing or the render failed.
    EEVEE first (EXPOSIT_BLENDER_ENGINE=cycles skips it). With EXPOSIT_BLENDER_CYCLES_FALLBACK=1 (the Docker image) a failed
    EEVEE render is retried once with Cycles on the CPU, and the engine that worked is logged and written to done.json."""
    first = "cycles" if config.env("EXPOSIT_BLENDER_ENGINE").lower() == "cycles" else "eevee"
    d = _render_shot_once(spec, base_dir, w, h, fps, log, first)
    if d is None and first == "eevee" and config.env("EXPOSIT_BLENDER_CYCLES_FALLBACK") == "1" and info().get("path"):
        log("3D: EEVEE failed; retrying with Cycles on the CPU.")
        d = _render_shot_once(spec, base_dir, w, h, fps, log, "cycles")
    return d


def _render_shot_once(spec: dict, base_dir: Path, w: int, h: int, fps: int, log, engine: str) -> Path | None:
    path = info().get("path")
    if not path:
        log("3D: Blender not found; using the 2D fallback.")
        return None
    w, h = render_size(w, h)
    hsh = shot_hash(spec, w, h, fps)
    d = Path(base_dir) / hsh
    n = frames_for(spec, fps)
    if (d / "done.json").exists():
        return d                                         # cache hit
    d.mkdir(parents=True, exist_ok=True)
    (d / "scene.py").write_text(script_for(spec), encoding="utf-8")
    args = render_args(spec, w, h, d, fps)
    if engine == "cycles":
        args["engine"] = "cycles"
    (d / "args.json").write_text(json.dumps(args), encoding="utf-8")
    # OpenGL backend: Blender 5.3's Vulkan backend crashed on this machine's Intel GPU (igvk64.dll access violation,
    # vk_texture_pool assertion) on 2026-12-09; EXPOSIT_BLENDER_GPU=vulkan switches back
    gpu = os.environ.get("EXPOSIT_BLENDER_GPU", "opengl")
    cmd = [path, "-b", "--factory-startup", "--gpu-backend", gpu, "--threads", str(THREADS), "-P", str(d / "scene.py"), "--",
           str(d / "args.json")]
    t0 = time.time()
    limit = timeout_for(spec, h, fps)
    peak = 0
    from ..heavy import heavy
    with _lock, heavy("blender " + str(spec.get("shot"))), open(d / "blender.log", "w", encoding="utf-8", errors="replace") as lf:
        proc = subprocess.Popen(cmd, stdout=lf, stderr=subprocess.STDOUT)
        rc = None
        while rc is None:                                 # poll: the timeout, and the peak memory for the report
            try:
                rc = proc.wait(timeout=0.5)
            except subprocess.TimeoutExpired:
                peak = max(peak, _rss(getattr(proc, "pid", None)))
                if peak > MAX_RSS_MB * 1e6:
                    proc.kill()
                    proc.wait(timeout=30)
                    log(f"3D: Blender used {peak / 1e9:.1f} GB (limit {MAX_RSS_MB / 1000:.1f} GB) on {spec.get('shot')}; "
                        f"aborted, using the 2D fallback.")
                    return None
                if time.time() - t0 > limit:
                    proc.kill()
                    proc.wait(timeout=30)
                    log(f"3D: Blender timed out after {limit} s on {spec.get('shot')}; using the 2D fallback.")
                    return None
    ok, why = _frames_ok(d, n) if rc == 0 else (False, f"Blender exited with code {rc}")
    if not ok or not (d / "anchors.json").exists():
        log(f"3D: {spec.get('shot')} failed ({why or 'no anchors'}); using the 2D fallback. Log: {d / 'blender.log'}")
        return None
    (d / "done.json").write_text(json.dumps({"seconds": round(time.time() - t0, 1), "frames": n, "w": w, "h": h,
                                             "peak_rss_mb": round(peak / 1e6), "engine": engine}), encoding="utf-8")
    log(f"3D: {spec.get('shot')} rendered with {'Cycles (CPU)' if engine == 'cycles' else 'EEVEE'} in {time.time() - t0:.0f} s.")
    return d


def _rss(pid) -> int:
    """Resident memory of the Blender process (bytes), 0 if unknown."""
    try:
        import psutil
        pr = psutil.Process(pid)
        return pr.memory_info().rss + sum(ch.memory_info().rss for ch in pr.children(recursive=True))
    except Exception:                                      # noqa: BLE001
        return 0


def cache_dir() -> Path:
    return config.DATA / "cache" / "blender"


def fallback_spec(spec: dict) -> dict:
    """The 2D version of a 3D shot: the spec's own "fallback", else stacking cards built from its labels."""
    if spec.get("fallback"):
        return dict(spec["fallback"], id=spec.get("id"), title=spec.get("title", ""), pad_start=spec.get("pad_start", 0.4),
                    pad_end=spec.get("pad_end", 0.5))
    items = [{"title": l["text"], "at": l.get("at")} for l in spec.get("labels", []) if l.get("text")][:4] or [{"title": spec.get("title", "")}]
    keep = {k: spec[k] for k in ("id", "title", "heading", "pad_start", "pad_end", "cues", "transition", "theme") if k in spec}
    return dict(keep, treatment="motion", effect="stacking_cards", items=items, _fallback_of=spec.get("shot"))


def test_render(log=print) -> tuple[bool, str]:
    """The doctor's check: a 1-frame 64x64 cube with EEVEE, headless."""
    import tempfile
    if not available():
        return False, "Blender not found"
    with tempfile.TemporaryDirectory() as tmp:
        d = render_shot({"shot": "test", "frames": 1, "palette": {"bg": "#101010", "base": "#334455", "accent": "#D97757",
                                                                   "glow": "#FFD37A", "rim": "#8899AA", "text": "#FFFFFF"}},
                        Path(tmp), 64, 64, 30, log)
        return (d is not None), ("1 frame rendered" if d else "test render failed; see the log above")
