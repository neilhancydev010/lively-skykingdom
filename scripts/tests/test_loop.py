"""Headless test: blender -b --factory-startup --python-exit-code 1 -P scripts/tests/test_loop.py -- OUTDIR

Renders the noise helpers over the source image and proves frame 151 == frame 1.
"""
import pathlib
import sys
import time

import bpy
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/lib"))
import skyloop as sl

out = pathlib.Path(sys.argv[sys.argv.index("--") + 1]).resolve()
out.mkdir(parents=True, exist_ok=True)

for f in (1, 40, 75, 151):
    a, b, wa, wb = sl.flow_phases(f, 3)
    assert abs(wa + wb - 1) < 1e-9
assert abs(sl.wave(1, 3, .2) - sl.wave(151, 3, .2)) < 1e-9

sc = bpy.context.scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
bpy.ops.mesh.primitive_plane_add(size=1)
plane = bpy.context.object
plane.scale = (16 / 9, 1, 1)
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
sc.collection.objects.link(cam)
cam.location.z = 2
cam.data.type = "ORTHO"
cam.data.ortho_scale = 16 / 9
sc.camera = cam

m = bpy.data.materials.new("t")
if not m.node_tree:
    m.use_nodes = True
nt = m.node_tree
nt.nodes.clear()
uv = nt.nodes.new("ShaderNodeTexCoord")
sep = nt.nodes.new("ShaderNodeSeparateXYZ")
nt.links.new(uv.outputs["UV"], sep.inputs[0])
x, y = sep.outputs[0], sep.outputs[1]
e = sl.evolving_noise(nt, x, y)
f = sl.falling_noise(nt, x, y)
img = nt.nodes.new("ShaderNodeTexImage")
img.image = bpy.data.images.load(str(ROOT / "assets/source/source.png"))
nt.links.new(uv.outputs["UV"], img.inputs[0])
fac = sl.math_node(nt, "ADD", sl.math_node(nt, "MULTIPLY", e.outputs[0], .5),
                   sl.math_node(nt, "MULTIPLY", f.outputs[0], .5))
em = nt.nodes.new("ShaderNodeEmission")
nt.links.new(img.outputs[0], em.inputs[0])
nt.links.new(fac, em.inputs[1])
o = nt.nodes.new("ShaderNodeOutputMaterial")
nt.links.new(em.outputs[0], o.inputs[0])
plane.data.materials.append(m)

sc.render.engine = "BLENDER_EEVEE"
sc.eevee.taa_render_samples = 16
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
sc.view_settings.view_transform = "Standard"
sc.render.image_settings.file_format = "PNG"


def shot(n):
    sc.frame_set(n)
    sc.render.filepath = str(out / f"t{n:04d}.png")
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    dt = time.time() - t0
    i = bpy.data.images.load(sc.render.filepath)
    px = np.array(i.pixels[:], dtype=np.float32)
    return px, dt


r = {n: shot(n) for n in (1, 2, 75, 150, 151)}
d = lambda a, b: float(np.abs(r[a][0] - r[b][0]).mean())
print("TEST 1v151 %.7f | 1v2 %.6f | 150v1 %.6f | 1v75 %.6f" % (d(1, 151), d(1, 2), d(150, 1), d(1, 75)))
print("TEST seconds/frame", [round(r[n][1], 2) for n in r])
assert d(1, 151) < 1e-4, "frame 151 differs from frame 1"
assert d(1, 2) > 1e-4, "nothing moves"
assert d(150, 1) < 2 * d(1, 2), "seam step too large"
print("TEST PASS")
# API facts the skills depend on
s = bpy.context.scene
print("API compositing_node_group", hasattr(s, "compositing_node_group"), "| scene.node_tree", hasattr(s, "node_tree"))
print("API surface_render_method", [i.identifier for i in m.bl_rna.properties["surface_render_method"].enum_items])
print("API Action.fcurves", "fcurves" in bpy.types.Action.bl_rna.properties, "| layers", "layers" in bpy.types.Action.bl_rna.properties)
print("API raytracing", hasattr(s.eevee, "use_raytracing"), "| persistent", hasattr(s.render, "use_persistent_data"))
print("API media_type", hasattr(s.render.image_settings, "media_type"), "| volumetric", [p for p in dir(s.eevee) if "volumetric" in p])
