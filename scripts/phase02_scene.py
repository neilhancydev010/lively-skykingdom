"""Phase 2, step 2: build blender/sky-kingdom.blend from the accepted layers.

blender -b --factory-startup --python-exit-code 1 -P scripts/phase02_scene.py
Every layer is a grid card seen from the camera. A Geometry Nodes modifier slides each vertex along its
own sight line to the distance in the layer's map, so relief never changes where a pixel lands.
PLATE objects carry the painting (unlit). PROXY objects share the relief, are opaque, and are kept out of
the render until lighting needs them.
"""
import json
import math
import pathlib

import bpy
import numpy as np
from mathutils import Vector

ROOT = pathlib.Path(__file__).resolve().parents[1]
BLEND = ROOT / "blender/sky-kingdom.blend"
W, H = 1672, 941
G = json.load(open(ROOT / "assets/geometry/geometry.json"))
F, HOR, CAM_H = G["f_px"], G["horizon"], G["cam_h"]
CAM = Vector((0, 0, CAM_H))
IDS = json.load(open(ROOT / "assets/masks/semantic_ids.json"))

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
for c in list(bpy.data.collections):
    bpy.data.collections.remove(c)
for m in list(bpy.data.materials) + []:
    bpy.data.materials.remove(m)
sc = bpy.context.scene
sc.name = "SkyKingdom"
BLEND.parent.mkdir(exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(BLEND), check_existing=False)     # so that // paths resolve

COLS = ["01_Background_Sky", "02_Distant_Mountains_Islands", "03_Central_Architecture", "04_Cliffs_Terrain",
        "05_Water_Surfaces", "06_Waterfalls", "07_Foreground_Tree", "08_Vegetation", "09_Atmosphere", "10_Camera_Lighting"]
COL = {}
for c in COLS:
    COL[c[:2]] = bpy.data.collections.new(c)
    sc.collection.children.link(COL[c[:2]])
PX = bpy.data.collections.new("PROXY_Light_Receivers")
sc.collection.children.link(PX)


def image(rel, color):
    im = bpy.data.images.load("//../" + rel, check_existing=True)
    im.colorspace_settings.name = "sRGB" if color else "Non-Color"
    im.alpha_mode = "CHANNEL_PACKED"
    return im


def pixels(im, ch):
    a = np.empty(W * H * 4, np.float32)
    im.pixels.foreach_get(a)
    return a.reshape(H, W, 4)[::-1, :, ch]


# ---------------------------------------------------------------- camera and sun
cd = bpy.data.cameras.new("SKY_Camera")
cam = bpy.data.objects.new("SKY_Camera", cd)
COL["10"].objects.link(cam)
cam.location = CAM
cam.rotation_euler = (math.radians(90), 0, 0)
cd.sensor_width = 36
cd.lens = 36 * F / W
cd.shift_y = (HOR - H / 2) / W          # level camera; the lens shift puts the horizon where it was painted
cd.clip_start, cd.clip_end = .5, 6000
cam.lock_location = cam.lock_rotation = (True,) * 3
sc.camera = cam
sun = bpy.data.objects.new("SKY_Sun", bpy.data.lights.new("SKY_Sun", "SUN"))
COL["10"].objects.link(sun)
ray = Vector(((279 - W / 2) / F, 1, (HOR - 160) / F))        # towards the painted sun
sun.rotation_euler = ray.to_track_quat("Z", "Y").to_euler()
sun.data.energy, sun.data.angle, sun.data.color = 3, math.radians(.6), (1, .86, .68)


# ---------------------------------------------------------------- relief modifier
def relief_group():
    g = bpy.data.node_groups.new("SKY_ViewRelief", "GeometryNodeTree")
    I = g.interface
    I.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    I.new_socket("Distance Map", in_out="INPUT", socket_type="NodeSocketImage")
    for n, d in (("Near", 1.0), ("Far", 10.0), ("Card Distance", 5.0), ("Shape", 1.0), ("Fine Relief", 0.0)):
        s = I.new_socket(n, in_out="INPUT", socket_type="NodeSocketFloat")
        s.default_value = d
    I.new_socket("Camera", in_out="INPUT", socket_type="NodeSocketObject")
    I.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, L = g.nodes, g.links
    gi, go = N.new("NodeGroupInput"), N.new("NodeGroupOutput")

    def math_(op, a, b=None):
        n = N.new("ShaderNodeMath")
        n.operation = op
        for k, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[k].default_value = v
            else:
                L.new(v, n.inputs[k])
        return n.outputs[0]

    uv = N.new("GeometryNodeInputNamedAttribute")
    uv.data_type = "FLOAT_VECTOR"
    uv.inputs[0].default_value = "UVMap"
    im = N.new("GeometryNodeImageTexture")
    im.extension = "EXTEND"
    L.new(gi.outputs["Distance Map"], im.inputs["Image"])
    L.new(uv.outputs[0], im.inputs["Vector"])
    sep = N.new("FunctionNodeSeparateColor")
    L.new(im.outputs["Color"], sep.inputs[0])
    ratio = math_("DIVIDE", gi.outputs["Far"], gi.outputs["Near"])
    dist = math_("MULTIPLY", gi.outputs["Near"], math_("POWER", ratio, sep.outputs[0]))
    fine = math_("MULTIPLY", math_("SUBTRACT", .5, sep.outputs[1]), math_("MULTIPLY", gi.outputs["Fine Relief"], 2))
    dist = math_("MULTIPLY", dist, math_("ADD", 1, fine))
    k = math_("DIVIDE", dist, gi.outputs["Card Distance"])
    k = math_("ADD", 1, math_("MULTIPLY", math_("SUBTRACT", k, 1), gi.outputs["Shape"]))
    oi = N.new("GeometryNodeObjectInfo")
    oi.transform_space = "RELATIVE"
    L.new(gi.outputs["Camera"], oi.inputs["Object"])
    pos = N.new("GeometryNodeInputPosition")

    def vec(op, a, b, sock=1):
        n = N.new("ShaderNodeVectorMath")
        n.operation = op
        L.new(a, n.inputs[0])
        L.new(b, n.inputs["Scale"] if op == "SCALE" else n.inputs[1])
        return n.outputs[0]

    c = oi.outputs["Location"]
    out = vec("ADD", c, vec("SCALE", vec("SUBTRACT", pos.outputs[0], c), k))
    sp = N.new("GeometryNodeSetPosition")
    L.new(gi.outputs["Geometry"], sp.inputs["Geometry"])
    L.new(out, sp.inputs["Position"])
    # Texture coordinates weighted by depth. The shader divides by Z again, which makes them exactly linear on
    # screen, so relief cannot make the painting drift inside a cell.
    cx = N.new("ShaderNodeSeparateXYZ")
    L.new(uv.outputs[0], cx.inputs[0])
    cb = N.new("ShaderNodeCombineXYZ")
    L.new(math_("MULTIPLY", cx.outputs[0], k), cb.inputs[0])
    L.new(math_("MULTIPLY", cx.outputs[1], k), cb.inputs[1])
    L.new(k, cb.inputs[2])
    st = N.new("GeometryNodeStoreNamedAttribute")
    st.data_type, st.domain = "FLOAT_VECTOR", "POINT"
    st.inputs["Name"].default_value = "plate_uvz"
    L.new(sp.outputs[0], st.inputs["Geometry"])
    L.new(cb.outputs[0], st.inputs["Value"])
    L.new(st.outputs[0], go.inputs[0])
    return g


GROUP = relief_group()


def add_relief(o, name):
    g = G["layers"][name]
    m = o.modifiers.new("ViewRelief", "NODES")
    m.node_group = GROUP
    val = {"Distance Map": image(f"assets/geometry/{name}.png", False), "Near": g["near"], "Far": g["far"],
           "Card Distance": float(o["card_distance"]), "Shape": 1.0, "Fine Relief": g["relief"], "Camera": cam}
    for it in GROUP.interface.items_tree:
        if it.item_type == "SOCKET" and it.in_out == "INPUT" and it.name in val:
            getattr(m.properties.inputs, it.identifier).value = val[it.name]     # Blender 5.3 modifier API
    o.update_tag()


# ---------------------------------------------------------------- meshes
def grid(name, d, cell, keep):
    """Card at distance d, cut to the cells where `keep` is true. Vertices sit on exact pixel positions."""
    xs = np.unique(np.append(np.arange(0, W, cell), W))
    ys = np.unique(np.append(np.arange(0, H, cell), H))
    X, Y = np.meshgrid(xs, ys)
    v = np.stack([(X - W / 2) / F * d, np.zeros_like(X, float), (HOR - Y) / F * d + CAM_H - CAM_H], -1).reshape(-1, 3)
    n = len(xs)
    faces = []
    for j in range(len(ys) - 1):
        for i in range(n - 1):
            if keep[ys[j]:ys[j + 1], xs[i]:xs[i + 1]].any():
                a = j * n + i
                faces.append((a, a + n, a + n + 1, a + 1))
    used = np.unique(np.array(faces))
    remap = np.full(len(v), -1)
    remap[used] = np.arange(len(used))
    me = bpy.data.meshes.new(name)
    me.from_pydata(v[used].tolist(), [], remap[np.array(faces)].tolist())
    uv = np.stack([X / W, 1 - Y / H], -1).reshape(-1, 2)[used]
    lay = me.uv_layers.new(name="UVMap")
    li = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", li)
    lay.data.foreach_set("uv", uv[li].astype(np.float32).ravel())
    me.shade_smooth()
    return me


def obj(name, me, d, col):
    o = bpy.data.objects.new(name, me)
    o.location = (0, d, CAM_H)            # the origin's distance also decides the drawing order
    o["card_distance"] = d
    col.objects.link(o)
    return o


def plate_uv(nt):
    N, L = nt.nodes, nt.links
    at, sx, dv = N.new("ShaderNodeAttribute"), N.new("ShaderNodeSeparateXYZ"), N.new("ShaderNodeVectorMath")
    at.attribute_name, dv.operation = "plate_uvz", "DIVIDE"
    zz = N.new("ShaderNodeCombineXYZ")
    L.new(at.outputs["Vector"], sx.inputs[0])
    for i in range(3):
        L.new(sx.outputs[2], zz.inputs[i])
    L.new(at.outputs["Vector"], dv.inputs[0])
    L.new(zz.outputs[0], dv.inputs[1])
    for i, n in enumerate((at, sx, zz, dv)):
        n.location = (-900 + i * 200, 0)
    return dv.outputs[0]


def plate_material(name, tex, mask=None):
    m = bpy.data.materials.new(name)
    if not m.node_tree:
        m.use_nodes = True
    m.surface_render_method = "BLENDED"
    m.use_transparent_shadow = False
    nt = m.node_tree
    nt.nodes.clear()
    N, L = nt.nodes, nt.links
    t = N.new("ShaderNodeTexImage")
    t.image, t.extension = image(tex, True), "EXTEND"
    e, tr, mx, out = (N.new(x) for x in ("ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeOutputMaterial"))
    uv = plate_uv(nt)
    L.new(uv, t.inputs["Vector"])
    L.new(t.outputs["Color"], e.inputs["Color"])
    a = t.outputs["Alpha"]
    if mask:
        k = N.new("ShaderNodeTexImage")
        k.image, k.extension = image(mask, False), "EXTEND"
        L.new(uv, k.inputs["Vector"])
        a = k.outputs["Color"]
    L.new(a, mx.inputs[0])
    L.new(tr.outputs[0], mx.inputs[1])
    L.new(e.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], out.inputs[0])
    for i, n in enumerate((t, e, tr, mx, out)):
        n.location = (i * 220, 0)
    return m


def proxy_material(name, tex):
    """Neutral grey, cut to the layer's outline. Phase 3 gives these real surface settings."""
    m = bpy.data.materials.new(name)
    if not m.node_tree:
        m.use_nodes = True
    m.surface_render_method = "DITHERED"
    nt = m.node_tree
    nt.nodes.clear()
    N, L = nt.nodes, nt.links
    t = N.new("ShaderNodeTexImage")
    t.image, t.extension = image(tex, True), "EXTEND"
    L.new(plate_uv(nt), t.inputs["Vector"])
    cut, b, tr, mx, out = (N.new(x) for x in ("ShaderNodeMath", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent",
                                              "ShaderNodeMixShader", "ShaderNodeOutputMaterial"))
    cut.operation, cut.inputs[1].default_value = "GREATER_THAN", .5
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (.5, .5, .5, 1), .9
    L.new(t.outputs["Alpha"], cut.inputs[0])
    L.new(cut.outputs[0], mx.inputs[0])
    L.new(tr.outputs[0], mx.inputs[1])
    L.new(b.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], out.inputs[0])
    for i, n in enumerate((t, cut, b, tr, mx, out)):
        n.location = (i * 200, 0)
    return m


DEST = {"sky": "01", "mountain": "02", "far_lands": "02", "castle_ruins": "03", "ruins_near": "03", "plateau": "04", "bank": "04",
        "pool_rim": "04", "front_boulders": "04", "pool": "05", "cascade": "06", "falls": "06", "tree_limbs": "07", "tree_leaves": "07",
        "shrub": "08", "near_flowers": "08", "lily_pads": "08", "cloud_mid": "09", "cloud_sea": "09", "cloud_front": "09"}
CELL = {"sky": 38, "cloud_sea": 10, "cloud_mid": 8, "cloud_front": 8, "mountain": 8, "far_lands": 6, "pool": 8}
PARTS = {"falls": {"fall_left": (690, 795), "fall_broken": (800, 862), "fall_centre": (863, 930), "fall_right": (1240, 1420)},
         "castle_ruins": {"castle": (0, 1380), "ruins_right": (1380, W)}}
SOLID = ["mountain", "far_lands", "plateau", "castle_ruins", "ruins_near", "bank", "pool", "pool_rim", "shrub", "tree_limbs", "tree_leaves",
         "front_boulders", "near_flowers", "lily_pads"]
stats = {}
for name, g in G["layers"].items():
    tex = f"assets/layers/{g['index']:02d}_{name}.png"
    alpha = pixels(image(tex, True), 3)
    mat = plate_material("PLATE_" + name, tex)
    pmat = proxy_material("PROXY_" + name, tex) if name in SOLID else None
    for part, (x0, x1) in PARTS.get(name, {name: (0, W)}).items():
        keep = alpha > 0
        keep[:, :x0] = keep[:, x1:] = False
        me = grid("PLATE_" + part, g["sort"], CELL.get(name, 4), keep)
        o = obj("PLATE_" + part, me, g["sort"], COL[DEST[name]])
        me.materials.append(mat)
        add_relief(o, name)
        stats[part] = len(me.polygons)
        if name in SOLID:
            pm = grid("PROXY_" + part, g["sort"], CELL.get(name, 4), keep & (alpha > .4))
            q = obj("PROXY_" + part, pm, g["sort"], PX)
            pm.materials.append(pmat)
            add_relief(q, name)
            q.hide_render = True
            q.hide_set(True)

# Separate handles for water painted inside a larger layer: same colours laid over themselves, so nothing changes at rest.
lab = np.rint(pixels(image("assets/masks/semantic_ids.png", False), 0) * 255).astype(int)
for part, src, col, lift in (("river_strip", "plateau", "05", .9995), ("fall_far", "far_lands", "06", .9995)):
    g = G["layers"][src]
    m = lab == IDS[part]
    keep = m.copy()
    for ax in (0, 1):
        for s in (-3, 3):
            keep |= np.roll(m, s, ax)
    d = g["sort"] * lift
    me = grid("PLATE_" + part, d, 4, keep)
    o = obj("PLATE_" + part, me, d, COL[col])
    me.materials.append(plate_material("PLATE_" + part, f"assets/layers/{g['index']:02d}_{src}.png", f"assets/geometry/handle_{part}.png"))
    add_relief(o, src)
    stats[part] = len(me.polygons)

# Empty haze cards for Phase 7. Hidden; no material effect yet.
for n, d in (("HAZE_sky_to_mountain", 2300), ("HAZE_mountain_to_islands", 1340), ("HAZE_islands_to_plateau", 800)):
    o = obj(n, grid(n, d, 209, np.ones((H, W), bool)), d, COL["09"])
    o.hide_render = True
    o.hide_set(True)

# ---------------------------------------------------------------- render settings
r = sc.render
r.engine = "BLENDER_EEVEE"
r.resolution_x, r.resolution_y, r.resolution_percentage = W, H, 100
r.fps, sc.frame_start, sc.frame_end = 30, 1, 150
r.filter_size = 0.0                       # one texture pixel per render pixel: no softening
sc.eevee.taa_render_samples = 16
sc.view_settings.view_transform, sc.view_settings.look = "Standard", "None"
r.dither_intensity = 0
r.image_settings.file_format, r.image_settings.color_depth = "PNG", "16"
if not sc.world:
    sc.world = bpy.data.worlds.new("World")
if sc.world.node_tree:
    for n in sc.world.node_tree.nodes:
        if n.type == "BACKGROUND":
            n.inputs[0].default_value, n.inputs[1].default_value = (0, 0, 0, 1), 1
r.filepath = "//../renders/preview/phase02/frame_"
for im in list(bpy.data.images):
    if im.users == 0:
        bpy.data.images.remove(im)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(BLEND), check_existing=False)
print("FACES", sum(stats.values()), stats)
print("PATHS", sorted({p[:5] for p in bpy.utils.blend_paths(absolute=False)}), len(bpy.utils.blend_paths()))
