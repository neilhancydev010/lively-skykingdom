"""Phase 7, step 3. blender -b --factory-startup --python-exit-code 1 -P scripts/atmosphere/build_atmosphere_scene.py
Opens blender/phase06-lighting.blend (never changed), adds the air, writes blender/phase07-atmosphere.blend."""
import pathlib
import sys

import bpy

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts/atmosphere"), str(ROOT / "scripts/water")]
bpy.ops.wm.open_mainfile(filepath=str(ROOT / "blender/phase06-lighting.blend"))
import atm_nodes
import atmospheric_particles
import atmospheric_scattering
import cloud_animation
import cloud_shadows
import fog_system
import volumetric_lighting
import waterfall_mist_integration

sc = bpy.context.scene
sc.frame_set(1)
cam = sc.camera
col = bpy.data.collections.new("ATMOSPHERE_SYSTEM")
sc.collection.children.link(col)
# Loop time ran 0..1. Near 0 Blender 5.3 folds it into the code and recompiles every material at frame 1 (over 9 GB). Running 1..2 gives
# the same picture, since everything repeats each whole unit.
clock = bpy.data.node_groups["WATER_Clock"].animation_data.drivers[0].driver
assert clock.expression == "(frame-1)/150", clock.expression
clock.expression = "(frame-1)/150+1"
atm_nodes.controls()
atm_nodes.build()
cloud_shadows.build()
print("AIR clouds", cloud_animation.attach(), "shade", cloud_shadows.attach())
print("AIR sheets", atmospheric_scattering.build(cam, col), fog_system.build(cam, col, ("Fog",)), waterfall_mist_integration.build(cam, col), volumetric_lighting.build(cam, col))
print("AIR motes", atmospheric_particles.build(cam, col))
bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=False, do_recursive=True)
sc.render.filepath = "//../renders/preview/phase07/frame_"
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "blender/phase07-atmosphere.blend"), check_existing=False)
print("SAVED")
