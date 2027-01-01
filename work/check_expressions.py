"""Run the full DSH mesh audit with each preset evaluated at full strength."""
from pathlib import Path
import json
import os
import sys
import bpy

root = Path(__file__).resolve().parents[1]
plugin = Path(os.environ.get("DSH_BLENDER_PLUGIN",
              Path.home() / ".dsh/profiles/desktop/node_modules/dsh-blender-plugin"))
sys.path[:0] = [str(root / "work"), str(plugin / "runtime/py/core")]
import expressions
import offline_bootstrap

audit = offline_bootstrap.boot(["audit"])["kapi"]("audit")
results = {}
for i, (name, weights) in enumerate(expressions.PRESETS):
    expressions.select(i, 1.0)
    r = audit("scene", dict(self_intersect=True, summary_only=True))
    results[name] = {k: r[k] for k in ("verdict", "self_intersections_analyzed", "totals")}
    assert r["verdict"] == "pass" and r["self_intersections_analyzed"] and r["totals"]["objects"] == 175
    print(name, r["verdict"])
expressions.select(0)
(root / ("reports/v7/presets.json" if "--v7" in sys.argv else "reports/presets_v6.json")).write_text(json.dumps(results, indent=2)+"\n")
