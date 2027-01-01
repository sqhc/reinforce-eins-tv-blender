"""Same DSH thresholds, v6.2 collision pairs and export assertions, with local head counts."""
from pathlib import Path
import sys,math,json,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
import verify_v62 as v62
from upgrade_v62 import (bpy, RIG, SCENE, BASE, ENDS, defaults, activate, collisions, evaluated, tree,
                         snapshot,digest,expressions,obj,Vector)
from mouth_v7 import OUT,ROOT,SOURCE,CONTROL,N,record
from lashes_v62 import audit
import hair_v62

TRIS=67538
JAW_ACTION='0e6b2543b6393be567dc84e4c0cd2c8876713263900ec0697af0e7708533c2fa'


def read(key):
    return json.loads((OUT/(key+'.json')).read_text())


def sha():
    return hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()


def protected():
    meshes=sorted([o for o in SCENE.objects if o.type=='MESH' and o!=obj('Head')],key=lambda o:o.name)
    geometry=digest([(o.name,[tuple(v.co) for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons],
                     [[(o.vertex_groups[g.group].name,g.weight) for g in v.groups] for v in o.data.vertices])
                     for o in meshes])
    lashes={}
    for s in 'LR':
        ds=obj('Lash_Up_'+s).animation_data.drivers
        lashes[s]=[(d.data_path,d.driver.expression,d.driver.variables[0].targets[0].id.name,
                    d.driver.variables[0].targets[0].data_path) for d in ds]
    return dict(geometry=geometry,lashes=lashes,pose={b:list(p) for b,p in defaults().items()},
                drivers=digest([(k.name,sorted((f.data_path,f.driver.type,f.driver.expression,
                        [(v.name,v.type,v.targets[0].id.name,v.targets[0].data_path)
                         for v in f.driver.variables]) for f in k.animation_data.drivers))
                        for k in sorted(bpy.data.shape_keys,key=lambda k:k.name)]))


def contract():
    assert json.loads(json.dumps(protected()))==read('protected')
    data=snapshot()
    expected=v62.read('expected')['scene']
    # The historic construction pass still has the source clip. Only the pinned
    # jaw correction is accepted as the alternative. All other digests stay fixed.
    if data['actions']['FaceDemoV5']==JAW_ACTION:
        expected['actions']['FaceDemoV5']=JAW_ACTION
    for key in ('objects','meshes','bones','hierarchy','actions','morphs','shapes'):
        assert data[key]==expected[key],key
    assert sum(len(o.data.vertices) for o in SCENE.objects if o.type=='MESH')==34071
    assert json.loads(json.dumps(v62.prior.render_contract()))==BASE['style']
    assert all(obj('Head').modifiers[k].type=='DISPLACE' for k in CONTROL)
    return data


def preflight():
    data=read('scene')
    assert contract()==data['snapshot'] and data['sha256']==sha()
    assert not any(data['clothing'].values())
    assert not any(p for act in read('hair').values() for p in act.values())
    assert len(read('expressions'))==9 and all(not v['failed'] and v['zero_triangles']==0 for v in read('expressions').values())


def rays(angle=0):
    # Distinguish the exterior seam from an actual view into the pocket.
    head,mouth=tree('Head'),tree('Mouth')
    me=obj('Head').evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    interior=[t.material_index in (1,2) for t in me.loop_triangles]
    count=0
    center=0
    a=math.radians(angle)
    direction=Vector((-math.sin(a),math.cos(a),0))
    for x in range(-80,81):
        for z in range(-38,25):
            p=Vector((x*.00025,-.0665,1.4965+z*.00025))-.15*direction
            _,_,face,h=head.ray_cast(p,direction)
            m=mouth.ray_cast(p,direction)[3]
            if h is not None and interior[face] and (m is None or m>h):
                count+=1
                center+=int(x==0)
    return dict(visible_interior_rays=count,projected_center_mm=center*.25)


def mouth():
    ids=read('rings')
    poses={}
    expressions.select(0,1)
    original={n:evaluated(n)[0] for n in ('Head','Mouth')}
    for i,(name,_) in enumerate(expressions.PRESETS):
        expressions.select(i,1)
        p,ts=evaluated('Head')
        top,bottom=[p[ids['lip'][k]] for k in (N//4,3*N//4)]
        center=(top+bottom)*.5
        stats=dict(gap_mm=(top.z-bottom.z)*1000,depth_mm=(p[ids['center']].y-center.y)*1000,
                   max_head_mm=max((a-b).length*1000 for a,b in zip(p,original['Head'])),
                   max_mouth_mm=max((a-b).length*1000 for a,b in zip(evaluated('Mouth')[0],original['Mouth'])),**rays())
        if name in ('Neutral','Smile','Open'):
            stats['oblique_rays']=[rays(a)['visible_interior_rays'] for a in (-30,30)]
        poses[name]=stats
        if name in ('Neutral','Open','Smile'):print(name,stats,flush=True)
    assert poses['Neutral']['visible_interior_rays']==0 and poses['Open']['projected_center_mm']>4
    assert not any(poses['Neutral']['oblique_rays'])
    assert abs(poses['Open']['max_mouth_mm']-3.4)<.01
    expressions.select(0,1)
    return poses


def validate():
    result=dict(sha256=sha(),snapshot=contract(),clothing={},jaw={})
    audit(TRIS,record)
    pose=defaults()
    result['mouth']=mouth()
    for name in ENDS:
        result['clothing'][name]=collisions(name,pose)
        assert not result['clothing'][name]
        if name in ('FaceDemo','FaceDemoV5'):
            for i in (0,4,5,7):
                expressions.select(i,1)
                bad=[]
                for frame in range(1,ENDS[name]+1):
                    SCENE.frame_set(frame)
                    pts,tris=evaluated('Head')
                    b=tree('Head')
                    if any(a<c and set(tris[a]).isdisjoint(tris[c]) for a,c in b.overlap(b)):
                        bad.append(frame)
                print(name,i,bad,flush=True)
                assert not bad
                result['jaw'][name+'/'+expressions.PRESETS[i][0]]=dict(frames=ENDS[name],hits=bad)
    expressions.select(0,1)
    data=hair_v62.scan('hair',record)
    assert not any(p for d in data.values() for p in d.values())
    record('scene',result)


if __name__=='__main__':
    mode=sys.argv[-1]
    if mode=='reference':
        assert sha()==SOURCE
        v62.contract()
        record('protected',protected())
    elif mode=='validate':
        validate()
    elif mode in ('glb','fbx'):
        v62.imported(mode,TRIS,record)
