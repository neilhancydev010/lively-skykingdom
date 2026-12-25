"""Phase 3, step 3: evaluate the static plate materials once, then build the fast scene.

blender -b blender/sky-kingdom_p03_live.blend -P scripts/phase03_bake.py -- bake 0 2     (half of the layers)
blender -b blender/sky-kingdom_p03_live.blend -P scripts/phase03_bake.py -- bake 1 2     (the other half)
blender -b blender/sky-kingdom_p03_live.blend -P scripts/phase03_bake.py -- build
The fixed camera makes this exact: one stored pixel per picture pixel. Water, clouds, sky and flower glow stay live.
"""
import pathlib
import sys

import bpy

ROOT = pathlib.Path(bpy.data.filepath).resolve().parents[1]
OUT = ROOT / "assets/materials/surface"
OUT.mkdir(parents=True, exist_ok=True)
args = sys.argv[sys.argv.index("--") + 1:]
sc = bpy.context.scene
STATIC = ["mountain", "far_lands", "plateau", "castle_ruins", "ruins_near", "bank", "pool_rim", "front_boulders", "tree_limbs", "tree_leaves",
          "shrub", "near_flowers", "lily_pads"]
ctl = bpy.data.node_groups["SKY_Strength"].nodes
plates = [o for o in sc.objects if o.name.startswith("PLATE_")]
node = lambda nt, kind: next(n for n in nt.nodes if n.type == kind)

if args[0] == "bake":
    ctl["Flower Glow"].outputs[0].default_value = 0
    sc.eevee.taa_render_samples = 1                             # nothing varies inside a pixel, so one sample is exact
    for name in STATIC[int(args[1])::int(args[2])]:
        m = bpy.data.materials["PLATE_" + name]
        nt = m.node_tree
        nt.links.new(node(nt, "EMISSION").outputs[0], node(nt, "OUTPUT_MATERIAL").inputs[0])      # ignore transparency
        node(nt, "EMISSION").inputs["Strength"].default_value = .5      # headroom: highlights can pass 1 before blending
        for o in plates:
            o.hide_render = o.data.materials[0] != m
        sc.render.filepath = str(OUT / f"{name}.png")
        bpy.ops.render.render(write_still=True)
        print("BAKED", name, flush=True)
else:
    for name in STATIC:
        m = bpy.data.materials["PLATE_" + name]
        nt = m.node_tree
        N, L = nt.nodes, nt.links
        paint = next(n for n in N if n.type == "TEX_IMAGE" and "layers/" in n.image.filepath)
        em, mix, tr, out = (node(nt, k) for k in ("EMISSION", "MIX_SHADER", "BSDF_TRANSPARENT", "OUTPUT_MATERIAL"))
        uv = paint.inputs[0].links[0].from_socket
        keep, todo = set(), [out, paint]
        L.remove(em.inputs["Color"].links[0])
        while todo:                                             # keep only what the output still needs
            n = todo.pop()
            if n in keep:
                continue
            keep.add(n)
            todo += [l.from_node for i in n.inputs for l in i.links]
        for n in [n for n in N if n not in keep]:
            N.remove(n)

        def tex(path, color):
            t = N.new("ShaderNodeTexImage")
            t.image = bpy.data.images.load("//../" + path, check_existing=True)
            t.image.colorspace_settings.name = "sRGB" if color else "Non-Color"
            t.extension = "EXTEND"
            L.new(uv, t.inputs[0])
            return t.outputs["Color"]

        def new(kind, **a):
            n = N.new(kind)
            for k, v in a.items():
                setattr(n, k, v)
            return n
        g = new("ShaderNodeGroup")
        g.node_tree = bpy.data.node_groups["SKY_Strength"]
        x = new("ShaderNodeMix", data_type="VECTOR", clamp_factor=True, label="painting to material")
        q = [i for i in x.inputs if i.type == "VECTOR" and i.name in "AB"]
        L.new(g.outputs["Strength"], x.inputs[0])
        L.new(paint.outputs["Color"], q[0])
        up = new("ShaderNodeVectorMath", operation="SCALE", label="stored at half brightness")
        up.inputs["Scale"].default_value = 2
        L.new(tex(f"assets/materials/surface/{name}.png", True), up.inputs[0])
        L.new(up.outputs[0], q[1])
        res = next(o for o in x.outputs if o.type == "VECTOR")
        if name in ("bank", "near_flowers"):                   # petals lift by their own colour; Phase 5 may animate this
            s = new("ShaderNodeSeparateXYZ")
            L.new(tex("assets/materials/splat_c.png", False), s.inputs[0])
            a = new("ShaderNodeMath", operation="MULTIPLY")
            L.new(s.outputs[2], a.inputs[0])
            L.new(g.outputs["Flower Glow"], a.inputs[1])
            b = new("ShaderNodeMath", operation="MULTIPLY")
            L.new(a.outputs[0], b.inputs[0])
            k = new("ShaderNodeMath", operation="MULTIPLY")
            L.new(g.outputs["Strength"], k.inputs[0])
            k.inputs[1].default_value = .035
            L.new(k.outputs[0], b.inputs[1])
            c = new("ShaderNodeVectorMath", operation="ADD")
            L.new(paint.outputs["Color"], c.inputs[0])
            c.inputs[1].default_value = (.02, .03, .10)
            d = new("ShaderNodeVectorMath", operation="SCALE")
            L.new(c.outputs[0], d.inputs[0])
            L.new(b.outputs[0], d.inputs["Scale"])
            e = new("ShaderNodeVectorMath", operation="ADD")
            L.new(res, e.inputs[0])
            L.new(d.outputs[0], e.inputs[1])
            res = e.outputs[0]
        L.new(res, em.inputs["Color"])
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=False, do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "blender/sky-kingdom.blend"), check_existing=False)
    print("BUILT", sorted(bpy.data.node_groups.keys()))
