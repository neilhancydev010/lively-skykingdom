#!/usr/bin/env bash
# Rebuild and test Phase 8: about 9 minutes. Earlier phases are only read. The small animal renders run side by side; the main scene runs alone.
set -euo pipefail
cd "$(dirname "$0")/../.."
Y=.venv/bin/python; Q=renders/preview/phase08; C=scripts/lib/blender_capped.sh; W=scripts/world_balance
$Y $W/flight.py
R="$C -b --factory-startup --python-exit-code 1 -P $W/build_wildlife_rig.py"
$R 2>&1 | grep -E 'Error|^RIG'
for g in kettle,passage cliff white_flower,purple_flower open_water,slope_high,slope_low; do $R -- render 1 150 1 $g 2>&1 | grep -E 'Error|frames,' & done; wait
[ "$(find assets/world_balance/seq -name '0*.exr' | wc -l)" = 1200 ]
$C -b --factory-startup --python-exit-code 1 -P $W/build_balanced_scene.py 2>&1 | grep -E 'Error|^BAL|SAVED'
scripts/lib/warm_shaders.sh blender/phase08-world-balance.blend
rm -rf $Q/frames $Q/off $Q/plain
$C -b blender/phase08-world-balance.blend --python-exit-code 1 -P scripts/lib/sky_render.py -- frames $Q/frames 1 151 + frames $Q/off 1 150 10 LIFE.Master=0 + frames $Q/plain 1 150 10 LIFE.Master=0 ATM.Rays=1 ATM.Fog=1 2>&1 | grep -E 'Error|SHOT'
$Y $W/balance_validation.py
$Y $W/separation.py
$Y $W/balance_previews.py
