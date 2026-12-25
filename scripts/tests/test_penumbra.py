"""Does the shadow edge widen with distance? blender -b blender/light-rig.blend --python-exit-code 1 -P scripts/tests/test_penumbra.py
A tilted edge above a plane, lit by the rig's own sun lamp and shadow settings, seen from above."""
import math
import pathlib
import sys
import tempfile

import bpy
import numpy as np

sys.path.insert(0, str(pathlib.Path(bpy.data.filepath).resolve().parents[1] / "scripts/lighting"))
import shadow_system

sc = bpy.data.scenes.new("T")
bpy.context.window.scene = sc
sc.render.engine = "BLENDER_EEVEE"
shadow_system.quality(sc)
sc.eevee.taa_render_samples = 64
me = bpy.data.meshes.new("m")
me.from_pydata([(-4, -4, 0), (4, -4, 0), (4, 4, 0), (-4, 4, 0)], [], [(0, 1, 2, 3)])
b = bpy.data.meshes.new("b")
b.from_pydata([(-4, -.5, .1), (-4, .5, 4), (0, .5, 4), (0, -.5, .1)], [], [(0, 1, 2, 3)])
o, blade = bpy.data.objects.new("m", me), bpy.data.objects.new("b", b)
sc.collection.objects.link(o)
sc.collection.objects.link(blade)
blade.visible_camera = False
s = bpy.data.objects.new("s", bpy.data.lights["RIG_Sun"].copy())
sc.collection.objects.link(s)
c = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
c.data.type, c.data.ortho_scale, c.location, c.rotation_euler = "ORTHO", 1, (0, 0, 9), (0, 0, 0)
sc.collection.objects.link(c)
me.materials.append(bpy.data.materials.new("w"))
me.materials[0].use_nodes = True
nt = me.materials[0].node_tree
nt.nodes.clear()
t, q = nt.nodes.new("ShaderNodeBsdfDiffuse"), nt.nodes.new("ShaderNodeOutputMaterial")
nt.links.new(t.outputs[0], q.inputs[0])
sc.camera = c
sc.view_settings.view_transform = "Raw"
sc.render.resolution_x = sc.render.resolution_y = 1000
sc.render.image_settings.file_format = "OPEN_EXR"
sc.render.filepath = tempfile.mkdtemp() + "/p.exr"
bpy.ops.render.render(write_still=True, scene=sc.name)
im = bpy.data.images.load(sc.render.filepath)
a = np.array(im.pixels[:]).reshape(1000, 1000, 4)[..., 1]
w = []
for r in (100, 300, 500, 700, 900):
    v = a[r - 8:r + 8].mean(0)
    v = (v - v.min()) / (v.max() - v.min())
    w.append(((v > .1) & (v < .9)).sum())
if w[0] > w[-1]:
    w.reverse()
print("PENUMBRA mm, near edge to far edge:", w)
assert all(b > a for a, b in zip(w, w[1:])), w
print("PASS")
