#!/usr/bin/env bash
# Rebuild and test all Phase 5 plants: about 5 minutes. Usage: scripts/vegetation/vegetation_all.sh [render]   (render = keep maps and scene)
# One Blender at a time: two are no faster on this graphics chip and nearly fill memory.
set -euo pipefail
cd "$(dirname "$0")/../.."
P=.venv/bin/python; F=renders/preview/phase05/frames; R="blender -b blender/sky-kingdom.blend --python-exit-code 1 -P scripts/vegetation/veg_render.py --"
if [ "${1:-}" != render ]; then
  $P scripts/vegetation/vegetation_maps.py
  blender -b --factory-startup --python-exit-code 1 -P scripts/vegetation/build_vegetation_scene.py 2>&1 | grep -E 'Error|line|SAVED'
fi
rm -rf "$F"
$R frames $F 1 151 2>&1 | grep -E 'Error|TOTAL'
$R still veg_off 40 Master=0 + veg_off_glow 40 only=Glow + noglow 40 Glow=0 + light_off 40 Leaf_Light=0 + only_Branches 40 only=Branches + only_Leaves 40 only=Leaves + only_Shrub 40 only=Shrub + only_Flowers 40 only=Flowers + only_Slope 40 only=Slope + only_Ruins 40 only=Ruins + only_Rim 40 only=Rim + only_Far_Shade 40 only=Far_Shade 2>&1 | grep -E 'Error' || true
