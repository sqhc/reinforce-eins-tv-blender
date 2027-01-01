#!/bin/sh
# Preserve the 4.5.1 receipt, including when the engine fails.
set -eu
cd "$(dirname "$0")/.."
D=work/backup/v7/godot_compare
mkdir -p "$D/engine_test" "$D/export" "$D/reports/v7"
cp engine_test/project.godot engine_test/test.gd engine_test/test.tscn "$D/engine_test/"
cp reports/v7/lip_profile.csv "$D/reports/v7/"
cp export/Reinforce_Eins_TV.glb "$D/export/"
cmp engine_test/test.gd "$D/engine_test/test.gd"
cmp export/Reinforce_Eins_TV.glb "$D/export/Reinforce_Eins_TV.glb"
printf '{}' > "$D/engine_test/results.json"
if ! "${GODOT:-godot}" --path "$D/engine_test" --audio-driver Dummy --quit-after 600 "$@" > "$D/engine.log" 2>&1; then
    cat "$D/engine.log"
    exit 1
fi
cat "$D/engine.log"
if grep -Eq 'handle_crash|SCRIPT ERROR:|^ERROR:' "$D/engine.log"; then exit 1; fi
python3 - "$D/engine_test/results.json" <<'PY'
import sys,json,hashlib
from pathlib import Path
p=Path('engine_test')
old=json.loads((p/'results.json').read_text())
new=json.loads(Path(sys.argv[1]).read_text())
assert new['godot'].startswith('4.6.') and new['passed'] and old['passed']
for k in ('glb_sha256','csv_sha256','mapped_vertices','open_index','bones','profile_rows'):
    assert old[k]==new[k], k
assert len(new['samples'])==len(old['samples'])==4
for a,b in zip(old['samples'],new['samples']):
    for k in ('open','profile','interior_rays'):
        assert a[k]==b[k], k
    for k in ('gap_mm','visible_mm'):
        assert abs(a[k]-b[k])<.01, (a,b)
assert new['glb_sha256']==hashlib.sha256(Path('export/Reinforce_Eins_TV.glb').read_bytes()).hexdigest()
assert new['csv_sha256']==hashlib.sha256(Path('reports/v7/lip_profile.csv').read_bytes()).hexdigest()
new['script_sha256']=hashlib.sha256((p/'test.gd').read_bytes()).hexdigest()
(p/'results_46.json').write_text(json.dumps(new,indent=2)+'\n')
PY
