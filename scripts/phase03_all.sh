#!/usr/bin/env bash
# Rebuild Phase 3: maps, live master, stored surfaces, fast scene, previews, checks.
# About 1 minute when Blender has the shaders cached, up to 8 the first time.
set -euo pipefail
cd "$(dirname "$0")/.."
LIVE=blender/sky-kingdom_p03_live.blend FAST=blender/sky-kingdom.blend
run() { blender -b "$1" --python-exit-code 1 -P "scripts/$2" -- "${@:3}" 2>&1 | grep -E 'SHOT|BAKED|BUILT|CHECK|rror|File "'; }
.venv/bin/python scripts/phase03_maps.py
blender -b --factory-startup --python-exit-code 1 -P scripts/phase03_materials.py >/dev/null
run $LIVE phase03_bake.py bake 0 2 & a=$!
run $LIVE phase03_bake.py bake 1 2 & b=$!
wait $a; wait $b
run $LIVE phase03_bake.py build
P=renders/preview/phase03/parts
run $LIVE phase03_render.py on; mv $P/on.png $P/live.png
(run $FAST phase03_render.py on; run $FAST phase03_render.py strong) & a=$!
(run $FAST phase03_render.py off; run $FAST phase03_render.py noglow; run $FAST phase03_render.py surfaces) & b=$!
wait $a; wait $b
run $FAST phase03_render.py bench                 # alone, so the timing is honest
run $FAST phase02_verify.py & a=$!
.venv/bin/python scripts/phase03_check.py & b=$!
wait $a; wait $b
sha256sum --quiet -c docs/phase01-accepted.sha256 docs/phase02-accepted.sha256 && echo "locked files unchanged"
