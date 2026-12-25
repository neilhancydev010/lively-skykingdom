#!/usr/bin/env bash
# Rebuild and test Phase 7.75: about 10 minutes. Earlier phases are only read. The small people renders run side by side; the main scene runs alone.
set -euo pipefail
cd "$(dirname "$0")/../.."
P=.venv/bin/python; Q=renders/preview/phase07_75; C=scripts/lib/blender_capped.sh
R="$C -b --factory-startup --python-exit-code 1 -P scripts/inhabitants/build_people_rig.py"
$P scripts/inhabitants/figure.py
$R 2>&1 | grep -E 'Error|^RIG'
for g in hill bridge,balcony arch,river,garden meadow,terrace; do $R -- render 1 150 1 $g 2>&1 | grep -E 'Error|frames' & done; wait
[ "$(find assets/inhabitants/seq -name '0*.exr' | wc -l)" = 1200 ]
$C -b --factory-startup --python-exit-code 1 -P scripts/inhabitants/build_inhabited_scene.py 2>&1 | grep -E 'Error|^FOLK|SAVED'
scripts/lib/warm_shaders.sh blender/phase07-75-inhabited.blend
rm -rf $Q/frames $Q/off
$C -b blender/phase07-75-inhabited.blend --python-exit-code 1 -P scripts/lib/sky_render.py -- frames $Q/frames 1 151 + frames $Q/off 1 150 10 FOLK.Master=0 2>&1 | grep -E 'Error|SHOT'
$P scripts/inhabitants/inhabitants_validation.py
$P scripts/inhabitants/inhabitants_previews.py
