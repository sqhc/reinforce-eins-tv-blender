"""Check release measurements against the actual exports and decoded baseline frames."""
import hashlib,json,subprocess
from pathlib import Path

root=Path(__file__).resolve().parents[1]
temp=root/'work/backup/v7'
out=root/'reports/v7'


def read(name):
    return json.loads((out/(name+'.json')).read_text())


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def rgb(key):
    seq=[temp/f'{key}_{i:02d}.png' for i in range(30)]
    assert all(p.exists() for p in seq)
    cmd=['ffmpeg','-v','error','-i',str(temp/f'{key}_%02d.png'),'-frames:v','30',
         '-pix_fmt','rgb24','-f','rawvideo','-']
    data=subprocess.check_output(cmd)
    length=896*720*3
    assert len(data)==30*length
    return data


def check():
    digest=sha(root/'Reinforce_Eins_TV.blend')
    assert all(read(k)['sha256']==digest for k in ['pose_independence','dynamic','scene'])
    assert not any(v[k] for v in read('dynamic')['actions'].values()
                   for k in ('head','garment','hair','entire_head_mouth'))
    assert all(r['before']==r['after'] and not r.get('head_mouth') for r in read('geometry_check').values())
    pose=read('pose_independence')
    assert not any(v[k] for v in pose['jaw_only'] for k in ('self_hits','mouth_pairs','miss_or_beyond'))
    assert all(max(v['max_vertex_delta_when_cleared_mm'].values())==0 and v['max_formula_error_mm']<.001
               for v in pose['tests'].values())
    assert not any(pose['cross_max_mm']['restored'].values())
    godot=json.loads((root/'engine_test/results.json').read_text())
    assert godot['passed'] and godot['profile_rows']==266
    assert godot['csv_sha256']==sha(out/'lip_profile.csv')
    for ext in ('glb','fbx'):
        assert read('engine_drive')[ext]['sha256']==sha(root/f'export/Reinforce_Eins_TV.{ext}')
    assert godot['glb_sha256']==read('engine_drive')['glb']['sha256']
    assert [v['open'] for v in godot['samples'] if v['profile']]==[.5,1]
    for v in godot['samples']:
        if v['profile']:
            ref=pose['tests']['Open0.5' if v['open']==.5 else 'Open1']
            assert all(abs(v[k]-ref[k])<.5 for k in ('gap_mm','visible_mm'))
            assert v['interior_rays']==ref['rays']
    saved,current=rgb('detail'),rgb('regression')
    size=896*720*3
    diff=[i+1 for i in range(30) if saved[i*size:(i+1)*size]!=current[i*size:(i+1)*size]]
    result=dict(frames=30,format='RGB24 896x720',different_frames=diff,
                before=hashlib.sha256(saved).hexdigest(),after=hashlib.sha256(current).hexdigest())
    (out/'render_regression.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result)


if __name__=='__main__':
    check()
