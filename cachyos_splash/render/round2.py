# Round 2: the frosted shell (concept 3) with a mechanical interior, seams and hinges; one exploded take (concept 4).
# Run: blender -b -P round2.py -- <out_dir> <font_file> [size] [samples] [variant ...]
import bpy, sys, os, math
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_concepts as m

V, S = m.V, m.S
F = -0.22          # cavity floor
QUADS = {"A": [V[0], V[1], V[2], V[3]], "B": [V[0], V[3], V[4], V[9]],
         "C": [V[9], V[4], V[5], V[8]], "D": [V[8], V[5], V[6], V[7]]}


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
    return [m.w(p) for p in m.fillet(pts, r, 5)]


def orect(c, d, hl, hw):
    c = Vector(c); d = Vector(d).normalized(); n = Vector((-d.y, d.x))
    return [tuple(c + d * hl + n * hw), tuple(c - d * hl + n * hw), tuple(c - d * hl - n * hw), tuple(c + d * hl - n * hw)]


def box(c, wd, ht, z0, z1, mat, d=(1, 0), r=1.5, bevel=0.006):
    return m.plate("box", fil(orect(c, d, wd / 2, ht / 2), r), [], z0, z1, mat, bevel)


def rod(p0, p1, r, z, mat, verts=24):
    a = Vector((*m.w(p0), z)); b = Vector((*m.w(p1), z)); d = b - a
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=d.length, location=(a + b) / 2)
    ob = bpy.context.object
    ob.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    for p in ob.data.polygons:
        p.use_smooth = len(p.vertices) == 4
    for c in list(ob.users_collection):
        c.objects.unlink(ob)
    return m.link(ob, mat)


def cable(pts, z, r, mat):
    cu = bpy.data.curves.new("cable", 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = r
    cu.bevel_resolution = 4
    sp = cu.splines.new('BEZIER')
    sp.bezier_points.add(len(pts) - 1)
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = (*m.w(p), z)
        bp.handle_left_type = bp.handle_right_type = 'AUTO'
    return m.link(bpy.data.objects.new("cable", cu), mat)


def frost_mat(rough, clear, tint=(0.9, 0.93, 0.95)):
    mt = m.mat("frost", tint, 0, rough, transmission=1.0)
    nt = mt.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    mix = nt.nodes.new('ShaderNodeMixShader')
    mix.inputs['Fac'].default_value = clear
    nt.links.new(b.outputs[0], mix.inputs[1])
    nt.links.new(tr.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs['Surface'])
    return mt


class Mats:
    def __init__(self):
        self.black = m.mat("black", (0.016, 0.016, 0.018), 0.85, 0.4)
        self.dark = m.mat("dark", (0.045, 0.047, 0.052), 0.9, 0.5)
        self.alu = m.mat("alu", (0.62, 0.63, 0.65), 1.0, 0.33)
        self.steel = m.mat("steel", (0.55, 0.55, 0.58), 1.0, 0.25)
        self.brass = m.mat("brass", (0.9, 0.62, 0.25), 1.0, 0.22)
        self.copper = m.mat("copper", (0.95, 0.3, 0.06), 1.0, 0.32)
        self.pcb = m.mat("pcb", (0.012, 0.035, 0.03), 0.0, 0.5)
        self.gold = m.mat("gold", (1.0, 0.72, 0.25), 1.0, 0.25)
        self.glow = m.mat("glow", (1, 0.1, 0.03), 0, 0.4, (1.0, 0.13, 0.04), 13)
        self.white = m.mat("strip", (1, 1, 1), 0, 0.4, (1.0, 0.97, 0.92), 10)
        self.teal = m.mat("led", (0, 1, 0.8), 0, 0.4, (0.0, 1.0, 0.75), 20)
        self.cab_o = m.mat("cab_o", (1.0, 0.27, 0.02), 0, 0.45)
        self.cab_w = m.mat("cab_w", (0.8, 0.8, 0.78), 0, 0.45)
        self.ink = m.mat("ink", (0.02, 0.02, 0.02), 0, 0.5)
        self.paint = m.mat("paint", (0.85, 0.85, 0.83), 0, 0.6)


def tub(M, dz):
    m.plate("floor", m.OUTLINE, [], dz - 0.32, dz + F, M.black, 0.025)
    m.plate("wall", m.OUTLINE, [fil(offset_poly(V, 8), 5)], dz + F, dz + 0.06, M.black, 0.012)
    # brass contact pins out of the two arm ends
    for a, b in (((370, 125), (410, 125)), ((346, 165), (386, 165)), ((436, 440), (476, 440)), ((413, 480), (453, 480))):
        rod(a, b, 0.032, dz - 0.08, M.brass)


def internals(M, dz):
    f = dz + F
    m.plate("chassis", fil(offset_poly(V, 10), 4), [], f, f + 0.012, M.dark, 0.003)
    # top arm: heat sink and a column of contacts
    box((282, 140), 118, 70, f, f + 0.05, M.dark)
    for x in range(232, 335, 12):
        box((x, 140), 4.5, 62, f + 0.05, f + 0.25, M.alu, r=1, bevel=0.004)
    for y in range(114, 172, 11):
        box((212, y), 7, 5, f, f + 0.03, M.gold, r=0.5, bevel=0.002)
    # upper diagonal: backlit rotor
    c = (124, 222)
    m.plate("rotor_glow", m.circle(*c, 37), [], f + 0.012, f + 0.03, M.glow, 0.002)
    m.plate("rotor_ring", m.circle(*c, 42), [m.circle(*c, 35)], f + 0.03, f + 0.22, M.alu, 0.012)
    for k in range(14):
        a = 2 * math.pi * k / 14
        rad = Vector((math.cos(a), math.sin(a)))
        swept = Vector((math.cos(a + 0.5), math.sin(a + 0.5)))
        box(Vector(c) + rad * 23, 24, 3, f + 0.06, f + 0.17, M.dark, d=swept, r=0.8, bevel=0.003)
    m.cyl("hub", c, 0.11, f + 0.03, f + 0.26, M.brass)
    m.cyl("hub_socket", c, 0.05, f + 0.24, f + 0.262, M.black, 6)
    u = Vector((0.5, -0.866)); n = Vector((0.866, 0.5))
    m.plate("bar", fil(orect(Vector((17, 298)) + u * 122 + n * 13, u, 77, 2.5), 2), [], f, f + 0.2, M.glow, 0.004)
    # lower diagonal: three cells
    dc = Vector((0.4987, 0.8667)); nc = Vector((0.8667, -0.4987)); cc = Vector((122, 384))
    for k in (-27, 0, 27):
        p = cc + nc * k
        rod(p - dc * 40, p + dc * 40, 0.105, f + 0.13, M.copper, 40)
        for e in (-1, 1):
            rod(p + dc * e * 40, p + dc * e * 47, 0.112, f + 0.13, M.steel, 40)
        rod(p - dc * 12, p - dc * 8, 0.108, f + 0.13, M.black, 40)
    # bottom arm: board, chips, contacts, lights
    m.plate("board", fil(offset_poly(QUADS["D"], 14), 4), [], f + 0.012, f + 0.04, M.pcb, 0.004)
    b = f + 0.04
    box((262, 458), 46, 34, b, b + 0.05, M.black)
    box((262, 458), 30, 20, b + 0.05, b + 0.056, M.paint, bevel=0.001)
    box((312, 441), 22, 20, b, b + 0.04, M.black)
    box((312, 476), 26, 13, b, b + 0.035, M.black)
    box((362, 456), 32, 40, b, b + 0.07, M.alu)
    box((228, 436), 14, 26, b, b + 0.09, M.paint)
    for p in ((216, 474), (232, 474)):
        m.cyl("cap", p, 0.055, b, b + 0.14, M.alu, 32)
    for x in range(250, 385, 10):
        box((x, 497), 5, 7, b, b + 0.008, M.gold, r=0.5, bevel=0.002)
    m.cyl("led", (398, 432), 0.03, b, b + 0.03, M.teal, 16)
    m.cyl("led", (410, 432), 0.03, b, b + 0.03, M.glow, 16)
    m.plate("bar2", fil(orect((345, 419), (1, 0), 75, 2.5), 2), [], f, f + 0.2, M.glow, 0.004)
    # harness along the inner wall, from the heat sink to the board
    path = [((330, 190), (0, -1)), ((205, 190), (-0.5, -0.87)), ((159, 244), (-0.87, -0.5)), ((127, 300), (-1, 0)),
            ((159, 358), (-0.87, 0.5)), ((197, 410), (-0.5, 0.87)), ((228, 424), (0, 1))]
    for k, mt in ((0, M.cab_o), (6.5, M.cab_w), (13, M.ink)):
        cable([(p[0] + nn[0] * k, p[1] + nn[1] * k) for p, nn in path], f + 0.05 + k * 0.004, 0.026, mt)


def machined(q, z, M):
    m.plate("panel", fil(offset_poly(q, 2.5), 6), [], z, z + 0.06, M.black, 0.01)
    m.plate("panel_top", fil(offset_poly(q, 2.5), 6), [fil(offset_poly(q, 20), 6)], z + 0.06, z + 0.12, M.black, 0.015)
    c = sum((Vector(p) for p in q), Vector((0, 0))) / 4
    d = (Vector(q[1]) - Vector(q[0])) if q is not QUADS["B"] and q is not QUADS["C"] else (Vector(q[3]) - Vector(q[0]))
    for k in (-14, 14):
        n = Vector((-d.normalized().y, d.normalized().x))
        m.plate("strip", fil(orect(c + n * k, d, 26, 2.2), 1.5), [], z + 0.06, z + 0.066, M.white, 0.001)


def covers(M, dz, kinds, frost, open_lid=False):
    z = dz + 0.07
    T = z + 0.12
    for key, q in QUADS.items():
        if key == "D" and open_lid:
            x0, yh = m.w((0, 517))
            lid = bpy.data.objects.new("lid", None)
            bpy.context.scene.collection.objects.link(lid)
            lid.parent = m.ROOT
            lid.location = (0, yh, z)
            lid.rotation_euler.x = math.radians(112)
            ob = m.plate("lid_panel", [(x, y - yh) for x, y in fil(offset_poly(q, 2.5), 6)], [], 0, 0.12, frost, 0.02)
            ob.parent = lid
            rod((165, 517), (392, 517), 0.02, z, M.brass)
            for i, x in enumerate(range(170, 380, 42)):
                rod((x, 517), (x + 38, 517), 0.05, z, M.steel if i % 2 else M.black, 32)
            continue
        if kinds.get(key) == "machined":
            machined(q, z, M)
        else:
            m.plate("cover", fil(offset_poly(q, 2.5), 6), [], z, T, frost, 0.02)
    for b in m.BOLTS:
        if open_lid and b in m.BOLTS[5:9]:
            continue
        m.bolt(b, T, M.steel, M.black, 0.065, 0.03)
    # knee hinge across the left point
    a = Vector((32, 298.3)); e = Vector((128, 299.8)); d = (e - a) / 5
    rod(a - d * 0.3, e + d * 0.3, 0.02, T + 0.025, M.brass)
    for i in range(5):
        rod(a + d * i + d * 0.06, a + d * (i + 1) - d * 0.06, 0.05, T + 0.025, M.black if i % 2 else M.steel, 32)
    # latches bridging the two bend seams
    for p, q2 in ((V[0], V[3]), (V[8], V[5])):
        if open_lid and p == V[8]:
            continue
        mid = (Vector(p) + Vector(q2)) / 2
        sd = (Vector(q2) - Vector(p)).normalized(); n = Vector((-sd.y, sd.x))
        for off in (-22, 22):
            c = mid + sd * off
            m.plate("latch", fil(orect(c, n, 19, 8), 4), [], T, T + 0.035, M.alu, 0.008)
            for s in (-11, 11):
                m.cyl("lbolt", tuple(c + n * s), 0.035, T + 0.035, T + 0.05, M.black, 6)
    if not open_lid and kinds.get("D") != "machined":
        m.text("CACHY/OS", (200, 446), T, 0.27, M.ink, 1.1)
    elif kinds.get("A") == "machined":
        pass


def dots(M, frost, dz_tub, dz_in, dz_cov):
    for (x, y, r) in m.DOTS:
        m.plate("base", m.circle(x, y, r), [], dz_tub - 0.32, dz_tub + F, M.black, 0.02)
        m.plate("wall", m.circle(x, y, r), [m.circle(x, y, r * 0.86)], dz_tub + F, dz_tub + 0.06, M.black, 0.01)
        m.plate("core", m.circle(x, y, r * 0.42), [], dz_in + F, dz_in + F + 0.2, M.glow, 0.005)
        m.plate("ring", m.circle(x, y, r * 0.72), [m.circle(x, y, r * 0.58)], dz_in + F, dz_in + F + 0.14, M.alu, 0.008)
        m.plate("lens", m.circle(x, y, r * 0.97), [], dz_cov + 0.07, dz_cov + 0.19, frost, 0.02)


def make(rot, kinds=None, rough=0.26, clear=0.32, open_lid=False, explode=0.0):
    m.reset(rot)
    M = Mats()
    frost = frost_mat(rough, clear)
    tub(M, -explode)
    internals(M, 0)
    covers(M, explode, kinds or {}, frost, open_lid)
    dots(M, frost, -explode, 0, explode)
    if explode:
        for b in m.BOLTS:
            m.cyl("standoff", b, 0.022, -explode - 0.3, explode + 0.2, M.steel, 16)


VARIANTS = [
    ("3a-vitrine", lambda: make((-16, -30, 4))),
    ("3b-halfshell", lambda: make((-16, -30, 4), {"A": "machined", "C": "machined"})),
    ("3c-service", lambda: make((-16, -30, 4), open_lid=True)),
    ("3d-exploded", lambda: make((-18, -36, 5), explode=0.75)),
]
if __name__ == "__main__":
    m.render_all(VARIANTS)
