#!/bin/sh
# From Model_test. A full build replaces the tracked blend, exports and v7 receipts.
set -eu
cd "$(dirname "$0")/.."
B=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}
D=work/backup/v7
MODEL=Reinforce_Eins_TV.blend
mkdir -p "$D" reports/v7/phase1 render/v7
run_v7_blender() {
    "$B" --factory-startup -b "$1" --python-exit-code 1 -P "work/$2.py" -- "$3"
}
verify_v7_stage() {
    "$B" --factory-startup -b "$MODEL" --python-exit-code 1 -P work/make_manifest.py -P work/check_scene.py -P work/check_expressions.py -- --v7
    run_v7_blender "$MODEL" verify_v7 validate
    run_v7_blender "$MODEL" export_v6 --v7
    run_v7_blender "$MODEL" verify_v7 glb
    run_v7_blender "$MODEL" verify_v7 fbx
}
if [ "${1:-build}" = build ]; then
    git show "2f30816:$MODEL" > "$D/v62.blend"
    run_v7_blender "$D/v62.blend" verify_v7 reference
    run_v7_blender "$D/v62.blend" mouth_v7 build
    verify_v7_stage
    cp "$MODEL" "$D/phase1.blend"
    cp reports/audit_scene.txt reports/asm_scan.txt reports/asm_gate.txt reports/assembly.json reports/v7/glb.json reports/v7/fbx.json reports/v7/expressions.json reports/v7/scene.json reports/v7/hair.json reports/v7/bake.json reports/v7/phase1/
    run_v7_blender "$D/phase1.blend" render_v7 --before
    run_v7_blender "$D/phase1.blend" style_v7 apply
    run_v7_blender "$MODEL" jaw_v7 before
    run_v7_blender "$MODEL" jaw_v7 apply
elif [ "$1" != verify ]; then
    echo "Usage: sh work/build_v7.sh [build|verify]" >&2
    exit 2
fi
verify_v7_stage
if [ "${1:-build}" = build ]; then
    run_v7_blender "$MODEL" render_v7 after
    python3 work/compose_v7.py
fi
python3 work/finalize_v6.py --v7
