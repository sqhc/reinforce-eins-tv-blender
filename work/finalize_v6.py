"""Generate the inventories and sync measurements with the current DSH receipt."""
from pathlib import Path
import hashlib
import sys

v7 = "--v7" in sys.argv
v62 = "--v62" in sys.argv or v7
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
if v62 and not v7:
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
if v7:
    current = read("reports/v7/scene.json")
    assert current["sha256"] == hashlib.sha256((root/"Reinforce_Eins_TV.blend").read_bytes()).hexdigest()
    historic = read("reports/v7/phase1/scene.json")
    jaw = read("reports/v7/jaw_fix.json")
    assert historic["snapshot"]["actions"]["FaceDemoV5"] == jaw["before_hash"]
    assert not jaw["after"] and jaw["checked"] == [1,48]
    historic["snapshot"]["actions"]["FaceDemoV5"] = jaw["after_hash"]
    assert all(current[key]==historic[key] for key in ("mouth","snapshot","clothing","jaw"))
    assert not any(current["clothing"].values()) and not any(p for act in read("reports/v7/hair.json").values() for p in act.values())
    assert len(read("reports/v7/expressions.json")) == 9
    for ext in ("glb", "fbx"):
        result = read("reports/v7/"+ext+".json")
        assert [result[k] for k in ("meshes","bones","actions","morph_objects","triangles")] == [175,89,5,7,67538]
        assert sum(d["frames"] for d in result["scan"].values()) == 289
        assert not any(d["hits"] for d in result["scan"].values())
    m.update(vertices=34071,triangles_audit=audit["totals"]["tris"],oral_depth_mm=round(current["mouth"]["Open"]["depth_mm"],2))
    spec["design"]["face"] = "ellipsoid eyeballs, iris/pupil disks, 4 eyelid caps, 2 blink cards, upper lashes, jaw/brow bones and closed oral pocket in Head"
    spec["design"]["render"] = "EEVEE, Standard, Constant three-tone cel shading, 0.02 band edge width"
m["overall_bbox_mm"] = [round(x*1000, 1) for corner in ("min", "max") for x in audit["aabb"][corner]]
m["wing_top_mm"] = m["overall_bbox_mm"][-1]
spec["rig"]["presets"] = check["presets"]
write("spec.json", spec)
write("reports/measures.json", m)
paths = {Path(p) for p in ("README.md", "spec.json", "spec.md", "Reinforce_Eins_TV.blend", "design_preview_eye_v5.md")}
for folder in ("render/final", "render/qc", "render/anim", "render/face", "render/rig",
               "reports", "reports/baseline_v5", "reports/research_v6", "export", "work") + (("reports/v61", "render/v61") if v61 else ()) + (("reports/v62", "render/v62") if v62 else ()) + (("reports/v7", "reports/v7/phase1", "render/v7", "engine_test") if v7 else ()):
    for f in (root/folder).iterdir():
        if f.is_file() and f.suffix in {".png", ".jpg", ".mp4", ".py", ".sh", ".md", ".json", ".txt", ".csv", ".gd", ".godot", ".tscn", ".glb", ".obj", ".mtl", ".fbx"}:
            if f.name not in {"manifest.json", "deliverables.json"}:
                paths.add(f.relative_to(root))
files = {}
for rel in sorted(paths):
    data = (root/rel).read_bytes()
    files[str(rel)] = {"bytes": len(data), "md5": hashlib.md5(data).hexdigest()}
manifest = dict(name="Reinforce_Eins_TV", version=7 if v7 else 6.2 if v62 else 6.1 if v61 else 6, units="mm", coordinate=spec["coordinate"],
                bbox_mm=m["overall_bbox_mm"], files=files,
                rig={k: spec["rig"][k] for k in ("armature", "bones", "actions", "morph_targets")},
                note="EEVEE in Blender. GLB/FBX: baked motion, neutral morph weights. OBJ: static with MTL and PNGs.")
write("export/manifest.json", manifest)
write("reports/deliverables.json", manifest)
