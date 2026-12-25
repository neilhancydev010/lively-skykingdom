"""Loop maths and shader-node helpers shared by every animation system.

Contract: frames 1..150 are rendered at 30 fps; frame 151 equals frame 1.
The pure functions work anywhere. The node helpers import bpy lazily.
"""
import math

FPS = 30
FRAMES = 150


def t_of(frame):
    """Normalised loop time: 0 at frame 1, 1 at frame 151."""
    return (frame - 1) / FRAMES


def wave(frame, cycles=1, offset=0.0):
    """Sine with a whole number of cycles per loop. offset is in turns."""
    if cycles != int(cycles):
        raise ValueError("cycles must be a whole number or the loop will jump")
    return math.sin(2 * math.pi * (cycles * t_of(frame) + offset))


def flow_phases(frame, cycles=1):
    """Two-phase flow map: (phase_a, phase_b, weight_a, weight_b).

    Each phase resets while its weight is 0. Displace the image by
    flow * (phase - 0.5) and blend with the weights, which sum to 1.
    """
    if cycles != int(cycles):
        raise ValueError("cycles must be a whole number or the loop will jump")
    a = (cycles * t_of(frame)) % 1.0
    b = (a + 0.5) % 1.0
    wa = 1 - abs(2 * a - 1)
    return a, b, wa, 1 - wa


def drive(socket, expression):
    """Attach a driver to a node socket's default_value.

    Use simple expressions of `frame` only, so that no Python auto-run
    permission is needed when the .blend is opened elsewhere.
    """
    d = socket.driver_add("default_value").driver
    d.type = "SCRIPTED"
    d.expression = expression
    return d


def value_node(nodes, expression, label):
    n = nodes.new("ShaderNodeValue")
    n.label = label
    drive(n.outputs[0], expression)
    return n


def math_node(nt, op, a, b=None):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    for sock, v in zip(n.inputs, (a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            sock.default_value = v
        else:
            nt.links.new(v, sock)
    return n.outputs[0]


def evolving_noise(nt, x, y, scale=5.0, radius=0.3, detail=4.0):
    """2D noise that changes shape in place and loops (clouds, mist, ripples).

    Time travels round a circle in the Z and W axes of 4D noise.
    A larger radius gives more change per loop.
    """
    turn = "2*pi*(frame-1)/%d" % FRAMES
    z = value_node(nt.nodes, "%g*cos(%s)" % (radius, turn), "loop z")
    w = value_node(nt.nodes, "%g*sin(%s)" % (radius, turn), "loop w")
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    # Scale the plane here and keep noise Scale at 1, so radius is independent.
    nt.links.new(math_node(nt, "MULTIPLY", x, scale), comb.inputs[0])
    nt.links.new(math_node(nt, "MULTIPLY", y, scale), comb.inputs[1])
    nt.links.new(z.outputs[0], comb.inputs[2])
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.noise_dimensions = "4D"
    n.inputs["Scale"].default_value = 1.0
    n.inputs["Detail"].default_value = detail
    nt.links.new(comb.outputs[0], n.inputs["Vector"])
    nt.links.new(w.outputs[0], n.inputs["W"])
    return n


def falling_noise(nt, x, y, cycles=2, x_scale=20.0, y_radius=0.6, detail=4.0):
    """Noise that travels towards -y and loops (waterfalls).

    y (0..1 over one repeat) is wrapped round a cylinder, so the pattern tiles
    in y and may scroll by a whole number of repeats per loop.
    """
    if cycles != int(cycles):
        raise ValueError("cycles must be a whole number or the loop will jump")
    t = value_node(nt.nodes, "%d*(frame-1)/%d" % (cycles, FRAMES), "fall")
    ang = math_node(nt, "MULTIPLY",
                    math_node(nt, "ADD", y, t.outputs[0]), 2 * math.pi)
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(math_node(nt, "MULTIPLY", x, x_scale), comb.inputs[0])
    nt.links.new(math_node(nt, "MULTIPLY",
                           math_node(nt, "COSINE", ang), y_radius), comb.inputs[1])
    nt.links.new(math_node(nt, "MULTIPLY",
                           math_node(nt, "SINE", ang), y_radius), comb.inputs[2])
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.noise_dimensions = "3D"
    n.inputs["Scale"].default_value = 1.0
    n.inputs["Detail"].default_value = detail
    nt.links.new(comb.outputs[0], n.inputs["Vector"])
    return n
