"""Blender half of the tree: Geometry Nodes that bend the tree meshes, and the hidden fractal skeleton (Phase 6 can cast shadows from it)."""
import math

from nodes import D, T, image
from veg_config import *


def wind_group(cam):
    """Moves the vertices of any tree mesh by the stored branch pictures. The painting stays stuck to the mesh."""
    x0, y0, x1, y1 = PLANTS["tree_leaves"]["box"]
    g = D.node_groups.new("VEG_WindBranches", "GeometryNodeTree")
    g.is_modifier = True
    g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    g.interface.new_socket("Strength", in_out="INPUT", socket_type="NodeSocketFloat").default_value = 1
    g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    t = T(g)
    i, o = t.new("NodeGroupInput"), t.new("NodeGroupOutput")
    uv = t.new("GeometryNodeInputNamedAttribute", data_type="FLOAT_VECTOR")
    uv.inputs[0].default_value = "UVMap"
    c = t.sep(uv.outputs[0])
    at = t.xyz(t.div(t.sub(t.mul(c[0], W), x0), x1 - x0), t.div(t.sub(t.mul(c[1], H), H - y1), y1 - y0))
    turn = t.mul(t.sub(t.new("GeometryNodeInputSceneTime").outputs["Frame"], 1), 2 * math.pi / 150)
    dx = dy = 0.0
    for k in SWAY:
        im = t.new("GeometryNodeImageTexture", interpolation="Linear", extension="EXTEND")
        im.inputs["Image"].default_value = image(f"assets/vegetation/branch_{k}.png", exact=True)
        t.put(at, im.inputs["Vector"])
        q = t.new("FunctionNodeSeparateColor")
        t.put(im.outputs["Color"], q.inputs[0])
        cs, sn = t.m("COSINE", t.mul(turn, k)), t.m("SINE", t.mul(turn, k))
        r, gr, b, a = [t.sub(v, .5) for v in (*q.outputs[:3], im.outputs["Alpha"])]
        dx = t.add(dx, t.add(t.mul(r, cs), t.mul(gr, sn)))
        dy = t.add(dy, t.add(t.mul(b, cs), t.mul(a, sn)))
    cm = t.new("GeometryNodeObjectInfo", transform_space="RELATIVE")
    cm.inputs["Object"].default_value = cam
    dist = t.sub(t.sep(t.new("GeometryNodeInputPosition").outputs[0])[1], t.sep(cm.outputs["Location"])[1])
    m = t.mul(t.mul(dist, 2 * SCALE / F), i.outputs["Strength"])
    sp = t.new("GeometryNodeSetPosition")
    t.L.new(i.outputs[0], sp.inputs[0])
    t.put(t.xyz(t.mul(dx, m), 0.0, t.mul(t.mul(dy, m), -1)), sp.inputs["Offset"])
    t.L.new(sp.outputs[0], o.inputs[0])
    return g


def attach(o, g, first=False):
    m = o.modifiers.new("WindBranches", "NODES")
    m.node_group = g
    if first:
        o.modifiers.move(len(o.modifiers) - 1, 0)


def skeleton(tree, cam, col):
    """The grown branches as thin tubes at the tree's distance. Never rendered."""
    d = PLANTS["tree_leaves"]["depth"]
    hor = cam.data.shift_y * W + H / 2
    me = D.meshes.new("VEG_FractalTree")
    P = tree["pos"]
    me.from_pydata([((x - W / 2) / F * d, 0, (hor - y) / F * d) for x, y in P], [(p, i) for i, p in enumerate(tree["parent"]) if p >= 0], [])
    for n, kind, v in (("UVMap", "FLOAT2", [c for x, y in P for c in (x / W, 1 - y / H)]), ("radius_m", "FLOAT", [r / F * d for r in tree["radius"]]), ("level", "INT", tree["level"])):
        a = me.attributes.new(n, kind, "POINT")
        a.data.foreach_set("vector" if kind == "FLOAT2" else "value", v)
    o = D.objects.new("VEG_FractalTree", me)
    o.location = (cam.location.x, cam.location.y + d, cam.location.z)
    o.hide_render = True
    o.display_type = "WIRE"
    col.objects.link(o)
    g = D.node_groups.new("VEG_Tubes", "GeometryNodeTree")
    g.is_modifier = True
    g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    t = T(g)
    i, out = t.new("NodeGroupInput"), t.new("NodeGroupOutput")
    mc, circ, cv = t.new("GeometryNodeMeshToCurve"), t.new("GeometryNodeCurvePrimitiveCircle"), t.new("GeometryNodeCurveToMesh")
    circ.inputs["Resolution"].default_value = 5
    circ.inputs["Radius"].default_value = 1
    ra = t.new("GeometryNodeInputNamedAttribute", data_type="FLOAT")
    ra.inputs[0].default_value = "radius_m"
    t.L.new(i.outputs[0], mc.inputs[0])
    t.L.new(mc.outputs[0], cv.inputs[0])
    t.L.new(circ.outputs[0], cv.inputs["Profile Curve"])
    t.L.new(ra.outputs[0], cv.inputs["Scale"])
    t.L.new(cv.outputs[0], out.inputs[0])
    o.modifiers.new("Tubes", "NODES").node_group = g
    return o
