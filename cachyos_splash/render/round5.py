# Round 5: back to the original concept 3 (few large angular cells with rounded corners under a frosted
# cover), made a little more complex: split cells, a second finer frame underneath, or stepped pockets.
# Run: blender -b -P round5.py -- <out_dir> <font_file> [size] [samples] [variant ...]
import bpy, sys, os
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_concepts as m
import round2 as r2

V, F = m.V, r2.F
TRIS = [[V[i] for i in t] for t in m.TRIS_TOP + m.TRIS_ARM]


def mid(a, b):
    return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)


def split2(t):      # longest edge to the opposite corner
    i = max(range(3), key=lambda k: (Vector(t[k]) - Vector(t[(k + 1) % 3])).length)
    a, b, c = t[i], t[(i + 1) % 3], t[(i + 2) % 3]
    return [[a, mid(a, b), c], [mid(a, b), b, c]]


def split3(t):      # from the centre to each corner
    g = ((t[0][0] + t[1][0] + t[2][0]) / 3, (t[0][1] + t[1][1] + t[2][1]) / 3)
    return [[t[0], t[1], g], [t[1], t[2], g], [t[2], t[0], g]]


def split4(t):      # corner triangles plus the middle one (last)
    ab, bc, ca = mid(t[0], t[1]), mid(t[1], t[2]), mid(t[2], t[0])
    return [[t[0], ab, ca], [ab, t[1], bc], [ca, bc, t[2]], [ab, bc, ca]]


def whole(t):
    return [t]


def cells(tris, margin, rnd):
    """Inset, round-cornered openings; None where a cell is too thin to cut."""
    out = []
    for t in tris:
        q = m.inset(t, margin)
        out.append([m.w(p) for p in m.fillet(q, rnd, 5)] if q else None)
    return out


def build(frames, glows, rough=0.56, strength=2.4, squash=0.62):
    """frames: [(tris, margin, rnd, z0, z1, material name)], top first. glows: [(tri, margin)] lit floors."""
    m.reset((-16, -30, 4))
    M = r2.Mats()
    M.graphite = m.mat("graphite", (0.1, 0.1, 0.11), 0.7, 0.5)
    M.frame = m.mat("frame", (0.3, 0.3, 0.32), 0.6, 0.5)
    glow = m.mat("glow", (1, 0.1, 0.03), 0, 0.4, (1.0, 0.12, 0.04), strength)
    frost = m.mat("frost", (0.9, 0.93, 0.95), 0, rough, transmission=1.0)
    m.plate("back", m.OUTLINE, [], -0.32, F, M.black, 0.025)
    for t, margin in glows:
        q = m.inset(t, margin)
        if q:
            m.plate("lit", [m.w(p) for p in m.fillet(q, 3, 4)], [], F, F + 0.02, glow, 0.003)
    # frames sit lower than the cover, so light spreads in the gap and the glow goes soft
    lo = F + 0.02
    frames = [(t, mg, rn, lo + (a - lo) * squash, lo + (b - lo) * squash, mt) for t, mg, rn, a, b, mt in frames]
    for tris, margin, rnd, z0, z1, mat in frames:
        m.plate("frame", m.OUTLINE, [c for c in cells(tris, margin, rnd) if c], z0, z1, getattr(M, mat), 0.012)
    m.plate("cover", m.OUTLINE, [], 0.07, 0.2, frost, 0.03)
    for b in m.BOLTS:
        m.bolt(b, 0.2, M.steel, M.black, 0.07, 0.035)
    for (x, y, r) in m.DOTS:
        m.plate("base", m.circle(x, y, r), [], -0.32, F, M.black, 0.02)
        m.plate("core", m.circle(x, y, r * 0.5), [], F, 0.05, glow, 0.005)
        m.plate("lens", m.circle(x, y, r), [], F + 0.01, 0.2, frost, 0.03)


def split_cells():
    how = [split2, whole, split4, whole, split3, whole, split2, split4]
    tris = [c for t, f in zip(TRIS, how) for c in f(t)]
    lit = tris
    build([(tris, 8, 5, F + 0.02, 0.06, "frame")], [(t, 6) for t in lit])


def two_layer():
    fine = [c for t in TRIS for c in split4(t)]
    lit = fine
    build([(TRIS, 11, 6, -0.07, 0.06, "frame"), (fine, 5, 3, F + 0.02, -0.07, "graphite")], [(t, 4) for t in lit])


def stepped():
    halves = [c for t in TRIS for c in split2(t)]
    lit = halves
    build([(TRIS, 11, 6, -0.02, 0.06, "frame"), (TRIS, 21, 5, -0.1, -0.02, "graphite"),
           (halves, 15, 3, F + 0.02, -0.1, "black")], [(t, 13) for t in lit])


VARIANTS = [("3l-split", split_cells), ("3m-twolayer", two_layer), ("3n-stepped", stepped)]
if __name__ == "__main__":
    m.render_all(VARIANTS)
