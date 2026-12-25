"""Settings for Phase 6. Pixels are source pixels (1672x941). One sun, one sky, nothing else."""
W, H = 1672, 941
F = 1792.80775
SUN_PX = (280, 160)            # the painted sun: every shadow in the picture must run along lines from this point
SUN_COLOR = (1.0, .80, .56)
SUN_ANGLE = .9                 # degrees: the real sun is .53; haze and leaf edges widen it
# who may cast a shadow. Relief sheets have no backs: a mountain sheet would wrongly darken a kilometre of land in front of it.
CASTS = {"ruins_near": True, "bank": True, "pool_rim": True, "shrub": True, "tree_limbs": True, "tree_leaves": True, "front_boulders": True, "near_flowers": True, "lily_pads": True,
         "castle": True, "ruins_right": True, "plateau": True, "pool": False, "mountain": False, "far_lands": False}
MOVING = ("shrub", "near_flowers", "bank", "ruins_near", "pool_rim")          # plants that move in the material; the tree moves as a mesh
