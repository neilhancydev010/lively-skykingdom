"""Shader-node helper for the water modules: every call makes one node and returns its output."""
import bpy

D = bpy.data
KIND = {"f": "NodeSocketFloat", "v": "NodeSocketVector", "c": "NodeSocketColor"}


def image(rel, color=False, exact=False):
    im = D.images.load("//../" + rel, check_existing=True)
    im.colorspace_settings.name = "sRGB" if color else "Non-Color"
    im.alpha_mode = "CHANNEL_PACKED"
    if exact:
        im.use_half_precision = False         # positions need more than 11 bits, or motion would step
    return im


class T:
    def __init__(s, nt, x=0):
        s.nt, s.N, s.L, s.x = nt, nt.nodes, nt.links, x

    def new(s, kind, **a):
        n = s.N.new(kind)
        for k, v in a.items():
            setattr(n, k, v)
        n.location = (s.x % 2600, -(s.x // 2600) * 320)
        s.x += 190
        return n

    def put(s, v, sock):
        if isinstance(v, bpy.types.NodeSocket):
            s.L.new(v, sock)
        elif v is not None:
            sock.default_value = v

    def m(s, op, a, b=None, c=None, clamp=False):
        n = s.new("ShaderNodeMath", operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)):
            s.put(v, n.inputs[i])
        return n.outputs[0]

    add = lambda s, a, b: s.m("ADD", a, b)
    sub = lambda s, a, b: s.m("SUBTRACT", a, b)
    mul = lambda s, a, b: s.m("MULTIPLY", a, b)
    div = lambda s, a, b: s.m("DIVIDE", a, b)

    def v(s, op, a, b=None, scale=None):
        n = s.new("ShaderNodeVectorMath", operation=op)
        s.put(a, n.inputs[0])
        s.put(b, n.inputs[1])
        s.put(scale, n.inputs["Scale"]) if scale is not None else None
        return n.outputs["Value"] if op in ("DOT_PRODUCT", "LENGTH") else n.outputs["Vector"]

    def xyz(s, x, y, z=0.0):
        n = s.new("ShaderNodeCombineXYZ")
        for i, v in enumerate((x, y, z)):
            s.put(v, n.inputs[i])
        return n.outputs[0]

    def sep(s, v):
        n = s.new("ShaderNodeSeparateXYZ")
        s.put(v, n.inputs[0])
        return n.outputs

    def lerp(s, a, b, f):
        n = s.new("ShaderNodeMix", data_type="VECTOR", clamp_factor=True)
        s.put(f, n.inputs[0])
        q = [i for i in n.inputs if i.type == "VECTOR" and i.name in "AB"]
        s.put(a, q[0])
        s.put(b, q[1])
        return next(o for o in n.outputs if o.type == "VECTOR")

    def step(s, x, lo, hi):
        n = s.new("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
        for k, v in (("Value", x), ("From Min", lo), ("From Max", hi)):
            s.put(v, n.inputs[k])
        return n.outputs[0]

    def tex(s, name, vec, color=False, exact=False, repeat=False):
        """Returns red, green, blue, alpha, colour."""
        n = s.new("ShaderNodeTexImage", extension="REPEAT" if repeat else "EXTEND")
        n.image = image(name, color, exact)
        s.put(vec, n.inputs[0])
        q = s.sep(n.outputs["Color"])
        return q[0], q[1], q[2], n.outputs["Alpha"], n.outputs["Color"]

    def group(s, g, **a):
        n = s.new("ShaderNodeGroup")
        n.node_tree = D.node_groups[g] if isinstance(g, str) else g
        for k, v in a.items():
            s.put(v, n.inputs[k.replace("_", " ")])
        return n.outputs

    def lum(s, c):
        return s.v("DOT_PRODUCT", c, (.2126, .7152, .0722))

    def seen(s, base, rough, normal, ior):
        """Light a Principled surface sends to the camera."""
        n = s.new("ShaderNodeBsdfPrincipled")
        for k, v in (("Base Color", base), ("Roughness", rough), ("Normal", normal), ("IOR", ior)):
            s.put(v, n.inputs[k])
        r = s.new("ShaderNodeShaderToRGB")
        s.L.new(n.outputs[0], r.inputs[0])
        return s.lum(r.outputs[0])


def group(name, ins, outs):
    """ins/outs: 'Name:type' or 'Name:f=1.0'. Returns (helper, inputs, finish)."""
    g = D.node_groups.new(name, "ShaderNodeTree")
    for spec, way in [(x, "INPUT") for x in ins] + [(x, "OUTPUT") for x in outs]:
        n, k = spec.split(":")
        k, _, d = k.partition("=")
        q = g.interface.new_socket(n, in_out=way, socket_type=KIND[k])
        if d:
            q.default_value = float(d)
    t = T(g)
    i = t.new("NodeGroupInput")
    o = g.nodes.new("NodeGroupOutput")
    o.location = (2900, 0)

    def done(**a):
        for k, v in a.items():
            t.put(v, o.inputs[k.replace("_", " ")])
        return g
    return t, {q.name: q for q in i.outputs if q.name}, done


def plate_parts(m):
    """The painting's texture node, its coordinates, and the emission node of a PLATE material."""
    nt = m.node_tree
    paint = next(n for n in nt.nodes if n.type == "TEX_IMAGE" and "layers/" in n.image.filepath)
    return paint, paint.inputs[0].links[0].from_socket, next(n for n in nt.nodes if n.type == "EMISSION")


def prune(nt):
    """Delete nodes the output no longer uses."""
    todo, keep = [n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"], set()
    while todo:
        n = todo.pop()
        if n not in keep:
            keep.add(n)
            todo += [l.from_node for i in n.inputs for l in i.links]
    for n in [n for n in nt.nodes if n not in keep]:
        nt.nodes.remove(n)


def card(name, box, d, cam, col, hidden=False):
    """A flat card that exactly covers a picture rectangle at distance d."""
    from config import H, W
    F = cam.data.lens / 36 * W
    HOR = cam.data.shift_y * W + H / 2
    x0, y0, x1, y1 = box
    me = D.meshes.new(name)
    P = [((x - W / 2) / F * d, 0, (HOR - y) / F * d) for x, y in ((x0, y1), (x1, y1), (x1, y0), (x0, y0))]
    me.from_pydata(P, [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name="UVMap")
    for l, c in zip(uv.data, ((0, 0), (1, 0), (1, 1), (0, 1))):
        l.uv = c
    o = D.objects.new(name, me)
    o.location = (cam.location.x, d, cam.location.z)
    o.visible_shadow = False
    col.objects.link(o)
    return o


def overlay_material(name, build, additive=False):
    """See-through material. build(t) returns (colour, opacity)."""
    m = D.materials.new(name)
    if not m.node_tree:
        m.use_nodes = True
    m.surface_render_method = "BLENDED"
    m.use_transparent_shadow = False
    nt = m.node_tree
    nt.nodes.clear()
    t = T(nt)
    col, a = build(t)
    e, tr, out = t.new("ShaderNodeEmission"), t.new("ShaderNodeBsdfTransparent"), t.new("ShaderNodeOutputMaterial")
    t.put(col, e.inputs["Color"])
    if additive:
        t.put(a, e.inputs["Strength"])
        x = t.new("ShaderNodeAddShader")
        t.L.new(tr.outputs[0], x.inputs[0])
        t.L.new(e.outputs[0], x.inputs[1])
    else:
        x = t.new("ShaderNodeMixShader")
        t.put(a, x.inputs[0])
        t.L.new(tr.outputs[0], x.inputs[1])
        t.L.new(e.outputs[0], x.inputs[2])
    t.L.new(x.outputs[0], out.inputs[0])
    return m
