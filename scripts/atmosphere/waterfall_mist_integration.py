"""Moist air around the falls. Phase 4 already makes the puffs that rise where water lands; they stay exactly as approved.
This adds only what happens next: the moisture spreads, leans with the wind, catches the sun on its sunward side and thins into the valley fog."""
import fog_system


def build(cam, col):
    def warm(t, uv, air, billow):
        sun = t.step(billow, .5, .75)                       # the thick, lit tops
        return t.v("MULTIPLY", air, t.xyz(t.add(1.02, t.mul(.12, sun)), t.add(1.01, t.mul(.08, sun)), t.add(1.0, t.mul(.03, sun))))
    return fog_system.build(cam, col, ("Mist",), warm)
