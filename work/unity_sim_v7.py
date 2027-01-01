"""Fallback only. Evaluate FBX rest data in Blender with Unity-style percentages."""
from pathlib import Path
import sys,hashlib,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from engine_v7 import (bpy,ROOT,PROFILE,RIG,obj,v6,Vector,measure,lining,preflight,read)
from mathutils.kdtree import KDTree

def simulate():
    preflight()
    v6.hierarchy=v6.parents(RIG.data)
    fbx=ROOT/'export/Reinforce_Eins_TV.fbx'
    imported=v6.roundtrip('fbx')
    assert imported['morphs']['GEO-Mouth']==['smile','open']
    head,mouth=obj('Head'),obj('Mouth')
    # Use imported rest pose. No animation, jaw delta zero. Bone skin matrices are identity.
    hp,mp=[[o.matrix_world @ v.co for v in o.data.vertices] for o in (head,mouth)]
    hf,mf=[[t.vertices[:] for t in o.data.loop_triangles] for o in (head,mouth)]
    block=mouth.data.shape_keys.key_blocks['open']
    morph=[mouth.matrix_world.to_3x3() @ (a.co-b.co) for a,b in zip(block.data,block.relative_key.data)]
    rows=[list(map(float,line.split(','))) for line in PROFILE.read_text().splitlines()[1:]]
    kd=KDTree(len(rows))
    for i,(x,y,z,_) in enumerate(rows):
        kd.insert(Vector((x,-z,y)),i)
    kd.balance()
    mapped=set()
    lip=[]
    for p in hp:
        near=kd.find_range(p,.00001)
        assert len(near)<=1
        if near:mapped.add(near[0][1])
        lip.append(Vector((0,0,rows[near[0][1]][3] if near else 0)))
    assert len(mapped)==len(rows)==266
    centers=[next(i for i,p in enumerate(hp) if (p-Vector((0,-.0665,z))).length < .00001)
             for z in (1.49748,1.49552)]
    def sample(percent,profile):
        # Emulate legacyClampBlendShapeWeights=false: no implicit engine saturation.
        factor=percent/100
        m=[p+d*factor for p,d in zip(mp,morph)]
        h=[p+d*factor for p,d in zip(hp,lip)] if profile else hp
        return dict(percent=percent,profile=profile,**measure((h,hf),(m,mf),lining(head),centers))
    result=dict(mode='Blender simulation only, NOT measured in Unity',version=bpy.app.version_string,
                fbx_sha256=hashlib.sha256(fbx.read_bytes()).hexdigest(),
                csv_sha256=hashlib.sha256(PROFILE.read_bytes()).hexdigest(),mapped=len(mapped),tests=[])
    for w in (-.25,0,.5,1,1.25):
        raw=w*100
        pct=max(0,min(100,raw))
        row=dict(input=w,no_script_clamp=sample(raw,True),clamped=sample(pct,True))
        if w in (.5,1):
            row['morph_only']=sample(pct,False)
            row['wrong_units']=sample(w,True)
            ref=read('engine_drive')['blender'][int(w*4)]
            for k in ('gap_mm','visible_mm'):
                delta=row['clamped'][k]-ref[k]
                row['clamped'][k+'_error']=delta
                assert abs(delta)<.5
        result['tests'].append(row)
    (ROOT/'engine_test/unity/simulation.json').write_text(json.dumps(result,indent=2)+'\n')

if __name__=='__main__':
    simulate()
