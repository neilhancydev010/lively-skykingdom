"""Settings for Phase 7. Pixels are source pixels (1672x941); y runs down. Wind blows left to right."""
W, H = 1672, 941
SUN = (280, 160)
# roll: px a cloud part travels round its slow orbit; wave: px from one billow to the next (billows run with the wind, one wave per loop)
# swirl: px of small change of shape; cell: size of small swirls; sun: response of bright tops to light
CLOUDS = {
    "sky":         dict(roll=1.5, wave=620, swirl=.8, cell=110, seed=3.1, sun=.020),
    "cloud_mid":   dict(roll=1.8, wave=430, swirl=.9, cell=70, seed=11.7, sun=.022),
    "cloud_sea":   dict(roll=2.5, wave=480, swirl=1.2, cell=90, seed=23.9, sun=.028),
    "cloud_front": dict(roll=3.4, wave=560, swirl=1.7, cell=105, seed=37.3, sun=.030),
}
# haze and fog sheets between the painted layers. drift is a 4 m/s breeze at each distance (less for the damp air near the ground). alpha: highest opacity; cell: billow size px; drift px per loop
SHEETS = {
    "HAZE_mountain": dict(d=1340.0, mask="far", channel=0, alpha=.085, cell=(330, 110), drift=30, seed=5.3, soft=(.15, .95), kind="Haze"),
    "HAZE_islands":  dict(d=800.0, mask="far", channel=1, alpha=.085, cell=(280, 90), drift=46, seed=13.1, soft=(.2, .9), kind="Haze"),
    "FOG_valley":    dict(d=386.0, mask="far", channel=2, alpha=.24, cell=(150, 62), drift=90, seed=19.7, soft=(.34, .90), kind="Fog"),
    "FOG_falls":     dict(d=385.0, mask="near", channel=0, alpha=.20, cell=(80, 55), drift=84, seed=29.3, soft=(.36, .78), kind="Mist"),
    "FOG_bank":      dict(d=14.0, mask="near", channel=1, alpha=.06, cell=(120, 40), drift=95, seed=41.9, soft=(.42, .82), kind="Fog"),
}
# share of light that passing cloud takes from land; zero-mean, so exposure stays
SHADE = {"mountain": .030, "far_lands": .025, "plateau": .040, "castle": .034, "ruins_near": .012, "bank": .010}
RAYS = dict(d=5.4, strength=.092, reach=430, floor=(560, 690))
MOTES = dict(box=(150, 215, 470, 455), d=5.6, n=26, lives=(1, 1), side=12, wind=20, rise=5, drop=6, size=(.7, 1.25), alpha=.30, color=(.95, .74, .46), seed=43)
CONTROLS = ("Master", "Clouds", "Cloud Light", "Cloud Shade", "Haze", "Fog", "Mist", "Rays", "Motes")
