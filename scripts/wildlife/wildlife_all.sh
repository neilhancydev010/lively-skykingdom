#!/usr/bin/env bash
# Rebuild and test Phase 7.5: about 15 minutes. Earlier phases are only read. One Blender at a time, each under a memory limit.
set -euo pipefail
cd "$(dirname "$0")/../.."
P=.venv/bin/python; Q=renders/preview/phase07_5; C=scripts/lib/blender_capped.sh
$P scripts/pool_repair/pool_hold.py
$P scripts/wildlife/flight.py
$C -b --factory-startup --python-exit-code 1 -P scripts/wildlife/build_wildlife_rig.py -- render 2>&1 | grep -E 'Error|^RIG'
$C -b --factory-startup --python-exit-code 1 -P scripts/wildlife/build_ecology_scene.py 2>&1 | grep -E 'Error|^ECO|SAVED'
scripts/lib/warm_shaders.sh blender/phase07-5-living-ecology.blend
rm -rf $Q/frames $Q/off
J=""; for f in 27 53 75 101 127; do for c in VEG WATER; do J="$J + still $Q/cause ${c}_$f $f LIFE.Master=0 $c.Master=0"; done; done
$C -b blender/phase07-5-living-ecology.blend --python-exit-code 1 -P scripts/lib/sky_render.py -- frames $Q/frames 1 151 + frames $Q/off 1 150 2 LIFE.Master=0 $J 2>&1 | grep -E 'Error|SHOT'
$P scripts/wildlife/ecology_validation.py
$P scripts/wildlife/ecology_previews.py
$P scripts/wildlife/depth_view.py
