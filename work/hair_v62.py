"""Check all seven rear locks against garment panels, shoulders and every wing mesh."""
from pathlib import Path
import sys,math
sys.path.insert(0,str(Path(__file__).resolve().parent))
from upgrade_v62 import (bpy, SCENE, RIG, ENDS, BACK, GARMENTS, obj, tree, defaults, activate,
                         write, read, save, curves, shift, SWAY)

GROUPS={'coat':GARMENTS[1:], 'shoulder':['Dress_Shoulder_L','Dress_Shoulder_R'],
        'wing':sorted(o.name[4:] for o in SCENE.objects if o.name.startswith('GEO-Wing_'))}
assert len(GROUPS['wing'])==74


def hits():
    locks={n:tree(n) for n in BACK}
    for group,names in GROUPS.items():
        for name in names:
            target=tree(name)
            for lock,b in locks.items():
                if b.overlap(target):
                    yield group,lock+'/'+name


def scan(label,output=write):
    pose=defaults()
    data={}
    for act,end in ENDS.items():
        activate(act,pose)
        stats={g:{} for g in GROUPS}
        for f in range(1,end+1):
            SCENE.frame_set(f)
            for g,k in hits():
                stats[g].setdefault(k,[]).append(f)
        data[act]=stats
        print(act,{g:(len(set(sum(p.values(),[]))),len(p)) for g,p in stats.items()},flush=True)
    output(label,data)
    return data


HAIR='hair_back_01'
BIAS={'WingFlap':(1.5,5), SWAY:(5,0)}


def correct():
    from upgrade_v62 import local
    assert all(not any(f.data_path==f'pose.bones["{HAIR}"].location' for f in curves(n)) for n in ENDS)
    RIG.pose.bones[HAIR].location = local(HAIR,(0,130,0))
    for n in BACK:
        o=obj(n)
        for row,weight in [(1,.72 if n in (BACK[0],BACK[6]) else .45),(2,.98 if n in (BACK[0],BACK[6]) else .90),(3,1.)]:
            for group,val in [('head',1-weight),(HAIR,weight)]:
                o.vertex_groups[group].add(list(range(10*row,10*(row+1))),val,'REPLACE')
    for name,angles in BIAS.items():
        for fc in curves(name):
            if fc.data_path==f'pose.bones["{HAIR}"].rotation_euler' and fc.array_index<2 and angles[fc.array_index]:
                shift(fc,math.radians(angles[fc.array_index]))
    SCENE.frame_set(1)


if __name__=='__main__':
    if sys.argv[-1]=='correct':
        correct()
        save('v62')
        data=scan('hair_post')
        assert not any(p for d in data.values() for p in d.values())
    else:
        scan(sys.argv[-1])
