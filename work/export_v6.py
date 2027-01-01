"""Bake the five skeletal clips in memory. This process must never save the .blend."""
import hashlib
import json
from pathlib import Path
import sys
from unittest.mock import patch

import bpy
from mathutils import Matrix
from bpy_extras.anim_utils import BakeOptions, bake_action
from io_scene_fbx import export_fbx_bin as fbx

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_v6 import snapshot, BASE, ROOT, ACTIONS

scene = bpy.context.scene
rig = bpy.data.objects["RIG-Reinforce"]
base = ROOT / "export"
stem = "Reinforce_Eins_TV"


def preflight():
    if "--v7" in sys.argv:
        import verify_v7
        verify_v7.preflight()
    elif "--v62" in sys.argv:
        import verify_v62
        verify_v62.contract()
        assert verify_v62.read("scene")["sha256"] == hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()
    elif "--v61" in sys.argv:
        import verify_v61
        assert verify_v61.contract() == verify_v61.read("expected")
        assert verify_v61.render_contract()
        assert not any(p[k] for p in verify_v61.read("after").values() for k in verify_v61.u.TARGETS)
    else:
        assert snapshot() == json.loads((BASE / "verify.json").read_text())["scene"]
    manifest = ROOT / "reports/assembly.json"
    file_hash = hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()
    assert all(p["file_md5"] == file_hash for p in json.loads(manifest.read_text())["parts"])
    for name in ("audit_scene", "asm_scan", "asm_gate"):
        receipt = json.loads((ROOT / "reports" / (name+".txt")).read_text())
        assert receipt["verdict"] == "pass"
    assert receipt["export_allowed"] and receipt["coverage"]["complete"] and receipt["strict"]
    content = json.loads(manifest.read_text())
    for key in ("sealed_md5", "manifest_md5"):
        content.pop(key, None)
    canonical = json.dumps(content, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    assert receipt["manifest"]["manifest_md5"] == hashlib.sha256(canonical.encode()).hexdigest()


def bake():
    anim = rig.animation_data
    for track in anim.nla_tracks:
        track.mute = True
    options = BakeOptions(only_selected=False, do_pose=True, do_object=False, do_visual_keying=True,
                          do_constraint_clear=False, do_parents_clear=False, do_clean=False,
                          do_location=True, do_rotation=True, do_scale=True, do_bbone=False,
                          do_custom_props=False)
    # v5 has no animated morph channels. Check the evaluated drivers throughout
    # every action before freezing their constant samples, so animation cannot be lost.
    keys = [block for key in bpy.data.shape_keys for block in key.key_blocks[1:]]
    samples = {}
    offsets = {}
    lashes = []
    if "--v62" in sys.argv or "--v7" in sys.argv:
        from upgrade_v62 import defaults, obj
        offsets = defaults()
        lashes = [obj("Lash_Up_"+s) for s in "LR"]
    for name in sorted(ACTIONS):
        anim.action = None
        for pb in rig.pose.bones:
            pb.matrix_basis = Matrix.Identity(4)
        for bone, loc in offsets.items():
            rig.pose.bones[bone].location = loc
        act = anim.action = bpy.data.actions[name]
        first, last = map(int, act.frame_range)
        frames = range(first, last+1)
        for frame in frames:
            scene.frame_set(frame)
            assert all(k.value == 0 for k in keys), "Animated expression needs a dedicated morph bake"
            assert all(not o.hide_viewport and not o.hide_render for o in lashes)
            if "--v7" in sys.argv:
                assert all(m.strength == 0 for m in obj("Head").modifiers if m.type == "DISPLACE")
            samples[name, frame] = [pb.matrix.copy() for pb in rig.pose.bones]
        bake_action(rig, action=act, frames=frames, bake_options=options)
    if "--v7" in sys.argv:
        from mouth_v7 import CONTROL
        head = obj("Head")
        for name in CONTROL:
            mod = head.modifiers[name]
            assert mod.strength == 0 and mod.driver_remove("strength")
            mod.show_viewport = mod.show_render = False
    for ob in lashes:
        for prop in ("hide_viewport","hide_render"):
            assert ob.driver_remove(prop)
            setattr(ob,prop,False)
    for k in keys:
        value = k.value
        if not k.driver_remove("value"):
            raise RuntimeError(k.name)
        k.value = value
    for pb in rig.pose.bones:
        for constraint in pb.constraints:
            constraint.mute = True
    error = 0
    for (name, frame), matrices in samples.items():
        anim.action = bpy.data.actions[name]
        scene.frame_set(frame)
        for pb, matrix in zip(rig.pose.bones, matrices):
            error = max(error, max(abs(x) for row in (pb.matrix - matrix) for x in row))
    print("Bake", len(samples), "frames, max matrix error", error, flush=True)
    assert error < 1e-4
    anim.action = bpy.data.actions["Idle"]
    scene.frame_set(1)
    return dict(frames=len(samples), max_matrix_error=error, static_morph_channels=len(keys))


def portable_materials():
    # Exporters read Principled BSDF. Packed prints feed both it and the EEVEE shader.
    for mat in bpy.data.materials:
        tree = mat.node_tree
        if not tree:
            continue
        bs = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
        out = next(n for n in tree.nodes if n.type == 'OUTPUT_MATERIAL')
        tree.links.new(bs.outputs[0], out.inputs[0])
        for node in tree.nodes:
            if node.type == 'TEX_IMAGE':
                image = node.image
                path = base / image.name
                path.write_bytes(image.packed_file.data)
                image.filepath_raw = str(path)


def export():
    meshes = [o for o in scene.objects if o.type == 'MESH']
    assert len(meshes) == 175
    bpy.ops.object.select_all(action='DESELECT')
    for obj in meshes + [rig]:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = rig
    status = bpy.ops.export_scene.gltf(
        filepath=str(base/(stem+".glb")), use_selection=True, export_format='GLB',
        export_animations=True, export_animation_mode='ACTIONS', export_skins=True,
        export_apply=False, export_morph=True, export_force_sampling=True)
    assert "FINISHED" in status
    # Blender 5.2 forces even constant zero morph curves into every FBX take
    # in All Actions mode. Keep all bone keys, allow constant curves to simplify.
    original = fbx.fbx_animations_do
    def sample(data, *args, **kwargs):
        kwargs["force_keep"] = False
        return original(data, *args, **kwargs)
    with patch.object(fbx, "fbx_animations_do", sample):
        status = bpy.ops.export_scene.fbx(
            filepath=str(base/(stem+".fbx")), use_selection=True, add_leaf_bones=False,
            bake_anim=True, bake_anim_use_nla_strips=False, bake_anim_use_all_actions=True,
            bake_anim_use_all_bones=True, bake_anim_simplify_factor=0.01,
            path_mode='COPY', embed_textures=True, apply_scale_options='FBX_SCALE_ALL')
    assert "FINISHED" in status
    rig.select_set(False)
    bpy.context.view_layer.objects.active = meshes[0]
    status = bpy.ops.wm.obj_export(
        filepath=str(base/(stem+".obj")), export_selected_objects=True, apply_modifiers=True,
        export_materials=True, export_triangulated_mesh=True, path_mode='STRIP')
    assert "FINISHED" in status
    refs = [line[7:] for line in (base/(stem+".mtl")).read_text().splitlines() if line.startswith("map_Kd ")]
    assert len(refs) == 4 and all((base/p).is_file() for p in refs), refs



def prepare_scene():
    preflight()
    if any(arg in sys.argv for arg in ("--v61","--v62","--v7")):
        # The negative solidify hull is a render effect, never part of a skinned export.
        for obj in scene.objects:
            if "TV Ink" in obj.modifiers:
                obj.modifiers["TV Ink"].show_render = False
                assert obj.data.materials[-1].name == "TV Ink"
                obj.data.materials.pop(index=len(obj.data.materials)-1)
    metrics = bake()
    portable_materials()
    return metrics


if __name__ == "__main__":
    metrics = prepare_scene()
    export()
    (ROOT / ("reports/v7/bake.json" if "--v7" in sys.argv else "reports/v62/bake.json" if "--v62" in sys.argv else "reports/v61/bake.json" if "--v61" in sys.argv else "reports/bake_v6.json")).write_text(json.dumps(metrics, indent=2)+"\n")
