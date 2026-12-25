"""Joins the wind to the plant materials made in Phase 3. The painting, its matte, the baked surface detail and the glow all read the
same moved coordinate, so they cannot slide apart. Nothing else in the materials is changed."""
from nodes import D, T, group, image, plate_parts, prune
from veg_config import *


def controls():
    t, i, done = group("VEG_Controls", [], [k + ":f" for k in CONTROLS])
    out = {}
    for k, v in CONTROLS.items():
        n = t.new("ShaderNodeValue", label=k)
        n.name = k
        n.outputs[0].default_value = v
        out[k] = n.outputs[0]
    m = out["Master"]
    done(**{k.replace(" ", "_"): (v if k == "Master" else t.mul(v, m)) for k, v in out.items()})


def fine_picture(name):
    """Reads the 3x finer painting. Four exact texels are blended by hand, weighted by how much plant each holds: Blender's own filter
    would shrink the picture first (mipmaps) and soften every leaf edge, and plain blending would leave colour fringes."""
    x0, y0, x1, y1 = PLANTS[name]["box"]
    n = ((x1 - x0) * 3, (y1 - y0) * 3)
    t, i, done = group(f"VEG_Fine_{name}", ["Local:v"], ["Color:v", "Alpha:f"])
    im = image(f"assets/vegetation/{name}_paint.png", color=True)
    q = t.sep(i["Local"])
    fx, fy = t.sub(t.mul(q[0], n[0]), .5), t.sub(t.mul(q[1], n[1]), .5)
    ix, iy = t.m("FLOOR", t.add(fx, .002)), t.m("FLOOR", t.add(fy, .002))
    wx, wy = t.m("MAXIMUM", t.sub(fx, ix), 0), t.m("MAXIMUM", t.sub(fy, iy), 0)
    col, al = (0, 0, 0), 0.0
    for a in (0, 1):
        for b in (0, 1):
            e = t.new("ShaderNodeTexImage", extension="EXTEND", interpolation="Closest")
            e.image = im
            t.put(t.xyz(t.div(t.add(ix, a + .5), n[0]), t.div(t.add(iy, b + .5), n[1])), e.inputs[0])
            w = t.mul(t.mul(wx if a else t.sub(1, wx), wy if b else t.sub(1, wy)), e.outputs["Alpha"])
            col, al = t.v("ADD", col, t.v("SCALE", e.outputs["Color"], scale=w)), t.add(al, w)
    done(Color=t.v("SCALE", col, scale=t.div(1, t.m("MAXIMUM", al, 1e-5))), Alpha=al)
    return f"VEG_Fine_{name}"


def build(name):
    c = PLANTS[name]
    m = D.objects[f"PLATE_{name}"].data.materials[0]
    nt = m.node_tree
    paint, coord, em = plate_parts(m)
    t = T(nt, 5200)
    ctl = t.group("VEG_Controls")
    users = [l.to_socket for l in coord.links]
    mv = t.group(f"VEG_Move_{name}", Coord=coord, Strength=ctl[PART[name]])
    for s in users:
        nt.links.new(mv["Coord"], s)
    fine = t.group(fine_picture(name), Local=mv["Local"])
    for a, b in (("Color", "Color"), ("Alpha", "Alpha")):
        for s in [l.to_socket for l in paint.outputs[a].links]:
            nt.links.new(fine[b], s)
    q = t.tex(f"assets/vegetation/{name}_tilt.png", mv["Local"])
    glow = next((l for n in nt.nodes if n.type == "GROUP" and n.node_tree.name == "SKY_Strength" for l in n.outputs["Flower Glow"].links), None)
    col = em.inputs["Color"].links[0].from_socket
    if glow:                                                         # take the old petal lift out of the sum; the new light goes in its place
        add = col.node
        col = next(l.from_socket for i_ in add.inputs if i_.is_linked for l in i_.links if l.from_node.type == "MIX")
    amount = t.mul(t.mul(q[2], ctl["Leaf Light"]), t.mul(ctl[PART[name]], c["light"]))
    tilt = t.v("SCALE", t.v("SUBTRACT", t.xyz(q[0], q[1]), (.5, .5, 0)), scale=2)
    L = t.group("VEG_LeafLight", Tilt=tilt, Turn=mv["Turn"], Gust=mv["Gust"], Through=q[3], Amount=amount)["Light"]
    col = t.v("MULTIPLY", col, L)
    if glow:
        sg = next(n for n in nt.nodes if n.type == "GROUP" and n.node_tree.name == "SKY_Strength")
        g = t.group("VEG_Glow", Coord=mv["Coord"], Paint=fine["Color"], Strength=t.mul(ctl["Glow"], sg.outputs["Flower Glow"]))
        col = t.v("ADD", col, g["Light"])
    nt.links.new(col, em.inputs["Color"])
    prune(nt)
    return len(nt.nodes)


def far_woods():
    """Plateau trees: a slow run of light over the canopy as gusts pass. Outlines stay still, as they would at 400 m."""
    m = D.objects["PLATE_plateau"].data.materials[0]
    nt = m.node_tree
    paint, coord, em = plate_parts(m)
    t = T(nt, 5200)
    ctl = t.group("VEG_Controls")
    w = t.group("VEG_Wind", Coord=coord, Depth=FAR["depth"], Speed=FAR["wind"])
    q = t.tex("assets/vegetation/far_and_glow.png", coord)
    k = t.add(1, t.mul(t.mul(w["Gust"], q[0]), t.mul(ctl["Far Shade"], FAR["light"])))
    t.put(t.v("SCALE", em.inputs["Color"].links[0].from_socket, scale=k), em.inputs["Color"])
