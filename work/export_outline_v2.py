"""Export a disposable, baked, vertex-coloured GLB. Never write the delivery directory."""
from pathlib import Path
import hashlib, json, struct, sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import export_v6 as ex
from verify_v7 import read

OUT=ex.ROOT/'engine_test/outline_v2'
COLOR='InkWeight'


def unpack(path):
    raw=path.read_bytes()
    size=struct.unpack_from('<I',raw,12)[0]
    doc=json.loads(raw[20:20+size])
    blob=raw[28+size:]
    def acc(i):
        a=doc['accessors'][i]
        if 'sparse' in a:
            assert 'bufferView' not in a
            sparse=a['sparse']
            def part(name):
                entry=sparse[name]
                view=doc['bufferViews'][entry['bufferView']]
                offset=view.get('byteOffset',0)
                assert entry.get('byteOffset',0)==0
                return entry.get('componentType'),blob[offset:offset+view['byteLength']]
            return a['count'],a['type'],a['componentType'],sparse['count'],part('indices'),part('values')
        view=doc['bufferViews'][a['bufferView']]
        first=view.get('byteOffset',0)+a.get('byteOffset',0)
        assert 'byteStride' not in view and 'sparse' not in a
        return blob[first:first+view['byteLength']]
    return doc,acc


def verify(source,target,profile):
    a,old=unpack(source)
    b,new=unpack(target)
    assert a['nodes']==b['nodes'] and a['materials']==b['materials']
    assert len(b['animations'])==5 and len(b['skins'][0]['joints'])==89
    for x,y in zip(a['skins'],b['skins'],strict=True):
        assert x['joints']==y['joints'] and old(x['inverseBindMatrices'])==new(y['inverseBindMatrices'])
    for x,y in zip(a['animations'],b['animations'],strict=True):
        assert x['name']==y['name'] and x['channels']==y['channels']
        for j,k in zip(x['samplers'],y['samplers'],strict=True):
            assert j.get('interpolation')==k.get('interpolation')
            assert all(old(j[f])==new(k[f]) for f in ('input','output'))
    names={n['mesh']:n['name'] for n in b['nodes'] if 'mesh' in n}
    covered={}
    morphs=0
    for i,(x,y) in enumerate(zip(a['meshes'],b['meshes'],strict=True)):
        name=names[i]
        assert x.get('extras')==y.get('extras')
        morphs+=bool(y.get('extras',{}).get('targetNames'))
        for p,q in zip(x['primitives'],y['primitives'],strict=True):
            assert p['material']==q['material'] and old(p['indices'])==new(q['indices'])
            for k,v in p['attributes'].items():
                assert old(v)==new(q['attributes'][k]),(name,k)
            for j,k in zip(p.get('targets',[]),q.get('targets',[]),strict=True):
                assert j.keys()==k.keys() and all(old(j[f])==new(k[f]) for f in j)
            channel=q['attributes'].get('COLOR_0')
            if name not in profile:
                assert channel is None
                continue
            info=b['accessors'][channel]
            assert info['type']=='VEC4' and info['count']==b['accessors'][q['attributes']['POSITION']]['count']
            fmt,unit={5121:('B',255),5123:('H',65535),5126:('f',1)}[info['componentType']]
            values=list(struct.iter_unpack('<4'+fmt,new(channel)))
            assert len(values)==info['count'] and all(g==bl==alpha==unit for _,g,bl,alpha in values)
            reds=[v[0]/unit for v in values]
            positions=list(struct.iter_unpack('<3f',new(q['attributes']['POSITION'])))
            errors=[abs(r-profile[name][tuple(round(z,6) for z in (x,-front,up))])
                    for r,(x,up,front) in zip(reds,positions,strict=True)]
            assert max(errors)<.004
            row=covered.setdefault(name,dict(points=0,minimum=1.,maximum=0.,zero=0,below_one=0,max_error=0.))
            row.update(points=row['points']+len(reds),minimum=min(row['minimum'],min(reds)),
                       maximum=max(row['maximum'],max(reds)),zero=row['zero']+reds.count(0),
                       below_one=row['below_one']+sum(r<1 for r in reds),max_error=max(row['max_error'],max(errors)))
    assert len(names)==175 and len(covered)==103 and morphs==7
    return dict(source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                copy_sha256=hashlib.sha256(target.read_bytes()).hexdigest(),
                meshes=len(names),morphs=morphs,bones=89,actions=5,original_accessors_equal=True,objects=covered)


def main():
    assert '--v7' in sys.argv
    OUT.mkdir(exist_ok=True)
    ex.base=ex.ROOT/'work/backup/v7/outline_v2'
    ex.base.mkdir(parents=True,exist_ok=True)
    metrics=ex.prepare_scene()
    spec=read('style')['outline']
    meshes=[o for o in ex.scene.objects if o.type=='MESH']
    profile={}
    for o in meshes:
        if o.name not in spec:
            continue
        group=o.vertex_groups['outline-group']
        mod=o.modifiers['TV Ink']
        assert abs(mod.thickness_vertex_group-.35)<.00001
        assert round(abs(mod.thickness),6)==spec[o.name]['thickness_m']
        attr=o.data.color_attributes.new(name=COLOR,type='FLOAT_COLOR',domain='POINT')
        points=profile[o.name]={}
        for v in o.data.vertices:
            w=next((g.weight for g in v.groups if g.group==group.index),0.0)
            assert 0<=w<=1
            attr.data[v.index].color=(w,1,1,1)
            pos=tuple(round(z,6) for z in (o.matrix_world @ v.co))
            assert pos not in points or abs(w-points[pos])<.0001
            points[pos]=w
    ex.bpy.ops.object.select_all(action='DESELECT')
    for o in meshes+[ex.rig]:
        o.select_set(True)
    ex.bpy.context.view_layer.objects.active=ex.rig
    target=ex.base/'Reinforce_Eins_TV_outline.glb'
    result=ex.bpy.ops.export_scene.gltf(filepath=str(target),use_selection=True,
        export_format='GLB',export_animations=True,export_animation_mode='ACTIONS',export_skins=True,
        export_apply=False,export_morph=True,export_force_sampling=True,
        export_vertex_color='NAME',export_vertex_color_name=COLOR,export_all_vertex_colors=False)
    assert 'FINISHED' in result
    audit=verify(ex.ROOT/'export/Reinforce_Eins_TV.glb',target,profile)
    audit['bake']=metrics
    (OUT/target.name).write_bytes(target.read_bytes())
    (OUT/'export_check.json').write_text(json.dumps(audit,indent=2)+'\n')
    print('COLOR_0:',len(profile),'meshes')


if __name__=='__main__':
    main()
