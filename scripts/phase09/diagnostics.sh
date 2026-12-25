#!/usr/bin/env bash
# (LIGHT is left out: compiling the shaders with it at 0 needs more than the 8 GB limit.)
# One system switched off at a time, round the restart and at an ordinary moment. diagnostics.sh SCENE.blend
cd "$(dirname "$0")/../.."; D=renders/preview/phase09/diag; J=()
for s in WATER VEG ATM LIFE FOLK; do J+=(frames $D/$s 148 153 1 CINE.Master=0 $s.Master=0 +); done
J+=(frames $D/none 148 153 1 CINE.Master=0)
scripts/lib/blender_capped.sh -b "$1" --python-exit-code 1 -P scripts/lib/sky_render.py -- "${J[@]}"
