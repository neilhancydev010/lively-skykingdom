"""Settings for the Phase 5 plants. Pixels are source pixels (1672x941); time is in seconds unless it says cycles."""
W, H = 1672, 941
LOOP = 5.0
F = 1792.80775                # camera focal length in px (Phase 2)
SWAY = (1, 2, 3, 4)           # whole cycles per loop: gusts and bending
FLUT = (5, 7, 9, 12)          # whole cycles per loop: leaves shaking (1 to 2.4 per second)
SCALE = 4.0                   # maps store movement as .5 + px / (2 * SCALE)
SEED = 20250
# depth: metres (Phase 2). wind: speed of the travelling gust, m/s. box: x0, y0, x1, y1. sway, leaf: peak movement, px.
# leaf_r, clump_r: Poisson spacing of leaves and clumps, px. f0: natural rate of a clump, per second. light: leaf-light strength.
PLANTS = {
    "tree_leaves":  dict(file="17_tree_leaves", depth=8.3, wind=2.0, box=(0, 0, 780, 262), sway=2.2, leaf=.85, leaf_r=6.5, clump_r=22, f0=(.8, 1.4), light=1.0),
    "shrub":        dict(file="15_shrub", depth=8.5, wind=2.0, box=(632, 618, 1028, 768), sway=1.35, leaf=.6, leaf_r=6, clump_r=15, f0=(.8, 1.3), light=.9),
    "near_flowers": dict(file="19_near_flowers", depth=6.1, wind=1.8, box=(0, 758, 412, 941), sway=1.3, leaf=.55, leaf_r=6, clump_r=17, f0=(.7, 1.4), light=.8),
    "bank":         dict(file="10_bank", depth=18.6, wind=2.4, box=(0, 458, 722, 941), sway=.95, leaf=.45, leaf_r=5, clump_r=13, f0=(.8, 1.6), light=.8),
    "ruins_near":   dict(file="09_ruins_near", depth=49.4, wind=3.0, box=(0, 203, 498, 941), sway=.75, leaf=.38, leaf_r=5, clump_r=14, f0=(.7, 1.3), light=.8),
    "pool_rim":     dict(file="14_pool_rim", depth=8.7, wind=2.0, box=(548, 709, 1492, 941), sway=.55, leaf=.3, leaf_r=5, clump_r=12, f0=(.9, 1.6), light=.6),
}
FAR = dict(depth=408.0, wind=8.0, light=.016)          # plateau woods: 5 cm of sway there is 0.2 px, so only light moves
EDGE = 26                                              # movement fades to nothing over this many px at the picture's edge
# damped spring per branch level: natural rate (per second), damping
LEVELS = {0: (.40, .5), 1: (.50, .42), 2: (.75, .34), 3: (1.15, .30), 4: (1.7, .28)}
# painted limbs, traced by eye: level, points, start and end radius in px
LIMBS = {
    "trunk":  (0, [(4, 262), (18, 205), (45, 168), (85, 141), (125, 128), (165, 124), (200, 122)], 34, 17),
    "up":     (1, [(98, 134), (112, 105), (124, 74), (134, 45), (146, 15), (151, 0)], 13, 10),
    "rise":   (1, [(178, 118), (200, 86), (220, 66), (243, 52), (268, 45), (300, 45), (350, 52), (405, 60), (455, 70), (478, 81), (500, 93), (535, 99), (575, 101), (612, 105), (645, 109)], 12, 3),
    "level":  (1, [(200, 122), (240, 121), (278, 120), (312, 123), (345, 130), (375, 146), (400, 156), (425, 166), (446, 178)], 9, 2),
    "low":    (2, [(172, 146), (184, 166), (205, 180), (222, 190), (245, 194), (270, 205)], 1.7, .7),
    "west":   (2, [(119, 42), (92, 39), (62, 44), (35, 49)], 4, 1.5),
    "mid":    (2, [(345, 88), (385, 104), (418, 114), (443, 131), (468, 140), (492, 148)], 2.5, 1),
    "fork":   (2, [(645, 109), (668, 120), (690, 131), (715, 143), (732, 158), (742, 168)], 2.5, 1),
    "crown":  (2, [(632, 107), (655, 95), (668, 82), (690, 72), (708, 60)], 2.5, 1),
    "hang":   (2, [(588, 103), (600, 118), (612, 128), (624, 136)], 2, 1),
    "east":   (3, [(662, 98), (682, 101), (700, 112), (728, 110), (750, 112)], 1.8, .8),
}
# vines that hang free of the stone: top y, bottom y, outline
VINES = [(300, 346, [(54, 298), (76, 300), (74, 322), (68, 340), (58, 350), (53, 335)]), (300, 342, [(80, 298), (86, 300), (87, 340), (83, 342)]),
         (320, 354, [(140, 317), (145, 322), (144, 354), (140, 350)]), (238, 262, [(178, 238), (188, 240), (186, 264), (178, 258)]),
         (268, 292, [(186, 266), (196, 270), (204, 290), (192, 292)]), (298, 356, [(193, 298), (200, 304), (200, 350), (194, 358), (193, 330)]),
         (404, 446, [(263, 404), (268, 410), (268, 446), (263, 440)]), (226, 238, [(66, 222), (96, 226), (96, 238), (70, 236)]), (232, 243, [(116, 234), (134, 230), (134, 244), (118, 244)])]
CONTROLS = {"Master": 1, "Branches": 1, "Leaves": 1, "Leaf Light": 1, "Shrub": 1, "Flowers": 1, "Slope": 1, "Ruins": 1, "Rim": 1, "Far Shade": 1, "Glow": 1}
PART = {"tree_leaves": "Leaves", "shrub": "Shrub", "near_flowers": "Flowers", "bank": "Slope", "ruins_near": "Ruins", "pool_rim": "Rim"}
