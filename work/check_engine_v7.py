"""Check the engine-only update without regenerating the frozen export manifests."""
from pathlib import Path
import json, hashlib, subprocess

root=Path(__file__).resolve().parents[1]
reports=root/'reports/v7'
engine=root/'engine_test'


def read(path):
    return json.loads(path.read_text())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_outline_and_cheek(glb, rgb):
    ref=json.loads(subprocess.check_output(['git','show','bb177b1:engine_test/verification.json'],cwd=root))
    assert rgb==ref['rgb24_sha256']
    subprocess.run(['git','diff','--exit-code','bb177b1','--','engine_test/outline',
                    'reports/v7/style.json','engine_test/godot_open.png'],cwd=root,check=True)
    folder=engine/'outline_v2'
    export=read(folder/'export_check.json')
    audit=read(folder/'audit.json')
    assert glb==export['source_sha256'] and export['original_accessors_equal']
    assert export['copy_sha256']==audit['glb_sha256']==digest(folder/'Reinforce_Eins_TV_outline.glb')
    assert audit['shader_sha256']==digest(engine/'outline.gdshader')==digest(engine/'outline_v2.gdshader')
    assert audit['fixed_rgb']=={'head':True,'coat':True} and audit['open']==1
    spec=read(reports/'style.json')['outline']
    assert len(spec)==103 and spec.keys()==audit['objects'].keys()==export['objects'].keys()
    for name,row in audit['objects'].items():
        source=export['objects'][name]
        assert row['width_m']==spec[name]['thickness_m']
        assert not (row['normal_splits'] or row['uv_splits'] or row['color_splits'])
        assert row['attenuated']==source['below_one']>0
        assert abs(row['red_min']-source['minimum'])<=1/255
    for view in ('head','coat','rear'):
        assert (folder/(view+'_comparison.png')).is_file()
        for row in audit['ink_pixels'][view].values():
            assert 0<row['variable']<row['fixed']
    cheek=read(engine/'cheek/results.json')
    assert cheek['baseline_rgb_equal'] and cheek['directional_lights']==0
    for row in cheek['samples'].values():
        assert row['other']==0 and row['shadow']+row['mid']+row['light']==31103
    samples=cheek['samples']
    assert samples['0.63']['mid']<samples['0.70']['mid']<samples['0.72']['mid']
    assert samples['0.63']['pixel_1160_590']==[255,230,215]


def check():
    # Verify unchanged delivery files and the two 4.5.1 inputs against the release.
    fixed=['Reinforce_Eins_TV.blend','export','reports/v7/lip_profile.csv',
           'engine_test/test.gd','engine_test/results.json','render/v7']
    subprocess.run(['git','diff','--exit-code','09b5d2e','--',*fixed],cwd=root,check=True)
    glb,fbx=[digest(root/f'export/Reinforce_Eins_TV.{i}') for i in ('glb','fbx')]
    csv=digest(reports/'lip_profile.csv')
    old,new=[read(engine/k) for k in ('results.json','results_46.json')]
    assert new['script_sha256']==digest(engine/'test.gd')
    assert new['glb_sha256']==old['glb_sha256']==glb
    assert new['csv_sha256']==old['csv_sha256']==csv
    assert old['samples']==new['samples'] and new['passed']
    u=read(engine/'unity/simulation.json')
    assert u['fbx_sha256']==fbx and u['csv_sha256']==csv
    assert [r['clamped']['percent'] for r in u['tests']]==[0,0,50,100,100]
    assert [r['no_script_clamp']['percent'] for r in u['tests']]==[-25,0,50,100,125]
    for r,s in zip(u['tests'][2:4],new['samples'][1::2]):
        assert s['profile'] and s['open']==r['input']
        assert max(abs(s[k]-r['clamped'][k]) for k in ('visible_mm','gap_mm'))<.001
    style=read(reports/'engine_style.json')
    assert style['glb']['sha256']==glb and style['fbx']['sha256']==fbx
    assert 'KHR_materials_unlit' not in style['glb']['extensions']
    assert set(style['fbx']['materials'])==set(style['ramps'])=={m['name'] for m in style['glb']['materials']}
    assert len(style['ramps'])==23 and 'TV Ink' not in style['ramps']
    assert all(v['softness']==.02 and [s[0] for s in v['stops']]==[0,.36,.72] for v in style['ramps'].values())
    assert (engine/'toon.gdshader').read_text() in (reports/'engine_style.md').read_text()
    sheet=read(engine/'style_samples.json')
    for k in ['blender','godot']:
        shadow=sheet['pixels']['(270, 590)'][k]
        lit=sheet['pixels']['(1160, 590)'][k]
        assert sum(shadow)<sum(lit) and shadow[2]>shadow[1]
    frames=subprocess.check_output(['ffmpeg','-v','error','-i',str(root/'work/backup/v7/detail_%02d.png'),
                                    '-frames:v','30','-pix_fmt','rgb24','-f','rawvideo','-'])
    assert len(frames)==896*720*3*30
    rgb=hashlib.sha256(frames).hexdigest()
    assert rgb==read(reports/'render_regression.json')['after']
    check_outline_and_cheek(glb,rgb)
    data=dict(release='09b5d2e',blend_sha256=digest(root/fixed[0]),frames=30,rgb24_sha256=rgb,
              godot_versions=[r['godot'] for r in (old,new)],samples_equal=True,
              unity='See reports/v7/engine_drive.md for Editor status. This check validates simulation only.',shader_sha256=digest(engine/'toon.gdshader'),
              godot_png_sha256=digest(engine/'godot_open.png'),comparison_png_sha256=digest(engine/'open_comparison.png'))
    (engine/'verification.json').write_text(json.dumps(data,indent=2)+'\n')
    print('Engine receipts and Blender RGB regression verified')


if __name__=='__main__':
    check()
