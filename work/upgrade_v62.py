"""v6.2 incremental edits. Do not create any objects, shape keys or actions."""
from pathlib import Path
import sys, hashlib, json, math
sys.path.insert(0,str(Path(__file__).resolve().parent))
from research_v6 import (bpy, ROOT, RIG, SCENE, Vector, Matrix, reset, obj, evaluated,
                         tree, contacts, GARMENTS, BACK, BVHTree, expressions)
from upgrade_v61 import ENDS, PATH
from verify_v6 import snapshot, digest

OUT = ROOT/'reports/v62'
TEMP = ROOT/'work/backup/v62'
V61 = '7ffbe4839ea749b5d165554737dc09805649b8434700853b8144994749d3fb2d'
BASE = json.loads((ROOT/'reports/v61/scene.json').read_text())
COMMON = {'coat_side_L_01':(165,0,0),
          'coat_side_L_02':(-140,0,0), 'coat_side_R_02':(140,0,0),
          'coat_back_L_01':(0,28,0), 'coat_back_R_01':(0,28,0)}
SWAY = 'SecondaryFlow'


def write(name, obj):
    OUT.mkdir(exist_ok=True,parents=True)
    (OUT/(name+'.json')).write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n')


def read(name):
    return json.loads((OUT/(name+'.json')).read_text())


def save(name):
    TEMP.mkdir(exist_ok=True,parents=True)
    bpy.context.preferences.filepaths.save_version=0
    assert 'FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(TEMP/(name+'.blend')),compress=True)


def curves(name):
    bag, = bpy.data.actions[name].layers[0].strips[0].channelbags
    return bag.fcurves


def local(bone, xyz):
    return RIG.data.bones[bone].matrix_local.to_3x3().inverted() @ Vector(xyz)*.001


def static_pose():
    # Unkeyed settings are part of the saved pose, like a nonanimated scale.
    for n,p in COMMON.items():
        assert all(not any(f.data_path == f'pose.bones["{n}"].location' for f in curves(a)) for a in ENDS)
        RIG.pose.bones[n].location = local(n,p)


def defaults():
    return {n:RIG.pose.bones[n].location.copy() for n in (*COMMON,"hair_back_01")}


def activate(name, pose):
    reset(bpy.data.actions[name])
    for bone,loc in pose.items():
        RIG.pose.bones[bone].location = loc
    SCENE.frame_set(1)
    bpy.context.view_layer.update()


def collisions(name,pose):
    activate(name,pose)
    result = {}
    for frame in range(1,ENDS[name]+1):
        SCENE.frame_set(frame)
        for pair in contacts():
            result.setdefault(pair,[]).append(frame)
        for part in GARMENTS:
            pts,ts=evaluated(part)
            bv=BVHTree.FromPolygons(pts,ts,all_triangles=True)
            if any(a<b and set(ts[a]).isdisjoint(ts[b]) for a,b in bv.overlap(bv)):
                result.setdefault('self/'+part,[]).append(frame)
    return result


def shift(f, delta):
    for kp in f.keyframe_points:
        kp.co.y += delta
        kp.handle_left.y += delta
        kp.handle_right.y += delta
    f.update()


def tailor(name):
    change = local('coat_side_R_01',(-150,0,0))
    channels=0
    for fc in curves(name):
        if fc.data_path==PATH:
            shift(fc,change[fc.array_index])
            channels+=1
        if name==SWAY and fc.data_path in [f'pose.bones["coat_back_{s}_01"].rotation_euler' for s in 'LR'] and fc.array_index==0:
            shift(fc,math.radians(4.5))
            channels+=1
    assert channels==(5 if name==SWAY else 3)
    SCENE.frame_set(1)


def step(name):
    if name=='Idle':
        assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==V61
        assert snapshot()==BASE['scene']
        static_pose()
    tailor(name)
    save(name)
    pose=defaults()
    hits=collisions(name,pose)
    print(name, ENDS[name], 'residual',hits,flush=True)
    write('clothes_'+name,dict(frames=ENDS[name],hits=hits))
    assert not hits


if __name__=='__main__':
    step(sys.argv[-1])
