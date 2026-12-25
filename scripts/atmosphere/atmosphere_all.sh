#!/usr/bin/env bash
# Rebuild and test Phase 7: about 20 minutes. Usage: scripts/atmosphere/atmosphere_all.sh [render]   (render = keep lit air, maps and scene)
# One Blender at a time, each under a memory limit. Phase 6 files are only read.
set -euo pipefail
cd "$(dirname "$0")/../.."
P=.venv/bin/python; Q=renders/preview/phase07; C=scripts/lib/blender_capped.sh
if [ "${1:-}" != render ]; then
  $C -b blender/light-rig.blend --python-exit-code 1 -P scripts/atmosphere/air_render.py 2>&1 | grep -E 'Error|^AIR'
  $P scripts/atmosphere/atmosphere_maps.py
  $C -b --factory-startup --python-exit-code 1 -P scripts/atmosphere/build_atmosphere_scene.py 2>&1 | grep -E 'Error|^AIR|SAVED'
fi
scripts/lib/warm_shaders.sh blender/phase07-atmosphere.blend
rm -rf $Q/frames $Q/off $Q/air $Q/rays $Q/shade $Q/clouds
all="Clouds Cloud_Light Cloud_Shade Haze Fog Mist Rays Motes"
without() { for o in $all; do case " $* " in *" $o "*) ;; *) printf ' ATM.%s=0' "$o";; esac; done; }
j="frames $Q/frames 1 151 + frames $Q/off 1 150 2 ATM.Master=0 + frames $Q/air 1 150 2$(without Haze Fog Mist) + frames $Q/rays 1 150 2$(without Rays Motes) + frames $Q/shade 1 150 2$(without Cloud_Shade Cloud_Light) + frames $Q/clouds 1 150 10$(without Clouds) + still $Q/parts off 40 ATM.Master=0"
for s in $all; do j="$j + still $Q/parts only_$s 40$(without $s)"; done
$C -b blender/phase07-atmosphere.blend --python-exit-code 1 -P scripts/lib/sky_render.py -- $j 2>&1 | grep -E 'Error|SHOT'
$P scripts/atmosphere/atmosphere_loop_validation.py
$P scripts/atmosphere/atmosphere_previews.py
$P scripts/atmosphere/shaft_comparison.py
