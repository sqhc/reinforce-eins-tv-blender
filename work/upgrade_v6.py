"""Migrate the checked v5 file in place in memory, save only after contract verification."""
import bpy
import json
from pathlib import Path
import sys
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "work"))
from verify_v6 import snapshot, test_presets
import expressions
import style_v6

expected = json.loads((root / "reports/baseline_v5/verify.json").read_text())["scene"]
assert snapshot() == expected
assert "Expression" not in bpy.data.objects[expressions.RIG], "Start from the v5 blend"
style_v6.apply()
expressions.install_controls()
panel = bpy.data.texts.new("Eins Expressions.py")
panel.write((root / "work/expressions.py").read_text())
test_presets()
bpy.context.scene.frame_set(1)
assert snapshot() == expected
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(root / "Reinforce_Eins_TV.blend"), compress=True)
