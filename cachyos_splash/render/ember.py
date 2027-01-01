# Ember: the CachyOS "C" as a stack of dark frosted glass plates in a void, its glow dialling up from nothing.
# The lit cells are the blue facets of the original logo; the green facets show unlit.
# Run: blender -b -P ember.py -- <out_dir> [size] [samples]          (defaults 720 and 64)
# Env: PALETTE=ember|blue|teal|violet, or "a+b" / "a/b" for two colours (default ember, the orange)
#      STAGGER=1 starts each lit panel's fade at its own time, round the C; STAGGER=scatter uses a jumbled order.
#      DEVICE=GPU renders on an Intel Arc GPU (oneAPI) instead of the CPU; DEVICE=BOTH uses both.
#      NAME=<file prefix> (default ember), FRAMES=<count> (default 40), ONLYF="39,0" to render just those frames.
#      SAVE=<file.blend> renders nothing: it keys the glow over frames 0..FRAMES-1 and saves the scene.
import bpy, sys, os, math
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]
SIZE = int(argv[1]) if len(argv) > 1 else 720
SAMPLES = int(argv[2]) if len(argv) > 2 else 64

S = 0.01  # logo pixels (600 box) to scene units
# the C outline, its three dots (x, y, radius) and the bolt positions, in logo pixels (y down)
V = [(137, 90), (403, 90), (338, 202), (200, 202), (143, 300),
     (200, 403), (470, 403), (405, 517), (143, 517), (17, 298)]
DOTS = [(473, 141, 17), (428, 268, 33), (540, 360, 43)]
BOLTS = [(157, 112), (378, 105), (327, 187), (188, 185), (120, 300),
         (188, 421), (445, 418), (396, 502), (158, 496), (45, 298)]
ROOT = None


def w(p):
    return ((p[0] - 300) * S, (300 - p[1]) * S)


def fillet(pts, r, segs=6):
    out = []
    n = len(pts)
    for i in range(n):
        p = Vector(pts[i]); a = Vector(pts[i - 1]); b = Vector(pts[(i + 1) % n])
        u = (a - p).normalized(); v = (b - p).normalized()
        ang = u.angle(v)
        t = min(r / math.tan(ang / 2), (a - p).length * 0.45, (b - p).length * 0.45)
        rr = t * math.tan(ang / 2)
        c = p + (u + v).normalized() * (rr / math.sin(ang / 2))
        s = p + u * t - c; e = p + v * t - c
        a0 = math.atan2(s.y, s.x); a1 = math.atan2(e.y, e.x)
        d = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
        for k in range(segs + 1):
            x = a0 + d * k / segs
            out.append((c.x + rr * math.cos(x), c.y + rr * math.sin(x)))
    return out


def inset(pts, m):
    """Inset a convex polygon by m; None if it is too thin."""
    n = len(pts)
    c = sum((Vector(p) for p in pts), Vector((0, 0))) / n
    lines = []
    for i in range(n):
        a = Vector(pts[i]); b = Vector(pts[(i + 1) % n])
        d = (b - a).normalized(); nrm = Vector((-d.y, d.x))
        if nrm.dot(c - a) < 0:
            nrm = -nrm
        if nrm.dot(c - a) < m + 7:
            return None
        lines.append((a + nrm * m, d))
    out = []
    for i in range(n):
        (p1, d1), (p2, d2) = lines[i - 1], lines[i]
        den = d1.x * d2.y - d1.y * d2.x
        t = ((p2.x - p1.x) * d2.y - (p2.y - p1.y) * d2.x) / den
        out.append(tuple(p1 + d1 * t))
    return out


def offset_poly(pts, d):
    """Move every edge of a simple polygon inward by d (logo pixels)."""
    n = len(pts)
    area = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))
    sg = 1 if area > 0 else -1
    lines = []
    for i in range(n):
        a = Vector(pts[i]); b = Vector(pts[(i + 1) % n])
        d1 = (b - a).normalized()
        lines.append((a + Vector((-d1.y, d1.x)) * sg * d, d1))
    out = []
    for i in range(n):
        (p1, d1), (p2, d2) = lines[i - 1], lines[i]
        den = d1.x * d2.y - d1.y * d2.x
        t = ((p2.x - p1.x) * d2.y - (p2.y - p1.y) * d2.x) / den
        out.append(tuple(p1 + d1 * t))
    return out


def fil(pts, r):
    return [w(p) for p in fillet(pts, r, 5)]


def openings(tris, margin, rnd):
    """Inset, round-cornered openings; None where a cell is too thin to cut."""
    out = []
    for t in tris:
        q = inset(t, margin)
        out.append([w(p) for p in fillet(q, rnd, 5)] if q else None)
    return out


OUTLINE = [w(p) for p in fillet(V, 9, 6)]


def link(ob, mat=None):
    bpy.context.scene.collection.objects.link(ob)
    if mat:
        ob.data.materials.append(mat)
    ob.parent = ROOT
    return ob


def plate(name, outer, holes, z0, z1, mat, bevel=0.018):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '2D'
    cu.fill_mode = 'BOTH'
    for loop in [outer] + holes:
        sp = cu.splines.new('POLY')
        sp.points.add(len(loop) - 1)
        for i, (x, y) in enumerate(loop):
            sp.points[i].co = (x, y, 0, 1)
        sp.use_cyclic_u = True
    cu.extrude = (z1 - z0) / 2 - bevel
    cu.bevel_depth = bevel
    cu.bevel_resolution = 1
    cu.offset = -bevel
    ob = bpy.data.objects.new(name, cu)
    ob.location.z = (z0 + z1) / 2
    return link(ob, mat)


def circle(cx, cy, r, n=72):
    return [w((cx + r * math.cos(2 * math.pi * k / n), cy + r * math.sin(2 * math.pi * k / n))) for k in range(n)]


def cyl(name, px, r, z0, z1, mat, verts=48):
    x, y = w(px)
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=z1 - z0, location=(x, y, (z0 + z1) / 2))
    ob = bpy.context.object
    ob.name = name
    if verts > 8:
        for p in ob.data.polygons:
            p.use_smooth = len(p.vertices) == 4
    bpy.context.scene.collection.objects.unlink(ob) if ob.name in bpy.context.scene.collection.objects else None
    for c in ob.users_collection:
        c.objects.unlink(ob)
    return link(ob, mat)


def mat(name, color, metallic=0.0, rough=0.5, emit=None, strength=0.0, transmission=0.0, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Metallic'].default_value = metallic
    b.inputs['Roughness'].default_value = rough
    b.inputs['Transmission Weight'].default_value = transmission
    b.inputs['Coat Weight'].default_value = coat
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = strength
    return m


def light(loc, energy, size, color=(1, 1, 1), target=(0, 0, 0)):
    d = bpy.data.lights.new("l", 'AREA')
    d.energy = energy
    d.size = size
    d.color = color
    ob = bpy.data.objects.new("l", d)
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.collection.objects.link(ob)


def reset(rot):
    global ROOT
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.render.resolution_x = sc.render.resolution_y = SIZE
    sc.render.image_settings.file_format = 'PNG'
    try:
        sc.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        pass
    wd = bpy.data.worlds.new("void")
    wd.use_nodes = True
    nt = wd.node_tree
    bg = next(n for n in nt.nodes if n.type == 'BACKGROUND')
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_WORLD')
    bg.inputs[0].default_value = (0.0035, 0.0035, 0.0045, 1)
    # the camera sees a near-black void; surfaces see a dim studio so metal has something to reflect
    studio = nt.nodes.new('ShaderNodeBackground')
    grad = nt.nodes.new('ShaderNodeTexGradient')
    grad.gradient_type = 'EASING'
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Rotation'].default_value = (0, 0, math.radians(90))
    nt.links.new(tc.outputs['Generated'], mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], grad.inputs['Vector'])
    nt.links.new(grad.outputs['Fac'], studio.inputs['Color'])
    studio.inputs['Strength'].default_value = 0.55
    lp = nt.nodes.new('ShaderNodeLightPath')
    mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(lp.outputs['Is Camera Ray'], mix.inputs['Fac'])
    nt.links.new(studio.outputs['Background'], mix.inputs[1])
    nt.links.new(bg.outputs['Background'], mix.inputs[2])
    nt.links.new(mix.outputs['Shader'], out.inputs['Surface'])
    sc.world = wd
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.lens = 85
    cam.location = (0.1, -0.1, 15.5)
    sc.collection.objects.link(cam)
    sc.camera = cam
    ROOT = bpy.data.objects.new("root", None)
    sc.collection.objects.link(ROOT)
    ROOT.rotation_euler = [math.radians(a) for a in rot]
    light((-6, 7, 9), 2600, 9)
    light((8, 3, -3), 2200, 5, (0.75, 0.86, 1.0))
    light((5, -8, 6), 350, 6)
    light((-9, -3, -2), 700, 5, (1.0, 0.8, 0.65))


KINDS = {   # tint, roughness, transmission (lower = more opaque)
    "smoke": ((0.045, 0.047, 0.055), 0.5, 1.0),
    "grey": ((0.32, 0.33, 0.36), 0.5, 0.88),
    "milk": ((0.9, 0.9, 0.9), 0.62, 0.55),
    "clear": ((0.9, 0.93, 0.95), 0.38, 1.0),
    "frost": ((0.9, 0.93, 0.95), 0.55, 1.0),
    "dusk": ((0.16, 0.165, 0.18), 0.55, 1.0),       # dark frosted cover
    "soot": ((0.02, 0.02, 0.024), 0.55, 0.9),       # near-black, slightly opaque
    "ash": ((0.2, 0.2, 0.21), 0.65, 0.6),           # dim milky grey
}


def ember(scale, strength):
    """Uneven emission: mostly dark red, with orange patches and a few hot spots."""
    mt = mat("ember", (0.02, 0.0, 0.0), 0, 0.5)
    nt = mt.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    noise = nt.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = scale
    noise.inputs['Detail'].default_value = 6
    noise.inputs['Roughness'].default_value = 0.62
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    el = ramp.color_ramp.elements
    el[0].position, el[0].color = 0.36, (0.03, 0.0, 0.0, 1)
    el[1].position, el[1].color = 0.74, (1.0, 0.42, 0.06, 1)
    for pos, col in ((0.5, (0.45, 0.02, 0.0, 1)), (0.62, (1.0, 0.1, 0.01, 1))):
        e = el.new(pos); e.color = col
    nt.links.new(tc.outputs['Object'], noise.inputs['Vector'])
    nt.links.new(noise.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = strength
    return mt


def build(back, frame, mid, cover, bezel, gap, strength, embers, lights, cells, mids, margins):
    """The C and its three dots, each a stack of separate frosted plates over a glowing sheet."""
    reset((-16, -30, 4))
    G = {k: mat(k, v[0], 0, v[1], transmission=v[2]) for k, v in KINDS.items()}
    glow = ember(embers, strength)
    for l in bpy.data.lights:
        l.energy *= lights
    out = lambda d: fil(offset_poly(V, d), 6) if d else OUTLINE
    # layer thicknesses, bottom to top; each layer sits `gap` above the one below
    z = -0.36
    def layer(name, outline, holes, th, mat, bevel=0.012):
        nonlocal z
        plate(name, outline, holes, z, z + th, mat, bevel)
        z += th + gap
        return z
    layer("back", out(0), [], 0.1, G[back], 0.025)
    layer("glow", out(7), [], 0.012, glow, 0.003)
    layer("frame", out(3), [c for c in openings(cells, margins[0], margins[1]) if c], 0.15, G[frame])
    layer("mid", out(1.5), [c for c in openings(mids, margins[2], margins[3]) if c], 0.07, G[mid])
    layer("cover", out(0), [], 0.12, G[cover], 0.03)
    top = z
    layer("bezel", out(0), [fil(offset_poly(V, 7), 5)], 0.045, G[bezel])
    for b in BOLTS:
        cyl("bolt", b, 0.06, top, top + 0.06, G["smoke"], 24)
    for (x, y, r) in DOTS:
        c = lambda k, n=72: circle(x, y, r * k, n)
        z = -0.36
        layer("d_back", c(1), [], 0.1, G[back], 0.025)
        layer("d_glow", c(0.8), [], 0.012, glow, 0.003)
        layer("d_frame", c(0.95), [c(0.5)], 0.15, G[frame])
        layer("d_mid", c(0.98), [c(0.68)], 0.07, G[mid])
        layer("d_cover", c(1), [], 0.12, G[cover], 0.03)
        layer("d_bezel", c(1), [c(0.8)], 0.045, G[bezel])


A, B, C, D, E, F, G, H, I, J = V
K = (J[0] + (I[0] - J[0]) * 0.2366, J[1] + (I[1] - J[1]) * 0.2366)   # where two facets meet the lower-left edge


def cross(p1, p2, p3, p4):
    """Where line p1-p2 meets line p3-p4."""
    d = (p1[0] - p2[0]) * (p3[1] - p4[1]) - (p1[1] - p2[1]) * (p3[0] - p4[0])
    a = p1[0] * p2[1] - p1[1] * p2[0]
    b = p3[0] * p4[1] - p3[1] * p4[0]
    return ((a * (p3[0] - p4[0]) - (p1[0] - p2[0]) * b) / d, (a * (p3[1] - p4[1]) - (p1[1] - p2[1]) * b) / d)


M = cross(A, C, D, B)
P = cross(A, E, J, D)
Q = cross(E, I, K, F)
BLUE = [[A, M, D], [A, P, J], [J, E, K], [Q, F, I], [F, H, G]]
GREEN = [[A, B, M], [D, B, C], [A, D, E], [J, P, E], [K, F, E], [K, Q, I], [F, I, H]]

NAME = os.environ.get("NAME", "ember")
N = int(os.environ.get("FRAMES", "40"))
PICK = [int(x) for x in os.environ["ONLYF"].split(",")] if os.environ.get("ONLYF") else range(N)
PEAK = 13.0
BASE = [0.36, 0.5, 0.62, 0.74]
COOL = [(0.03, 0, 0), (0.45, 0.02, 0), (1.0, 0.1, 0.01), (1.0, 0.42, 0.06)]
HOT = [(0.05, 0, 0), (0.6, 0.03, 0), (1.0, 0.16, 0.015), (1.0, 0.6, 0.16)]

# Both frames are cut at the blue facets, which are lit; the upper frame also shows the green facets, unlit.
build("soot", "ash", "smoke", "dusk", "soot", gap=0.05, strength=PEAK, embers=3.0, lights=0.45,
          cells=BLUE, mids=BLUE + GREEN, margins=(6, 5, 9, 6))
if os.environ.get("DEVICE") in ("GPU", "BOTH"):   # Cycles on the Intel Arc GPU through oneAPI; BOTH adds the CPU
    cp = bpy.context.preferences.addons['cycles'].preferences
    cp.compute_device_type = 'ONEAPI'
    cp.refresh_devices()
    for d in cp.devices:
        d.use = d.type == 'ONEAPI' or os.environ["DEVICE"] == "BOTH"
    bpy.context.scene.cycles.device = 'GPU'
    print("GPU", [d.name for d in cp.devices if d.use])
mt = next(x for x in bpy.data.materials if x.name.startswith("ember"))
nt = mt.node_tree
bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
ramp = next(n for n in nt.nodes if n.type == 'VALTORGB')
el = ramp.color_ramp.elements

# PALETTE: one name, "a+b" (two colours in soft patches) or "a/b" (a at lower left fading to b at upper right).
P4 = {
    "ember": HOT,
    "blue": [(0, 0.004, 0.05), (0.0, 0.06, 0.6), (0.02, 0.28, 1.0), (0.25, 0.68, 1.0)],
    "teal": [(0, 0.03, 0.02), (0.0, 0.38, 0.24), (0.0, 0.95, 0.5), (0.3, 1.0, 0.72)],
    "violet": [(0.02, 0, 0.04), (0.3, 0.0, 0.55), (0.68, 0.05, 1.0), (1.0, 0.45, 0.92)],
}
PAL = os.environ.get("PALETTE", "ember")
sep = "+" if "+" in PAL else "/" if "/" in PAL else None
names = PAL.split(sep) if sep else [PAL]


def cooler(h):
    return COOL if h is HOT else [tuple(c * k for c in col) for col, k in zip(h, (0.6, 0.75, 0.95, 0.75))]


RAMPS = [(el, cooler(P4[names[0]]), P4[names[0]])]
NODES = [ramp]
if sep:
    noise = next(n for n in nt.nodes if n.type == 'TEX_NOISE')
    tc = next(n for n in nt.nodes if n.type == 'TEX_COORD')
    r2 = nt.nodes.new('ShaderNodeValToRGB')
    e2 = r2.color_ramp.elements
    while len(e2) < 4:
        e2.new(0.5)
    nt.links.new(noise.outputs['Fac'], r2.inputs['Fac'])
    RAMPS.append((e2, cooler(P4[names[1]]), P4[names[1]]))
    NODES.append(r2)
    sharp = nt.nodes.new('ShaderNodeValToRGB')
    if sep == "+":
        n2 = nt.nodes.new('ShaderNodeTexNoise')
        n2.inputs['Scale'].default_value = 1.1
        n2.inputs['Detail'].default_value = 1.5
        nt.links.new(tc.outputs['Object'], n2.inputs['Vector'])
        nt.links.new(n2.outputs['Fac'], sharp.inputs['Fac'])
        sharp.color_ramp.elements[0].position, sharp.color_ramp.elements[1].position = 0.43, 0.57
    else:
        xyz = nt.nodes.new('ShaderNodeSeparateXYZ')
        add = nt.nodes.new('ShaderNodeMath')
        nt.links.new(tc.outputs['Generated'], xyz.inputs[0])
        nt.links.new(xyz.outputs[0], add.inputs[0])
        nt.links.new(xyz.outputs[1], add.inputs[1])
        nt.links.new(add.outputs[0], sharp.inputs['Fac'])
        sharp.color_ramp.elements[0].position, sharp.color_ramp.elements[1].position = 0.7, 1.3 / 2 + 0.45
        sharp.color_ramp.elements[0].position, sharp.color_ramp.elements[1].position = 0.38, 0.62
        add.operation = 'ADD'
        half = nt.nodes.new('ShaderNodeMath'); half.operation = 'MULTIPLY'; half.inputs[1].default_value = 0.5
        nt.links.new(add.outputs[0], half.inputs[0]); nt.links.new(half.outputs[0], sharp.inputs['Fac'])
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    cols = [x for x in mix.inputs if x.type == 'RGBA']
    nt.links.new(sharp.outputs['Color'], next(x for x in mix.inputs if x.type == 'VALUE'))
    nt.links.new(ramp.outputs['Color'], cols[0]); nt.links.new(r2.outputs['Color'], cols[1])
    nt.links.new(next(x for x in mix.outputs if x.type == 'RGBA'), bsdf.inputs['Emission Color'])

# STAGGER=1: each lit panel (five facets, three dots) starts its fade at its own time. A small map holds
# every point's start time (that of the nearest panel), and the material works out its own glow from a
# single clock value, so one material still serves every panel.
CLOCK = None
if os.environ.get("STAGGER"):
    import numpy as np
    ORDER = {                                 # panel numbers: 0-4 the facets from top arm to bottom arm, 5-7 the dots
        "scatter": [1, 7, 4, 5, 0, 3, 6, 2],  # jumps about: big upper-left facet, large dot, bottom arm, small dot ...
    }.get(os.environ["STAGGER"], [4, 3, 2, 1, 0, 5, 6, 7])   # default: bottom arm, round the C, then dots small to large
    SPREAD, DUR = 0.55, 0.45                  # last panel starts at SPREAD; each fade lasts DUR (of the whole run)
    R = 300
    px = (np.arange(R) + 0.5) * 600 / R
    X, Y = np.meshgrid(px, 600 - px)          # image rows run bottom to top, logo pixels top to bottom
    dist = []
    for tri in BLUE:
        d = np.full(X.shape, 1e9); inside = np.ones(X.shape, bool)
        turn = (tri[1][0] - tri[0][0]) * (tri[2][1] - tri[0][1]) - (tri[1][1] - tri[0][1]) * (tri[2][0] - tri[0][0])
        for (ax, ay), (bx, by) in zip(tri, tri[1:] + tri[:1]):
            ex, ey = bx - ax, by - ay
            u = np.clip(((X - ax) * ex + (Y - ay) * ey) / (ex * ex + ey * ey), 0, 1)
            d = np.minimum(d, np.hypot(X - ax - u * ex, Y - ay - u * ey))
            inside &= (ex * (Y - ay) - ey * (X - ax)) * turn >= 0
        dist.append(np.where(inside, 0, d))
    for (cx, cy, r) in DOTS:
        dist.append(np.maximum(0, np.hypot(X - cx, Y - cy) - r))
    start = np.zeros(len(ORDER))
    for k, i in enumerate(ORDER):
        start[i] = SPREAD * k / (len(ORDER) - 1)
    grey = start[np.argmin(np.stack(dist), axis=0)]
    img = bpy.data.images.new("fade-start", R, R, alpha=False)
    img.colorspace_settings.name = 'Non-Color'
    img.pixels.foreach_set(np.dstack([grey, grey, grey, np.ones_like(grey)]).astype(np.float32).ravel())
    img.pack()

    new = nt.nodes.new
    tc = next(n for n in nt.nodes if n.type == 'TEX_COORD')
    noise = next(n for n in nt.nodes if n.type == 'TEX_NOISE')
    mp = new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1 / (600 * S), 1 / (600 * S), 1)
    mp.inputs['Location'].default_value = (0.5, 0.5, 0)
    tex = new('ShaderNodeTexImage'); tex.image = img; tex.extension = 'EXTEND'; tex.interpolation = 'Closest'
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], tex.inputs['Vector'])
    CLOCK = new('ShaderNodeValue')

    def calc(op, a, b=None, c=None):
        n = new('ShaderNodeMath'); n.operation = op
        for sock, v in zip(n.inputs, (a, b, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                sock.default_value = v
            else:
                nt.links.new(v, sock)
        return n.outputs[0]

    mr = new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'
    nt.links.new(CLOCK.outputs[0], mr.inputs['Value'])
    nt.links.new(tex.outputs['Color'], mr.inputs['From Min'])
    nt.links.new(calc('ADD', tex.outputs['Color'], DUR), mr.inputs['From Max'])
    e_loc = mr.outputs['Result']
    nt.links.new(calc('MULTIPLY', calc('POWER', e_loc, 1.3), PEAK), bsdf.inputs['Emission Strength'])
    fac = calc('SUBTRACT', noise.outputs['Fac'], calc('MULTIPLY_ADD', e_loc, -0.23, 0.2))   # same as sliding the ramp stops
    for node, (els, cool, hot) in zip(NODES, RAMPS):
        targets = [l.to_socket for l in node.outputs['Color'].links]
        twin = new('ShaderNodeValToRGB'); te = twin.color_ramp.elements
        while len(te) < 4:
            te.new(0.5)
        for i in range(4):
            els[i].position = te[i].position = BASE[i]
            els[i].color, te[i].color = hot[i] + (1,), cool[i] + (1,)
        nt.links.new(fac, node.inputs['Fac']); nt.links.new(fac, twin.inputs['Fac'])
        mx = new('ShaderNodeMix'); mx.data_type = 'RGBA'
        cs = [x for x in mx.inputs if x.type == 'RGBA']
        nt.links.new(e_loc, next(x for x in mx.inputs if x.type == 'VALUE'))
        nt.links.new(twin.outputs['Color'], cs[0]); nt.links.new(node.outputs['Color'], cs[1])
        for t in targets:
            nt.links.new(next(x for x in mx.outputs if x.type == 'RGBA'), t)

for f in PICK:
    t = f / (N - 1)
    if CLOCK:
        CLOCK.outputs[0].default_value = t
        if os.environ.get("SAVE"):
            CLOCK.outputs[0].keyframe_insert("default_value", frame=f)
        else:
            bpy.context.scene.render.filepath = f"{OUT}/{NAME}-{f:03d}.png"
            bpy.ops.render.render(write_still=True)
            print("DONE", f)
        continue
    e = t * t * (3 - 2 * t)
    bsdf.inputs['Emission Strength'].default_value = PEAK * e ** 1.3
    shift = 0.2 * (1 - e) - 0.03 * e
    for el, cool, hot in RAMPS:
        for i in (3, 2, 1, 0) if shift > 0 else (0, 1, 2, 3):
            el[i].position = min(0.99, BASE[i] + shift)
        for i in range(4):
            el[i].color = tuple(a + (b - a) * e for a, b in zip(cool[i], hot[i])) + (1,)
    if os.environ.get("SAVE"):
        bsdf.inputs['Emission Strength'].keyframe_insert("default_value", frame=f)
        for el, cool, hot in RAMPS:
            for i in range(4):
                el[i].keyframe_insert("position", frame=f)
                el[i].keyframe_insert("color", frame=f)
        continue
    bpy.context.scene.render.filepath = f"{OUT}/{NAME}-{f:03d}.png"
    bpy.ops.render.render(write_still=True)
    print("DONE", f)

if os.environ.get("SAVE"):
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 0, N - 1
    sc.frame_set(N - 1)
    bpy.ops.wm.save_as_mainfile(filepath=os.environ["SAVE"])
    print("SAVED", os.environ["SAVE"])
