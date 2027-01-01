# Round 12: the Ember B look, with the lit interior cells taken from the blue facets of the
# original CachyOS logo (the green facets stay dark).
# Run: blender -b -P round12.py -- <out_dir> <font_file> [size] [samples]
# Env: VARIANT=blue|facets, FRAMES=<count> (default 40), ONLYF="39" to render just those frames.
#      SAVE=<file.blend> renders nothing: it keys the glow over frames 0..FRAMES-1 and saves the scene.
import bpy, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_concepts as m
import round10 as r10

A, B, C, D, E, F, G, H, I, J = m.V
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

VARIANT = os.environ.get("VARIANT", "facets")
NAME = os.environ.get("NAME", VARIANT)
N = int(os.environ.get("FRAMES", "40"))
PICK = [int(x) for x in os.environ["ONLYF"].split(",")] if os.environ.get("ONLYF") else range(N)
PEAK = 13.0
BASE = [0.36, 0.5, 0.62, 0.74]
COOL = [(0.03, 0, 0), (0.45, 0.02, 0), (1.0, 0.1, 0.01), (1.0, 0.42, 0.06)]
HOT = [(0.05, 0, 0), (0.6, 0.03, 0), (1.0, 0.16, 0.015), (1.0, 0.6, 0.16)]

# blue: only the blue facets are cut, in both frames. facets: the upper frame also shows the green facets, unlit.
mids = BLUE if VARIANT == "blue" else BLUE + GREEN
r10.build("soot", "ash", "smoke", "dusk", "soot", gap=0.05, strength=PEAK, embers=3.0, lights=0.45,
          cells=BLUE, mids=mids, margins=(6, 5, 9, 6))
mt = next(x for x in bpy.data.materials if x.name.startswith("ember"))
nt = mt.node_tree
bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
el = next(n for n in nt.nodes if n.type == 'VALTORGB').color_ramp.elements

for f in PICK:
    t = f / (N - 1)
    e = t * t * (3 - 2 * t)
    bsdf.inputs['Emission Strength'].default_value = PEAK * e ** 1.3
    shift = 0.2 * (1 - e) - 0.03 * e
    for i in (3, 2, 1, 0) if shift > 0 else (0, 1, 2, 3):
        el[i].position = min(0.99, BASE[i] + shift)
    for i in range(4):
        el[i].color = tuple(a + (b - a) * e for a, b in zip(COOL[i], HOT[i])) + (1,)
    if os.environ.get("SAVE"):
        bsdf.inputs['Emission Strength'].keyframe_insert("default_value", frame=f)
        for i in range(4):
            el[i].keyframe_insert("position", frame=f)
            el[i].keyframe_insert("color", frame=f)
        continue
    bpy.context.scene.render.filepath = f"{m.OUT}/{NAME}-{f:03d}.png"
    bpy.ops.render.render(write_still=True)
    print("DONE", f)

if os.environ.get("SAVE"):
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 0, N - 1
    sc.frame_set(N - 1)
    bpy.ops.wm.save_as_mainfile(filepath=os.environ["SAVE"])
    print("SAVED", os.environ["SAVE"])
