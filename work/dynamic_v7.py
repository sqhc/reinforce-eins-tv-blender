"""Direct triangle tests on the v7 patch, preserving all raw contacts, including the mouth stroke."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from upgrade_v62 import (bpy, SCENE, RIG, ENDS, defaults, activate, collisions, evaluated, tree,
                         expressions, obj, BACK, GARMENTS)
from research_v6 import LIMBS
import hair_v62
from verify_v7 import preflight, read, sha
from mouth_v7 import SOURCE, record, OUT
from engine_v7 import bvh, lining


def ranges(frames):
    out = []
    for f in sorted(set(frames)):
        if not out or f > out[-1][1]+1:
            out.append([f,f])
        else:
            out[-1][1] = f
    return out


def compress(hits):
    return {key:dict(count=len(set(fs)),ranges=ranges(fs)) for key,fs in sorted(hits.items())}


def legacy():
    assert sha() == SOURCE
    pose = defaults()
    results = {}
    for name,end in ENDS.items():
        activate(name,pose)
        frames = []
        for f in range(1,end+1):
            SCENE.frame_set(f)
            if tree('Head').overlap(tree('Mouth')):
                frames.append(f)
        results[name] = dict(frames=end,hits=ranges(frames),count=len(frames))
    record('legacy_mouth',dict(sha256=sha(),actions=results))


def segment(bv,a,b):
    d = b-a
    hit = bv.ray_cast(a,d.normalized(),d.length)[0] is not None
    return hit, min(bv.find_nearest(a+d*(i/64))[3] for i in range(65))*1000


def scan():
    preflight()
    pose = defaults()
    rings = read('rings')
    patch = {rings['center']}
    for key,ids in rings.items():
        if key != 'center':
            patch.update(ids)
    assert len(patch) == 321
    others = sorted(o.name for o in SCENE.objects if o.type=='MESH' and o != obj('Head'))
    assert len(others) == 174 and all(n.startswith('GEO-') for n in others)
    results = dict(sha256=sha(),patch_vertices=len(patch),against=others,
                   hyoid_candidates=[b.name for b in RIG.data.bones if 'hyo' in b.name.lower() or '舌' in b.name],
                   garment_parts=GARMENTS,limbs=LIMBS,hair=BACK,targets=hair_v62.GROUPS,actions={})
    for name,end in ENDS.items():
        cloth = collisions(name,pose)
        activate(name,pose)
        contacts, hair, mouth_all = {}, {}, []
        details = {}
        clear = {}
        for f in range(1,end+1):
            SCENE.frame_set(f)
            for group,pair in hair_v62.hits():
                hair.setdefault(group+'/'+pair,[]).append(f)
            assert abs(obj('Mouth').data.shape_keys.key_blocks['open'].value)<1e-6
            pts,tris = evaluated('Head')
            full = bvh(pts,tris)
            inside = lining(obj('Head'))
            indices = [i for i,t in enumerate(tris) if not patch.isdisjoint(t)]
            results['patch_triangles'] = len(indices)
            pocket = bvh(pts,[tris[i] for i in indices])
            # Include jaw-weighted chin surfaces and the whole head. Skip topological neighbours.
            for i,j in full.overlap(full):
                if i < j and set(tris[i]).isdisjoint(tris[j]):
                    region = 'oral' if (i in indices or j in indices) else 'other'
                    contacts.setdefault('Head/self/'+region,[]).append(f)
            for other in others:
                target = tree(other[4:])
                if other == 'GEO-Mouth' and full.overlap(target):
                    mouth_all.append(f)
                overlaps = pocket.overlap(target)
                if overlaps:
                    details.setdefault(other,{})[f] = dict(
                        triangle_pairs=len(overlaps),
                        rings=[k for k,r in rings.items() if k != 'center' and any(
                            not set(r).isdisjoint(tris[indices[i]]) for i,_ in overlaps)])
                for i,_ in overlaps:
                    part = 'lining' if inside[indices[i]] else 'surface'
                    contacts.setdefault('GEO-Head/'+part+' vs '+other,[]).append(f)
            rig = RIG.evaluated_get(bpy.context.evaluated_depsgraph_get())
            jaw,neck = [rig.pose.bones[k] for k in ('jaw','neck')]
            for key,a,b in [('jaw',jaw.head,jaw.tail),('neck',neck.head,neck.tail),
                            ('jaw_tail_to_neck_tail',jaw.tail,neck.tail)]:
                hit,dist = segment(pocket,rig.matrix_world @ a,rig.matrix_world @ b)
                if hit:
                    contacts.setdefault('oral vs '+key,[]).append(f)
                if key not in clear or dist < clear[key]['mm']:
                    clear[key] = dict(frame=f,mm=dist)
        stats = dict(frames=end,details=details,garment=compress(cloth),hair=compress(hair),head=compress(contacts),
                     sampled_clearance=clear,entire_head_mouth=ranges(mouth_all))
        if (OUT/'legacy_mouth.json').is_file():
            base = read('legacy_mouth')
            assert base['sha256'] == SOURCE and base['actions'][name]['frames'] == end
            before = {f for a,b in base['actions'][name]['hits'] for f in range(a,b+1)}
            stats['added_head_mouth_frames'] = ranges(set(mouth_all)-before)
        results['actions'][name] = stats
        print(name,stats,flush=True)
    assert sum(ENDS.values()) == 289
    record('dynamic',results)


if __name__ == '__main__':
    legacy() if sys.argv[-1]=='legacy' else scan()
