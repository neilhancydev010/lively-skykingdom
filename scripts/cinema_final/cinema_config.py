"""Settings for the Phase 8 cinematic light. Source pixels (1672x941, y down); metres; linear light. Nothing here adds an object: it says how the
light of the one painted sun falls on, and scatters in front of, what is already there. 0 switches a part off."""
W, H, FPS, N = 1672, 941, 30, 150
SUN = (280, 160)
# visible layers, far to near, with their distance (m) and family
LAYERS = [("00_sky", 3000, "sky"), ("01_mountain", 1511, "mountain"), ("02_cloud_mid", 1302, "cloud"), ("03_far_lands", 1088, "islands"), ("04_cloud_sea", 923, "cloud"), ("05_plateau", 408, "plateau"),
          ("06_castle_ruins", 402, "castle"), ("07_falls", 391, "falls"), ("08_cloud_front", 373, "cloud"), ("09_ruins_near", 49, "ruins"), ("10_bank", 19, "bank"), ("11_pool", 11, "pool"),
          ("12_cascade", 10.5, "cascade"), ("13_lily_pads", 8.8, "bank"), ("14_pool_rim", 8.7, "bank"), ("15_shrub", 8.5, "leaves"), ("16_tree_limbs", 8.4, "limbs"), ("17_tree_leaves", 8.3, "leaves"),
          ("18_front_boulders", 8.1, "bank"), ("19_near_flowers", 6.1, "flowers")]
WARM, COOL = (1.0, .70, .38), (.62, .80, 1.0)
SHAFT = dict(canopy=0., beam=0., reach=520, clear=700.0)     # shafts just under the leaves; long beams across the valley; metres of air for full scatter
# User direction, 2026-12-25: the sun and its rays look as in Phase 8 before the cinematic stage. No added shafts or beams; where the rays
# are, the picture without this stage shows through. sun: size of that place round the sun, px; full: ray strength that counts as a full ray
RAYS_KEPT = dict(sun=(250, 190), full=.10, most=.96)
FIELD = dict(land=.13, cloud=.09, shaft=.38, mist=.34)                # how far passing cloud changes the light on each
