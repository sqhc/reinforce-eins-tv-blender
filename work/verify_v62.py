"""Verify the scoped v6.2 delta and rescan geometry after both independent imports."""
import sys,json,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import verify_v6 as v6
import verify_v61 as prior
import upgrade_v62 as u
import hair_v62 as hair
from upgrade_v62 import (write,read,bpy,ROOT,BASE,ENDS,SCENE,RIG,snapshot,digest,defaults,curves,
                         obj,contacts,collisions,activate,Vector,Matrix)


def signatures():
    data=snapshot()
    for key in ('objects','meshes','bones','hierarchy','topology','morphs','shapes'):
        assert data[key]==BASE['scene'][key],key
    meshes=sorted((o for o in SCENE.objects if o.type=='MESH'),key=lambda o:o.name)
    assert sum(len(o.data.vertices) for o in meshes)==33760
    assert digest([(o.name,[tuple(v.co) for v in o.data.vertices]) for o in meshes])==BASE['coords']
    drivers=[(k.name,sorted((f.data_path,f.driver.type,f.driver.expression,
                           [(v.name,v.type,v.targets[0].id.name,v.targets[0].data_path)
                            for v in f.driver.variables]) for f in k.animation_data.drivers))
             for k in sorted(bpy.data.shape_keys,key=lambda k:k.name)]
    assert digest(drivers)==BASE['drivers']
    assert json.loads(json.dumps(prior.render_contract()))==BASE['style']
    return dict(scene=data,pose={n:list(p) for n,p in defaults().items()})


def reference():
    assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==u.V61
    assert signatures()['scene']==BASE['scene']
    u.static_pose()
    for name in ENDS:
        u.tailor(name)
    hair.correct()
    write('expected',signatures())


def contract():
    assert signatures()==read('expected')
    for s in 'LR':
        ds=obj('Lash_Up_'+s).animation_data.drivers
        assert {f.data_path for f in ds}=={'hide_viewport','hide_render'}
        for fc in ds:
            assert fc.driver.expression=='blink >= 0.45' and fc.driver.is_simple_expression
            t=fc.driver.variables[0].targets[0]
            assert t.id==obj('BlinkLid_'+s).data.shape_keys and t.data_path=='key_blocks["blink"].value'


def validate():
    contract()
    pose=defaults()
    data=dict(sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),
              style=prior.render_contract(),clothing={},cleared_pose={},samples={})
    for name,end in ENDS.items():
        data['clothing'][name]=collisions(name,pose)
        assert not data['clothing'][name]
        data['cleared_pose'][name]={k:len(v) for k,v in collisions(name,{}).items()}
        activate(name,pose)
        data['samples'][name]=[]
        for f in range(1,end+1):
            SCENE.frame_set(f)
            data['samples'][name].append([round(sum(p[i] for p in u.evaluated(n)[0])/len(obj(n).data.vertices),6)
                                          for n,i in [('Coat_Side_R',0),('Hair_Back_0',1)]])
        print(name,'cleared',data['cleared_pose'][name],flush=True)
    assert not any(p for groups in hair.scan('hair_post').values() for p in groups.values())
    write('scene',data)


def imported(ext, triangles=66916, output=write):
    v6.hierarchy=v6.parents(RIG.data)
    r=v6.roundtrip(ext)
    assert (r['meshes'],r['bones'],r['actions'],r['morph_objects'])==(175,89,5,7)
    assert r['hierarchy_matches'] and r['morphs']==BASE['scene']['morphs']
    assert r['textures']==['M_Bolero','M_ClosedLash','M_Mantle','M_Peplum']
    r['triangles']=sum(len(o.data.loop_triangles) for o in bpy.data.objects if o.type=='MESH')
    assert r['triangles']==triangles
    rig,=[o for o in bpy.data.objects if o.type=='ARMATURE']
    scene=bpy.context.scene
    anim=rig.animation_data
    for tr in anim.nla_tracks:
        tr.mute=True
    acts={a.name.split('|')[-1]:a for a in bpy.data.actions}
    assert set(acts)==set(ENDS)
    r['scan']={}
    for name,end in ENDS.items():
        anim.action=None
        for pb in rig.pose.bones:
            pb.matrix_basis=Matrix.Identity(4)
        anim.action=act=acts[name]
        first,last=map(round,act.frame_range)
        assert last-first+1==end,(name,first,last)
        issues={}
        for f in range(first,last+1):
            scene.frame_set(f)
            for pair in list(contacts())+[k for g,k in hair.hits()]:
                issues.setdefault(pair,[]).append(f-first+1)
        r['scan'][name]=dict(first=first,last=last,frames=end,hits=issues)
        print(ext,name,first,last,'pairs',len(issues),list(issues)[:3],flush=True)
    output(ext,r)
    assert not any(row['hits'] for row in r['scan'].values())


if __name__=='__main__':
    arg=sys.argv[-1]
    if arg in ('glb','fbx'):
        imported(arg)
    elif arg=='reference':
        reference()
    elif arg=='validate':
        validate()
