#!/usr/bin/env bash
# Compile the big shaders one by one before the first render of a new scene. Usage: warm_shaders.sh SCENE.blend
# Each plant material needs over 3 GB while it compiles. Together in one process they passed 8 GB; apart, each hands its memory back.
# The graphics driver keeps the result on disk, so a second run takes seconds.
set -euo pipefail
cd "$(dirname "$0")/../.."
for o in bank tree_leaves tree_limbs ruins_near shrub near_flowers pool_rim pool plateau; do
  scripts/lib/blender_capped.sh -b "$1" --python-exit-code 1 -P scripts/lib/sky_render.py -- warm PLATE_$o 2>&1 | grep -E 'WARM|Error'
done
