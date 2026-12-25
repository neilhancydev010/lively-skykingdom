#!/usr/bin/env bash
# Rebuild and test the whole Phase 4 water system: about 5 minutes. Usage: scripts/water/water_all.sh [quick]
# quick = maps, scene and full loop only. One Blender at a time: two are no faster on this graphics chip and use twice the memory.
set -euo pipefail
cd "$(dirname "$0")/../.."
P=.venv/bin/python; F=renders/preview/phase04/frames; R="blender -b blender/sky-kingdom.blend --python-exit-code 1 -P scripts/water/water_render.py --"
only() { for s in Fall_Right Fall_Centre Fall_Left Fall_Broken Fall_Far Cascade River Pool_Ripples Foot_Foam Caustics Spray Mist; do printf ' + only_%s 40 only=%s' $s $s; done; }
$P scripts/water/flow_map_system.py > /dev/null
$P scripts/water/pool_maps.py
blender -b --factory-startup --python-exit-code 1 -P scripts/water/build_water_scene.py 2>&1 | grep -E 'Error|PARTICLES|NODES' || true
rm -rf "$F"
$R frames $F 1 151 2>&1 | grep -E 'Error|TOTAL'
[ "${1:-}" = quick ] && exit 0
L=$(mktemp); ( $R still water_off 40 Master=0 $(only) 2>&1 | grep -E 'Error' || true ; $P scripts/water/water_loop_validation.py alone ) > "$L" 2>&1 & A=$!
ok=0; $P scripts/water/water_loop_validation.py loop || ok=1
wait $A || ok=1; cat "$L"; rm -f "$L"; exit $ok
