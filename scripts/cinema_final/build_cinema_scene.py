"""The cinematic stage in Blender. blender -b --factory-startup --python-exit-code 1 -P scripts/cinema_final/build_cinema_scene.py
Opens blender/phase08-world-balance.blend (never changed), adds one compositor tree that does the sums of look.py on the finished picture,
writes blender/phase10-final.blend. No object, plate, animal, person or water system is touched. CINE_Controls Master = 0 gives the old picture."""
import pathlib
import sys

import bpy
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts/cinema_final"), str(ROOT / "scripts/water"), str(ROOT / "scripts/inhabitants")]
bpy.ops.wm.open_mainfile(filepath=str(ROOT / "blender/phase08-world-balance.blend"))
from cinema_config import *
from exr_out import write
from nodes import T

A = ROOT / "assets/cinema_final"
rgb = lambda a, b, c: np.stack([a, b, c, np.ones_like(a)], -1)
K = np.load(A / "masks.npy")
g_, h_ = np.load(A / "gain.npy"), np.load(A / "haze.npy")
err = [write(A / "gain.exr", rgb(*np.moveaxis(g_, -1, 0))), write(A / "haze.exr", rgb(*np.moveaxis(h_, -1, 0))), write(A / "mask_a.exr", rgb(*K[:3])), write(A / "mask_b.exr", rgb(*K[3:]))]
kp = np.load(A / "keep.npy")
err.append(write(A / "keep.exr", rgb(kp, kp, kp)))
V = np.load(A / "moving.npy")
for k in ("a", "b"):
    (A / f"moving_{k}").mkdir(exist_ok=True)
for f, v in enumerate(V, 1):
    err += [write(A / f"moving_a/{f:04d}.exr", rgb(v[..., 0], v[..., 1], v[..., 2])), write(A / f"moving_b/{f:04d}.exr", rgb(v[..., 3], v[..., 3] * 0, v[..., 3] * 0))]
print("CINE maps written and read back, largest difference", max(err))

sc = bpy.context.scene
sc.frame_set(1)
CTL = ("Master", "Sun", "Air", "Water", "Sky", "Colour")
c = bpy.data.node_groups.new("CINE_Controls", "CompositorNodeTree")
o = c.nodes.new("NodeGroupOutput")
for i, n in enumerate(CTL):
    c.interface.new_socket(n, in_out="OUTPUT", socket_type="NodeSocketFloat")
    v = c.nodes.new("ShaderNodeValue")
    v.name = v.label = n
    v.outputs[0].default_value = 1.0
    c.links.new(v.outputs[0], o.inputs[i])

nt = bpy.data.node_groups.new("CINE_Finish", "CompositorNodeTree")
nt.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
t = T(nt)
cg = t.new("CompositorNodeGroup")
cg.node_tree = c
on = {n: cg.outputs[n] for n in CTL}


def pic(path, seq=False):
    n = t.new("CompositorNodeImage")
    im = bpy.data.images.load("//../assets/cinema_final/" + path)
    im.colorspace_settings.name = "Linear Rec.709"
    if seq:
        im.source = "SEQUENCE"
    n.image = im
    if not seq:
        return n.outputs["Image"]
    n.frame_duration, n.frame_start, n.frame_offset, n.use_cyclic, n.use_auto_refresh = N, 1, 0, True, True
    s = t.new("CompositorNodeScale")
    s.inputs["Type"].default_value, s.inputs["Frame Type"].default_value, s.inputs["Interpolation"].default_value = "Render Size", "Stretch", "Bicubic"
    s.inputs["Extension X"].default_value = s.inputs["Extension Y"].default_value = "Extend"
    nt.links.new(n.outputs["Image"], s.inputs["Image"])
    return s.outputs["Image"]


rl = t.new("CompositorNodeRLayers")
img = rl.outputs["Image"]
ONE = (1, 1, 1)
vadd = lambda a, b: t.v("ADD", a, b)
vmul = lambda a, b: t.v("MULTIPLY", a, b)
sca = lambda a, s: t.v("SCALE", a, scale=s)
tint = lambda k, col: vadd(ONE, sca(col, k))
inv = lambda a: t.sub(1, a)
fmax = lambda a, b: t.m("MAXIMUM", a, b)
fmin = lambda a, b: t.m("MINIMUM", a, b)
clip = lambda a: fmin(fmax(a, 0), 1)
# ---- the same lines as look.py
pool, falls, leaves = t.sep(pic("mask_a.exr"))
flowers, skyish, cascade = t.sep(pic("mask_b.exr"))
m0, m1, m2 = t.sep(pic("moving_a/0001.exr", True))
m3 = t.sep(pic("moving_b/0001.exr", True))[0]
y = t.lum(img)
wet = clip(t.add(t.add(falls, pool), cascade))
use = t.add(t.add(t.mul(on["Sun"], fmax(inv(t.add(skyish, wet)), 0)), t.mul(on["Sky"], skyish)), t.mul(on["Water"], wet))
x = vmul(img, vadd(ONE, sca(t.v("SUBTRACT", pic("gain.exr"), ONE), use)))
x = sca(x, t.add(1, t.mul(t.sub(m0, 1), on["Sun"])))
x = t.v("MAXIMUM", vadd(x, sca(pic("haze.exr"), on["Air"])), (0, 0, 0))
thin = t.mul(t.mul(t.add(t.mul(leaves, .40), t.mul(flowers, .26)), t.mul(t.step(y, .05, .30), t.step(inv(y), .2, .6))), on["Sun"])
x = vmul(x, tint(thin, (1.0, .92, .30)))
glint = t.mul(t.add(t.mul(t.mul(pool, .55), t.step(y, .42, .85)), t.mul(t.mul(falls, .18), t.step(y, .30, .60))), on["Water"])
x = vmul(x, tint(glint, (1.0, .90, .70)))
x = vmul(x, tint(t.mul(t.mul(t.mul(pool, .16), t.step(inv(y), .55, .85)), on["Water"]), (-.55, .65, .75)))
SC, MC = (1.0, .73, .42), (1.0, .84, .62)
x = vadd(x, sca(SC, t.mul(t.mul(m1, on["Sun"]), inv(t.mul(.92, t.step(t.lum(x), .10, .75))))))
b = t.mul(m3, t.mul(SHAFT["beam"], on["Sun"]))
x = vadd(vmul(x, tint(b, (1.0, .84, .62))), sca(SC, t.mul(fmax(b, 0), .13)))
x = vadd(x, sca(MC, t.mul(t.mul(t.mul(m2, .055), t.step(y, .06, .40)), on["Water"])))
k = on["Colour"]
hi = sca(x, t.step(t.lum(x), .55, 1.1))


def blur(a, sigma):
    n = t.new("CompositorNodeBlur")
    n.inputs["Type"].default_value, n.inputs["Size"].default_value = "Gaussian", (3 * sigma, 3 * sigma)
    nt.links.new(a, n.inputs["Image"])
    return n.outputs["Image"]


x = vadd(x, sca(vmul(vadd(sca(blur(hi, 9), .035), sca(blur(hi, 42), .030)), (1, .86, .66)), k))
y = fmax(t.lum(x), 1e-5)
q = t.m("POWER", y, .4545)
wave = t.m("SINE", t.sub(t.mul(2 * np.pi, clip(q)), np.pi))
cv = t.add(q, t.mul(t.mul(.052, wave), t.add(.70, t.mul(.10, t.m("GREATER_THAN", q, .5)))))
over = fmax(t.sub(cv, .80), 0)
cv = t.add(fmin(cv, .80), t.mul(.205, inv(t.m("EXPONENT", t.div(over, -.205)))))
g = t.div(t.m("POWER", fmax(cv, t.mul(.55, q)), 2.2), y)
z = sca(x, t.add(1, t.mul(t.sub(g, 1), k)))
y = t.lum(z)
p = t.sep(z)
green = t.step(t.sub(p[1], p[2]), 0, .05)
sat = t.add(1, t.mul(k, t.mul(t.add(.13, t.mul(.22, green)), t.mul(t.step(y, .01, .10), inv(t.step(y, .55, .95))))))
Y3 = t.xyz(y, y, y)
z = vadd(Y3, sca(t.v("SUBTRACT", z, Y3), sat))
toneadd = vadd(sca((-.030, .004, .030), inv(t.step(y, .02, .22))), sca((.020, .003, -.026), t.step(y, .30, .80)))
x = vmul(z, vadd(ONE, sca(toneadd, k)))
# Master: 0 is the picture without this stage
keep = t.sep(pic("keep.exr"))[0]                               # the sun and its rays as accepted in Phase 8 before the cinematic stage
x = vadd(img, sca(t.v("SUBTRACT", x, img), t.mul(on["Master"], inv(keep))))
out = nt.nodes.new("NodeGroupOutput")
nt.links.new(x, out.inputs[0])
sc.compositing_node_group = nt
sc.render.use_compositing = True
sc.render.compositor_device, sc.render.compositor_precision = "CPU", "FULL"
sc.render.filepath = "//../renders/final/frame_"
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "blender/phase10-final.blend"), check_existing=False)
print("CINE nodes", len(nt.nodes), "SAVED")
