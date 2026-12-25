"""Distance haze. The painting already fades with distance, so this adds only a thin, slowly breathing part on the mountain and islands.
In-scatter is the painted air colour, which is already warm near the sun and blue away from it. This is an approximation: single
scattering folded into one colour per spot, not a simulated sky."""
import fog_system


def build(cam, col):
    return fog_system.build(cam, col, ("Haze",))
