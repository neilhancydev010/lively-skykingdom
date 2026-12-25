"""Settings for the Phase 4 water. Shared by the map maker (numpy) and the Blender modules. Pixels are source pixels (1672x941)."""
W, H = 1672, 941
LOOP = 5.0                    # seconds
# seconds: time from lip to foot (from the real height: Phase 2 distance x picture height; tall falls a little slower, air drag)
# start: share of the speed the water already has at the lip. blur: how far the still base is smoothed along the fall.
# gain: strength of moving light and dark. paint: share taken from the painting's own detail, carried by the flow map.
# melt: how much of the painting's fixed texture gives way to moving water.
# hold: share of the drop below the lip where the painted gaps and rock edges stay put.
# length: how long clumps are, in time. A short fall needs short ones, or they would fill it and nothing would seem to move.
# level: overall brightness, to match the painting on average.
# phases: two-phase resets per loop. sway: sideways wander, px. foam: whitewater. rough: smooth to broken water.
FALLS = {
    "fall_right":  dict(seconds=4.2, start=.34, blur=17, gain=0.23, paint=0.8, phases=10, cap=34, sway=2.2, foam=0.42, rough=(.28, .70), veil=1.30, seed=11, hold=.20, strand=1.3, size=1.0, melt=1, length=1, level=1.0, water=None),
    "fall_centre": dict(seconds=3.4, start=.36, blur=13, gain=0.21, paint=.45, phases=11, cap=26, sway=1.2, foam=0.32, rough=(.32, .72), veil=1.22, seed=23, hold=.20, strand=1.0, size=.62, melt=0.95, length=0.9, level=1.0, water=None),
    "fall_left":   dict(seconds=3.0, start=.42, blur=9, gain=0.07, paint=.20, phases=9, cap=18, sway=1.6, foam=.12, rough=(.45, .80), veil=1.45, seed=37, hold=.12, strand=2.2, size=.85, melt=0.6, length=1, level=1.0, water=None),
    "fall_broken": dict(seconds=2.3, start=.40, blur=8, gain=0.17, paint=0.6, phases=12, cap=14, sway=1.5, foam=.20, rough=(.38, .75), veil=1.35, seed=41, hold=.10, strand=1.2, size=.5, melt=0.8, length=0.7, level=1.0, water=(.30, .43)),
    "fall_far":    dict(seconds=3.8, start=.50, blur=5, gain=.075, paint=.30, phases=6, cap=8, sway=.6, foam=.06, rough=(.55, .85), veil=1.20, seed=53, hold=.05, strand=1.3, size=.45, melt=0.45, length=1, level=1.0, water=(.56, .68)),
    "cascade":     dict(seconds=.72, start=.42, blur=7, gain=0.34, paint=.12, phases=23, cap=22, sway=1.0, foam=.28, rough=(.12, .55), veil=1.25, seed=67, hold=.22, strand=0.85, size=.55, melt=.62, length=0.36, level=0.9, water=(.10, .20)),
}
RIVER = dict(seconds=4.4, gain=.12, sway=1.0, glint=.05, seed=71)
# Pool: whole cycles per loop. Wavelength follows from gravity: 1.56 m / f^2.
WAVES = (4, 5, 6, 7, 9, 11, 13, 16)
POOL_BOX = (0, 692, 1400, 941)
RIPPLE_Y, RIPPLE_X = 1.6, .7      # rms movement of the reflection near the camera, px
FOOT = (475, 702)                  # where the cascade meets the pool
