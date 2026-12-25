#!/usr/bin/env bash
# Rebuild and test Phase 6: about 15 minutes. Usage: scripts/lighting/lighting_all.sh [render]   (render = keep passes, maps and scene)
# One Blender at a time. Never touches Phase 5 files or blender/sky-kingdom.blend.
set -euo pipefail
cd "$(dirname "$0")/../.."
P=.venv/bin/python; O=renders/preview/phase06; Q=assets/lighting/passes
B() { scripts/lib/blender_capped.sh -b "$1" --python-exit-code 1 -P "$2" -- "${@:3}" 2>&1 | grep -E 'Error|line [0-9]|RIG|PASS|RELIT|SAVED|SHOT'; }
if [ "${1:-}" != render ]; then
  blender -b --factory-startup --python-exit-code 1 -P scripts/lighting/build_light_rig.py 2>&1 | grep -E 'Error|RIG'
  B blender/light-rig.blend scripts/lighting/lighting_passes.py $Q/single sun:sun:off:64:40 sky:sky:off:64:40 off:both:off:32:40 fast:both:fast:32:40 screen:both:screen:32:40 cycles:both:cycles:48:40
  B blender/light-rig.blend scripts/lighting/lighting_passes.py $Q/seq sun:sun:off:16:1-149/2
  B blender/light-rig.blend scripts/tests/test_penumbra.py
  $P scripts/lighting/light_maps.py
  blender -b --factory-startup --python-exit-code 1 -P scripts/lighting/build_lighting_scene.py 2>&1 | grep -E 'Error|RELIT|SAVED'
fi
rm -rf $O/frames $O/nolight
B blender/phase06-lighting.blend scripts/lib/sky_render.py frames $O/frames 1 151 + frames $O/nolight 1 150 2 LIGHT.Master=0 + still $O/parts off 40 LIGHT.Master=0 + still $O/parts on 40 + still $O/parts fixed 40 LIGHT.Moving_Shade=0
$P scripts/lighting/lighting_validation.py
$P scripts/lighting/lighting_previews.py
