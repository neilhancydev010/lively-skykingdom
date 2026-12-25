"""Saves the scene again from a neutral folder and with Blender's plain window layout, so the file does not carry the name of the computer's user.
blender -b --factory-startup --python-exit-code 1 -P neutral_path.py -- SCENE OUT      OUT must lie in a folder named blender; then copy it back."""
import sys, bpy
src, out = sys.argv[-2:]
bpy.ops.wm.open_mainfile(filepath=src, load_ui=False)
for sp in (x for s in bpy.data.screens for a in s.areas for x in a.spaces if x.type == "FILE_BROWSER" and x.params):
    sp.params.directory = b"/" + b"." * 40                     # as long as the old one, so nothing of it is left behind
    sp.params.directory = b"/"
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=out, relative_remap=False, compress=True, check_existing=False)
print("NEUTRAL", [s.name for s in bpy.data.scenes], bpy.context.scene.name)
