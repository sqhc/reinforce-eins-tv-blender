"""Build a blind oral pocket in the original head, preserving the seven shape-key owners."""
from pathlib import Path
import math, sys, json, hashlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bmesh
from upgrade_v62 import bpy, ROOT, obj, Vector, RIG, SCENE, BVHTree, expressions
import verify_v62

TEMP=ROOT/'work/backup/v7'
OUT=ROOT/'reports/v7'
SOURCE='3f7b03002bce7ea340227d68edd70a4dd2faf32be757ec23c4948d856ff03cd0'
N=40
CONTROL=('Open upper','Open lower','Smile edge')


def record(name,data):
    OUT.mkdir(exist_ok=True,parents=True)
    (OUT/(name+'.json')).write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')


def save():
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Reinforce_Eins_TV.blend'),compress=True)


def bridge(bm,a,b,material):
    def face(vs):
        f=bm.faces.new(vs)
        f.material_index=material
        f.smooth=True
    if len(a)==len(b):
        for i in range(len(a)):
            face((a[i-1],a[i],b[i],b[i-1]))
        return
    # Close the uneven outer perimeter with a monotonic radial triangulation.
    def angle(v):
        return math.atan2((v.co.z-1.4965)/.014,v.co.x/.021)%math.tau
    a,b=[sorted(vs,key=angle) for vs in (a,b)]
    i=j=0
    while i<len(a) or j<len(b):
        if j==len(b) or (i<len(a) and angle(a[i])<angle(b[j])):
            face((a[i-1],a[i],b[j-1]))
            i+=1
        else:
            face((a[i-1],b[j],b[j-1]))
            j+=1


def pocket():
    o=obj('Head')
    me=o.data
    assert not me.shape_keys and len(me.vertices)==912
    surface=BVHTree.FromPolygons([v.co.copy() for v in me.vertices],[p.vertices[:] for p in me.polygons])
    # Keep the render-only ink in the last slot so exporters can strip it.
    ink=me.materials[-1]
    assert ink.name=='TV Ink'
    me.materials[1]=bpy.data.materials['M_Mouth']
    me.materials.append(bpy.data.materials['M_Lash'])
    me.materials.append(ink)
    o.modifiers['TV Ink'].material_offset=3
    for g in CONTROL:
        o.vertex_groups.new(name=g)
    groups={g.name:g.index for g in o.vertex_groups}
    bm=bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    layer=bm.verts.layers.deform.verify()
    patch={bm.verts[48*r+c] for r in range(3,7) for c in range(33,40)}
    faces=[f for f in bm.faces if set(f.verts)<=patch]
    assert len(faces)==18
    bmesh.ops.delete(bm,geom=faces,context='FACES')
    edge=[v for v in bm.verts if v.is_boundary]
    assert len(edge)==18
    rings={}
    # horizontal radius, vertical radius, depth behind lip, response, material
    for label,rx,rz,depth,response,mat in [
        ('cheek',21,14,0,0,0),('roll',16.8,7.5,-.4,.38,0),
        ('crest',14.1,2.5,-.9,.91,0),('lip',11.35,.98,0,1,0),
        ('inner',11.5,1.35,1.8,1,1),('vault',13.3,4.8,6,.78,1),
        ('throat',11,5.8,13,.4,2),('base',7.5,4.2,18,.14,2)]:
        ring=[]
        for i in range(N):
            a=math.tau*i/N
            c,s=math.cos(a),math.sin(a)
            x=rx*c
            z=1496.5-2.5*c*c*min(1,response*1.5)+rz*s
            y0=surface.ray_cast(Vector((x/1000,-.12,z/1000)),Vector((0,1,0)))[0].y*1000
            y=-66.5+2.7*c*c+depth
            if label in ('cheek','roll','crest'):
                y=y0+depth if label!='crest' else .45*y0+.55*y
            if label in ('throat','base'):
                y=-66.5+depth+1.2*c*c
            v=bm.verts.new(Vector((x,y,z))*.001)
            w=v[layer]
            jaw0=.9*max(0,min(1,(1520-z)/55))
            blend=.82 if label=='roll' else response
            jaw=jaw0*(1-blend)+blend*(.85-.64*max(0,s))
            for g,val in [('jaw',jaw),('head',1-jaw),('outline-group',1-response),
                          (CONTROL[0],response*max(0,s)),(CONTROL[1],response*max(0,-s)),
                          (CONTROL[2],response*abs(c)**1.65)]:
                if val>0:w[groups[g]]=val
            ring.append(v)
        bridge(bm,edge,ring,mat)
        edge=rings[label]=ring
    center=bm.verts.new((0,-.0465,1.4965))
    center[layer][groups['head']]=.55
    center[layer][groups['jaw']]=.45
    for i in range(N):
        f=bm.faces.new((edge[i-1],edge[i],center))
        f.material_index=2
        f.smooth=True
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.verts.index_update()
    indices={k:[v.index for v in ring] for k,ring in rings.items()}
    indices['center']=center.index
    bm.to_mesh(me)
    bm.free()
    me.update()
    record('rings',indices)
    # Local displacements precede armature skinning. The existing key drivers remain untouched.
    for i,(g,amount,key) in enumerate(zip(CONTROL,(.0038,-.0034,.0026),('open','open','smile'))):
        mod=o.modifiers.new(g,'DISPLACE')
        mod.direction='Z'
        mod.mid_level=0
        mod.vertex_group=g
        d=mod.driver_add('strength').driver
        v=d.variables.new()
        v.name='value'
        v.type='SINGLE_PROP'
        t=v.targets[0]
        t.id_type='KEY'
        t.id=obj('Mouth').data.shape_keys
        t.data_path=f'key_blocks["{key}"].value'
        d.expression=f'{amount}*value'
        o.modifiers.move(len(o.modifiers)-1,i)
    expressions.select(0,1)
    print('Head',len(me.vertices),len(me.loop_triangles),'modifiers',list(o.modifiers.keys()))


if __name__=='__main__':
    assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==SOURCE
    verify_v62.contract()
    pocket()
    save()
