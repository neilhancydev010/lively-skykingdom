"""Settings for Phase 7.75. Picture positions are source pixels (1672x941, y down) of the FEET; d is the scene's own distance there, in metres, so
size follows from perspective alone. face: 0 away from us, 90 to the right, 180 towards us, -90 to the left. tall: metres."""
import pathlib
import sys

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parents[2] / "scripts/wildlife")]
from life_config import CAM_Z, F, FPS, H, HOR, LOOP, W

SS = 8                                          # drawn this many times larger, then averaged down
LINEN, OCHRE, MADDER, MOSS, SLATE, UMBER, CREAM = (.58, .50, .38), (.50, .29, .10), (.40, .12, .08), (.20, .24, .10), (.17, .23, .32), (.17, .115, .075), (.70, .63, .50)
SKIN, HAIR, GREY = (.44, .26, .17), (.045, .028, .018), (.38, .36, .33)

# clear: share of a person's own light that survives the air on the way to us. sun: strength of the sunlight at that spot in the painting.
GROUPS = {
    "arch":    dict(order=395.0, clear=.90, sun=.55, who=["watcher"]),
    "bridge":  dict(order=396.0, clear=.90, sun=1.0, who=["teller", "listener"]),
    "meadow":  dict(order=395.5, clear=.88, sun=.9, who=["parent", "child"]),
    "river":   dict(order=396.5, clear=.87, sun=.8, who=["sitter"]),
    "hill":    dict(order=397.0, clear=.86, sun=.95, who=["carrier0", "carrier1"]),
    "garden":  dict(order=397.5, clear=.85, sun=.95, who=["gardener"]),
    "terrace": dict(order=398.0, clear=.84, sun=1.0, who=["elder", "friend"]),
    "balcony": dict(order=398.5, clear=.84, sun=1.0, who=["lookout"]),
}
# the path the carriers take, from under the trees on the left to under the trees on the right: twice five seconds
HILL = [(897.5, 392.6), (902, 392.1), (907, 392.2), (912, 393.2), (918, 393.6), (924, 392.2), (930, 390.4), (936, 389.5), (941, 389.2), (947, 387.2)]
HILL_TURNS, HILL_STEPS = 2, 9                   # loops for the whole path, double steps on it
# foliage that hides people: polygons with a soft edge
MATTE = {"hill": [[(880, 370), (900.6, 370), (901.8, 383), (900.8, 387), (901.6, 392), (900.5, 400), (880, 400)], [(960, 370), (944.2, 370), (942.6, 381), (943.8, 385), (942.8, 392), (944, 400), (960, 400)]]}
PEOPLE = {
    "watcher":  dict(do="look", at=(1618.6, 371.2), d=334.8, face=12, tall=1.76, coat=MADDER, trim=UMBER, hem=.22, cloak=UMBER, hair=HAIR, seed=1),
    "teller":   dict(do="tell", at=(1543.6, 387.6), d=334.0, face=78, tall=1.74, coat=OCHRE, trim=UMBER, hem=.30, cloak=None, hair=GREY, seed=2),
    "listener": dict(do="listen", at=(1548.6, 387.4), d=334.0, face=-82, tall=1.64, coat=LINEN, trim=SLATE, hem=.14, cloak=None, hair=HAIR, seed=3),
    "parent":   dict(do="stand", at=(1523.0, 436.6), d=359.0, face=70, tall=1.68, coat=CREAM, trim=MADDER, hem=.12, cloak=None, hair=HAIR, seed=4),
    "child":    dict(do="wave", at=(1527.6, 436.9), d=359.0, face=60, tall=1.12, coat=MADDER, trim=UMBER, hem=.42, cloak=None, hair=HAIR, seed=5),
    "sitter":   dict(do="sit", at=(1380.0, 425.2), d=433.0, face=150, tall=1.74, coat=OCHRE, trim=LINEN, hem=.45, cloak=None, hair=HAIR, seed=6),
    "carrier0": dict(do="walk", turn=0, d=440.0, tall=1.72, coat=LINEN, trim=LINEN, hem=.20, cloak=None, hair=HAIR, basket=(.46, .33, .16), seed=7),
    "carrier1": dict(do="walk", turn=1, d=440.0, tall=1.72, coat=LINEN, trim=LINEN, hem=.20, cloak=None, hair=HAIR, basket=(.46, .33, .16), seed=7),
    "gardener": dict(do="hoe", at=(1279.0, 398.2), d=526.0, face=-75, tall=1.72, coat=CREAM, trim=OCHRE, hem=.52, cloak=None, hair=OCHRE, seed=8),
    "elder":    dict(do="listen", at=(1039.2, 345.2), d=632.0, face=60, tall=1.70, coat=CREAM, trim=OCHRE, hem=.06, cloak=None, hair=GREY, seed=9),
    "friend":   dict(do="tell", at=(1041.9, 345.0), d=632.0, face=-70, tall=1.74, coat=MADDER, trim=UMBER, hem=.12, cloak=None, hair=HAIR, seed=10),
    "lookout":  dict(do="look", at=(1063.6, 342.2), d=632.0, face=172, tall=1.76, coat=LINEN, trim=UMBER, hem=.10, cloak=OCHRE, hair=HAIR, seed=11),
}
CONTROLS = ("Master",)
