#!/usr/bin/env bash
# Rebuild Phase 2: distance maps, scene, previews, comparison.
set -euo pipefail
cd "$(dirname "$0")/.."
.venv/bin/python scripts/phase02_geometry_maps.py
blender -b --factory-startup --python-exit-code 1 -P scripts/phase02_scene.py | grep -E '^(FACES|PATHS)'
rm -f blender/sky-kingdom.blend1
job() { blender -b blender/sky-kingdom.blend --python-exit-code 1 -P scripts/phase02_render.py -- "$1" 2>&1 | grep -E 'SHOT|rror|File' || { echo "job $1 failed"; return 1; }; }
export -f job
printf '%s\n' match depth wire clay groups views nudge hd | xargs -P 2 -I{} bash -c 'job {}'
.venv/bin/python scripts/phase02_compare.py & blender -b blender/sky-kingdom.blend --python-exit-code 1 -P scripts/phase02_verify.py 2>&1 | grep -E "CHECK|rror|fail" & .venv/bin/python scripts/phase02_sheets.py &
for p in $(jobs -p); do wait "$p"; done
