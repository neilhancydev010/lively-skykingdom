"""Phase 8 (from Phase 7.5), step 1. blender -b --factory-startup --python-exit-code 1 -P scripts/world_balance/build_wildlife_rig.py -- [render [A B STEP]]
Builds blender/wildlife-rig-p08.blend: solid storks and butterflies at their true places and sizes in front of the project's own camera, moved
by flight.py. With 'render', Cycles draws each group alone, with real sun direction, light through the wings and motion blur, into
assets/world_balance/seq (colour already multiplied by coverage, linear light). The main scene shows those frames at the right depth.
Why separate: the main scene draws one sample per pixel, which is exact for painted layers but would make a 10 px bird flicker."""
import json
import math
import pathlib
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts/world_balance")]
from flight import bird, fly
from life_config import *

bpy.ops.wm.read_factory_settings(use_empty=True)
D, sc = bpy.data, bpy.context.scene
sc.name = "WILDLIFE_RIG"
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


# ------------------------------------------------------------------ materials
def material(name, trans=0.0, rough=.6):
    m = D.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    N = nt.nodes.new
    c, d, tr, mx, o = N("ShaderNodeVertexColor"), N("ShaderNodeBsdfDiffuse"), N("ShaderNodeBsdfTranslucent"), N("ShaderNodeMixShader"), N("ShaderNodeOutputMaterial")
    c.layer_name = "Col"
    d.inputs["Roughness"].default_value = rough
    mx.inputs[0].default_value = trans
    for a, b in ((c.outputs[0], d.inputs[0]), (c.outputs[0], tr.inputs[0]), (d.outputs[0], mx.inputs[1]), (tr.outputs[0], mx.inputs[2]), (mx.outputs[0], o.inputs[0])):
        nt.links.new(a, b)
    return m


FEATHER, BODY, SCALEWING = material("LIFE_feather", .34), material("LIFE_body"), material("LIFE_butterfly_wing", .60)


def sheen(m):
    """Azure wings only: a thin blue gloss that shows when the wing tilts to the light."""
    nt = m.node_tree
    N = nt.nodes.new
    g, lw, a, o = N("ShaderNodeBsdfAnisotropic"), N("ShaderNodeLayerWeight"), N("ShaderNodeMixShader"), next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    g.inputs["Color"].default_value, g.inputs["Roughness"].default_value = (.10, .42, .85, 1), .42
    lw.inputs["Blend"].default_value = .30
    src = o.inputs[0].links[0].from_socket
    for x, y in ((lw.outputs["Facing"], a.inputs[0]), (src, a.inputs[1]), (g.outputs[0], a.inputs[2]), (a.outputs[0], o.inputs[0])):
        nt.links.new(x, y)
    return m


AZURE = sheen(material("LIFE_azure_wing", .50))


def mesh(name, V, Fc, col, mat):
    me = D.meshes.new(name)
    me.from_pydata([tuple(v) for v in V], [], Fc)
    a = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    a.data.foreach_set("color", np.c_[np.asarray(col, float), np.ones(len(V))].ravel().astype(np.float32))
    me.materials.append(mat)
    me.shade_smooth()
    return me


# ------------------------------------------------------------------ white stork, 1.05 m long, +Y forward, +Z up
WHITE, BLACK, RED = (.72, .70, .66), (.022, .022, .026), (.42, .07, .03)


def tube(sections, n=10):
    """sections: y, z, half width, half height, colour"""
    V, C, Q = [], [], []
    for y, z, a, b, c in sections:
        for k in range(n):
            t = 2 * math.pi * k / n
            V.append((a * math.cos(t), y, z + b * math.sin(t)))
            C.append(c)
    for s in range(len(sections) - 1):
        for k in range(n):
            Q.append((s * n + k, s * n + (k + 1) % n, (s + 1) * n + (k + 1) % n, (s + 1) * n + k))
    return V, C, Q


def stork_body():
    V, C, Q = tube([(-.33, .012, .006, .006, WHITE), (-.25, .01, .062, .022, WHITE), (-.12, 0, .085, .062, WHITE), (.03, -.005, .095, .082, WHITE), (.15, .002, .078, .070, WHITE), (.23, .015, .040, .040, WHITE),
                    (.33, .012, .026, .028, WHITE), (.43, .012, .024, .026, WHITE), (.48, .015, .034, .034, WHITE), (.53, .012, .024, .024, WHITE), (.545, .010, .013, .013, RED), (.72, 0, .002, .002, RED)])
    for sx in (-.022, .022):
        v, c, q = tube([(-.18, -.03, .012, .012, WHITE), (-.32, -.022, .008, .008, RED), (-.55, -.030, .007, .007, RED), (-.62, -.034, .013, .005, RED)], 5)
        n = len(V)
        V += [(x + sx, y, z) for x, y, z in v]
        C += c
        Q += [tuple(i + n for i in f) for f in q]
    n = len(V)                                                      # short white tail fan
    V += [(-.035, -.22, .012), (.035, -.22, .012), (.085, -.40, .010), (0, -.425, .014), (-.085, -.40, .010)]
    C += [WHITE] * 5
    Q += [(n, n + 1, n + 2, n + 3, n + 4)]
    return V, C, Q


def panel(x0, x1, le, te, side, nx=6, ny=6, black=lambda s, c: False):
    """Wing part from x0 to x1 (metres from its joint), le/te: front and back edge as functions of 0..1. Slightly cambered."""
    V, C, Q = [], [], []
    for i in range(nx + 1):
        s = i / nx
        for j in range(ny + 1):
            c = j / ny
            y = le(s) + (te(s) - le(s)) * c
            V.append((side * (x0 + (x1 - x0) * s), y, .028 * math.sin(math.pi * min(1, c * 1.25)) * (1 - .4 * s) - .012 * c))
            C.append(BLACK if black(s, c) else WHITE)
    w = ny + 1
    for i in range(nx):
        for j in range(ny):
            Q.append((i * w + j, i * w + j + 1, (i + 1) * w + j + 1, (i + 1) * w + j))
    return V, C, Q


INNER, OUTER = .40, .34                                                 # arm and forearm; the hand with its spread feathers is the rest


def wings(side):
    a = panel(0, INNER, lambda s: .13 + .05 * s, lambda s: -.17 - .03 * s, side, black=lambda s, c: c > .52)
    b = panel(0, OUTER, lambda s: .18 - .035 * s * s, lambda s: -.20 - .01 * s, side, black=lambda s, c: c > .44 + .1 * s)
    V, C, Q = panel(0, .10, lambda s: .145 - .03 * s, lambda s: -.21 + .05 * s, side, 2, 6, lambda s, c: c > .30)
    for k in range(6):                                                    # separate outer feathers
        r = k / 5
        an = math.radians(16 - 74 * r)
        L = .20 - .035 * abs(r - .25) * 2
        y0 = .105 - .25 * r
        ux, uy = math.cos(an), math.sin(an)
        n = len(V)
        for t, w in ((-.04, .021), (.5 * L, .020), (.9 * L, .013), (L, .004)):
            for e in (-1, 1):
                V.append((side * (.09 + ux * t - uy * w * e), y0 + uy * t + ux * w * e, .012 + .05 * (max(t, 0) / L) ** 2 * (1 - .5 * r)))
                C.append(BLACK)
        Q += [(n + 2 * j, n + 2 * j + 1, n + 2 * j + 3, n + 2 * j + 2) for j in range(3)]
    return a, b, (V, C, Q)


STORK = [mesh("STORK_body", *(lambda v, c, q: (v, q, c, BODY))(*stork_body()))]
SW = {s: [mesh(f"STORK_{n}_{'R' if s > 0 else 'L'}", v, q, c, FEATHER) for n, (v, c, q) in zip(("arm", "forearm", "hand"), wings(s))] for s in (1, -1)}

# ------------------------------------------------------------------ butterflies: front wing length = 1, body along +Y
COATS = {"amber": dict(base=(.74, .30, .055), edge=(.040, .022, .012), inner=(.50, .17, .035), spot=(.90, .78, .58)),
         "azure": dict(base=(.22, .46, .72), edge=(.030, .035, .060), inner=(.40, .58, .74), spot=(.80, .84, .88)),
         "cream": dict(base=(.85, .78, .60), edge=(.075, .062, .050), inner=(.62, .54, .36), spot=(.045, .040, .036))}
FORE = [(.04, .16), (.30, .46), (.62, .74), (.90, .90), (.985, .86), (.95, .66), (.86, .42), (.76, .20), (.50, .06), (.20, .00), (.04, -.02)]
HIND = [(.04, .02), (.32, .10), (.60, .06), (.76, -.12), (.76, -.36), (.62, -.58), (.42, -.68), (.24, -.62), (.12, -.40), (.04, -.14)]


def fly_wing(P, c, side, z, hind):
    q = np.array(P)
    fine = np.concatenate([q[i] + (q[(i + 1) % len(q)] - q[i]) * np.linspace(0, 1, 4)[:3, None] for i in range(len(q))])
    hub = np.array([.03, .05 if not hind else -.05])
    V, C, Q = [(side * hub[0], hub[1], z)], [c["inner"]], []
    R, n = 7, len(fine)
    for r in range(1, R + 1):
        for k, p in enumerate(fine):
            v = hub + (p - hub) * r / R
            V.append((side * v[0], v[1], z + .03 * math.sin(math.pi * r / R)))
            m = (r - 1) / (R - 1)
            col = np.array(c["inner"]) * (1 - min(1, m * 2.2)) + np.array(c["base"]) * min(1, m * 2.2)
            outer = p[0] > (.55 if not hind else .3)
            if outer and m > (.66 if not hind else .80):
                col = np.array(c["edge"])
                if m < .95 and k % 5 == 2:
                    col = np.array(c["spot"])
            elif not hind and .40 < m < .62 and k % 9 in (1, 2):
                col = np.array(c["edge"])
            vein = .80 if k % 6 == 0 and .15 < m < .9 else 1.0                      # veins, and wings a little paler where they thin
            C.append(tuple(np.clip(col * vein * (1 + .12 * m), 0, .92)))
    for k in range(n):
        Q.append((0, 1 + k, 1 + (k + 1) % n))
        for r in range(R - 1):
            a, b = 1 + r * n + k, 1 + r * n + (k + 1) % n
            Q.append((a, b, b + n, a + n))
    return V, C, Q


def join(a, b):
    n = len(a[0])
    return a[0] + b[0], a[1] + b[1], a[2] + [tuple(i + n for i in f) for f in b[2]]


FLYW = {(k, s): mesh(f"FLY_{k}_{'R' if s > 0 else 'L'}", *(lambda v, c, q: (v, q, c, AZURE if k == "azure" else SCALEWING))(*join(fly_wing(HIND, C_, s, -.012, True), fly_wing(FORE, C_, s, 0, False)))) for k, C_ in COATS.items() for s in (1, -1)}
DK = (.035, .026, .020)
FLYB = mesh("FLY_body", *(lambda v, c, q: (v, q, c, BODY))(*tube([(-.52, .0, .008, .008, DK), (-.40, 0, .038, .038, DK), (-.12, 0, .045, .045, DK), (.0, .005, .07, .07, DK), (.16, .005, .065, .06, DK), (.24, 0, .045, .045, DK), (.31, 0, .01, .01, DK)], 8)))

# ------------------------------------------------------------------ the project's camera and sun
cam = D.objects.new("SKY_Camera", D.cameras.new("SKY_Camera"))
cam.data.sensor_width, cam.data.lens, cam.data.shift_y, cam.data.clip_end, cam.data.clip_start = 36, F / W * 36, (HOR - H / 2) / W, 6000, .1
cam.location, cam.rotation_euler = (0, 0, CAM_Z), (math.pi / 2, 0, 0)
sc.collection.objects.link(cam)
sc.camera = cam
r = sc.render
r.resolution_x, r.resolution_y, r.fps, sc.frame_start, sc.frame_end = W, H, FPS, 1, 150
sun = D.objects.new("LIFE_Sun", D.lights.new("LIFE_Sun", "SUN"))
to = Vector(((SUN[0] - W / 2) / F, 1, (HOR - SUN[1]) / F))
sun.rotation_euler = to.to_track_quat("Z", "Y").to_euler()
sun.data.energy, sun.data.color, sun.data.angle = 4.0, (1.0, .80, .56), math.radians(.9)            # as in Phase 6
sc.collection.objects.link(sun)


def world(name, up, low, down, k):
    """Light from around, in the painting's own colours: blue above, warm low sky by the sun, what lies beneath."""
    w = D.worlds.new(name)
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    N = nt.nodes.new
    tc, sp, rp, bg, o = N("ShaderNodeTexCoord"), N("ShaderNodeSeparateXYZ"), N("ShaderNodeValToRGB"), N("ShaderNodeBackground"), N("ShaderNodeOutputWorld")
    mr = N("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -1
    e = rp.color_ramp.elements
    e[0].position, e[0].color, e[1].position, e[1].color = 0, (*down, 1), 1, (*up, 1)
    for p_, c_ in ((.47, down), (.53, low), (.68, tuple((a + b) / 2 for a, b in zip(low, up)))):
        x = e.new(p_)
        x.color = (*c_, 1)
    bg.inputs["Strength"].default_value = k
    for a, b in ((tc.outputs["Generated"], sp.inputs[0]), (sp.outputs["Z"], mr.inputs[0]), (mr.outputs[0], rp.inputs[0]), (rp.outputs[0], bg.inputs[0]), (bg.outputs[0], o.inputs[0])):
        nt.links.new(a, b)
    return w


OPEN = world("LIFE_open_air", (.13, .28, .52), (.52, .54, .58), (.15, .17, .21), .9)                  # cloud sea below lights the birds from beneath
SHADE = world("LIFE_by_the_cliff", (.12, .20, .34), (.24, .28, .34), (.14, .16, .20), .9)               # the shaded cliff and cloud round them
GARDEN = world("LIFE_garden", (.12, .20, .30), (.40, .40, .40), (.035, .045, .025), .8)               # tree above, leaves below

# ------------------------------------------------------------------ animate
bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
KEYS = np.arange(0, 303) / 2                                           # frames 0 to 151, every half frame, so motion blur follows the wing
tk = (KEYS - 1) / FPS


def quats(M):
    q, last = [], None
    for m in M:
        x = m.to_quaternion()
        if last is not None and x.dot(last) < 0:
            x.negate()
        q.append(x)
        last = x
    return q


def key(o, path, vals):
    for f, v in zip(KEYS, vals):
        setattr(o, path, v)
        o.keyframe_insert(path, frame=float(f))


def obj(name, me, col, parent=None, loc=(0, 0, 0)):
    o = D.objects.new(name, me)
    o.location = loc
    o.parent = parent
    col.objects.link(o)
    return o


GROUPS = {}
for name, c in BIRDS.items():
    col = D.collections.new("BIRDS_" + name)
    sc.collection.children.link(col)
    GROUPS[name] = (col, OPEN if c["light"] == "back" else SHADE, c["sun"])
    for i in range(c["turns"]):
        s = bird(name, i, tk)
        b = obj(f"STORK_{name}_{i}", STORK[0], col)
        b.rotation_mode = "QUATERNION"
        M = []
        for f, bank in zip(s["fwd"], s["bank"]):
            f = Vector(f)
            x = f.cross(Vector((0, 0, 1))).normalized()
            up = x.cross(f)
            M.append(Matrix((x, f, up)).transposed() @ Matrix.Rotation(bank, 3, "Y"))
        size = c["span"] / 2.05 * (1 + .0 * i)
        key(b, "location", s["pos"])
        key(b, "rotation_quaternion", quats(M))
        key(b, "scale", [(size,) * 3 if v > .002 else (0, 0, 0) for v in s["see"]])
        for sd in (1, -1):
            a = obj(f"{b.name}_arm{sd}", SW[sd][0], col, b, (sd * .06, .035, .045))
            e = obj(f"{b.name}_fore{sd}", SW[sd][1], col, a, (sd * INNER, 0, 0))
            h = obj(f"{b.name}_hand{sd}", SW[sd][2], col, e, (sd * OUTER, 0, 0))
            for o, k in ((a, "inner"), (e, "outer"), (h, "hand")):
                key(o, "rotation_euler", [(0, -sd * x, 0) for x in s[k]])
for name, c in FLIES.items():
    col = D.collections.new("BUTTERFLY_" + name)
    sc.collection.children.link(col)
    GROUPS[name] = (col, GARDEN, c["sun"])
    s = fly(name, tk)
    b = obj(f"BUTTERFLY_{name}", FLYB, col)
    b.rotation_mode = "QUATERNION"
    b.scale = (c["wing"],) * 3
    key(b, "location", s["pos"])
    key(b, "rotation_quaternion", quats([Matrix.Rotation(y - math.pi / 2, 3, "Z") @ Matrix.Rotation(p, 3, "X") @ Matrix.Rotation(q, 3, "Y") for y, p, q in zip(s["yaw"], s["pitch"], s["roll"])]))
    for sd in (1, -1):
        w = obj(f"{b.name}_wing{sd}", FLYW[c["coat"], sd], col, b, (sd * .035, .06, .045))
        key(w, "rotation_euler", [(0, -sd * a, 0) for a in s["wing"]])

# ------------------------------------------------------------------ render settings and the picture box of each group
r.engine = "CYCLES"
cy = sc.cycles
cy.samples, cy.use_denoising, cy.device, cy.use_adaptive_sampling, cy.seed, cy.use_animated_seed = 192, False, "CPU", True, 7, False
cy.adaptive_threshold, cy.adaptive_min_samples = .015, 32
cy.max_bounces, cy.pixel_filter_type, cy.filter_width = 4, "BLACKMAN_HARRIS", 1.5
r.film_transparent, r.use_motion_blur, r.motion_blur_shutter = True, True, .5
r.use_persistent_data = True
r.image_settings.file_format = "OPEN_EXR"
r.image_settings.color_mode, r.image_settings.color_depth, r.image_settings.exr_codec = "RGBA", "16", "ZIP"
sc.view_settings.view_transform = "Standard"
boxes = {}
for name in GROUPS:
    P = np.concatenate([bird(name, i, tk)["pos"][bird(name, i, tk)["see"] > .002] for i in range(BIRDS[name]["turns"])]) if name in BIRDS else fly(name, tk)["pos"]
    size = 1.15 if name in BIRDS else FLIES[name]["wing"] * 1.1
    x, y, m = W / 2 + F * P[:, 0] / P[:, 1], HOR - F * (P[:, 2] - CAM_Z) / P[:, 1], F * size / P[:, 1].min() + 4
    boxes[name] = [int(max(0, x.min() - m)), int(max(0, y.min() - m)), int(min(W, x.max() + m + 1)), int(min(H, y.max() + m + 1))]
json.dump(boxes, open(ROOT / "assets/world_balance/boxes.json", "w"), indent=1)
sc.world = OPEN
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "blender/wildlife-rig-p08.blend"), check_existing=False)
print("RIG objects", len(sc.objects), "faces", sum(len(o.data.polygons) for o in sc.objects if o.type == "MESH"), boxes)

if args and args[0] == "render":
    A, B, S = (int(x) for x in args[1:4]) if len(args) > 3 else (1, 150, 1)
    only = args[4].split(",") if len(args) > 4 else GROUPS
    for name in only:
        t0 = time.time()
        col, w, s = GROUPS[name]
        for n, (c_, _, _) in GROUPS.items():
            c_.hide_render = n != name
        sc.world, sun.data.energy = w, 4.0 * s
        side = name in BIRDS and BIRDS[name]["light"] == "side"
        sun.rotation_euler = (Vector((-.74, -.42, .44)) if side else to).to_track_quat("Z", "Y").to_euler()
        x0, y0, x1, y1 = boxes[name]
        r.use_border = r.use_crop_to_border = True
        r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = (x0 + .01) / W, (x1 + .01) / W, 1 - (y1 - .01) / H, 1 - (y0 - .01) / H
        fr, stack = range(A, B + 1, S), []
        for f in fr:
            sc.frame_set(f)
            r.filepath = str(ROOT / f"assets/world_balance/seq/{name}/{f:04d}.exr")
            bpy.ops.render.render(write_still=True)
            im = D.images.load(r.filepath)                              # a copy the numpy checks can read
            im.alpha_mode = "CHANNEL_PACKED"
            a = np.empty(len(im.pixels), np.float32)
            im.pixels.foreach_get(a)
            assert tuple(im.size) == (x1 - x0, y1 - y0), (name, im.size[:])
            stack.append(a.reshape(y1 - y0, x1 - x0, 4)[::-1].astype(np.float16))
            D.images.remove(im)
        np.save(ROOT / f"assets/world_balance/seq/{name}.npy", np.stack(stack))
        print(f"RIG {name} {len(fr)} frames, {(time.time() - t0) / len(fr):.2f}s each", flush=True)
