"""Compare geometry and skinning to Git 1311119 and rescan the two baked mouth tracks."""
import hashlib,sys,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from upgrade_v62 import bpy,tree,ENDS,Matrix,digest
from mouth_v7 import ROOT,record,TEMP
from verify_v7 import preflight


def signature():
    meshes=sorted([o for o in bpy.data.objects if o.type=='MESH'],key=lambda o:o.name)
    assert len(meshes)==175
    return digest([(o.name,[tuple(v.co) for v in o.data.vertices],
                    [list(p.vertices) for p in o.data.polygons],
                    [[(o.vertex_groups[g.group].name,g.weight) for g in v.groups] for v in o.data.vertices],
                    [(k.name,[tuple(p.co) for p in k.data]) for k in o.data.shape_keys.key_blocks]
                    if o.data.shape_keys else []) for o in meshes])


def load(path):
    if path.suffix=='.blend':
        bpy.ops.wm.open_mainfile(filepath=str(path))
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        if path.suffix=='.glb':
            bpy.ops.import_scene.gltf(filepath=str(path), disable_bone_shape=True)
        else:
            bpy.ops.import_scene.fbx(filepath=str(path))


def scan():
    rig,=[o for o in bpy.data.objects if o.type=='ARMATURE']
    anim=rig.animation_data
    for tr in anim.nla_tracks:
        tr.mute=True
    actions={a.name.split('|')[-1]:a for a in bpy.data.actions}
    hits={}
    for name,end in ENDS.items():
        anim.action=None
        for pb in rig.pose.bones:
            pb.matrix_basis=Matrix.Identity(4)
        anim.action=act=actions[name]
        first,last=map(round,act.frame_range)
        assert last-first+1==end
        for i in range(1,end+1):
            bpy.context.scene.frame_set(first+i-1)
            if tree('Head').overlap(tree('Mouth')):
                hits.setdefault(name,[]).append(i)
    return hits


def compare():
    preflight()
    data={}
    TEMP.mkdir(parents=True,exist_ok=True)
    for ext in ['blend','glb','fbx']:
        target=('' if ext=='blend' else 'export/')+'Reinforce_Eins_TV.'+ext
        path=TEMP/('prior.'+ext)
        path.write_bytes(subprocess.check_output(['git','show','1311119:'+target],cwd=ROOT))
        load(path)
        before=signature()
        load(ROOT/target)
        after=signature()
        row=data[ext]=dict(before=before,after=after)
        if ext!='blend':
            row.update(frames=sum(ENDS.values()),head_mouth=scan())
        print(ext,row,flush=True)
    record('geometry_check',data)
    assert all(r['before']==r['after'] and not r.get('head_mouth') for r in data.values())


if __name__=='__main__':
    compare()
