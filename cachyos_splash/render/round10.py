# Round 10: Lite A rebuilt entirely from frosted glass/plastic of differing opacity, as a stack of
# separate layers. The three circles get the same stack.
# Run: blender -b -P round10.py -- <out_dir> <font_file> [size] [samples] [variant ...]
import bpy, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_concepts as m
import round2 as r2
import round5 as r5
import round7 as r7

V = m.V
CELLS = [c for t, f in zip(r5.TRIS, r7.HOW) for c in f(t)]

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
    mt = m.mat("ember", (0.02, 0.0, 0.0), 0, 0.5)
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


def build(back, frame, mid, cover, bezel, gap=0.015, strength=4.0, embers=None, lights=1.0,
          cells=None, mids=None, margins=(8, 5, 13, 7)):
    m.reset((-16, -30, 4))
    G = {k: m.mat(k, v[0], 0, v[1], transmission=v[2]) for k, v in KINDS.items()}
    glow = ember(embers, strength) if embers else m.mat("glow", (1, 0.06, 0.01), 0, 0.4, (1.0, 0.06, 0.01), strength)
    for l in bpy.data.lights:
        l.energy *= lights
    out = lambda d: r2.fil(r2.offset_poly(V, d), 6) if d else m.OUTLINE
    # layer thicknesses, bottom to top; each layer sits `gap` above the one below
    z = -0.36
    def layer(name, outline, holes, th, mat, bevel=0.012):
        nonlocal z
        m.plate(name, outline, holes, z, z + th, mat, bevel)
        z += th + gap
        return z
    layer("back", out(0), [], 0.1, G[back], 0.025)
    layer("glow", out(7), [], 0.012, glow, 0.003)
    layer("frame", out(3), [c for c in r5.cells(cells or CELLS, margins[0], margins[1]) if c], 0.15, G[frame])
    layer("mid", out(1.5), [c for c in r5.cells(mids or r5.TRIS, margins[2], margins[3]) if c], 0.07, G[mid])
    layer("cover", out(0), [], 0.12, G[cover], 0.03)
    top = z
    layer("bezel", out(0), [r2.fil(r2.offset_poly(V, 7), 5)], 0.045, G[bezel])
    for b in m.BOLTS:
        m.cyl("bolt", b, 0.06, top, top + 0.06, G["smoke"], 24)
    for (x, y, r) in m.DOTS:
        c = lambda k, n=72: m.circle(x, y, r * k, n)
        z = -0.36
        layer("d_back", c(1), [], 0.1, G[back], 0.025)
        layer("d_glow", c(0.8), [], 0.012, glow, 0.003)
        layer("d_frame", c(0.95), [c(0.5)], 0.15, G[frame])
        layer("d_mid", c(0.98), [c(0.68)], 0.07, G[mid])
        layer("d_cover", c(1), [], 0.12, G[cover], 0.03)
        layer("d_bezel", c(1), [c(0.8)], 0.045, G[bezel])


VARIANTS = [
    ("glass-a", lambda: build("smoke", "milk", "grey", "frost", "smoke")),
    ("glass-b", lambda: build("milk", "smoke", "milk", "clear", "frost")),
    ("ember-a", lambda: build("soot", "smoke", "soot", "dusk", "soot", strength=9, embers=2.2, lights=0.45)),
    ("ember-b", lambda: build("soot", "ash", "smoke", "dusk", "soot", gap=0.05, strength=9, embers=3.0, lights=0.45)),
    ("ember-c", lambda: build("soot", "smoke", "smoke", "smoke", "soot", strength=14, embers=1.6, lights=0.35)),
    ("glass-c", lambda: build("smoke", "milk", "grey", "frost", "smoke", gap=0.07)),
]
if __name__ == "__main__":
    m.render_all(VARIANTS)
