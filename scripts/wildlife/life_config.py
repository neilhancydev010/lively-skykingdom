"""Settings for Phase 7.5. Picture positions are source pixels (1672x941, y down); distances are metres; time is seconds.
Birds: 'turns' birds share one closed path that takes turns x 5 s, spaced 5 s apart. After one loop each stands exactly where the next one
stood, so the loop is exact without reversing, circling fast or jumping."""
W, H, F, HOR, CAM_Z = 1672, 941, 1792.80775, 478.0, 2.2
FPS, LOOP = 30, 5.0
SUN = (280, 160)
# order: distance at which the card is sorted against the painted layers (they are drawn back to front by object origin)
# clear: share of the animal's own light that survives the air at its distance; the rest becomes the painter's air colour
BIRDS = {
    "kettle":  dict(turns=3, order=255.0, clear=.90, span=2.05, beat=2.5, seed=4),      # soaring in rising air above the valley
    "passage": dict(turns=3, order=660.0, clear=.82, span=2.05, beat=2.6, seed=9),      # from behind the tree to behind the castle
    "cliff":   dict(turns=2, order=200.0, clear=.92, span=2.05, beat=2.5, seed=17),     # out from behind the shrub, up along the great cliff
}
# at: home flower or centre of flight. d: true distance. wing: length of a front wing, m. rest: seconds (from, to) on the flower
FLIES = {
    "white_flower": dict(at=(111, 781), d=8.6, order=6.03, plant="near_flowers", wing=.042, coat="tawny", rest=(-.9, 1.75), reach=(-62, -34), beat=7.0, seed=3, clear=1.0, sun=1.25),
    "blue_flower":  dict(at=(296, 831), d=7.9, order=6.02, plant="near_flowers", wing=.039, coat="cream", rest=(-9, 9), reach=(0, 0), beat=7.0, seed=8, clear=1.0, sun=1.1),
    "near_patch":   dict(at=(198, 836), d=6.5, order=6.01, plant=None, wing=.040, coat="tawny", rest=None, reach=(40, 19), beat=7.4, seed=12, clear=1.0, sun=1.2),
    "slope_high":   dict(at=(150, 503), d=27.0, order=18.0, plant=None, wing=.044, coat="cream", rest=None, reach=(27, 11), beat=6.8, seed=21, clear=.97, sun=1.25),
    "slope_low":    dict(at=(84, 582), d=17.0, order=17.9, plant="bank", wing=.043, coat="tawny", rest=(3.1, 4.9), reach=(44, -26), beat=7.2, seed=30, clear=.98, sun=1.2),
}
CONTROLS = ("Master", "Birds", "Butterflies")
