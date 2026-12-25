"""Phase 7, step 1: sunlight in the air under the tree. blender -b blender/light-rig.blend --python-exit-code 1 -P scripts/atmosphere/air_render.py
Real EEVEE volume: a box of thin mist between the leaves and the camera, lit only by the locked sun, shadowed by the moving leaf shapes.
Single scattering. The shapes are hidden from the camera, so a frame holds nothing but lit air. Writes assets/atmosphere/passes/air_FFFF.npy.
Blender 5.3: "volumetric shadows" (air shading air) makes a sun lamp vanish from the volume here, so it is off; leaves still cast shadow."""
import pathlib
import sys
import time

import bpy
import numpy as np
import OpenImageIO as oiio

ROOT = pathlib.Path(bpy.data.filepath).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts/lighting")]
import shadow_system

OUT = ROOT / "assets/atmosphere/passes"
OUT.mkdir(parents=True, exist_ok=True)
sc = bpy.data.scenes["LIGHT_RIG"]
bpy.context.window.scene = sc
shadow_system.quality(sc)
next(n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND").inputs["Strength"].default_value = 0
bpy.ops.mesh.primitive_cube_add(size=1, location=(-1, 4.8, 4))
o = bpy.context.object
o.name, o.scale = "ATM_CanopyAir", (12, 8.6, 8)
m = bpy.data.materials.new("ATM_CanopyAir")
if not m.node_tree:
    m.use_nodes = True
nt = m.node_tree
nt.nodes.clear()
v, q = nt.nodes.new("ShaderNodeVolumeScatter"), nt.nodes.new("ShaderNodeOutputMaterial")
v.inputs["Density"].default_value, v.inputs["Anisotropy"].default_value = .02, .6
nt.links.new(v.outputs[0], q.inputs["Volume"])
o.data.materials.append(m)
for x in sc.objects:
    if x.type == "MESH" and x != o:
        x.visible_camera = False
e, r = sc.eevee, sc.render
e.use_raytracing, e.use_volumetric_shadows = False, False
e.volumetric_samples, e.volumetric_tile_size, e.taa_render_samples = 128, "4", 16
e.use_volume_custom_range, e.volumetric_start, e.volumetric_end = True, .3, 12
r.film_transparent = False
r.image_settings.media_type, r.image_settings.file_format = "MULTI_LAYER_IMAGE", "OPEN_EXR_MULTILAYER"
r.filepath = str(OUT / "_tmp.exr")


def shot(f, name):
    if (OUT / name).exists():
        return
    sc.frame_set(f)
    bpy.ops.render.render(write_still=True, scene=sc.name)
    np.save(OUT / name, oiio.ImageBuf(r.filepath, 0, 0).get_pixels(oiio.HALF)[::2, ::2, 1])


t = time.time()
for f in range(1, 150, 2):
    shot(f, f"air_{f:04d}.npy")
print(f"AIR {time.time() - t:.0f}s for 75 frames")
bpy.data.lights["RIG_Sun"].use_shadow = False
shot(1, "open.npy")
(OUT / "_tmp.exr").unlink(missing_ok=True)
