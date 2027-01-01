#!/bin/sh
# Run after build_v7.sh verify. No writes to blend, GLB or FBX.
set -eu
cd "$(dirname "$0")/.."
D=work/backup/v7
mkdir -p "$D"
B=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}
G=${GODOT:-godot}
MODEL=Reinforce_Eins_TV.blend
for check in engine_v7 dynamic_v7 pose_v7 check_jaw_v7; do
    "$B" --factory-startup -b "$MODEL" --python-exit-code 1 -P "work/$check.py"
done
git show "1311119:$MODEL" > "$D/base131.blend"
"$B" --factory-startup -b "$D/base131.blend" --python-exit-code 1 -P work/render_v7.py -- --baseline-arc
"$B" --factory-startup -b "$MODEL" --python-exit-code 1 -P work/render_v7.py -- --regression
"$G" --path engine_test --audio-driver Dummy
python3 work/regression_v7.py
python3 work/finalize_v6.py --v7
