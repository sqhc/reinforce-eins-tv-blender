"""Snapshot the v5 contract or verify it in a fresh Blender process."""
import hashlib
import json
from pathlib import Path
import sys
import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "work"))
import expressions as face

ACTIONS = {"Idle", "WingFlap", "FaceDemo", "FaceDemoV5", "SecondaryFlow"}
BASE = ROOT / "reports/baseline_v5"


def digest(value):
    return hashlib.sha256(repr(value).encode()).hexdigest()


def snapshot():
    meshes = sorted((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: o.name)
    bones = bpy.data.objects[face.RIG].data.bones
    morphs = {o.name: o.data.shape_keys.key_blocks for o in meshes if o.data.shape_keys}
    result = dict(
        objects=digest(sorted((o.name, o.type) for o in bpy.data.objects)),
        meshes=len(meshes), bones=len(bones),
        hierarchy=digest([(b.name, b.parent and b.parent.name, tuple(map(tuple, b.matrix_local)),
                           b.length, b.use_deform) for b in bones]),
        topology=digest([(o.name, len(o.data.vertices), [tuple(p.vertices) for p in o.data.polygons])
                         for o in meshes]),
        skin=digest([(o.name, [[(o.vertex_groups[g.group].name, g.weight) for g in v.groups]
                                 for v in o.data.vertices]) for o in meshes]),
        actions={a.name: digest([(f.data_path, f.array_index, [tuple(p.co) for p in f.keyframe_points])
                                 for layer in a.layers for st in layer.strips
                                 for bag in st.channelbags for f in bag.fcurves]) for a in bpy.data.actions},
        morphs={name: list(keys.keys())[1:] for name, keys in morphs.items()},
        shapes=digest([(name, [(k.name, k.value, k.slider_min, k.slider_max, k.relative_key.name,
                                k.vertex_group, [tuple(p.co) for p in k.data]) for k in keys])
                       for name, keys in morphs.items()]))
    assert (len(meshes), len(bones), len(morphs)) == (175, 89, 7)
    assert set(result["actions"]) == ACTIONS
    return result


def parents(rig):
    return {b.name: b.parent.name if b.parent else None for b in rig.bones}


def roundtrip(ext):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    path = str(ROOT / "export" / ("Reinforce_Eins_TV." + ext))
    if ext == "glb":
        bpy.ops.import_scene.gltf(filepath=path, disable_bone_shape=True)
    else:
        bpy.ops.import_scene.fbx(filepath=path)
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    rig, = bpy.data.armatures
    keys = {o.name: list(o.data.shape_keys.key_blocks.keys())[1:] for o in meshes if o.data.shape_keys}
    textures = sorted(m.name for m in bpy.data.materials if m.node_tree and any(
        n.type == 'TEX_IMAGE' and n.image and n.image.size[0] for n in m.node_tree.nodes))
    return dict(meshes=len(meshes), bones=len(rig.bones), textures=textures,
                hierarchy_matches=parents(rig) == hierarchy, actions=len(bpy.data.actions),
                names=sorted(a.name for a in bpy.data.actions), morph_objects=len(keys), morphs=keys)


def test_presets():
    face.register()
    result = {}
    for i, (name, weights) in enumerate(face.PRESETS):
        for strength in (1.0, 0.37, 0.0):
            face.select((i+1) % len(face.PRESETS), strength)
            bpy.ops.eins.expression(preset=i)
            n = 0
            for key in bpy.data.shape_keys:
                assert all(f.driver.is_valid and f.driver.is_simple_expression for f in key.animation_data.drivers)
                for k in key.key_blocks[1:]:
                    expected = weights.get(k.name, 0.0) * strength
                    assert abs(k.value - expected) < 1e-6, (name, key.name, k.name, k.value, expected)
                    n += 1
            assert n == 12
        result[name] = weights
    face.select(0, 1.0)
    face.unregister()
    return result


if __name__ == "__main__":
    baseline = "--baseline" in sys.argv
    data = dict(scene=snapshot())
    if not baseline:
        original = json.loads((BASE / "verify.json").read_text())["scene"]
        assert data["scene"] == original, [k for k in original if data["scene"][k] != original[k]]
        data["presets"] = test_presets()
    hierarchy = parents(bpy.data.objects[face.RIG].data)
    for ext in ("glb", "fbx"):
        r = data[ext] = roundtrip(ext)
        print(ext, {k: r[k] for k in ("meshes", "bones", "actions", "morph_objects")}, r["morphs"], flush=True)
        if not baseline:
            assert (r["meshes"], r["bones"], r["actions"], r["morph_objects"]) == (175, 89, 5, 7)
            assert {n.split("|")[-1] for n in r["names"]} == ACTIONS
            assert r["morphs"] == original["morphs"]
            assert r["hierarchy_matches"], ext
            assert r["textures"] == ["M_Bolero", "M_ClosedLash", "M_Mantle", "M_Peplum"], r
    output = BASE / "verify.json" if baseline else ROOT / "reports/verify_v6.json"
    output.write_text(json.dumps(data, indent=2) + "\n")
