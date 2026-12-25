"""Time and controls. Everything that moves reads one clock, so everything loops together but nothing moves in step."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "lib"))
from nodes import D, group
from skyloop import FRAMES, drive

CONTROLS = {                       # 0 = off (the painting), 1 = approved strength
    "Master": 1, "Fall Right": 1, "Fall Centre": 1, "Fall Left": 1, "Fall Broken": 1, "Fall Far": 1, "Cascade": 1, "River": 1,
    "Pool Ripples": 1, "Pool Light": 1, "Sun Flecks": 1, "Whitewater": 1, "Foot Foam": 1, "Spray": 1, "Mist": 1, "Caustics": 1}


def build():
    t, i, done = group("WATER_Clock", [], ["T:f"])
    n = t.new("ShaderNodeValue", label="0 at frame 1, 1 at frame 151")
    drive(n.outputs[0], f"(frame-1)/{FRAMES}")
    done(T=n.outputs[0])
    t, i, done = group("WATER_Controls", [], [k + ":f" for k in CONTROLS])
    out = {}
    for k, v in CONTROLS.items():
        n = t.new("ShaderNodeValue", label=k)
        n.name = k
        n.outputs[0].default_value = v
        out[k.replace(" ", "_")] = n.outputs[0]
    done(**out)

    # two overlapping carries of a flow map: each jumps back only while it is invisible
    t, i, done = group("WATER_TwoPhase", ["T:f", "Cycles:f", "Offset:f"], ["A:f", "B:f", "Weight A:f", "Weight B:f"])
    a = t.m("FRACT", t.add(t.mul(i["T"], i["Cycles"]), i["Offset"]))
    b = t.m("FRACT", t.add(a, .5))
    wa = t.sub(1, t.m("ABSOLUTE", t.sub(t.mul(a, 2), 1)))
    wb = t.sub(1, wa)
    k = t.div(1, t.m("SQRT", t.add(t.mul(wa, wa), t.mul(wb, wb))))         # keeps contrast steady through the swap, so no pulse
    done(A=t.sub(a, .5), B=t.sub(b, .5), Weight_A=t.mul(wa, k), Weight_B=t.mul(wb, k))
