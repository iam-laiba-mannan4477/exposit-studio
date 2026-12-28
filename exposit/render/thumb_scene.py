"""Blender script (run by thumbs.py, never imported): one Cycles frame of realistic tech hardware for a thumbnail.
  blender -b --factory-startup -P thumb_scene.py -- args.json
args: {"w", "h", "samples", "out", "meta", "font", "textures": {"chat", "terminal", "doc"},
       "camera": {"pos", "target", "span", "fstop"}, "objects": [{"kind", "pos", "scale", "turn", "tilt"}],
       "links": [{"a", "b", "color": "orange"|"blue"}], "floor": z}
Kinds: app (glass browser window with a chat UI), agent (AI processor on a circuit board), tools (rack servers and a
terminal panel), data (metal database cylinder and document sheets). The only text made here is the "AI" etch on the
chip; the screens are pictures. "meta" receives each object's box in image pixels."""
import json, math, random, sys
import bpy, bmesh
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

A = json.load(open(sys.argv[sys.argv.index("--") + 1], encoding="utf-8"))
W, H = A["w"], A["h"]
rnd = random.Random(7)
scn = bpy.context.scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)


def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1.0]


def sock(node, name, value):
    if name in node.inputs:
        node.inputs[name].default_value = value


def mat(name, hexc, metal=0.0, rough=0.4, emit=0.0, coat=0.0, vary=0.0, brushed=0.0):
    """PBR. vary: noise-driven roughness (wear); brushed: streaks stretched along X."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    for k, v in (("Base Color", (0, 0, 0, 1) if emit else lin(hexc)), ("Specular IOR Level", 0.0 if emit else 0.5), ("Metallic", metal), ("Roughness", rough), ("Coat Weight", coat),
                 ("Coat Roughness", 0.05), ("Emission Color", lin(hexc)), ("Emission Strength", emit)):
        sock(b, k, v)
    if vary or brushed:
        co, mp, nz, rng = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeMapRange"))
        nt.links.new(co.outputs["Object"], mp.inputs["Vector"])
        mp.inputs["Scale"].default_value = (0.6, 40, 40) if brushed else (3, 3, 3)
        nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
        sock(nz, "Scale", 2.0); sock(nz, "Detail", 6.0)
        amt = brushed or vary
        rng.inputs["From Min"].default_value, rng.inputs["From Max"].default_value = 0.35, 0.65
        rng.inputs["To Min"].default_value, rng.inputs["To Max"].default_value = max(0.02, rough - amt), rough + amt
        nt.links.new(nz.outputs["Fac"], rng.inputs["Value"])
        nt.links.new(rng.outputs["Result"], b.inputs["Roughness"])
    return m


def screen(name, path, strength=1.0):
    """A lit display: the picture emits, under a thin glossy coat."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(path)
    t.interpolation = "Cubic"
    sock(b, "Base Color", (0, 0, 0, 1)); sock(b, "Roughness", 0.12); sock(b, "Specular IOR Level", 0.25)
    sock(b, "Emission Strength", strength)
    nt.links.new(t.outputs["Color"], b.inputs["Emission Color"])
    return m


ALU = lambda: mat("alu", "#AEB7C6", 1.0, 0.32, brushed=0.14)
STEEL = lambda: mat("steel", "#6E788A", 1.0, 0.34, brushed=0.16)
CHASSIS = lambda: mat("chassis", "#2A303C", 0.9, 0.38, vary=0.1)
BLACK = lambda: mat("black", "#0C0E13", 0.2, 0.42, vary=0.08)
GLASSDARK = lambda: mat("glassdark", "#0B1526", 0.6, 0.08, coat=1.0)
PCB = lambda: mat("pcb", "#0A1D22", 0.25, 0.36, coat=0.4, vary=0.1)
GOLD = lambda: mat("gold", "#C69A45", 1.0, 0.28)
CERAMIC = lambda: mat("ceramic", "#8C7A5C", 0.1, 0.55)
HOLE = lambda: mat("hole", "#020203", 0.0, 0.8)
ORANGE = lambda: mat("e_orange", "#FF7A0C", 0.0, 0.5, 7.0)
AMBER = lambda: mat("e_amber", "#FFA424", 0.0, 0.5, 3.2)
ARROW = lambda: mat("e_arrow", "#FF7A00", 0.0, 0.5, 0.95)
TRACE = lambda: mat("e_trace", "#FF7D12", 0.0, 0.5, 3.4)
BLUE = lambda: mat("e_blue", "#2B86FF", 0.0, 0.5, 6.0)
LINEBLUE = lambda: mat("e_line", "#2F9BFF", 0.0, 0.5, 5.0)
GREEN = lambda: mat("e_green", "#35F08A", 0.0, 0.5, 4.0)


def link(o, parent=None):
    scn.collection.objects.link(o)
    o.parent = parent
    return o


def box(parent, size, loc, m, bevel=0.02, rot=(0, 0, 0)):
    sx, sy, sz = (s / 2 for s in size)
    bm = bmesh.new()
    v = [bm.verts.new((x * sx, y * sy, z * sz)) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        bm.faces.new([v[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("box")
    bm.to_mesh(me)
    bm.free()
    o = link(bpy.data.objects.new("box", me), parent)
    o.location, o.rotation_euler = loc, rot
    me.materials.append(m)
    bevel = min(bevel, 0.45 * min(size))
    if bevel > 0:
        md = o.modifiers.new("bevel", "BEVEL")
        md.width, md.segments, md.limit_method = bevel, 3, "ANGLE"
    return o


def cyl(parent, r, depth, loc, m, rot=(0, 0, 0), bevel=0.02, seg=72, r2=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=depth)
    me = bpy.data.meshes.new("cyl")
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = len(p.vertices) == 4
    o = link(bpy.data.objects.new("cyl", me), parent)
    o.location, o.rotation_euler = loc, rot
    me.materials.append(m)
    if bevel:
        md = o.modifiers.new("bevel", "BEVEL")
        md.width, md.segments, md.limit_method = bevel, 3, "ANGLE"
    return o


def picture(parent, w, h, loc, m, rot=(0, 0, 0)):
    """A flat rectangle facing -Y with the whole texture on it."""
    me = bpy.data.meshes.new("pic")
    me.from_pydata([(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[i].uv = c
    me.materials.append(m)
    o = link(bpy.data.objects.new("pic", me), parent)
    o.location, o.rotation_euler = loc, rot
    return o


def screws(parent, pts, y, r=0.06):
    for x, z in pts:
        cyl(parent, r, 0.05, (x, y, z), ALU(), (math.pi / 2, 0, 0), 0.012, 24)
        box(parent, (r * 1.3, 0.02, r * 0.28), (x, y - 0.028, z), HOLE(), 0, (0, rnd.uniform(0, 3), 0))


# ---------------------------------------------------------------- APP: a glass browser window with a chat UI
def app(g):
    box(g, (3.34, 0.10, 2.50), (0, 0.05, 0), GLASSDARK(), 0.05)
    box(g, (3.42, 0.06, 2.58), (0, 0.09, 0), ALU(), 0.03)
    picture(g, 3.20, 2.36, (0, -0.012, 0), screen("chat", A["textures"]["chat"], 1.15))
    box(g, (0.5, 0.35, 0.10), (0, 0.15, -1.36), STEEL(), 0.02)
    cyl(g, 0.07, 0.35, (0, 0.2, -1.52), ALU())
    box(g, (1.3, 0.8, 0.07), (0, 0.1, -1.70), STEEL(), 0.02)
    box(g, (3.0, 0.02, 0.02), (0, -0.02, -1.262), BLUE(), 0)


# ---------------------------------------------------------------- AGENT: an AI processor on a circuit board
def agent(g):
    box(g, (3.5, 0.14, 3.4), (0, 0.16, 0), PCB(), 0.03)
    for side in range(4):                                   # glowing traces leaving the package on every side
        for k in range(-5, 6):
            a = k * 0.17
            L1 = 0.12 + 0.05 * (k % 3)
            bend = (0.10 + 0.03 * abs(k)) * (1 if k > 0 else -1 if k < 0 else 0)
            pts = [(1.07, a), (1.20 + L1 * 0.4, a), (1.34 + L1 * 0.4, a + bend * 0.5), (1.55 + 0.1 * (k % 2), a + bend * 0.5)]
            rot = [(1, 0, 0, 1), (0, -1, 1, 0), (-1, 0, 0, -1), (0, 1, -1, 0)][side]
            pts = [(rot[0] * x + rot[1] * z, rot[2] * x + rot[3] * z) for x, z in pts]
            lit = (k + side) % 3 == 0
            for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
                d = math.hypot(x1 - x0, z1 - z0)
                box(g, (d + 0.022, 0.012, 0.022), ((x0 + x1) / 2, 0.085, (z0 + z1) / 2), TRACE() if lit else GOLD(), 0,
                    (0, -math.atan2(z1 - z0, x1 - x0), 0))
            cyl(g, 0.035, 0.02, (pts[-1][0], 0.082, pts[-1][1]), TRACE() if lit else GOLD(), (math.pi / 2, 0, 0), 0, 12)
    for _ in range(150):                                    # small parts around the package
        x, z = rnd.uniform(-1.66, 1.66), rnd.uniform(-1.6, 1.6)
        if max(abs(x), abs(z)) < 1.15 or (abs(x) > 1.45 and abs(z) > 1.4):
            continue
        w, h = rnd.choice(((0.13, 0.07), (0.07, 0.13), (0.09, 0.05), (0.16, 0.16)))
        m = BLACK() if w == h else rnd.choice((CERAMIC(), CERAMIC(), BLACK()))
        box(g, (w, 0.07, h), (x, 0.06, z), m, 0.012)
        if w != h:
            for s in (-1, 1):
                box(g, (w * 0.18 if w > h else w, 0.072, h if w > h else h * 0.18),
                    (x + (s * w * 0.41 if w > h else 0), 0.06, z + (0 if w > h else s * h * 0.41)), ALU(), 0.006)
    screws(g, [(sx * 1.58, sz * 1.52) for sx in (-1, 1) for sz in (-1, 1)], 0.07, 0.09)
    box(g, (2.16, 0.12, 2.16), (0, 0.05, 0), STEEL(), 0.035)           # socket frame
    box(g, (1.98, 0.08, 1.98), (0, -0.03, 0), BLACK(), 0.02)
    for s in (-1, 1):                                       # heatsink fins on two sides, the lid stays open
        box(g, (0.34, 0.08, 1.72), (s * 0.78, -0.08, 0), STEEL(), 0.01)
        for i in range(17):
            box(g, (0.34, 0.34, 0.045), (s * 0.78, -0.24, -0.80 + i * 0.10), ALU(), 0.008)
    box(g, (1.10, 0.10, 1.72), (0, -0.10, 0), ORANGE(), 0.01)           # the core: a glowing seam around the lid
    box(g, (1.02, 0.20, 1.58), (0, -0.17, 0), mat("lid", "#3A404C", 1.0, 0.3, brushed=0.12), 0.05)
    for s in (-1, 1):
        box(g, (0.80, 0.02, 0.022), (0, -0.272, s * 0.66), AMBER(), 0)
        for i in range(7):
            box(g, (0.045, 0.02, 0.07), (-0.27 + 0.09 * i, -0.272, s * 0.54), GOLD(), 0.004)
    cu = bpy.data.curves.new("ai", "FONT")
    cu.body, cu.align_x, cu.align_y, cu.size, cu.extrude = "AI", "CENTER", "CENTER", 0.92, 0.012
    cu.font = bpy.data.fonts.load(A["font"])
    t = link(bpy.data.objects.new("ai", cu), g)
    t.location, t.rotation_euler = (0, -0.285, 0), (math.pi / 2, 0, 0)
    cu.materials.append(mat("e_ai", "#FFB444", 0.0, 0.5, 5.0))
    L = bpy.data.lights.new("core", "AREA")                 # the core lights its own board
    L.shape, L.size, L.color, L.energy = "SQUARE", 1.6, lin("#FF8416")[:3], 28
    o = link(bpy.data.objects.new("core", L), g)
    o.location, o.rotation_euler = (0, -0.75, 0), (math.pi / 2, 0, 0)


# ---------------------------------------------------------------- TOOLS: rack servers and a terminal / API panel
def server(g, z):
    w, d, h = 3.0, 1.5, 0.66
    box(g, (w, d, h), (0, d / 2, z), CHASSIS(), 0.025)
    for s in (-1, 1):                                       # rack ears with screws and handles
        box(g, (0.17, 0.07, h), (s * (w / 2 + 0.085), 0.03, z), ALU(), 0.012)
        screws(g, [(s * (w / 2 + 0.085), z + dz) for dz in (-0.22, 0.22)], -0.015, 0.045)
        box(g, (0.05, 0.14, 0.4), (s * (w / 2 - 0.07), -0.07, z), ALU(), 0.022)
    for i in range(4):                                      # drive trays
        x = -1.08 + i * 0.36
        box(g, (0.33, 0.04, 0.54), (x, -0.015, z), BLACK(), 0.008)
        box(g, (0.27, 0.035, 0.09), (x, -0.045, z - 0.19), STEEL(), 0.012)
        for r in range(6):
            box(g, (0.22, 0.012, 0.022), (x, -0.04, z - 0.07 + r * 0.055), HOLE(), 0)
        cyl(g, 0.02, 0.02, (x + 0.11, -0.045, z + 0.22), BLUE() if i != 2 else GREEN(), (math.pi / 2, 0, 0), 0, 12)
    for r in range(8):                                      # vent grille
        for c in range(13):
            cyl(g, 0.019, 0.02, (0.36 + c * 0.056 + (r % 2) * 0.028, -0.006, z - 0.20 + r * 0.054), HOLE(), (math.pi / 2, 0, 0), 0, 10)
    for i in range(3):                                      # network ports with link lights
        zz = z + 0.17 - i * 0.17
        box(g, (0.17, 0.04, 0.12), (1.17, -0.012, zz), ALU(), 0.006)
        box(g, (0.12, 0.03, 0.075), (1.17, -0.024, zz), HOLE(), 0.004)
        box(g, (0.028, 0.02, 0.028), (1.29, -0.02, zz + 0.03), BLUE(), 0)
    box(g, (0.95, 0.015, 0.022), (0.72, -0.01, z + 0.27), BLUE(), 0)


def tools(g):
    server(g, -0.98)
    server(g, -0.28)
    box(g, (2.84, 0.07, 1.54), (0.02, 0.2, 0.98), GLASSDARK(), 0.035)
    box(g, (2.90, 0.04, 1.60), (0.02, 0.23, 0.98), STEEL(), 0.02)
    picture(g, 2.72, 1.42, (0.02, 0.155, 0.98), screen("term", A["textures"]["terminal"], 1.2))


# ---------------------------------------------------------------- DATA: a metal database cylinder and documents
def data(g):
    for i, z in enumerate((-0.42, 0.0, 0.42)):
        cyl(g, 0.60, 0.36, (0, 0, z), ALU() if i != 1 else STEEL(), bevel=0.04)
        cyl(g, 0.55, 0.07, (0, 0, z + 0.21), BLUE(), bevel=0)
        for k in range(3):
            a = math.radians(-118 + k * 13)
            box(g, (0.05, 0.03, 0.035), (0.602 * math.cos(a), 0.602 * math.sin(a), z), BLUE() if k else GREEN(), 0, (0, 0, a + math.pi / 2))
    cyl(g, 0.60, 0.10, (0, 0, 0.70), ALU(), bevel=0.03)
    cyl(g, 0.40, 0.02, (0, 0, 0.755), STEEL(), bevel=0.006)
    doc = screen("doc", A["textures"]["doc"], 0.55)
    picture(g, 0.66, 0.88, (-0.72, 0.25, -0.16), doc, (math.radians(-9), math.radians(-7), math.radians(12)))
    picture(g, 0.66, 0.88, (-0.90, 0.02, -0.22), doc, (math.radians(-11), math.radians(-15), math.radians(18)))


KINDS = {"app": app, "agent": agent, "tools": tools, "data": data}
groups = {}
for ob in A["objects"]:
    g = link(bpy.data.objects.new(ob["kind"], None))
    KINDS[ob["kind"]](g)
    g.location, g.scale = ob["pos"], (ob["scale"],) * 3
    g.rotation_euler = (math.radians(ob.get("tilt", 0)), 0, math.radians(ob.get("turn", 0)))
    groups[ob["kind"]] = g

# ---------------------------------------------------------------- links: straight glowing geometry, lighting the floor
def arrow(a, b):
    """A straight bevelled plate with a triangular head, turned to face the camera (a cone reads as a disc)."""
    d = (b - a).normalized()
    n = (Vector(A["camera"]["pos"]) - (a + b) / 2).normalized()
    s = d.cross(n).normalized()
    n = s.cross(d).normalized()
    r, head = 0.085, min(0.55, (b - a).length * 0.6)
    k = b - d * head
    outline = [a + s * r, k + s * r, k + s * r * 3.0, b, k - s * r * 3.0, k - s * r, a - s * r]
    pts = [p + n * 0.05 for p in outline] + [p - n * 0.05 for p in outline]
    faces = [tuple(range(7)), tuple(range(13, 6, -1))] + [(i, i + 7, (i + 1) % 7 + 7, (i + 1) % 7) for i in range(7)]
    me = bpy.data.meshes.new("arrow")
    me.from_pydata([tuple(p) for p in pts], [], faces)
    me.materials.append(ARROW())
    link(bpy.data.objects.new("arrow", me))


for ln in A["links"]:
    a, b = Vector(ln["a"]), Vector(ln["b"])
    if ln["color"] == "orange":
        arrow(a, b)
        continue
    d = b - a                                              # the thin blue data line
    q = d.to_track_quat("Z", "Y").to_euler()
    cyl(None, 0.032, d.length - 0.16, tuple(a + d.normalized() * (d.length - 0.16) / 2), LINEBLUE(), q, 0, 24)
    cyl(None, 0.083, 0.16, tuple(b - d.normalized() * 0.08), LINEBLUE(), q, 0, 32, r2=0.0)
    cyl(None, 0.06, 0.06, tuple(a), LINEBLUE(), q, 0, 24)

# ---------------------------------------------------------------- floor, haze, lights
fm = mat("floor", "#080C16", 0.55, 0.16, coat=0.3, vary=0.06)
nt = fm.node_tree                                          # the floor fades into the horizon haze: soft fog, no hard line
out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
shader = out.inputs["Surface"].links[0].from_socket
geo, sep, rng, em, mix = (nt.nodes.new(t) for t in ("ShaderNodeNewGeometry", "ShaderNodeSeparateXYZ", "ShaderNodeMapRange",
                                                   "ShaderNodeEmission", "ShaderNodeMixShader"))
rng.interpolation_type = "SMOOTHSTEP"
nt.links.new(geo.outputs["Position"], sep.inputs[0])
nt.links.new(sep.outputs["Y"], rng.inputs["Value"])
rng.inputs["From Min"].default_value, rng.inputs["From Max"].default_value = 2.0, 40.0
em.inputs["Color"].default_value = lin("#172B50")
nt.links.new(rng.outputs["Result"], mix.inputs["Fac"])
nt.links.new(shader, mix.inputs[1])
nt.links.new(em.outputs[0], mix.inputs[2])
nt.links.new(mix.outputs[0], out.inputs["Surface"])
box(None, (400, 400, 0.2), (0, 160, A["floor"] - 0.1), fm, 0)

world = bpy.data.worlds.new("w")
scn.world = world
world.use_nodes = True
nt = world.node_tree
bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
tc = nt.nodes.new("ShaderNodeTexCoord")
sep = nt.nodes.new("ShaderNodeSeparateXYZ")
ramp = nt.nodes.new("ShaderNodeValToRGB")
nt.links.new(tc.outputs["Generated"], sep.inputs[0])
nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
el = ramp.color_ramp.elements
el[0].position, el[0].color = 0.0, lin("#172B50")          # soft haze along the horizon
el[1].position, el[1].color = 0.34, lin("#04060D")
e = el.new(0.09)
e.color = lin("#0D1A35")
nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
bg.inputs["Strength"].default_value = 1.0

tgt = Vector(A["camera"]["target"])


def area(offset, sx, sy, color, power):
    L = bpy.data.lights.new("area", "AREA")
    L.shape, L.size, L.size_y, L.color, L.energy = "RECTANGLE", sx, sy, lin(color)[:3], power
    o = link(bpy.data.objects.new("area", L))
    o.location = tgt + Vector(offset)
    o.rotation_euler = (-Vector(offset)).to_track_quat("-Z", "Y").to_euler()
    o.visible_camera = False


area((-6, -9, 6), 5, 3, "#FFB066", 650)          # warm key
area((10, -4, 2), 1.2, 7, "#2F7BFF", 900)        # blue rim, right
area((-10, 3, 2), 1.2, 7, "#2F7BFF", 800)        # blue rim, left
area((3, 5, 5), 8, 1.5, "#7FB0FF", 500)          # top back strip
area((0, -12, 1), 9, 5, "#8FA6D8", 130)          # weak fill, so metal has something to mirror
area((7, -7, 6), 3, 3, "#FF8A26", 220)           # orange kicker

# ---------------------------------------------------------------- camera
cam = bpy.data.cameras.new("cam")
pos = Vector(A["camera"]["pos"])
dist = (tgt - pos).length
cam.sensor_fit, cam.sensor_width, cam.sensor_height = ("HORIZONTAL" if W >= H else "VERTICAL"), 36, 36
cam.lens = 36 * dist / A["camera"]["span"]               # span: scene units across the long side, at the target
cam.dof.use_dof = True
cam.dof.focus_distance, cam.dof.aperture_fstop = dist, A["camera"]["fstop"]
co = link(bpy.data.objects.new("cam", cam))
co.location, co.rotation_euler = pos, (tgt - pos).to_track_quat("-Z", "Y").to_euler()
scn.camera = co

scn.render.engine = "CYCLES"
c = scn.cycles
c.device, c.samples, c.use_adaptive_sampling, c.adaptive_threshold, c.max_bounces = "CPU", A["samples"], True, 0.015, 6
c.use_denoising, c.denoiser, c.denoising_input_passes = True, "OPENIMAGEDENOISE", "RGB_ALBEDO_NORMAL"
c.sample_clamp_indirect = 8.0
scn.render.resolution_x, scn.render.resolution_y, scn.render.resolution_percentage = W, H, 100
scn.render.film_transparent = False
scn.render.image_settings.file_format, scn.render.image_settings.color_mode = "PNG", "RGB"
scn.view_settings.view_transform = "AgX"
for look in ("AgX - Medium High Contrast", "Medium High Contrast"):
    try:
        scn.view_settings.look = look
        break
    except Exception:
        pass
scn.view_settings.exposure = 0.25
scn.render.filepath = A["out"]

bpy.context.view_layer.update()
boxes = {}
for kind, g in groups.items():
    xs, ys = [], []
    for o in g.children_recursive:
        if o.type == "LIGHT":
            continue
        for corner in o.bound_box:
            p = world_to_camera_view(scn, co, o.matrix_world @ Vector(corner))
            xs.append(p.x * W)
            ys.append((1 - p.y) * H)
    boxes[kind] = [min(xs), min(ys), max(xs), max(ys)]
def pixel(p):
    v = world_to_camera_view(scn, co, Vector(p))
    return [v.x * W, (1 - v.y) * H]


links = [{"a": pixel(ln["a"]), "b": pixel(ln["b"]), "color": ln["color"]} for ln in A["links"]]
json.dump({"boxes": boxes, "links": links}, open(A["meta"], "w"))
bpy.ops.render.render(write_still=True)
