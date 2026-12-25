"""One material per waterfall, all from the same parts but each with its own maps, speeds and character.

still base (painting smoothed along the flow, wandering slightly) x moving detail x light on the moving surface, then whitewater.
Moving detail = plumes + a slower veil + strands, all read at (time since the lip) - (now), plus the painting's own detail carried
by the fall's flow map. Water therefore speeds up on its way down and never resets.
"""
from config import FALLS, H, LOOP, W
from nodes import D, T, group, plate_parts, prune

NAME = {"fall_right": "Fall Right", "fall_centre": "Fall Centre", "fall_left": "Fall Left", "fall_broken": "Fall Broken", "fall_far": "Fall Far", "cascade": "Cascade"}


def build_groups():
    # light: the same differential idea as Phase 3. Lit moving surface / lit flat surface, so painted light is not added twice.
    t, i, done = group("WATER_FallLight", ["Slope:v", "Rough:f"], ["Ratio:f", "Glint:f"])
    n0 = (0, -1, 0)
    n1 = t.v("NORMALIZE", t.v("ADD", n0, i["Slope"]))
    a, b = t.seen((.5, .5, .5, 1), i["Rough"], n1, 1.333), t.seen((.5, .5, .5, 1), i["Rough"], n0, 1.333)
    r = t.div(a, t.m("MAXIMUM", b, .02))
    done(Ratio=t.m("MINIMUM", t.m("MAXIMUM", r, .72), 1.38), Glint=t.m("MAXIMUM", t.sub(r, 1.12), 0))


def local_uv(t, uv, box):
    """Whole-picture coordinates to this fall's own box."""
    x0, y0, x1, y1 = box
    return t.v("MULTIPLY", t.v("SUBTRACT", uv, (x0 / W, 1 - y1 / H, 0)), (W / (x1 - x0), H / (y1 - y0), 1))


def build(info):
    for name, c in FALLS.items():
        me = D.objects["PLATE_" + name].data
        old = me.materials[0]
        m = old.copy()
        m.name = "WATER_" + name
        me.materials[0] = m
        paint, uv, em = plate_parts(m)
        t = T(m.node_tree, 2600 * 3)
        q = info[name]
        x0, y0, x1, y1 = q["box"]
        px = (1 / (x1 - x0), 1 / (y1 - y0))
        path = lambda k: f"assets/water/{k}_{name}.png"
        lv = local_uv(t, uv, q["box"])
        across, age, move, down, _ = t.tex(path("coords"), lv, exact=True)
        across = t.sub(t.mul(across, 1.1), .05)
        now = t.group("WATER_Clock")["T"]
        ctl = t.group("WATER_Controls")

        def stream(u, slow, du, dv):
            """Read the travelling texture; slow > 1 falls slower than the main body."""
            return t.tex(path("stream"), t.xyz(t.add(u, du), t.sub(t.add(t.mul(age, slow), dv), now)), repeat=True)
        wander = t.mul(t.sub(stream(across, .85, .0, .31)[3], .5), 8)          # about -2..2
        width = (q["size"][0] / 2)
        sway = t.mul(wander, t.mul(c["sway"], t.add(.25, t.mul(down, .75))))     # px, grows on the way down
        u2 = t.add(across, t.mul(sway, .8 / width))
        body, _, clumps, _, _ = stream(u2, 1.0, 0, 0)
        veil = stream(u2, c["veil"], .43, .57)
        strand = stream(u2, 1.0, .19, .23)[1]
        z = lambda a: t.mul(t.sub(a, .5), 8)                                   # back to mean 0, deviation 1
        body, slowv, strand = z(body), z(veil[0]), z(strand)

        # the painting's own detail, carried down the flow map in two overlapping steps
        fx, fy, fs, foff, _ = t.tex(path("flow"), lv, exact=True)
        ph = t.group("WATER_TwoPhase", T=now, Cycles=float(c["phases"]), Offset=foff)
        carry = t.m("MINIMUM", t.mul(fs, 250 * LOOP / c["phases"]), c["cap"])
        dirv = t.xyz(t.mul(t.sub(fx, .5), 2 * px[0]), t.mul(t.sub(fy, .5), -2 * px[1]))

        def carried(phase):
            return t.tex(path("detail"), t.v("SUBTRACT", lv, t.v("SCALE", dirv, scale=t.mul(phase, carry))))[0]
        own = t.add(t.mul(t.sub(carried(ph["A"]), .5), ph["Weight A"]), t.mul(t.sub(carried(ph["B"]), .5), ph["Weight B"]))
        own = t.mul(t.mul(own, 2.4 * c["paint"]), t.step(down, .0, c["hold"] + .06))

        flow = t.add(t.add(t.mul(body, .62), t.mul(slowv, .32)), t.mul(strand, .72))
        log = t.add(t.sub(t.mul(flow, c["gain"]), c["gain"] ** 2 / 2), own)
        log = t.m("MINIMUM", t.m("MAXIMUM", log, -.9), .75)

        # surface light
        s = t.tex(path("slope"), t.xyz(u2, t.sub(age, now)), repeat=True)
        slope = t.xyz(t.mul(t.sub(s[0], .5), -.9), 0, t.mul(t.sub(s[1], .5), .7))
        foam = t.group("WATER_Whitewater", Clumps=t.add(clumps, t.mul(veil[2], .6)), Body=body, Down=down,
                       Amount=t.mul(c["foam"], ctl["Whitewater"]))["Foam"]
        rough = t.add(c["rough"][0], t.mul(c["rough"][1] - c["rough"][0], t.m("MINIMUM", t.add(t.mul(down, .7), foam), 1)))
        lit = t.group("WATER_FallLight", Slope=slope, Rough=rough)
        lit = t.add(1, t.mul(t.sub(lit["Ratio"], 1), .55))
        # thin water shows deeper blue-green, thick water whiter: red changes most, blue least
        gain = t.v("SCALE", t.xyz(*(t.m("EXPONENT", t.mul(log, k)) for k in (1.14, 1.0, .84))), scale=t.mul(lit, c["level"]))

        still = t.v("ADD", lv, t.xyz(t.mul(sway, px[0]), 0))
        base = t.tex(path("base"), still, color=True)[4]
        hold = t.add(.22, t.mul(.78, t.step(down, .0, c["hold"])))              # at the lip, rock parts the water: painted gaps stay put
        base = t.lerp(paint.outputs["Color"], base, t.mul(hold, c["melt"]))
        col = t.v("MULTIPLY", base, gain)
        br = q["bright"]                                                       # whitewater takes the fall's own brightest painted colour
        local = t.v("ADD", t.v("SCALE", base, scale=.75), tuple(v * .45 for v in br))
        col = t.lerp(col, local, foam)
        amount = t.mul(t.mul(move, ctl["Master"]), ctl[NAME[name]])
        out = t.lerp(paint.outputs["Color"], col, amount)
        t.L.new(out, em.inputs["Color"])
        prune(m.node_tree)
