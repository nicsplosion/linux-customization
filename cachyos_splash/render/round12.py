# Round 12: the Ember B look, with the lit interior cells taken from the blue facets of the
# original CachyOS logo (the green facets stay dark).
# Run: blender -b -P round12.py -- <out_dir> <font_file> [size] [samples]
# Env: PALETTE=ember|blue|teal|violet, or "a+b" / "a/b" for two colours; VARIANT=blue|facets, FRAMES=<count> (default 40), ONLYF="39" to render just those frames.
#      STAGGER=1 starts each lit panel's fade at its own time, round the C; STAGGER=scatter uses a jumbled order.
#      DEVICE=GPU renders on the Intel Arc GPU (oneAPI) instead of the CPU; DEVICE=BOTH uses both.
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
    for (cx, cy, r) in m.DOTS:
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
    mp.inputs['Scale'].default_value = (1 / (600 * m.S), 1 / (600 * m.S), 1)
    mp.inputs['Location'].default_value = (0.5, 0.5, 0)
    tex = new('ShaderNodeTexImage'); tex.image = img; tex.extension = 'EXTEND'; tex.interpolation = 'Closest'
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], tex.inputs['Vector'])
    CLOCK = new('ShaderNodeValue')

    def math(op, a, b=None, c=None):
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
    nt.links.new(math('ADD', tex.outputs['Color'], DUR), mr.inputs['From Max'])
    e_loc = mr.outputs['Result']
    nt.links.new(math('MULTIPLY', math('POWER', e_loc, 1.3), PEAK), bsdf.inputs['Emission Strength'])
    fac = math('SUBTRACT', noise.outputs['Fac'], math('MULTIPLY_ADD', e_loc, -0.23, 0.2))   # same as sliding the ramp stops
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
            bpy.context.scene.render.filepath = f"{m.OUT}/{NAME}-{f:03d}.png"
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
    bpy.context.scene.render.filepath = f"{m.OUT}/{NAME}-{f:03d}.png"
    bpy.ops.render.render(write_still=True)
    print("DONE", f)

if os.environ.get("SAVE"):
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 0, N - 1
    sc.frame_set(N - 1)
    bpy.ops.wm.save_as_mainfile(filepath=os.environ["SAVE"])
    print("SAVED", os.environ["SAVE"])
