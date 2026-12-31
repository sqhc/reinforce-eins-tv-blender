"""Independent reference from the pinned v6 input, plus saved-file and import checks."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import verify_v6 as v6
import upgrade_v61 as u
import style_v61 as style
from upgrade_v61 import bpy, digest, json, OUT, ROOT, RIG, SCENE, ORIGINAL, report


def read(name):
    return json.loads((OUT/(name+'.json')).read_text())


def signatures():
    meshes = sorted((o for o in bpy.data.objects if o.type=='MESH'),key=lambda o:o.name)
    assert style.GROUP not in RIG.data.bones
    skin = digest([(o.name,[[(o.vertex_groups[g.group].name,g.weight) for g in v.groups
                             if o.vertex_groups[g.group].name != style.GROUP] for v in o.data.vertices])
                   for o in meshes])
    assert skin == ORIGINAL['skin']
    drivers = [(k.name,sorted((f.data_path,f.driver.type,f.driver.expression,
                              [(v.name,v.type,v.targets[0].id.name,v.targets[0].data_path)
                               for v in f.driver.variables]) for f in k.animation_data.drivers))
               for k in sorted(bpy.data.shape_keys,key=lambda k:k.name)]
    for a in bpy.data.actions:
        curves = a.layers[0].strips[0].channelbags[0].fcurves
        original = [(f.data_path,f.array_index,[tuple(p.co) for p in f.keyframe_points])
                    for f in curves if f.data_path != u.PATH]
        assert digest(original) == ORIGINAL['actions'][a.name]
    data = v6.snapshot()
    for key in ('objects','meshes','bones','hierarchy','topology','morphs'):
        assert data[key] == ORIGINAL[key]
    return dict(scene=data, vertices=sum(len(o.data.vertices) for o in meshes),
                coords=digest([(o.name,[tuple(v.co) for v in o.data.vertices]) for o in meshes]),
                drivers=digest(drivers), skin_excluding_outline=skin)


def reference():
    u.source()
    drivers = signatures()['drivers']
    u.hair()
    u.add_curves(u.curve_plan(read('before')))
    u.blink()
    style.outlines()
    data = signatures()
    assert data['drivers'] == drivers
    report('expected',data)


def contract():
    actual = signatures()
    expected = read('expected')
    assert actual == expected, [(k,actual[k]) for k in actual if actual[k]!=expected[k]]
    for name,keys in u.curve_plan(read('before')).items():
        curves = bpy.data.actions[name].layers[0].strips[0].channelbags[0].fcurves
        for axis in range(3):
            fc, = [f for f in curves if f.data_path==u.PATH and f.array_index==axis]
            assert all(p.interpolation=='LINEAR' for p in fc.keyframe_points)
            assert [(p.co.x,p.co.y) for p in fc.keyframe_points]==[(f,v[axis]) for f,v in keys.items()]
    return actual


def render_contract():
    ramps,lines = {},{}
    for m in bpy.data.materials:
        if m.node_tree:
            for node in m.node_tree.nodes:
                if node.type=='VALTORGB':
                    r = node.color_ramp
                    assert r.interpolation=='CONSTANT' and len(r.elements)==3
                    color = tuple(round(c,4) for c in r.elements[0].color[:3])
                    assert color[2]>max(color[:2])
                    ramps[m.name] = color
    assert len(ramps)==23
    for o in SCENE.objects:
        if style.category(o):
            mod = o.modifiers[style.INK]
            assert mod.type=='SOLIDIFY' and mod.show_render and not mod.show_viewport
            assert tuple(o.scale)==(1,1,1) and .002 <= abs(mod.thickness) <= .006
            assert mod.vertex_group==style.GROUP and mod.thickness_vertex_group>0
            lines[o.name] = round(mod.thickness,6)
    lamps = [(o.name,o.data.type) for o in SCENE.objects if o.type=='LIGHT' and o.data.energy and not o.hide_render]
    assert lamps==[('LGT_Key','SUN')]
    assert SCENE.view_settings.view_transform=='Standard' and SCENE.render.filter_size==2
    assert SCENE.render.engine=='BLENDER_EEVEE'
    return dict(shadows_linear_rgb=ramps,solidify_m=lines,lights=lamps,filter_px=SCENE.render.filter_size,
                samples=SCENE.eevee.taa_render_samples,view=SCENE.view_settings.view_transform)


def validate():
    data = contract()
    data['style'] = render_contract()
    data['presets'] = v6.test_presets()
    assert data['presets']==json.loads((ROOT/'reports/verify_v6.json').read_text())['presets']
    assert u.check_hair()==read('hair')
    assert u.deformation()==read('blink')
    assert u.scan()==read('after')
    assert not any(p[k] for p in read('after').values() for k in u.TARGETS)
    report('scene',data)


def imports():
    v6.hierarchy = v6.parents(RIG.data)
    data = {}
    for ext in ('glb','fbx'):
        r = data[ext] = v6.roundtrip(ext)
        print(ext,{k:r[k] for k in ('meshes','bones','actions','morph_objects','hierarchy_matches')},flush=True)
        assert (r['meshes'],r['bones'],r['actions'],r['morph_objects']) == (175,89,5,7)
        assert {n.split('|')[-1] for n in r['names']}==v6.ACTIONS
        assert r['hierarchy_matches'] and r['morphs']==ORIGINAL['morphs']
        assert r['textures']==['M_Bolero','M_ClosedLash','M_Mantle','M_Peplum']
        r['triangles'] = sum(len(o.data.loop_triangles) for o in bpy.data.objects if o.type=='MESH')
        assert r['triangles']==66916,r['triangles']
    report('imports',data)


if __name__=='__main__':
    {'reference':reference,'validate':validate,'imports':imports}[sys.argv[-1]]()
