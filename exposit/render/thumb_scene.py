"""Blender script (run by thumbs.py, never imported): one transparent frame of glossy 3D objects for a thumbnail.
  blender -b --factory-startup -P thumb_scene.py -- args.json
args: {"w", "h", "samples", "out", "objects": [{"kind", "x", "y", "r", "hero"}]} with x, y, r in canvas pixels.
The camera is orthographic and faces the XZ plane, 1 unit = 100 px, so every object lands exactly where the 2D layer
(labels, arrows) expects it. No text is made here."""
import json, math, sys
import bpy, bmesh
from mathutils import Vector

A = json.load(open(sys.argv[sys.argv.index("--") + 1], encoding="utf-8"))
W, H = A["w"], A["h"]
scn = bpy.context.scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)


def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1.0]


def mat(name, hexc, metal=0.35, rough=0.18, emit=0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    vals = {"Base Color": lin(hexc), "Metallic": metal, "Roughness": rough, "Coat Weight": 0.6, "Coat Roughness": 0.08,
            "Emission Color": lin(hexc), "Emission Strength": emit}
    for k, v in vals.items():
        if k in b.inputs:
            b.inputs[k].default_value = v
    return m


BLUE = lambda: mat("blue", "#2F7BFF", 0.55, 0.16, 0.06)
NAVY = lambda: mat("navy", "#152A66", 0.6, 0.2)
STEEL = lambda: mat("steel", "#C4D2EE", 0.95, 0.2)
WHITE = lambda: mat("white", "#F4F7FF", 0.1, 0.15, 0.12)
ORANGE = lambda: mat("orange", "#FF8A14", 0.45, 0.18, 0.35)
GLOW = lambda: mat("glow", "#FF8A0A", 0.0, 0.3, 2.2)
HOT = lambda: mat("hot", "#FFC65C", 0.0, 0.3, 3.2)
CYAN = lambda: mat("cyan", "#4FD8FF", 0.0, 0.4, 3.0)
GREEN = lambda: mat("green", "#22D37A", 0.3, 0.2, 0.9)


def add(o, parent, m, loc=(0, 0, 0), rot=(0, 0, 0), bevel=0.0):
    o.parent, o.location, o.rotation_euler = parent, loc, rot
    o.data.materials.clear()
    o.data.materials.append(m)
    if bevel:
        md = o.modifiers.new("bevel", "BEVEL")
        md.width, md.segments, md.limit_method = bevel, 4, "ANGLE"
    for p in o.data.polygons:
        p.use_smooth = True
    if hasattr(o.data, "set_sharp_from_angle"):
        o.data.set_sharp_from_angle(angle=math.radians(35))
    return o


def mesh(name, bm):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    scn.collection.objects.link(o)
    return o


def prism(parent, pts, depth, m, y=0.0, bevel=0.08):
    """A closed outline in the XZ (screen) plane, extruded towards the camera and away."""
    bm = bmesh.new()
    front = [bm.verts.new((x, -depth / 2, z)) for x, z in pts]
    back = [bm.verts.new((x, depth / 2, z)) for x, z in pts]
    bm.faces.new(front)
    bm.faces.new(back[::-1])
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        bm.faces.new((front[i], back[i], back[j], front[j]))
    return add(mesh("prism", bm), parent, m, (0, y, 0), bevel=bevel)


def rounded(w, h, r, n=8, at=(0, 0)):
    pts = []
    for cx, cz, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            pts.append((at[0] + cx + r * math.cos(a), at[1] + cz + r * math.sin(a)))
    return pts


def sphere(parent, r, loc, m, sub=4):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    return add(mesh("sphere", bm), parent, m, loc)


def cyl(parent, r, depth, loc, m, rot=(0, 0, 0), bevel=0.05):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=64, radius1=r, radius2=r, depth=depth)
    return add(mesh("cyl", bm), parent, m, loc, rot, bevel)


def torus(parent, R, r, loc, m, rot=(0, 0, 0), arc=360.0, start=0.0):
    cu = bpy.data.curves.new("ring", "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = "3D", r, 6, True
    s = cu.splines.new("POLY")
    n = 96
    s.points.add(n)
    for i in range(n + 1):                                 # in the XZ plane
        a = math.radians(start + arc * i / n)
        s.points[i].co = (R * math.cos(a), 0, R * math.sin(a), 1)
    o = bpy.data.objects.new("ring", cu)
    scn.collection.objects.link(o)
    o.parent, o.location, o.rotation_euler = parent, loc, rot
    cu.materials.append(m)
    return o


def tube(parent, pts, r, m):
    cu = bpy.data.curves.new("tube", "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = "3D", r, 6, True
    s = cu.splines.new("POLY")
    s.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        s.points[i].co = (*p, 1)
    o = bpy.data.objects.new("tube", cu)
    scn.collection.objects.link(o)
    o.parent = parent
    cu.materials.append(m)
    for p in (pts[0], pts[-1]):
        sphere(parent, r, p, m, 3)
    return o


# ---------------------------------------------------------------- objects, each about radius 1
def chat(g):
    body = [p for p in rounded(2.1, 1.45, 0.42, at=(0, 0.14))]
    prism(g, body, 0.5, BLUE())
    prism(g, [(-0.62, -0.5), (-0.14, -0.5), (-0.72, -0.98)], 0.34, BLUE(), bevel=0.05)
    for x in (-0.52, 0.0, 0.52):
        sphere(g, 0.17, (x, -0.3, 0.14), WHITE())


def core(g):
    sphere(g, 0.56, (0, 0, 0), GLOW(), 5)
    sphere(g, 0.30, (0, -0.42, 0), HOT(), 4)
    for rot, m in (((math.radians(66), 0, 0), STEEL()), ((math.radians(18), math.radians(62), 0), ORANGE()),
                   ((math.radians(-22), math.radians(-52), 0), BLUE())):
        torus(g, 0.93, 0.065, (0, 0, 0), m, rot)
        p = Vector((0.93 * math.cos(0.7), 0, 0.93 * math.sin(0.7)))
        p.rotate(__import__("mathutils").Euler(rot))
        sphere(g, 0.13, tuple(p), HOT(), 3)


def gear_pts(n, r1, r2, at=(0, 0)):
    pts = []
    for i in range(n):
        for f, r in ((0.00, r1), (0.20, r2), (0.50, r2), (0.70, r1)):
            a = 2 * math.pi * (i + f) / n
            pts.append((at[0] + r * math.cos(a), at[1] + r * math.sin(a)))
    return pts


def tools(g):
    prism(g, gear_pts(9, 0.68, 0.92, (0.22, 0.16)), 0.36, STEEL(), y=0.25, bevel=0.04)
    cyl(g, 0.30, 0.5, (0.22, 0.2, 0.16), ORANGE(), (math.radians(90), 0, 0))
    # wrench, in front, at 45 degrees
    d, p = Vector((1, 1)).normalized(), Vector((-1, 1)).normalized()
    at = lambda u, v: tuple(d * u + p * v + Vector((-0.12, -0.12)))
    prism(g, [at(-0.86, -0.15), at(0.5, -0.15), at(0.5, 0.15), at(-0.86, 0.15)], 0.28, ORANGE(), y=-0.28, bevel=0.09)
    for u, a0 in ((0.72, 80), (-1.02, 260)):               # an open jaw at each end
        c = d * u + Vector((-0.12, -0.12))
        arc = [(c.x + 0.36 * math.cos(math.radians(a0 + k * 10)), c.y + 0.36 * math.sin(math.radians(a0 + k * 10))) for k in range(29)]
        inner = [(c.x + 0.16 * math.cos(math.radians(a0 + k * 10)), c.y + 0.16 * math.sin(math.radians(a0 + k * 10))) for k in range(28, -1, -1)]
        prism(g, arc + inner, 0.3, ORANGE(), y=-0.28, bevel=0.04)


def db(g):
    for z in (-0.56, 0.0, 0.56):
        cyl(g, 0.82, 0.44, (0, 0, z), BLUE(), bevel=0.09)
        torus(g, 0.825, 0.032, (0, 0, z), CYAN(), (math.radians(90), 0, 0))
    cyl(g, 0.55, 0.05, (0, 0, 0.80), CYAN())


SHIELD = [(0, 1.05), (0.42, 0.86), (0.90, 0.80), (0.86, 0.05), (0.66, -0.46), (0.36, -0.82), (0, -1.05),
          (-0.36, -0.82), (-0.66, -0.46), (-0.86, 0.05), (-0.90, 0.80), (-0.42, 0.86)]


def shield(g):
    prism(g, SHIELD, 0.34, STEEL(), y=0.1, bevel=0.07)
    prism(g, [(x * 0.8, z * 0.8) for x, z in SHIELD], 0.3, BLUE(), y=-0.14, bevel=0.07)
    tube(g, [(-0.34, -0.36, 0.02), (-0.08, -0.36, -0.26), (0.40, -0.36, 0.30)], 0.11, WHITE())


def approve(g):
    sphere(g, 0.42, (-0.18, 0, 0.45), STEEL(), 5)          # the human
    prism(g, [(-0.92, -0.85), (0.56, -0.85)] + [(-0.18 + 0.74 * math.cos(math.radians(a)), -0.55 + 0.56 * math.sin(math.radians(a)))
                                                for a in range(0, 181, 12)], 0.55, BLUE(), bevel=0.1)
    cyl(g, 0.55, 0.3, (0.55, -0.55, -0.38), GREEN(), (math.radians(90), 0, 0), bevel=0.08)
    tube(g, [(0.30, -0.78, -0.38), (0.48, -0.78, -0.58), (0.84, -0.78, -0.18)], 0.095, WHITE())


def think(g):
    sphere(g, 0.66, (0, 0, 0.26), mat("bulb", "#F0A428", 0.1, 0.1, 0.45), 5)
    cyl(g, 0.34, 0.3, (0, 0, -0.48), STEEL())
    for z in (-0.68, -0.83):
        torus(g, 0.27, 0.07, (0, 0, z), STEEL(), (math.radians(90), 0, 0))
    for a in (15, 52, 90, 128, 165):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        tube(g, [(0.86 * c, 0, 0.26 + 0.86 * s), (1.08 * c, 0, 0.26 + 1.08 * s)], 0.055, HOT())


def result(g):
    prism(g, rounded(1.45, 1.85, 0.2), 0.24, WHITE(), bevel=0.07)
    for z, w in ((0.48, 0.9), (0.16, 0.9), (-0.16, 0.5)):
        tube(g, [(-0.45, -0.18, z), (-0.45 + w, -0.18, z)], 0.07, BLUE())
    cyl(g, 0.46, 0.28, (0.52, -0.32, -0.62), GREEN(), (math.radians(90), 0, 0), bevel=0.07)
    tube(g, [(0.31, -0.52, -0.62), (0.46, -0.52, -0.79), (0.76, -0.52, -0.45)], 0.08, WHITE())


KINDS = {"chat": chat, "core": core, "tools": tools, "db": db, "shield": shield, "approve": approve, "think": think, "result": result}
TURN = {"chat": 22, "core": 0, "tools": -18, "db": 0, "shield": 18, "approve": -16, "think": 0, "result": -22}

for ob in A["objects"]:
    g = bpy.data.objects.new(ob["kind"], None)
    scn.collection.objects.link(g)
    KINDS[ob["kind"]](g)
    g.location = ((ob["x"] - W / 2) / 100, 0, (H / 2 - ob["y"]) / 100)
    g.scale = (ob["r"] / 100,) * 3
    g.rotation_euler = (math.radians(24 if ob["kind"] == "db" else 12), 0, math.radians(TURN[ob["kind"]]))

cam = bpy.data.cameras.new("cam")
cam.type, cam.ortho_scale = "ORTHO", max(W, H) / 100
co = bpy.data.objects.new("cam", cam)
scn.collection.objects.link(co)
co.location, co.rotation_euler = (0, -60, 0), (math.radians(90), 0, 0)
scn.camera = co

world = bpy.data.worlds.new("w")
scn.world = world
world.use_nodes = True
bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = lin("#33477A"), 0.55


def area(loc, size, color, power):
    L = bpy.data.lights.new("area", "AREA")
    L.shape, L.size, L.color, L.energy = "SQUARE", size, lin(color)[:3], power
    o = bpy.data.objects.new("area", L)
    scn.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (-Vector(loc)).to_track_quat("-Z", "Y").to_euler()


s = max(W, H) / 1280
area((-5 * s, -12, 7 * s), 5, "#FFFFFF", 1700 * s)        # key
area((9 * s, -10, -2 * s), 6, "#7FA8FF", 900 * s)         # cool fill
area((-10 * s, 3, 1), 4, "#2E7BFF", 2600 * s)             # blue rim
area((10 * s, 3, 2), 4, "#FF8A1E", 2600 * s)              # orange rim
area((0, 2, 9 * s), 7, "#BFD4FF", 1300 * s)               # top rim

scn.render.engine = "CYCLES"                               # one frame: path traced for real reflections
c = scn.cycles
c.device, c.samples, c.use_denoising, c.use_adaptive_sampling, c.max_bounces = "CPU", A["samples"], True, True, 4
scn.render.resolution_x, scn.render.resolution_y, scn.render.resolution_percentage = W, H, 100
scn.render.film_transparent = True
scn.render.image_settings.file_format, scn.render.image_settings.color_mode = "PNG", "RGBA"
scn.view_settings.view_transform = "Standard"
scn.render.filepath = A["out"]
bpy.ops.render.render(write_still=True)
