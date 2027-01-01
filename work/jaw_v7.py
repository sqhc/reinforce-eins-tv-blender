"""Only FaceDemoV5 jaw X, preserving the two outer Bezier spans and their slopes."""
import math,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from upgrade_v62 import (SCENE, RIG, bpy, activate, defaults, curves, tree, snapshot)
from mouth_v7 import record,save
from verify_v7 import read

ACT='FaceDemoV5'
DATA='pose.bones["jaw"].rotation_euler'


def test():
    activate(ACT,defaults())
    hits={}
    for f in range(1,49):
        SCENE.frame_set(f)
        n=len(tree('Head').overlap(tree('Mouth')))
        if n:
            hits[f]=n
    return hits


def evaluate(fc):
    return [math.degrees(fc.evaluate(i/16)) for i in range(16,48*16+1)]


def patch():
    old=snapshot()
    assert old==read('phase1/scene')['snapshot']
    assert tuple(bpy.data.actions[ACT].frame_range)==(1,42)
    fc,=[c for c in curves(ACT) if c.data_path==DATA and c.array_index==0]
    base=evaluate(fc)
    key=fc.keyframe_points
    assert [p.co.x for p in key]==[1,18,26,34,42]
    # The two original spans are cubic smoothsteps. Split them at 24 and 29.
    left,low,right=[p.co.y for p in list(key)[1:4]]
    start,end=fc.evaluate(24),fc.evaluate(29)
    slope1=(low-left)*6*.75*.25/8
    slope2=(right-low)*6*.375*.625/8
    minimum=math.radians(-.48)
    for f,val in [(24,start),(29,end)]:
        key.insert(f,val,options={'FAST'})
    fc.update()
    for i in (1,2,3,4,5):
        key[i].handle_left_type=key[i].handle_right_type='FREE'
    key[1].handle_right=(20,left)
    key[2].handle_left=(22,start-slope1*2)
    # Short internal tangents keep localization and avoid overshoot.
    key[2].handle_right=(24.15,start+slope1*.15)
    key[3].co=(26,minimum)
    key[3].handle_left=(25,minimum)
    key[3].handle_right=(27.5,minimum)
    key[4].handle_left=(28.95,end-slope2*.05)
    key[4].handle_right=(29+5/3,end+slope2*5/3)
    key[5].handle_left=(34-5/3,right)
    fc.update()
    post=evaluate(fc)
    change=max(abs(a-b) for i,(a,b) in enumerate(zip(base,post),16) if i<=24*16 or i>=29*16)
    assert change<.00001,change
    assert min(post)>-.481
    new=snapshot()
    original=old['actions'][ACT]
    expected=dict(old,actions={**old['actions'],ACT:new['actions'][ACT]})
    assert expected==new
    return dict(action=ACT,path=DATA,axis='X',before_hash=original,after_hash=new['actions'][ACT],
                max_outside_degrees=change,degrees={f:[base[(f-1)*16],post[(f-1)*16]] for f in range(24,30)})


if __name__=='__main__':
    from mouth_v7 import TEMP
    import json
    TEMP.mkdir(parents=True,exist_ok=True)
    log=TEMP/'jaw_pre.json'
    if sys.argv[-1]=='before':
        before=test()
        assert list(before)==[25,26,27,28]
        log.write_text(json.dumps(before))
        sys.exit(0)
    before=json.loads(log.read_text())
    result=patch()
    print(result,flush=True)
    if sys.argv[-1]=='apply':
        save()
    after=test()
    assert not after,after
    for tick in range(24*16,29*16+1):
        SCENE.frame_set(tick//16,subframe=tick%16/16)
        assert not tree('Head').overlap(tree('Mouth')),tick
    if sys.argv[-1]=='apply':
        record('jaw_fix',dict(**result,before=before,after=after,checked=[1,48],substep=1/16))
