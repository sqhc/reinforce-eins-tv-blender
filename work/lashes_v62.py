"""Switch only the two independent lashes when the existing blink covers the iris."""
import sys,os,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from upgrade_v62 import bpy, obj, SCENE, Vector, TEMP, save, expressions, write, ROOT
from verify_v6 import test_presets


def install():
    for s in 'LR':
        lash=obj('Lash_Up_'+s)
        assert not lash.animation_data
        for prop in ('hide_render','hide_viewport'):
            d=lash.driver_add(prop).driver
            v=d.variables.new()
            v.name='blink'
            v.type='SINGLE_PROP'
            v.targets[0].id_type='KEY'
            v.targets[0].id=obj('BlinkLid_'+s).data.shape_keys
            v.targets[0].data_path='key_blocks["blink"].value'
            d.expression='blink >= 0.45'
    expressions.select(0,1)
    save('lashes')


def audit(triangles=66916, output=write):
    plugin=Path(os.environ.get('DSH_BLENDER_PLUGIN',Path.home()/'.dsh/profiles/desktop/node_modules/dsh-blender-plugin'))
    sys.path.insert(0,str(plugin/'runtime/py/core'))
    import offline_bootstrap
    offline_bootstrap.boot(['audit'])
    from audit_impl import mesh
    test_presets()
    results={}
    for i,(name,_) in list(enumerate(expressions.PRESETS))+[(1,('Half',{}))]:
        expressions.select(i,.5 if name=='Half' else 1.)
        expected=i==1
        for s in 'LR':
            lash=obj('Lash_Up_'+s)
            assert lash.hide_render==lash.hide_viewport==expected, (name,lash.hide_render,lash.hide_viewport)
        dg=bpy.context.evaluated_depsgraph_get()
        totals=mesh._mesh_totals()
        bad=[]
        zero=0
        for o in SCENE.objects:
            if o.type!='MESH':
                continue
            ob=o.evaluated_get(dg)
            info=mesh._mesh_object_info(ob,1e-9,True,20,1e-6,False,0,None)
            mesh._mesh_totals_add(totals,info)
            if info['state']!='pass':
                bad.append(o.name)
            zero+=sum(t.area<=1e-14 for t in ob.data.loop_triangles)
        results[name]=dict(totals=totals,failed=bad,zero_triangles=zero,hide_upper_lashes=expected)
        print(name,totals['objects'],totals['tris'],bad,zero,flush=True)
        assert totals['objects']==175 and totals['tris']==triangles and not bad and not zero,totals
    expressions.select(0,1)
    output('expressions',results)


def preview():
    cam=SCENE.camera=bpy.data.objects['CAM_FaceV5']
    cam.data.lens=81
    expressions.select(1,.5)
    for a in (0,30,-30):
        r=math.radians(a)
        cam.location=(.71*math.sin(r),-.05-.71*math.cos(r),1.55)
        cam.rotation_euler=(Vector((0,-.05,1.55))-cam.location).to_track_quat('-Z','Y').to_euler()
        SCENE.render.resolution_x,SCENE.render.resolution_y=1120,840
        SCENE.render.filepath=str(ROOT/'render/v62'/f'half_{a}.png')
        bpy.ops.render.render(write_still=True)
    expressions.select(0,1)


if __name__=='__main__':
    if '--install' in sys.argv:
        install()
    audit()
    preview()
