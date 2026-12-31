"""Generate the inventories and sync measurements with the current DSH receipt."""
from pathlib import Path
import hashlib
import json

root = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((root/name).read_text())


def write(name, data):
    (root/name).write_text(json.dumps(data, indent=2, ensure_ascii=False)+"\n")


spec = read("spec.json")
audit = read("reports/audit_scene.txt")
assert audit["verdict"] == "pass" and read("reports/asm_gate.txt")["export_allowed"]
check = read("reports/verify_v6.json")
assert check["scene"] == read("reports/baseline_v5/verify.json")["scene"]
m = spec["measured"]
m["overall_bbox_mm"] = [round(x*1000, 1) for corner in ("min", "max") for x in audit["aabb"][corner]]
m["wing_top_mm"] = m["overall_bbox_mm"][-1]
spec["rig"]["presets"] = check["presets"]
write("spec.json", spec)
write("reports/measures.json", m)
paths = {Path(p) for p in ("README.md", "spec.json", "spec.md", "Reinforce_Eins_TV.blend", "design_preview_eye_v5.md")}
for folder in ("render/final", "render/qc", "render/anim", "render/face", "render/rig",
               "reports", "reports/baseline_v5", "reports/research_v6", "export", "work"):
    for f in (root/folder).iterdir():
        if f.is_file() and f.suffix in {".png", ".jpg", ".mp4", ".py", ".md", ".json", ".txt", ".glb", ".obj", ".mtl", ".fbx"}:
            if f.name not in {"manifest.json", "deliverables.json"}:
                paths.add(f.relative_to(root))
files = {}
for rel in sorted(paths):
    data = (root/rel).read_bytes()
    files[str(rel)] = {"bytes": len(data), "md5": hashlib.md5(data).hexdigest()}
manifest = dict(name="Reinforce_Eins_TV", version=6, units="mm", coordinate=spec["coordinate"],
                bbox_mm=m["overall_bbox_mm"], files=files,
                rig={k: spec["rig"][k] for k in ("armature", "bones", "actions", "morph_targets")},
                note="EEVEE in Blender. GLB/FBX: baked motion, neutral morph weights. OBJ: static with MTL and PNGs.")
write("export/manifest.json", manifest)
write("reports/deliverables.json", manifest)
