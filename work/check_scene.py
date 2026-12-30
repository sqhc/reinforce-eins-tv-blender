"""Run the v5 DSH checks against the open file. Never save the scene."""
import json
import os
from pathlib import Path
import sys
import bpy

root = Path(bpy.data.filepath).parent
reports = root / "reports"
out = reports / "baseline_v5" if "--baseline" in sys.argv else reports
out.mkdir(exist_ok=True)
plugin = Path(os.environ.get("DSH_BLENDER_PLUGIN",
              Path.home() / ".dsh/profiles/desktop/node_modules/dsh-blender-plugin"))
sys.path.insert(0, str(plugin / "runtime/py/core"))
import offline_bootstrap

api = offline_bootstrap.boot(["audit", "assembly"])["kapi"]
manifest = str(reports / "assembly.json")
checks = [
    ("audit_scene", "audit", "scene", dict(self_intersect=True)),
    ("asm_scan", "assembly", "scan", dict(manifest=manifest, max_pairs=20000)),
    ("asm_gate", "assembly", "gate", dict(manifest=manifest, strict=True)),
]
failed = []
for name, module, op, args in checks:
    result = api(module)(op, dict(args, summary_only=True))
    (out / (name + ".txt")).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(name, result.get("verdict"), result.get("totals", result.get("counts")),
          result.get("export_allowed"), result.get("error"), flush=True)
    if result.get("verdict") != "pass" or not result.get("ok"):
        failed.append(name)
    if name == "audit_scene" and (not result["self_intersections_analyzed"] or result["count"] != 175):
        failed.append("incomplete mesh audit")
    if name == "asm_gate" and result.get("export_allowed") is not True:
        failed.append("export_allowed")
if failed:
    raise RuntimeError(failed)
