# Logo concepts: the CachyOS "C" as a hard-surface object floating in a dark void.
# Run: blender -b -P make_concepts.py -- <out_dir> <font_file> [size] [samples] [variant ...]
import bpy, sys, math
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
OUT, FONT = argv[0], argv[1]
SIZE = int(argv[2]) if len(argv) > 2 else 1200
SAMPLES = int(argv[3]) if len(argv) > 3 else 64
ONLY = argv[4:]

S = 0.01  # logo pixels (600 box) to scene units


def w(p):
    return ((p[0] - 300) * S, (300 - p[1]) * S)


# the C outline and its three dots, in logo pixels (y down)
V = [(137, 90), (403, 90), (338, 202), (200, 202), (143, 300),
     (200, 403), (470, 403), (405, 517), (143, 517), (17, 298)]
DOTS = [(473, 141, 17), (428, 268, 33), (540, 360, 43)]
TRIS_TOP = [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 9), (9, 4, 8), (4, 5, 8)]
TRIS_ARM = [(8, 5, 7), (5, 6, 7)]
BOLTS = [(157, 112), (378, 105), (327, 187), (188, 185), (120, 300),
         (188, 421), (445, 418), (396, 502), (158, 496), (45, 298)]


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


def pockets(tris, m=13, r=7):
    res = []
    for t in tris:
        q = inset([V[i] for i in t], m)
        if q:
            res.append([w(p) for p in fillet(q, r, 5)])
    return res


OUTLINE = [w(p) for p in fillet(V, 9, 6)]
ROOT = None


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


def sphere(name, px, r, z, mat):
    x, y = w(px)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=r, location=(x, y, z))
    ob = bpy.context.object
    for p in ob.data.polygons:
        p.use_smooth = True
    for c in ob.users_collection:
        c.objects.unlink(ob)
    return link(ob, mat)


def bolt(px, z, head, socket, r=0.085, h=0.05):
    cyl("bolt", px, r, z, z + h, head, 32)
    cyl("socket", px, r * 0.55, z + h - 0.02, z + h + 0.002, socket, 6)


def text(body, px, z, size, mat, spacing=1.0):
    cu = bpy.data.curves.new("txt", 'FONT')
    cu.body = body
    cu.font = bpy.data.fonts.load(FONT, check_existing=True)
    cu.size = size
    cu.space_character = spacing
    cu.extrude = 0.002
    ob = bpy.data.objects.new("txt", cu)
    x, y = w(px)
    ob.location = (x, y, z + 0.003)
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


def gradient(name, stops, rough=0.5):
    """Vertical gradient over the logo height (bottom to top)."""
    m = mat(name, (1, 1, 1), 0.0, rough)
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = -2.4
    mr.inputs['From Max'].default_value = 2.3
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    el = ramp.color_ramp.elements
    el[0].position, el[0].color = stops[0][0], (*stops[0][1], 1)
    el[1].position, el[1].color = stops[-1][0], (*stops[-1][1], 1)
    for pos, col in stops[1:-1]:
        e = el.new(pos)
        e.color = (*col, 1)
    nt.links.new(tc.outputs['Object'], sep.inputs[0])
    nt.links.new(sep.outputs['Y'], mr.inputs['Value'])
    nt.links.new(mr.outputs['Result'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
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


WHITE = (0.85, 0.85, 0.83)
ORANGE = (1.0, 0.27, 0.02)


def label(z, ink, small=None):
    text("CACHY", (182, 492), z, 0.66, ink, 0.96)
    text("OS-015   BLAZINGLY FAST", (203, 428), z, 0.085, small or ink, 1.25)
    text("X86-64-V3 / V4", (345, 508), z, 0.06, small or ink, 1.25)


def billet():
    reset((-20, -34, 6))
    black = mat("anodised", (0.03, 0.03, 0.034), 1.0, 0.38)
    graphite = mat("graphite", (0.09, 0.092, 0.1), 0.9, 0.5)
    steel = mat("steel", (0.6, 0.6, 0.62), 1.0, 0.25)
    brass = mat("brass", (0.9, 0.62, 0.25), 1.0, 0.22)
    ink = mat("ink", WHITE, 0, 0.6)
    red = mat("red", (0.9, 0.03, 0.02), 0, 0.5, (1, 0.05, 0.02), 1.5)
    plate("back", OUTLINE, [], -0.22, 0.0, graphite, 0.03)
    plate("front", OUTLINE, pockets(TRIS_TOP), 0.0, 0.16, black)
    for b in BOLTS:
        bolt(b, 0.16, steel, black)
    label(0.16, ink)
    text("▲", (160, 468), 0.16, 0.07, red)
    for (x, y, r) in DOTS:
        plate("knob", circle(x, y, r), [], -0.22, 0.12, black, 0.03)
        plate("ring", circle(x, y, r * 0.78), [circle(x, y, r * 0.7)], 0.12, 0.125, ink, 0.001)
        cyl("pin", (x, y), r * S * 0.28, 0.12, 0.3, brass)


def cartridge():
    reset((-14, 30, -5))
    shell = gradient("shell", [(0.0, (0.82, 0.8, 0.78)), (0.3, (0.95, 0.12, 0.03)),
                               (0.62, (1.0, 0.42, 0.02)), (1.0, (0.9, 0.86, 0.8))], 0.55)
    rubber = mat("rubber", (0.02, 0.02, 0.022), 0, 0.75)
    steel = mat("steel", (0.6, 0.6, 0.62), 1.0, 0.3)
    ink = mat("ink", (0.012, 0.012, 0.012), 0, 0.5)
    plate("back", OUTLINE, [], -0.34, -0.06, shell, 0.05)
    plate("core", OUTLINE, [], -0.06, 0.0, rubber, 0.012)
    plate("front", OUTLINE, pockets(TRIS_TOP, 14, 12), 0.0, 0.3, shell, 0.05)
    for b in (BOLTS[0], BOLTS[2], BOLTS[4], BOLTS[6], BOLTS[8]):
        cyl("pin", b, 0.03, -0.5, 0.52, steel, 24)
    label(0.3, ink)
    plate("sticker", [w(p) for p in fillet([(60, 285), (118, 285), (118, 312), (60, 312)], 4)], [], 0.3, 0.304, ink, 0.001)
    for (x, y, r) in DOTS:
        plate("dot", circle(x, y, r), [], -0.34, 0.3, shell, 0.05)
        plate("slot", circle(x, y, r * 0.45), [], 0.3, 0.303, ink, 0.001)


def frost():
    reset((-16, -30, 4))
    frosted = mat("frost", (0.9, 0.93, 0.95), 0, 0.42, transmission=1.0)
    black = mat("frame", (0.015, 0.015, 0.017), 0.8, 0.4)
    glow = mat("glow", (1, 0.1, 0.03), 0, 0.4, (1.0, 0.12, 0.04), 28)
    steel = mat("steel", (0.55, 0.55, 0.58), 1.0, 0.3)
    ink = mat("ink", (0.02, 0.02, 0.02), 0, 0.5)
    plate("back", OUTLINE, [], -0.24, -0.12, black, 0.02)
    plate("frame", OUTLINE, pockets(TRIS_TOP + TRIS_ARM, 11, 6), -0.12, 0.06, black)
    bar = [w(p) for p in fillet([(52, 262), (128, 130), (140, 137), (64, 269)], 6)]
    plate("bar", bar, [], -0.12, 0.05, glow, 0.005)
    bar2 = [w(p) for p in fillet([(215, 462), (385, 462), (385, 474), (215, 474)], 5)]
    plate("bar2", bar2, [], -0.12, 0.05, glow, 0.005)
    plate("cover", OUTLINE, [], 0.07, 0.2, frosted, 0.03)
    for b in BOLTS:
        bolt(b, 0.2, steel, black, 0.07, 0.035)
    text("CACHY/OS", (200, 446), 0.2, 0.27, ink, 1.1)
    for (x, y, r) in DOTS:
        plate("core", circle(x, y, r * 0.5), [], -0.12, 0.05, glow, 0.005)
        plate("base", circle(x, y, r), [], -0.24, -0.12, black, 0.02)
        plate("lens", circle(x, y, r), [], -0.11, 0.2, frosted, 0.03)


def exploded():
    reset((-24, -40, 8))
    white = mat("white", WHITE, 0, 0.5)
    black = mat("black", (0.014, 0.014, 0.016), 0.6, 0.42)
    orange = mat("orange", ORANGE, 0, 0.45)
    steel = mat("steel", (0.6, 0.6, 0.62), 1.0, 0.22)
    ink = mat("ink", (0.012, 0.012, 0.012), 0, 0.5)
    plate("back", OUTLINE, [], -0.95, -0.8, orange, 0.02)
    plate("mid", OUTLINE, pockets(TRIS_TOP + TRIS_ARM, 22, 8), -0.12, 0.12, black, 0.02)
    plate("front", OUTLINE, pockets(TRIS_TOP), 0.8, 0.92, white)
    for b in BOLTS:
        cyl("standoff", b, 0.028, -1.15, 1.12, steel, 24)
        bolt(b, 1.12, steel, black, 0.07, 0.05)
    label(0.92, ink)
    for (x, y, r) in DOTS:
        plate("d0", circle(x, y, r), [], -0.95, -0.8, orange, 0.02)
        plate("d1", circle(x, y, r), [circle(x, y, r * 0.55)], -0.12, 0.12, black, 0.02)
        plate("d2", circle(x, y, r), [], 0.8, 0.92, white)
        cyl("axis", (x, y), 0.02, -1.15, 1.15, steel, 16)


def lattice():
    reset((-18, 36, -6))
    sls = mat("sls", (0.8, 0.8, 0.78), 0, 0.85)
    black = mat("black", (0.014, 0.014, 0.016), 0.7, 0.4)
    orange = mat("orange", ORANGE, 0, 0.35, coat=0.6)
    ink = mat("ink", (0.012, 0.012, 0.012), 0, 0.5)
    holes = pockets(TRIS_TOP + TRIS_ARM, 10, 9)
    plate("truss", OUTLINE, holes, -0.3, 0.3, sls, 0.03)
    plate("rim_f", OUTLINE, pockets(TRIS_TOP + TRIS_ARM, 17, 6), 0.3, 0.34, black, 0.008)
    for b in BOLTS:
        bolt(b, 0.34, black, sls, 0.06, 0.03)
    tag = [w(p) for p in fillet([(250, 300), (370, 300), (370, 345), (250, 345)], 5)]
    plate("tag", tag, [], 0.1, 0.13, black, 0.008)
    text("CACHY/OS", (258, 328), 0.13, 0.15, mat("w", WHITE, 0, 0.6), 1.05)
    for (x, y, r) in DOTS:
        sphere("dot", (x, y), r * S, 0, orange)


def monolith():
    reset((-18, -38, 5))
    gun = mat("gunmetal", (0.11, 0.118, 0.13), 1.0, 0.28)
    seam = mat("seam", (0, 1, 0.8), 0, 0.4, (0.0, 1.0, 0.75), 18)
    plate("rear", OUTLINE, [], -0.34, -0.02, gun, 0.07)
    plate("seam", [w(p) for p in fillet(V, 9, 6)], [], -0.02, 0.02, seam, 0.004).scale = (0.992, 0.992, 1)
    plate("fore", OUTLINE, [], 0.02, 0.34, gun, 0.07)
    for (x, y, r) in DOTS:
        sphere("dot", (x, y), r * S, 0, gun)
        plate("halo", circle(x, y, r * 1.02), [circle(x, y, r * 0.9)], -0.012, 0.012, seam, 0.003)


VARIANTS = [("1-billet", billet), ("2-cartridge", cartridge), ("3-frost", frost),
            ("4-exploded", exploded), ("5-lattice", lattice), ("6-monolith", monolith)]


def render_all(variants):
    for name, fn in variants:
        if ONLY and name not in ONLY:
            continue
        fn()
        bpy.context.scene.render.filepath = f"{OUT}/{name}.png"
        bpy.ops.render.render(write_still=True)
        print("DONE", name)


if __name__ == "__main__":
    render_all(VARIANTS)
