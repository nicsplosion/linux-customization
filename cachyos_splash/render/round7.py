# Round 7: design 3L (split cells, all softly glowing) with black metal/plastic parts mixed in.
# Run: blender -b -P round7.py -- <out_dir> <font_file> [size] [samples] [variant ...]
import bpy, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_concepts as m
import round2 as r2
import round5 as r5

V, F = m.V, r2.F
HOW = [r5.split2, r5.whole, r5.split4, r5.whole, r5.split3, r5.whole, r5.split2, r5.split4]
CELLS = [c for t, f in zip(r5.TRIS, HOW) for c in f(t)]
CAPS = [[V[1], V[2], (V[2][0] - 36, V[2][1]), (V[1][0] - 36, V[1][1])],
        [V[6], V[7], (V[7][0] - 36, V[7][1]), (V[6][0] - 36, V[6][1])]]
KNUCKLE = [(17, 298), (37, 263), (60, 298), (37, 333)]


def build(panels=(), exo=False, clamps=False, cap=36, mark=True, knuckle=True, bezel=True,
          how=None, web=8, rough=0.56, strength=3.2, bezel_w=7, black_bolts=False):
    m.reset((-16, -30, 4))
    M = r2.Mats()
    CELLS = [c for t, f in zip(r5.TRIS, how or HOW) for c in f(t)]
    plastic = m.mat("plastic", (0.02, 0.02, 0.022), 0.0, 0.45)
    glow = m.mat("glow", (1, 0.06, 0.01), 0, 0.4, (1.0, 0.06, 0.01), strength)
    frost = m.mat("frost", (0.9, 0.93, 0.95), 0, rough, transmission=1.0)
    m.plate("back", m.OUTLINE, [], -0.32, F, M.black, 0.025)
    for t in CELLS:
        q = m.inset(t, web - 2)
        if q:
            m.plate("lit", [m.w(p) for p in m.fillet(q, 3, 4)], [], F, F + 0.02, glow, 0.003)
    m.plate("frame", m.OUTLINE, [c for c in r5.cells(CELLS, web, 5) if c], F + 0.02, -0.03, M.black, 0.012)
    m.plate("cover", m.OUTLINE, [], 0.07, 0.2, frost, 0.03)
    # black trim: a bezel around the cover, caps over both arm ends, a knuckle on the left point
    if bezel:
        m.plate("bezel", m.OUTLINE, [r2.fil(r2.offset_poly(V, bezel_w), 5)], 0.19, 0.235, M.black, 0.012)
    caps = [[a, b, (b[0] - cap, b[1]), (a[0] - cap, a[1])] for a, b in ((V[1], V[2]), (V[6], V[7]))] if cap else []
    for c in caps:
        m.plate("cap", r2.fil(r2.offset_poly(c, -3), 4), [], -0.35, 0.26, plastic, 0.03)
        cx = sum(p[0] for p in c) / 4; cy = sum(p[1] for p in c) / 4
        if mark:
            m.plate("mark", r2.fil(r2.orect((cx, cy), (-0.5, 0.87), 20, 1.8), 1), [], 0.26, 0.264, M.paint, 0.001)
    if knuckle:
        m.plate("knuckle", r2.fil(r2.offset_poly(KNUCKLE, -3), 4), [], -0.35, 0.26, plastic, 0.03)
        m.cyl("kpin", (37, 298), 0.06, 0.26, 0.29, M.steel, 6)
    if exo:   # an outer black truss over the cover, following the eight large triangles
        m.plate("exo", m.OUTLINE, [c for c in r5.cells(r5.TRIS, 10, 7) if c], 0.2, 0.25, M.black, 0.015)
    for i in panels:   # some cells capped with bolted black plates
        q = m.inset(CELLS[i], 6)
        if q:
            m.plate("panel", [m.w(p) for p in m.fillet(q, 4, 4)], [], 0.2, 0.24, M.black, 0.012)
            cx = sum(p[0] for p in q) / 3; cy = sum(p[1] for p in q) / 3
            m.cyl("pbolt", (cx, cy), 0.04, 0.24, 0.255, M.steel, 6)
    if clamps:   # bolted straps across the two bends
        for p, q2 in ((V[0], V[3]), (V[8], V[5])):
            mx, my = (p[0] + q2[0]) / 2, (p[1] + q2[1]) / 2
            d = (q2[0] - p[0], q2[1] - p[1])
            m.plate("strap", r2.fil(r2.orect((mx, my), d, 58, 7), 4), [], 0.2, 0.25, plastic, 0.012)
            for s in (-0.38, 0.38):
                m.cyl("sbolt", (mx + d[0] * s, my + d[1] * s), 0.04, 0.25, 0.265, M.steel, 6)
    for b in m.BOLTS:
        m.bolt(b, 0.235, M.black if black_bolts else M.steel, M.black, 0.065, 0.03)
    for (x, y, r) in m.DOTS:   # black pucks with a small frosted window
        m.plate("puck", m.circle(x, y, r), [m.circle(x, y, r * 0.62)], F, 0.22, plastic, 0.03)
        m.plate("base", m.circle(x, y, r), [], -0.32, F, plastic, 0.025)
        m.plate("core", m.circle(x, y, r * 0.5), [], F, F + 0.03, glow, 0.005)
        m.plate("lens", m.circle(x, y, r * 0.61), [], 0.02, 0.17, frost, 0.02)


VARIANTS = [
    ("3l-trim", lambda: build()),
    ("3l-panels", lambda: build(panels=(0, 5, 9, 13, 16), clamps=True)),
    ("3l-exo", lambda: build(exo=True)),
    ("3l-lite-a", lambda: build(cap=0, knuckle=False)),
    ("3l-lite-b", lambda: build(cap=16, mark=False, knuckle=False)),
    ("lite-a2", lambda: build(cap=0, knuckle=False, web=10,
                              how=[r5.whole, r5.split3, r5.split2, r5.split4, r5.whole, r5.split2, r5.split4, r5.split2])),
    ("lite-a3", lambda: build(cap=0, knuckle=False, rough=0.48, black_bolts=True)),
    ("lite-a4", lambda: build(cap=0, knuckle=False, web=9, strength=2.4, bezel_w=4.5,
                              how=[r5.split4, r5.split2, r5.whole, r5.split3, r5.split2, r5.split4, r5.whole, r5.split3])),
    ("3l-lite-c", lambda: build(cap=16, mark=False, bezel=False)),
]
if __name__ == "__main__":
    m.render_all(VARIANTS)
