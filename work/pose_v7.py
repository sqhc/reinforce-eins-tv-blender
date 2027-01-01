"""Independent controls, evaluated in memory only. Never save this test scene."""
import math,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from upgrade_v62 import (RIG,SCENE,bpy,Vector,defaults,activate,reset,expressions,tree,
                         obj,evaluated,ENDS,curves,collisions)
from mouth_v7 import record,CONTROL,ROOT
from research_v6 import GARMENTS,BACK
import runpy
from verify_v7 import preflight,read,sha
from engine_v7 import bvh,group,measure,lining,LIP
import hair_v62


def isolated_jaw(deg):
    RIG.pose.bones['jaw'].rotation_euler.x=math.radians(deg)
    bpy.context.view_layer.update()
    head,tris=evaluated('Head')
    h,m=bvh(head,tris),tree('Mouth')
    assert all(obj('Head').modifiers[g].strength==0 for g in CONTROL)
    hits=sum(a<b and set(tris[a]).isdisjoint(tris[b]) for a,b in h.overlap(h))
    # The central fan closes the pocket. Seeing its surface differs from seeing through it.
    cap=read('rings')['center']
    inside=lining(obj('Head'))
    walls=base=miss=center=0
    d=Vector((0,1,0))
    for x in range(-80,81):
        for z in range(-38,25):
            p=Vector((x*.00025,-.2165,1.4965+z*.00025))
            loc,_,face,t=h.ray_cast(p,d)
            mt=m.ray_cast(p,d)[3]
            if t is None or loc.y>-.02:
                miss+=1
            elif inside[face] and (mt is None or mt>t):
                walls+=1
                base+=int(cap in tris[face])
                center+=int(x==0)
    return dict(degrees=deg,gap_mm=1000*(head[LIP[0]].z-head[LIP[1]].z),visible_mm=.25*center,
                self_hits=hits,mouth_pairs=len(h.overlap(m)),interior=walls,cap=base,miss_or_beyond=miss)


def cross_check(pose):
    activate('Idle',pose)
    parts=dict(clothes=GARMENTS,hair=BACK,face=['Head','Mouth'])
    def coords(group):
        return [p for name in parts[group] for p in evaluated(name)[0]]
    ref={g:coords(g) for g in parts}
    def changes():
        return {g:max((a-b).length*1000 for a,b in zip(ref[g],coords(g))) for g in parts}
    result={}
    for label in ('clothes','hair','both'):
        for k in pose:
            clear=label=='both' or (k=='hair_back_01')==(label=='hair')
            RIG.pose.bones[k].location=Vector((0,0,0)) if clear else pose[k]
        bpy.context.view_layer.update()
        result['clear_'+label]=changes()
    runpy.run_path(str(ROOT/'work/restore_pose_v62.py'))
    result['restored']=changes()
    for preset in (4,5):
        expressions.select(preset,1)
        result[expressions.PRESETS[preset][0]]=changes()
    expressions.select(0,1)
    RIG.pose.bones['jaw'].rotation_euler.x=math.radians(10)
    bpy.context.view_layer.update()
    result['jaw10']=changes()
    return result


def run():
    preflight()
    pose=defaults()
    out=dict(sha256=sha(),offsets=list(pose),tests={},jaw_only=[],cleared={})
    for name in ENDS:
        assert not any(c.data_path==f'pose.bones["{bone}"].location' for c in curves(name) for bone in pose)
    out['cross_max_mm']=cross_check(pose)
    activate('Idle',pose)
    basis=evaluated('Head')[0]
    for preset,w in [(0,1),(5,.5),(5,1),(4,1)]:
        expressions.select(preset,w)
        assert RIG.pose.bones['jaw'].matrix_basis.to_quaternion().angle < 1e-6
        h,m=evaluated('Head'),evaluated('Mouth')
        values=[obj('Head').modifiers[k].strength*1000 for k in CONTROL]
        expect=[3.8*w if preset==5 else 0,-3.4*w if preset==5 else 0,2.6*w if preset==4 else 0]
        err=0
        for i,v in enumerate(obj('Head').data.vertices):
            z=sum(group(obj('Head'),v,k)*s for k,s in zip(CONTROL,expect))
            err=max(err,((h[0][i]-basis[i])*1000-Vector((0,0,z))).length)
        diff={}
        for label,keys in [('clothes',list(pose)[:-1]),('hair',['hair_back_01']),('both',list(pose))]:
            for k in pose:
                RIG.pose.bones[k].location=Vector((0,0,0)) if k in keys else pose[k]
            bpy.context.view_layer.update()
            diff[label]=max((a-b).length*1000 for n,part in [('Head',h),('Mouth',m)]
                            for a,b in zip(evaluated(n)[0],part[0]))
        for k in pose:
            RIG.pose.bones[k].location=pose[k]
        bpy.context.view_layer.update()
        out['tests'][expressions.PRESETS[preset][0]+str(w)]=dict(
            **measure(h,m,lining(obj('Head')),LIP),strength_mm=values,
            max_formula_error_mm=err,max_vertex_delta_when_cleared_mm=diff)
    # Replay each distinct X rotation from the two face clips, without the other controls.
    angles={0.0}
    for name in ENDS:
        for c in curves(name):
            if c.data_path=='pose.bones["jaw"].rotation_euler' and c.array_index==0:
                angles.update(round(math.degrees(c.evaluate(f)),6) for f in range(1,ENDS[name]+1))
    reset()
    for a in sorted(angles):
        out['jaw_only'].append(isolated_jaw(a))
    for name,end in ENDS.items():
        cloth=collisions(name,{})
        activate(name,{})
        hair=set()
        for f in range(1,end+1):
            SCENE.frame_set(f)
            for _ in hair_v62.hits():
                hair.add(f)
        out['cleared'][name]=dict(garment_frames=len(set(sum(cloth.values(),[]))),hair_frames=len(hair))
        print(name,out['cleared'][name],flush=True)
    record('pose_independence',out)


if __name__=='__main__':
    run()
