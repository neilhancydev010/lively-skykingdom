"""Phase 9: what the scene really holds. blender -b SCENE.blend --python-exit-code 1 -P scripts/phase09/scene_audit.py -- OUT.json    Reads only."""
import json
import os
import sys
from collections import Counter

import bpy

D, sc = bpy.data, bpy.context.scene
r, e, v = sc.render, sc.eevee, sc.view_settings
prop = lambda o, *n: {k: getattr(o, k) for k in n if hasattr(o, k)}
out = dict(file=D.filepath, blender=bpy.app.version_string,
           render=dict(engine=r.engine, size=[r.resolution_x, r.resolution_y, r.resolution_percentage], fps=[r.fps, r.fps_base], frames=[sc.frame_start, sc.frame_end], transparent=r.film_transparent, motion_blur=r.use_motion_blur,
                       filter=r.filter_size, compositing=r.use_compositing, tree=sc.compositing_node_group.name if sc.compositing_node_group else None, comp=[r.compositor_device, r.compositor_precision], format=prop(r.image_settings, "file_format", "color_mode", "color_depth", "compression")),
           eevee={k: (x if isinstance(x, (int, float, str, bool)) else str(x)) for k, x in prop(e, "taa_render_samples", "use_raytracing", "use_fast_gi", "use_shadows", "shadow_ray_count", "shadow_step_count", "volumetric_samples", "use_volumetric_shadows", "fast_gi_method").items()},
           colour=dict(display=sc.display_settings.display_device, view=v.view_transform, look=v.look, exposure=v.exposure, gamma=v.gamma, curves=v.use_curve_mapping), camera={}, objects=[], materials={}, groups={}, images=[], missing=[], drivers=0)
c = sc.camera
out["camera"] = dict(name=c.name, location=list(c.location), rotation=list(c.rotation_euler), lens=c.data.lens, shift=[c.data.shift_x, c.data.shift_y], animated=bool(c.animation_data and (c.animation_data.action or c.animation_data.drivers)))


def nodes(nt):
    n = Counter(x.type for x in nt.nodes)
    g = sorted({x.node_tree.name for x in nt.nodes if x.type == "GROUP" and x.node_tree})
    im = sorted({os.path.relpath(bpy.path.abspath(x.image.filepath), bpy.path.abspath("//..")) for x in nt.nodes if x.type in ("TEX_IMAGE", "IMAGE") and x.image})
    return dict(types=dict(n), groups=g, images=im)


layer = {}


def walk(lc, off=False):
    o = off or lc.exclude or lc.collection.hide_render
    for x in lc.collection.objects:
        layer[x.name] = layer.get(x.name, False) or not o
    for k in lc.children:
        walk(k, o)


walk(bpy.context.view_layer.layer_collection)
for o in sc.objects:
    seen = layer.get(o.name, False) and not o.hide_render
    out["objects"].append(dict(name=o.name, type=o.type, rendered=seen, camera=o.visible_camera, y=round(o.matrix_world.translation.y, 2), collections=[k.name for k in o.users_collection], mods=[[m.name, m.type, m.node_group.name if m.type == "NODES" and m.node_group else ""] for m in o.modifiers],
                               materials=[s.material.name for s in o.material_slots if s.material], image=None, faces=len(o.data.polygons) if o.type == "MESH" else 0))
for m in D.materials:
    if m.node_tree:
        out["materials"][m.name] = nodes(m.node_tree) | dict(method=m.surface_render_method, users=m.users)
for g in D.node_groups:
    out["groups"][g.name] = nodes(g) | dict(kind=g.type, users=g.users)
for im in D.images:
    if im.source in ("FILE", "SEQUENCE", "TILED") and im.users:
        p = bpy.path.abspath(im.filepath)
        n = 1
        if im.source == "SEQUENCE":
            d = os.path.dirname(p)
            n = sum(os.path.isfile(os.path.join(d, f"{k:04d}.exr")) for k in range(1, 151))
        ok = os.path.isfile(p) and (im.source != "SEQUENCE" or n == 150)
        out["images"].append(dict(name=im.name, path=os.path.relpath(p, bpy.path.abspath("//..")), size=list(im.size), source=im.source, files=n, relative=im.filepath.startswith("//"), space=im.colorspace_settings.name))
        if not ok:
            out["missing"].append(p)
out["missing"] += [bpy.path.abspath(l.filepath) for l in D.libraries if not os.path.isfile(bpy.path.abspath(l.filepath))]
bad = []
for coll in (D.node_groups, D.materials, D.objects, D.scenes, D.shape_keys):
    for x in coll:
        for a in (x, getattr(x, "node_tree", None)):
            ad = getattr(a, "animation_data", None)
            for d in (ad.drivers if ad else []):
                out["drivers"] += 1
                if not d.is_valid or not d.driver.is_valid:
                    bad.append([x.name, d.data_path])
out["bad_drivers"] = bad
out["lights"] = [dict(name=l.name, type=l.type, energy=l.energy, angle=getattr(l, "angle", None)) for l in D.lights if l.users]
json.dump(out, open(sys.argv[sys.argv.index("--") + 1], "w"), indent=1, default=str)
print("AUDIT objects", len(out["objects"]), "rendered", sum(o["rendered"] for o in out["objects"]), "materials", len(out["materials"]), "images", len(out["images"]), "missing", out["missing"], "drivers", out["drivers"], "bad", bad)
