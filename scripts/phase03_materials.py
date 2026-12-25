"""Phase 3, step 2: add materials to the approved Phase 2 scene. Geometry is not touched.

blender -b --factory-startup --python-exit-code 1 -P scripts/phase03_materials.py
Opens blender/sky-kingdom_p02_v01.blend, writes blender/sky-kingdom_p03_live.blend: the editable master.
phase03_bake.py then stores the static surfaces as images and writes the fast scene, blender/sky-kingdom.blend.

PLATE materials (what the camera sees): painting x gain, where
    gain = tint x lit(with surface detail) / lit(smooth) x small local effects.
Both "lit" terms are the same Principled surface under the same lamps, so the painted light is never added twice:
a surface with no detail gives a gain of exactly 1. SKY_Strength fades the whole system back to the painting.
PROXY materials (hidden shapes that catch light later): full Principled surfaces using the same recipes.
"""
import math
import pathlib

import bpy
import numpy as np
from mathutils import Vector

ROOT = pathlib.Path(__file__).resolve().parents[1]
bpy.ops.wm.open_mainfile(filepath=str(ROOT / "blender/sky-kingdom_p02_v01.blend"))
sc = bpy.context.scene
cam = sc.camera
W, H = 1672, 941
F = cam.data.lens / 36 * W
HOR = cam.data.shift_y * W + H / 2
D = bpy.data


# ================================================================ small node helper
class T:
    """Thin wrapper: every call makes one node and returns its output socket. Numbers and sockets mix freely."""

    def __init__(s, nt):
        s.nt, s.N, s.L, s.x = nt, nt.nodes, nt.links, 0

    def new(s, kind, **a):
        n = s.N.new(kind)
        for k, v in a.items():
            setattr(n, k, v)
        n.location = (s.x % 2600, -(s.x // 2600) * 320)
        s.x += 190
        return n

    def put(s, v, sock):
        if v is None:
            return
        if isinstance(v, bpy.types.NodeSocket):
            s.L.new(v, sock)
        else:
            sock.default_value = v

    def m(s, op, a, b=None, c=None, clamp=False):
        n = s.new("ShaderNodeMath", operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)):
            s.put(v, n.inputs[i])
        return n.outputs[0]

    def v(s, op, a, b=None, scale=None):
        n = s.new("ShaderNodeVectorMath", operation=op)
        s.put(a, n.inputs[0])
        s.put(b, n.inputs[1])
        if scale is not None:
            s.put(scale, n.inputs["Scale"])
        return n.outputs["Value"] if op in ("DOT_PRODUCT", "LENGTH") else n.outputs["Vector"]

    def xyz(s, x, y, z):
        n = s.new("ShaderNodeCombineXYZ")
        for i, v in enumerate((x, y, z)):
            s.put(v, n.inputs[i])
        return n.outputs[0]

    def sep(s, v):
        n = s.new("ShaderNodeSeparateXYZ")
        s.put(v, n.inputs[0])
        return n.outputs

    def lerp(s, a, b, f):
        """Vector or colour a to b by f."""
        n = s.new("ShaderNodeMix", data_type="VECTOR", clamp_factor=True)
        s.put(f, n.inputs[0])
        q = [i for i in n.inputs if i.type == "VECTOR" and i.name in "AB"]
        s.put(a, q[0])
        s.put(b, q[1])
        return next(o for o in n.outputs if o.type == "VECTOR")

    def step(s, x, lo, hi):
        n = s.new("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
        for k, v in (("Value", x), ("From Min", lo), ("From Max", hi)):
            s.put(v, n.inputs[k])
        return n.outputs[0]

    def noise(s, vec, detail=2.0, rough=.5, dims="2D"):
        n = s.new("ShaderNodeTexNoise", noise_dimensions=dims)
        s.put(vec, n.inputs["Vector"])
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value, n.inputs["Roughness"].default_value = 1, detail, rough
        return n.outputs[0], n.outputs[1]

    def tex(s, name, vec, color=False):
        n = s.new("ShaderNodeTexImage", extension="EXTEND")
        n.image = image(name, color)
        s.put(vec, n.inputs[0])
        return n.outputs["Color"], n.outputs["Alpha"]

    def group(s, g, **a):
        n = s.new("ShaderNodeGroup")
        n.node_tree = g
        for k, v in a.items():
            s.put(v, n.inputs[k.replace("_", " ")])
        return n.outputs

    def lum(s, c):
        return s.v("DOT_PRODUCT", c, (.2126, .7152, .0722))


def image(rel, color):
    im = D.images.load("//../" + rel, check_existing=True)
    im.colorspace_settings.name = "sRGB" if color else "Non-Color"
    im.alpha_mode = "CHANNEL_PACKED"
    return im


KIND = {"f": "NodeSocketFloat", "v": "NodeSocketVector", "c": "NodeSocketColor", "s": "NodeSocketShader"}


def group(name, ins, outs):
    """ins/outs: 'Name:type' or 'Name:f=1.0'. Returns (tree helper, input sockets dict, finish function)."""
    g = D.node_groups.new(name, "ShaderNodeTree")
    for spec, way in [(x, "INPUT") for x in ins] + [(x, "OUTPUT") for x in outs]:
        n, k = spec.split(":")
        k, _, d = k.partition("=")
        s = g.interface.new_socket(n, in_out=way, socket_type=KIND[k])
        if d:
            s.default_value = float(d)
    t = T(g)
    i = t.new("NodeGroupInput")
    o = g.nodes.new("NodeGroupOutput")
    o.location = (2900, 0)

    def done(**a):
        for k, v in a.items():
            t.put(v, o.inputs[k.replace("_", " ")])
        return g
    return t, {s.name: s for s in i.outputs if s.name}, done


# ================================================================ light for material response
def lamp(name, towards, energy, color):
    l = D.lights.new(name, "SUN")
    o = D.objects.new(name, l)
    D.collections["10_Camera_Lighting"].objects.link(o)
    o.rotation_euler = Vector(towards).to_track_quat("Z", "Y").to_euler()
    l.energy, l.color, l.use_shadow, l.angle = energy, color, False, math.radians(3)
    return o


lamp("SKY_Key", (-.70, -.42, .58), 2.2, (1, .95, .88))         # the side the painting is lit from: high left
D.objects["SKY_Sun"].data.use_shadow = False                      # cast shadows belong to Phase 6
for n in sc.world.node_tree.nodes:
    if n.type == "BACKGROUND":
        n.inputs[0].default_value, n.inputs[1].default_value = (.50, .60, .75, 1), .55
for o in sc.objects:
    if o.name.startswith("PLATE_"):
        o.visible_shadow = False

# ================================================================ master control
t, i, done = group("SKY_Strength", [], ["Strength:f", "Flower Glow:f"])
a, b = t.new("ShaderNodeValue", label="Material strength, 0 = painting only"), t.new("ShaderNodeValue", label="Flower glow")
a.name, b.name = "Strength", "Flower Glow"
a.outputs[0].default_value, b.outputs[0].default_value = 1.0, 1.0
STRENGTH = done(Strength=a.outputs[0], Flower_Glow=b.outputs[0])

# ================================================================ surface recipes
# size: feature size in picture pixels (x, y). Smallest octave stays at 3 px or more, so detail cannot shimmer.
# tint A and B average to 1. bump: how far detail tips the surface.
RECIPE = {
    "rock":  dict(size=(20, 31), detail=3, a=(.930, .940, .960), b=(1.070, 1.060, 1.040), rough=(.76, .94), bump=.95),
    "moss":  dict(size=(6, 5), detail=1, a=(.900, .955, .930), b=(1.100, 1.045, 1.070), rough=(.90, 1.0), bump=.80),
    "soil":  dict(size=(8, 7), detail=1, a=(.950, .950, .950), b=(1.050, 1.050, 1.050), rough=(.86, .98), bump=.70),
    "grass": dict(size=(6, 13), detail=1, a=(.930, .955, .940), b=(1.070, 1.045, 1.060), rough=(.52, .70), bump=.50),
    "stone": dict(size=(9, 11), detail=1.5, a=(.960, .962, .968), b=(1.040, 1.038, 1.032), rough=(.72, .90), bump=.80),
    "bark":  dict(size=(9, 15), detail=1.5, a=(.945, .950, .955), b=(1.055, 1.050, 1.045), rough=(.80, .95), bump=.85),
    "leaf":  dict(size=(11, 10), detail=1, a=(.930, .955, .945), b=(1.070, 1.045, 1.055), rough=(.42, .60), bump=.45),
    "fall":  dict(size=(7, 70), detail=1, a=(.970, .968, .965), b=(1.030, 1.032, 1.035), rough=(.30, .60), bump=.45),
}
G = {}
for k, r in RECIPE.items():
    t, i, done = group("MAT_" + k, ["Pixel:v"], ["Tint:v", "Rough:f", "Bump:v", "Height:f"])
    p = t.v("DIVIDE", i["Pixel"], (*r["size"], 1))
    fac, col = t.noise(p, r["detail"])
    fac = t.step(fac, .28, .72)
    dev = t.v("SCALE", t.v("SUBTRACT", col, (.5, .5, .5)), scale=r["bump"])
    G[k] = done(Tint=t.lerp(r["a"], r["b"], fac), Rough=t.m("ADD", r["rough"][0], t.m("MULTIPLY", fac, r["rough"][1] - r["rough"][0])), Bump=dev, Height=fac)

# ---------------------------------------------------------------- splatting: weight x height, so borders break up naturally
t, i, done = group("SKY_SplatAdd", ["Sum Tint:v", "Sum Bump:v", "Sum Rough:f", "Sum:f", "Tint:v", "Bump:v", "Rough:f", "Height:f", "Weight:f"],
                   ["Sum Tint:v", "Sum Bump:v", "Sum Rough:f", "Sum:f"])
w = t.m("MULTIPLY", i["Weight"], t.m("ADD", .4, t.m("MULTIPLY", i["Height"], 1.2)))
ADD = done(Sum_Tint=t.v("ADD", i["Sum Tint"], t.v("SCALE", i["Tint"], scale=w)), Sum_Bump=t.v("ADD", i["Sum Bump"], t.v("SCALE", i["Bump"], scale=w)),
           Sum_Rough=t.m("ADD", i["Sum Rough"], t.m("MULTIPLY", i["Rough"], w)), Sum=t.m("ADD", i["Sum"], w))


def splat(t, px, parts):
    """parts: [(recipe, weight socket or 1.0)]. Returns tint, bump, roughness; weights are normalised to 1."""
    st, sb, sr, s = (.02, .02, .02), (0, 0, 0), .017, .02
    for k, w in parts:
        o = t.group(G[k], Pixel=px)
        q = t.group(ADD, Sum_Tint=st, Sum_Bump=sb, Sum_Rough=sr, Sum=s, Tint=o["Tint"], Bump=o["Bump"], Rough=o["Rough"], Height=o["Height"], Weight=w)
        st, sb, sr, s = q["Sum Tint"], q["Sum Bump"], q["Sum Rough"], q["Sum"]
    inv = t.m("DIVIDE", 1, s)
    return t.v("SCALE", st, scale=inv), t.v("SCALE", sb, scale=inv), t.m("MULTIPLY", sr, inv)


# ---------------------------------------------------------------- differential light
def principled(t, base, rough, normal, spec=.5, ior=1.45, **kw):
    n = t.new("ShaderNodeBsdfPrincipled")
    t.put(base, n.inputs["Base Color"])
    for k, v in (("Roughness", rough), ("Normal", normal), ("IOR", ior), ("Specular IOR Level", spec), *kw.items()):
        t.put(v, n.inputs[k.replace("_", " ")])
    return n.outputs[0]


def seen(t, shader):
    n = t.new("ShaderNodeShaderToRGB")
    t.L.new(shader, n.inputs[0])
    return n.outputs[0]


t, i, done = group("SKY_LightRatio", ["Normal:v", "Bump:v", "Rough:f=0.8"], ["Ratio:f"])
n1 = t.v("NORMALIZE", t.v("ADD", i["Normal"], i["Bump"]))
hi = t.lum(seen(t, principled(t, (.3, .3, .3, 1), i["Rough"], n1)))
lo = t.lum(seen(t, principled(t, (.3, .3, .3, 1), i["Rough"], i["Normal"])))
RATIO = done(Ratio=t.m("MINIMUM", t.m("MAXIMUM", t.m("DIVIDE", hi, t.m("MAXIMUM", lo, .02)), .80), 1.25))

t, i, done = group("SKY_WetSheen", ["Normal:v", "Bump:v", "Wet:f", "Paint:v"], ["Darken:f", "Sheen:v"])
nb = t.v("NORMALIZE", t.v("ADD", i["Normal"], t.v("SCALE", i["Bump"], scale=.55)))     # broad highlights: single-pixel sparkle would flicker
a = seen(t, principled(t, (0, 0, 0, 1), .38, nb, ior=1.33))
b = seen(t, principled(t, (0, 0, 0, 1), .85, i["Normal"], ior=1.45))
d = t.v("MAXIMUM", t.v("SUBTRACT", a, b), (0, 0, 0))        # only what water adds beyond dry rock, which the painting already has
d = t.v("SCALE", d, scale=t.m("MULTIPLY", i["Wet"], .8))
d = t.v("SCALE", d, scale=t.m("DIVIDE", 1, t.m("ADD", 1, t.m("MULTIPLY", t.lum(d), 16))))       # eases off towards 0.06, never clips
d = t.v("SCALE", d, scale=t.step(t.lum(i["Paint"]), .006, .06))                                # painted shadow blocks the light too
WET = done(Darken=t.m("SUBTRACT", 1, t.m("MULTIPLY", i["Wet"], .07)), Sheen=d)

# ---------------------------------------------------------------- castle recesses: a dark box behind each opening
t, i, done = group("SKY_Interior", ["Interior:v", "Pixel:v"], ["Shade:f"])
u, v, k = t.sep(i["Interior"])
px, py, _ = t.sep(i["Pixel"])
dep = 3.0                                                       # room depth, in half-widths of the opening
best = dep
for q, ray in ((u, t.m("DIVIDE", t.m("SUBTRACT", px, W / 2), F)), (v, t.m("DIVIDE", t.m("SUBTRACT", py, HOR), F))):
    q = t.m("SUBTRACT", t.m("MULTIPLY", q, 2), 1)
    wall = t.m("DIVIDE", t.m("SUBTRACT", 1, t.m("MULTIPLY", q, t.m("SIGN", ray))), t.m("MAXIMUM", t.m("ABSOLUTE", ray), .001))
    best = t.m("MINIMUM", best, wall)
top = t.m("SUBTRACT", 1, t.m("MULTIPLY", v, .4))              # the ceiling end is darker than the floor
far = t.m("MULTIPLY", t.m("DIVIDE", best, dep), top)
INTERIOR = done(Shade=t.m("SUBTRACT", 1, t.m("MULTIPLY", t.m("MULTIPLY", far, .14), k)))

# ---------------------------------------------------------------- decals, projected from an Empty (local -1..1)
DECAL = {}
for kind in ("lichen", "streak", "crack"):
    t, i, done = group("DECAL_" + kind, ["Local:v", "Seed:f"], ["Tint:v"])
    x, y, z = t.sep(i["Local"])
    fall = t.m("SUBTRACT", 1, t.step(t.v("LENGTH", t.xyz(x, t.m("MULTIPLY", y, .5), z)), .45, 1.0))
    p = t.xyz(t.m("ADD", x, i["Seed"]), z, 0)
    if kind == "lichen":
        n = t.noise(t.v("SCALE", p, scale=2.6), 1.5)[0]
        amt, col = t.step(n, .50, .60), (1.09, 1.10, 1.02)
    elif kind == "streak":
        n = t.noise(t.v("MULTIPLY", p, (3.2, .5, 1)), 1)[0]
        amt, col = t.step(n, .44, .64), (.89, .90, .92)
    else:
        q = t.v("ADD", p, t.v("SCALE", t.noise(t.v("SCALE", p, scale=2), 1)[1], scale=.5))
        n = t.new("ShaderNodeTexVoronoi", voronoi_dimensions="2D", feature="DISTANCE_TO_EDGE")
        n.inputs["Scale"].default_value = .9
        t.put(q, n.inputs["Vector"])
        amt, col = t.m("SUBTRACT", 1, t.step(n.outputs[0], .01, .07)), (.86, .86, .88)
    DECAL[kind] = done(Tint=t.lerp((1, 1, 1), col, t.m("MULTIPLY", amt, fall)))

# ---------------------------------------------------------------- air: domain-warped turbulence plus a little forward scatter
t, i, done = group("SKY_Air", ["Pixel:v"], ["Gain:v"])
warp = t.noise(t.v("DIVIDE", i["Pixel"], (190, 110, 1)), 1)[1]
den = t.noise(t.v("ADD", t.v("DIVIDE", i["Pixel"], (120, 60, 1)), t.v("SCALE", warp, scale=1.6)), 2)[0]
ds = t.v("LENGTH", t.v("DIVIDE", t.v("SUBTRACT", i["Pixel"], (279, 160, 0)), (420, 420, 1)))
fwd = t.m("MULTIPLY", t.m("SUBTRACT", 1, t.step(ds, 0, 1)), .02)
g = t.m("ADD", t.m("ADD", 1, t.m("MULTIPLY", t.m("SUBTRACT", den, .5), .10)), fwd)
AIR = done(Gain=t.v("SCALE", (1, 1, 1), scale=g))

# ---------------------------------------------------------------- pool: Fresnel light on ripples against the same on still water
t, i, done = group("SKY_Pool", ["Position:v"], ["Gain:f"])
r1 = t.noise(t.v("MULTIPLY", i["Position"], (1.6, 1.1, 0)), 2)[1]
nr = t.v("MULTIPLY", t.v("SUBTRACT", r1, (.5, .5, .5)), (.10, .10, 0))
a = seen(t, principled(t, (0, 0, 0, 1), .16, t.v("NORMALIZE", t.v("ADD", (0, 0, 1), nr)), ior=1.333))
b = seen(t, principled(t, (0, 0, 0, 1), .16, (0, 0, 1), ior=1.333))
a, b = t.lum(a), t.lum(b)                                       # (a-b)/(a+b) runs smoothly from -1 to 1, so no hard edges
d = t.m("DIVIDE", t.m("SUBTRACT", a, b), t.m("ADD", t.m("ADD", a, b), .001))
POOL = done(Gain=t.m("ADD", 1, t.m("MULTIPLY", d, .07)))

# ================================================================ decals in the scene
dec = D.collections.new("11_Decal_Projectors")
sc.collection.children.link(dec)
import json
GEO = json.load(open(ROOT / "assets/geometry/geometry.json"))["layers"]


def surface_z(layer, x, y):
    im = image(f"assets/geometry/{layer}.png", False)
    a = np.empty(W * H * 4, np.float32)
    im.pixels.foreach_get(a)
    g = GEO[layer]
    return g["near"] * (g["far"] / g["near"]) ** float(a[((H - 1 - y) * W + x) * 4])


DEC = {"ruins_near": [("lichen", 178, 262, 24, 22), ("lichen", 236, 398, 20, 14), ("streak", 122, 330, 15, 42), ("crack", 182, 330, 16, 34)],
       "bank": [("streak", 420, 655, 26, 42), ("lichen", 300, 640, 34, 26), ("crack", 345, 650, 26, 34)],
       "pool_rim": [("lichen", 930, 782, 44, 20)], "front_boulders": [("lichen", 470, 890, 26, 14)]}
EMPTY = {}
for layer, items in DEC.items():
    for n, (kind, x, y, rx, ry) in enumerate(items):
        z = surface_z(layer, x, y)
        e = D.objects.new(f"DECAL_{layer}_{n}_{kind}", None)
        e.empty_display_type, e.empty_display_size = "CUBE", 1
        e.location = (cam.location.x + (x - W / 2) / F * z, cam.location.y + z, cam.location.z + (HOR - y) / F * z)
        e.scale = (rx * z / F, .25 * z, ry * z / F)
        dec.objects.link(e)
        EMPTY.setdefault(layer, []).append((kind, e, n * 7.3 + len(layer)))

# ================================================================ assemble
A, B_, C = ("assets/materials/splat_%s.png" % c for c in "abc")
WHERE = {"rock": (A, 0), "moss": (A, 1), "soil": (A, 2), "grass": (B_, 0), "stone": (B_, 1), "bark": (B_, 2), "leaf": (C, 0)}
# layer: recipes, fade (haze hides surface response with distance), extras
PLAN = {
    "mountain": (["rock"], .35, ""), "far_lands": (["rock"], .30, ""),
    "plateau": (["rock", "grass"], .70, "wet"), "castle_ruins": (["stone", "moss"], .70, "blocks interior"),
    "ruins_near": (["stone", "leaf", "rock", "moss"], 1, "blocks wear"), "bank": (["rock", "moss", "soil", "grass"], 1, "wet glow"),
    "pool_rim": (["rock", "moss", "soil"], 1, "wet"), "front_boulders": (["rock", "moss", "soil"], 1, "wet"),
    "tree_limbs": (["bark", "moss"], 1, ""), "tree_leaves": (["leaf"], 1, "thin blocks"), "shrub": (["leaf"], 1, "blocks"),
    "near_flowers": (["leaf"], 1, "glow blocks"), "lily_pads": (["leaf"], 1, "blocks"),
    "falls": (["fall"], .8, ""), "cascade": (["fall"], 1, ""), "river_strip": (["fall"], .6, ""), "fall_far": (["fall"], .3, ""),
}


# how strongly painted relief tips each surface
FORM = {"rock": 2.2, "stone": 2.0, "bark": 2.0, "leaf": 1.1, "fall": 0}


class Maps:
    """Loads each map once per material."""

    def __init__(s, t, uv):
        s.t, s.uv, s.c = t, uv, {}

    def __call__(s, path, ch=None):
        if path not in s.c:
            c = s.t.tex(path, s.uv)[0]
            s.c[path] = (c, s.t.sep(c))
        return s.c[path][0] if ch is None else s.c[path][1][ch]


def surface(t, layer, uv):
    kinds, fade, extra = PLAN[layer]
    M = Maps(t, uv)
    x, y, _ = t.sep(uv)
    px = t.xyz(t.m("MULTIPLY", x, W), t.m("MULTIPLY", t.m("SUBTRACT", 1, y), H), 0)
    tint, bump, rough = splat(t, px, [(k, M(*WHERE[k]) if k in WHERE else 1.0) for k in kinds])
    if layer not in ("falls", "cascade", "river_strip", "fall_far"):
        fx, fy, _ = t.sep(M("assets/materials/form.png"))         # a brighter bump leans away from its own rise
        s = FORM[kinds[0]]
        bump = t.v("ADD", bump, t.xyz(t.m("MULTIPLY", t.m("SUBTRACT", fx, .5), -s), 0, t.m("MULTIPLY", t.m("SUBTRACT", fy, .5), s)))
    return M, px, tint, bump, rough, fade, extra


def scale1(t, v, f):
    return t.v("SCALE", v, scale=f)


for m in [m for m in D.materials if m.name.startswith("PLATE_")]:
    layer = m.name[6:]
    nt = m.node_tree
    paint = next(n for n in nt.nodes if n.type == "TEX_IMAGE" and "layers/" in n.image.filepath)
    em = next(n for n in nt.nodes if n.type == "EMISSION")
    uv = paint.inputs[0].links[0].from_socket
    t = T(nt)
    t.x = 2600 * 2
    ctl = None
    if layer in PLAN:
        M, px, tint, bump, rough, fade, extra = surface(t, layer, uv)
        N = t.v("NORMALIZE", t.v("SUBTRACT", t.v("SCALE", M("assets/materials/normal.png"), scale=2), (1, 1, 1)))
        gain = scale1(t, tint, t.group(RATIO, Normal=N, Bump=bump, Rough=rough)["Ratio"])
        add = None
        if "blocks" in extra:
            gain = scale1(t, gain, t.m("ADD", 1, t.m("MULTIPLY", t.m("SUBTRACT", M("assets/materials/detail.png", 0), .5), .07)))
        if "wear" in extra:
            gain = scale1(t, gain, t.m("ADD", 1, t.m("MULTIPLY", t.m("MULTIPLY", M("assets/materials/detail.png", 1), .07), t.step(t.noise(t.v("DIVIDE", px, (11, 9, 1)), 1)[0], .4, .6))))
        if "thin" in extra:                                    # sun through thin leaves, warm green, 4% at most
            gain = t.v("MULTIPLY", gain, t.v("ADD", (1, 1, 1), scale1(t, (.040, .036, .006), M("assets/materials/detail.png", 2))))
        if "interior" in extra:
            gain = scale1(t, gain, t.group(INTERIOR, Interior=M("assets/materials/interior.png"), Pixel=px)["Shade"])
        for kind, e, seed in EMPTY.get(layer, []):
            tc = t.new("ShaderNodeTexCoord", object=e)
            gain = t.v("MULTIPLY", gain, t.group(DECAL[kind], Local=tc.outputs["Object"], Seed=seed)["Tint"])
        if "wet" in extra:
            o = t.group(WET, Normal=N, Bump=bump, Wet=M(C, 1), Paint=paint.outputs["Color"])
            gain, add = scale1(t, gain, o["Darken"]), o["Sheen"]
    elif layer.startswith("cloud"):
        x, y, _ = t.sep(uv)
        px = t.xyz(t.m("MULTIPLY", x, W), t.m("MULTIPLY", t.m("SUBTRACT", 1, y), H), 0)
        gain, fade, extra, add = t.group(AIR, Pixel=px)["Gain"], 1, "", None
    elif layer == "pool":
        fade, extra, add = 1, "", None
        gain = scale1(t, (1, 1, 1), t.group(POOL, Position=t.new("ShaderNodeNewGeometry").outputs["Position"])["Gain"])
    else:
        continue                                                # sky stays exactly as painted
    ctl = t.group(STRENGTH)
    s = t.m("MULTIPLY", ctl["Strength"], fade)
    out = t.v("MULTIPLY", paint.outputs["Color"], t.lerp((1, 1, 1), gain, s))
    if add is not None:
        out = t.v("ADD", out, scale1(t, add, s))
    if "glow" in extra:                                        # petals lift by their own colour, 3% at most
        g = t.m("MULTIPLY", t.m("MULTIPLY", M(C, 2), ctl["Flower Glow"]), t.m("MULTIPLY", ctl["Strength"], .035))
        out = t.v("ADD", out, scale1(t, t.v("ADD", paint.outputs["Color"], (.02, .03, .10)), g))
    nt.links.new(out, em.inputs["Color"])

# ---------------------------------------------------------------- hidden shapes: the same recipes as full surfaces
for m in [m for m in D.materials if m.name.startswith("PROXY_")]:
    layer = m.name[6:]
    nt = m.node_tree
    old = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    mix = next(n for n in nt.nodes if n.type == "MIX_SHADER")
    uv = next(n for n in nt.nodes if n.type == "TEX_IMAGE").inputs[0].links[0].from_socket
    t = T(nt)
    t.x = 2600 * 2
    geo = t.new("ShaderNodeNewGeometry")
    if layer == "pool":
        sh = principled(t, (.012, .02, .025, 1), .05, geo.outputs["Normal"], ior=1.333)
    else:
        M, px, tint, bump, rough, fade, extra = surface(t, layer, uv)
        base = t.v("MULTIPLY", t.tex(f"assets/materials/albedo_{layer}.png", uv, True)[0], tint)
        N = t.v("NORMALIZE", t.v("ADD", geo.outputs["Normal"], bump))
        kw = {}
        if "moss" in PLAN[layer][0]:
            kw = dict(Subsurface_Weight=t.m("MULTIPLY", M(A, 1), .12), Subsurface_Scale=.02)
        if "wet" in extra:
            w = M(C, 1)
            base = scale1(t, base, t.m("SUBTRACT", 1, t.m("MULTIPLY", w, .4)))
            kw |= dict(Coat_Weight=w, Coat_Roughness=.18, Coat_IOR=1.33)
        sh = principled(t, base, rough, N, spec=.15 if PLAN[layer][0][0] == "leaf" else .5, **kw)
        if "leaf" in PLAN[layer][0]:
            tr = t.new("ShaderNodeBsdfTranslucent")
            t.put(t.v("MULTIPLY", base, (1.3, 1.5, .5)), tr.inputs["Color"])
            mx = t.new("ShaderNodeMixShader")
            t.put(t.m("MULTIPLY", M(*WHERE["leaf"]), .35), mx.inputs[0])
            t.L.new(sh, mx.inputs[1])
            t.L.new(tr.outputs[0], mx.inputs[2])
            sh = mx.outputs[0]
    nt.links.new(sh, mix.inputs[2])
    nt.nodes.remove(old)

for im in list(D.images):
    if im.users == 0:
        D.images.remove(im)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "blender/sky-kingdom_p03_live.blend"), check_existing=False)
print("NODES", {m.name: len(m.node_tree.nodes) for m in D.materials if m.name.startswith("PLATE_")})
