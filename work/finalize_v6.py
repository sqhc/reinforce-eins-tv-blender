"""Generate the inventories and sync measurements with the current DSH receipt."""
from pathlib import Path
import hashlib
import sys

v62 = "--v62" in sys.argv
v61 = "--v61" in sys.argv or v62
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
if v61:
    current = read("reports/v61/scene.json")
    assert all(current[k] == v for k,v in read("reports/v61/expected.json").items())
    assert current["skin_excluding_outline"] == check["scene"]["skin"]
    for ext in ("glb","fbx"):
        imp = read("reports/v61/imports.json")[ext]
        assert [imp[k] for k in ("meshes","bones","actions","morph_objects","triangles")] == [175,89,5,7,66916]
        assert imp["hierarchy_matches"] and imp["morphs"] == check["scene"]["morphs"]
if v62:
    current = read("reports/v62/scene.json")
    assert current["sha256"] == hashlib.sha256((root/"Reinforce_Eins_TV.blend").read_bytes()).hexdigest()
    assert current["style"] == read("reports/v61/scene.json")["style"]
    assert not any(current["clothing"].values())
    assert not any(p for act in read("reports/v62/hair_post.json").values() for p in act.values())
    for ext in ("glb", "fbx"):
        result = read("reports/v62/"+ext+".json")
        assert [result[k] for k in ("meshes","bones","actions","morph_objects","triangles")] == [175,89,5,7,66916]
        assert sum(d["frames"] for d in result["scan"].values()) == 289
        assert not any(d["hits"] for d in result["scan"].values())
m = spec["measured"]
m["overall_bbox_mm"] = [round(x*1000, 1) for corner in ("min", "max") for x in audit["aabb"][corner]]
m["wing_top_mm"] = m["overall_bbox_mm"][-1]
spec["rig"]["presets"] = check["presets"]
write("spec.json", spec)
write("reports/measures.json", m)
paths = {Path(p) for p in ("README.md", "spec.json", "spec.md", "Reinforce_Eins_TV.blend", "design_preview_eye_v5.md")}
for folder in ("render/final", "render/qc", "render/anim", "render/face", "render/rig",
               "reports", "reports/baseline_v5", "reports/research_v6", "export", "work") + (("reports/v61", "render/v61") if v61 else ()) + (("reports/v62", "render/v62") if v62 else ()):
    for f in (root/folder).iterdir():
        if f.is_file() and f.suffix in {".png", ".jpg", ".mp4", ".py", ".md", ".json", ".txt", ".glb", ".obj", ".mtl", ".fbx"}:
            if f.name not in {"manifest.json", "deliverables.json"}:
                paths.add(f.relative_to(root))
files = {}
for rel in sorted(paths):
    data = (root/rel).read_bytes()
    files[str(rel)] = {"bytes": len(data), "md5": hashlib.md5(data).hexdigest()}
manifest = dict(name="Reinforce_Eins_TV", version=6.2 if v62 else 6.1 if v61 else 6, units="mm", coordinate=spec["coordinate"],
                bbox_mm=m["overall_bbox_mm"], files=files,
                rig={k: spec["rig"][k] for k in ("armature", "bones", "actions", "morph_targets")},
                note="EEVEE in Blender. GLB/FBX: baked motion, neutral morph weights. OBJ: static with MTL and PNGs.")
write("export/manifest.json", manifest)
write("reports/deliverables.json", manifest)
