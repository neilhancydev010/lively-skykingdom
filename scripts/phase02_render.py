"""Phase 2 previews. blender -b blender/sky-kingdom.blend --python-exit-code 1 -P scripts/phase02_render.py -- JOB
One job per run, because jobs change the open scene. The .blend is never saved from here."""
import math
import pathlib
import sys
import time

import bpy
from mathutils import Vector

ROOT = pathlib.Path(bpy.data.filepath).resolve().parents[1]
OUT = ROOT / "renders/preview/phase02/parts"
OUT.mkdir(parents=True, exist_ok=True)
sc, vl = bpy.context.scene, bpy.context.view_layer
cam = sc.camera
plates = [o for o in sc.objects if o.name.startswith("PLATE_")]
proxies = [o for o in sc.objects if o.name.startswith("PROXY_")]
home = cam.location.copy()


def shot(name, pct=100):
    sc.render.resolution_percentage = pct
    sc.render.filepath = str(OUT / f"{name}.png")
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"SHOT {name} {time.time() - t:.1f}s", flush=True)


def show(objs):
    for o in plates + proxies:
        o.hide_render = o not in objs
        o.hide_set(o not in objs)


def set_input(o, name, v):
    m = o.modifiers["ViewRelief"]
    for it in m.node_group.interface.items_tree:
        if it.item_type == "SOCKET" and it.name == name:
            getattr(m.properties.inputs, it.identifier).value = v
    o.update_tag()


def get_input(o, name):
    m = o.modifiers["ViewRelief"]
    return next(getattr(m.properties.inputs, it.identifier).value for it in m.node_group.interface.items_tree if it.item_type == "SOCKET" and it.name == name)


def paint(objs, kind):
    """Swap the picture or clay for a distance reading (white 5 m, dark 2200 m), keeping each outline."""
    for m in {o.data.materials[0] for o in objs}:
        nt = m.node_tree
        N, L = nt.nodes, nt.links
        mx = next(n for n in N if n.type == "MIX_SHADER")
        e, c, r, lg = (N.new(x) for x in ("ShaderNodeEmission", "ShaderNodeCameraData", "ShaderNodeMapRange", "ShaderNodeMath"))
        lg.operation, lg.inputs[1].default_value = "LOGARITHM", math.e
        L.new(c.outputs["View Z Depth"], lg.inputs[0])
        L.new(lg.outputs[0], r.inputs["Value"])
        r.inputs["From Min"].default_value, r.inputs["From Max"].default_value = math.log(5), math.log(2200)
        r.inputs["To Min"].default_value, r.inputs["To Max"].default_value = .9, .01
        src = r.outputs[0]
        if kind == "wire":
            w, k = N.new("ShaderNodeWireframe"), N.new("ShaderNodeMix")
            w.use_pixel_size, w.inputs[0].default_value = True, 1.6
            k.data_type = "RGBA"
            L.new(w.outputs[0], k.inputs["Factor"])
            cs = [s for s in k.inputs if s.type == "RGBA"]
            L.new(src, cs[0])
            cs[1].default_value = (0, .35, .45, 1)
            src = next(s for s in k.outputs if s.type == "RGBA")
        L.new(src, e.inputs[0])
        L.new(e.outputs[0], mx.inputs[2])


def world(v):
    for n in sc.world.node_tree.nodes:
        if n.type == "BACKGROUND":
            n.inputs[0].default_value = (v, v * 1.08, v * 1.2, 1)


def job_match():
    magenta()           # behind everything, so any gap would show
    shot("match")


def job_groups():
    far = {"sky", "mountain", "cloud_mid", "far_lands", "fall_far", "cloud_sea"}
    mid = {"plateau", "river_strip", "castle", "ruins_right", "fall_left", "fall_broken", "fall_centre", "fall_right", "cloud_front"}
    world(.18)
    for n, s in (("far", far), ("mid", mid), ("near", {p.name[6:] for p in plates} - far - mid)):
        show([p for p in plates if p.name[6:] in s])
        shot("group_" + n, 60)


def job_depth():
    paint(plates, "depth")
    shot("depth")


def job_wire():
    """Close-ups at 4x: the grid is 4 picture pixels wide, too fine to read at full size."""
    show(proxies)
    paint(proxies, "wire")
    r = sc.render
    r.use_border = r.use_crop_to_border = True
    for i, (x, y) in enumerate(((20, 210), (430, 560), (1230, 380), (1000, 170))):
        r.border_min_x, r.border_max_x = x / 1672, (x + 300) / 1672
        r.border_min_y, r.border_max_y = 1 - (y + 200) / 941, 1 - y / 941
        shot(f"wire{i}", 400)


def job_hd():
    """Direct 1920x1080 render, to compare with scaling a source-size frame."""
    sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
    shot("hd_linear")
    for m in bpy.data.materials:
        for n in m.node_tree.nodes if m.node_tree else ():
            if n.type == "TEX_IMAGE":
                n.interpolation = "Cubic"
    shot("hd_cubic")


def job_clay():
    show(proxies)
    world(.35)
    sun = bpy.data.objects["SKY_Sun"]
    sun.rotation_euler = Vector((-1, -.55, .8)).to_track_quat("Z", "Y").to_euler()      # side light, only to show form
    old = {o: (get_input(o, "Shape"), get_input(o, "Fine Relief")) for o in proxies}
    for o in proxies:
        set_input(o, "Shape", 0.0)
    shot("clay_flat")
    for o in proxies:
        set_input(o, "Shape", 1.0), set_input(o, "Fine Relief", 0.0)
    shot("clay_shape")
    for o in proxies:
        set_input(o, "Fine Relief", old[o][1])
    shot("clay_full")


def job_views():
    """Off-axis looks at the geometry, by a camera that is not saved."""
    world(.18)
    c2 = bpy.data.objects.new("review", cam.data.copy())
    sc.collection.objects.link(c2)
    c2.data.shift_y, c2.data.clip_end = 0, 20000
    sc.camera = c2
    near = [p for p in plates if p.name[6:] in ("ruins_near", "bank", "pool", "cascade", "lily_pads", "pool_rim", "shrub", "tree_limbs",
                                                "tree_leaves", "front_boulders", "near_flowers")]
    mid = [p for p in plates if p not in near and p.name != "PLATE_sky"]
    for n, objs, loc, at, lens in (("view_near", near, (6.5, -2, 5.5), (-2, 20, 2.4), 32),
                                   ("view_mid", mid, (-190, -60, 130), (90, 620, 15), 34)):
        show(objs)
        c2.location, c2.data.lens = loc, lens
        c2.rotation_euler = (Vector(loc) - Vector(at)).to_track_quat("Z", "Y").to_euler()
        shot(n, 75)


def magenta():
    for n in sc.world.node_tree.nodes:
        if n.type == "BACKGROUND":
            n.inputs[0].default_value = (1, 0, 1, 1)


def job_nudge():
    """Stress test: a 3 cm sidestep shows gaps and stretching that the fixed camera never will."""
    c2 = bpy.data.objects.new("review", cam.data)       # a second camera, because the relief follows the first
    sc.collection.objects.link(c2)
    c2.matrix_world = cam.matrix_world.copy()
    c2.location = home + Vector((.03, 0, 0))
    sc.camera = c2
    magenta()
    shot("nudge")


globals()["job_" + sys.argv[sys.argv.index("--") + 1]]()
