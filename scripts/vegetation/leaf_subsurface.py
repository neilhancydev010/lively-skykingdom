"""Light on turning leaves. A small lit leaf surface is shaded twice by EEVEE with the scene's own lamps: as it hangs, and as the wind
has turned it. The ratio multiplies the painting, so at rest the painting is untouched. The low sun stands behind the leaves,
so most of the change is light coming through them (thin-sheet translucency plus a little subsurface scattering)."""
from nodes import D, group


def build_nodes():
    t, i, done = group("VEG_LeafLight", ["Tilt:v", "Turn:v", "Gust:f", "Through:f", "Amount:f"], ["Light:v"])

    def lit(tilt):
        q = t.sep(tilt)
        N = t.v("NORMALIZE", t.xyz(q[0], -1.0, q[1]))                      # facing the camera, tipped right and up
        p = t.new("ShaderNodeBsdfPrincipled")
        for k, v in (("Base Color", (.10, .17, .05, 1)), ("Roughness", .48), ("Specular IOR Level", .35), ("Subsurface Weight", .15), ("Subsurface Scale", .01), ("Normal", N)):
            t.put(v, p.inputs[k])
        b = t.new("ShaderNodeBsdfTranslucent")
        t.put((.16, .24, .05, 1), b.inputs["Color"])
        t.put(N, b.inputs["Normal"])
        x = t.new("ShaderNodeMixShader")
        t.put(t.mul(i["Through"], .7), x.inputs[0])
        t.L.new(p.outputs[0], x.inputs[1])
        t.L.new(b.outputs[0], x.inputs[2])
        r = t.new("ShaderNodeShaderToRGB")
        t.L.new(x.outputs[0], r.inputs[0])
        return t.v("ADD", r.outputs[0], (.004, .004, .004))
    q = t.sep(i["Turn"])
    turned = t.v("ADD", i["Tilt"], t.xyz(t.add(t.mul(q[0], .30), t.mul(i["Gust"], .10)), t.add(t.mul(q[1], -.30), t.mul(i["Gust"], .06))))
    ratio = t.v("DIVIDE", lit(turned), lit(i["Tilt"]))
    y = t.lum(ratio)
    ratio = t.lerp(t.xyz(y, y, y), ratio, .35)                            # keep the painted hue; mostly lighter and darker
    ratio = t.v("MINIMUM", t.v("MAXIMUM", ratio, (.86, .86, .86)), (1.16, 1.16, 1.16))
    done(Light=t.lerp((1, 1, 1), ratio, i["Amount"]))
