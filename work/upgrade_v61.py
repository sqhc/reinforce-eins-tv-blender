"""Stage v6.1 in Model_test. Start with the unmodified a0483f3 blend."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from research_v6 import (bpy, ROOT, SCENE, RIG, BACK, obj, reset, tree, hair_study,
                         contacts, evaluated, eye_sample, expressions, snapshot, hashlib, json, Vector)
from verify_v6 import digest

TEMP = ROOT/'work/backup/v61'
OUT = ROOT/'reports/v61'
V6 = 'aaa2ba1d016baa6c3426d10dd544ef17c7f8ab96eb0c50aa01c460825e75eea8'
ORIGINAL = json.loads((ROOT/'reports/verify_v6.json').read_text())['scene']
STEM = 'Reinforce_Eins_TV.blend'


def report(name, data):
    OUT.mkdir(exist_ok=True, parents=True)
    (OUT/(name+'.json')).write_text(json.dumps(data, indent=2, ensure_ascii=False)+'\n')


def save(name):
    TEMP.mkdir(exist_ok=True, parents=True)
    bpy.context.preferences.filepaths.save_version = 0
    assert 'FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(TEMP/name), compress=True)


def hair():
    for i, name in enumerate(BACK):
        me = obj(name).data
        assert len(me.vertices) == 90 and not me.shape_keys
        # Clamp the research table's one-decimal envelope even at full precision.
        for row in range(2,9):
            ring = list(me.vertices)[row*10:row*10+10]
            cx = sum(v.co.x for v in ring)/10
            t = (row-1)/7
            for v in ring:
                v.co.x += t*t*(.036*(i-3)/3-.32*(v.co.x-cx))
                if row == 6:
                    v.co.x += (0.00003,0,-0.00002,0,0.00002,0,-0.00003)[i]
        me.update()
    bpy.context.view_layer.update()


def check_hair():
    metrics = hair_study()['trials'][0]
    gaps = metrics.pop('ring6_x_gap_mm')
    metrics.pop('outer_tip_shift_mm')
    metrics.pop('taper')
    metrics.update(overlap_mm=[-x for x in gaps], spread_mm=36, taper=.32)
    assert all(16.5 <= -x <= 18.3 for x in gaps) and metrics["back_coat_pairs"] <= 6, metrics
    assert metrics['self_hits'] == 0
    print('A1',metrics,flush=True)
    return metrics


def source():
    assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest() == V6
    assert snapshot() == ORIGINAL


def a1():
    source()
    hair()
    assert snapshot() == ORIGINAL
    save('a1.blend')
    report('hair',check_hair())


BONE = 'coat_side_R_01'
PATH = f'pose.bones["{BONE}"].location'
ENDS = dict(Idle=72, WingFlap=31, FaceDemo=48, FaceDemoV5=42, SecondaryFlow=96)
TARGETS = ['Coat_Side_R/'+n for n in ('Stocking_Long_R','Leg_R')]


def scan():
    records = {}
    for name, end in ENDS.items():
        action = bpy.data.actions[name]
        assert tuple(action.frame_range) == (1,end)
        reset(action)
        pairs = records[name] = {key:[] for key in TARGETS}
        for frame in range(1,end+1):
            SCENE.frame_set(frame)
            for key in contacts():
                pairs.setdefault(key,[]).append(frame)
        print(name,{k:len(v) for k,v in pairs.items() if k in TARGETS or k.endswith('/Coat_Side_R')},flush=True)
    return records


def curve_plan(before):
    # Open before the first sample. Lead the original leg crossings by 4 frames.
    inv = RIG.data.bones[BONE].matrix_local.to_3x3().inverted()
    plan = {}
    for name,end in ENDS.items():
        leg = before[name][TARGETS[1]]
        positions = {}
        for f in (range(1,end+1) if leg else (1,end)):
            d = min((abs(t-f) for t in leg),default=99)
            u = max(0,1-d/5)
            mm = 15+3*u*u*(3-2*u)
            positions[f] = tuple(inv @ Vector((-mm/1000,0,0)))
        plan[name] = positions
    return plan


def add_curves(plan):
    for name,frames in plan.items():
        bag, = bpy.data.actions[name].layers[0].strips[0].channelbags
        assert not any(f.data_path == PATH for f in bag.fcurves)
        for axis in range(3):
            fc = bag.fcurves.new(PATH,index=axis)
            for f,xyz in frames.items():
                fc.keyframe_points.insert(f,xyz[axis]).interpolation = 'LINEAR'
            fc.update()
    SCENE.frame_set(1)


def a2():
    assert snapshot() == ORIGINAL
    before = scan()
    history = json.loads((ROOT/'reports/research_v6/measurements.json').read_text())['garments']['actions']
    for name,pairs in before.items():
        for key in TARGETS:
            assert len(pairs[key]) == history[name]['overlaps'].get(key,{}).get('frames',0)
    report('before',before)
    # Reload before writing, restoring all action slots, NLA, drivers and pose.
    bpy.ops.wm.open_mainfile(filepath=bpy.data.filepath)
    import research_v6 as r
    global SCENE,RIG
    SCENE = r.SCENE = bpy.context.scene
    RIG = r.RIG = bpy.data.objects[expressions.RIG]
    add_curves(curve_plan(before))
    save('a2.blend')
    after = scan()
    report('after',after)
    assert all(not pairs[k] for pairs in after.values() for k in TARGETS)


def blink():
    for side in 'LR':
        me = obj('BlinkLid_'+side).data
        assert me.users == 1 and list(me.shape_keys.key_blocks.keys()) == ['Basis','blink']
    for side,sign in zip('LR',(1,-1)):
        me = obj('BlinkLid_'+side).data
        basis, target = me.shape_keys.key_blocks
        for src,p in zip(basis.data,target.data):
            # Keep both layers 1 mm apart. Arc around the visible eye, top leads bottom.
            x = (src.co.x-sign*.04005)/.027
            z = (src.co.z-1.548)/.0155
            p.co = (sign*.04355+.030*x,
                    src.co.y+.055+(-91.5+17*x*x+12*z*z-8*z)*.001,1.548+.016*z)
        me.update()
    bpy.context.view_layer.update()


def deformation():
    reset()
    rays = {s:{str(a):eye_sample(s,a) for a in (0,30,-30)} for s in 'LR'}
    tests = {}
    for t in (.5,1.):
        expressions.select(1,t)
        n = tri = zeros = 0
        lids = {}
        for ob in bpy.data.objects:
            if ob.type != 'MESH':
                continue
            n += 1
            pts,tris = evaluated(ob.name[4:])
            tri += len(tris)
            areas = [(pts[b]-pts[a]).cross(pts[c]-pts[a]).length*.5 for a,b,c in tris]
            zeros += sum(a <= 1e-14 for a in areas)
            if ob.name.startswith('GEO-BlinkLid_'):
                from mathutils.bvhtree import BVHTree
                bv = BVHTree.FromPolygons(pts,tris,all_triangles=True)
                hits = sum(a<b and set(tris[a]).isdisjoint(tris[b]) for a,b in bv.overlap(bv))
                thickness = min((a-b).length for a,b in zip(pts[::2],pts[1::2]))
                lids[ob.name] = dict(self_hits=hits, min_area_mm2=min(areas)*1e6,
                                     min_layer_distance_mm=thickness*1000)
                assert hits == 0 and thickness > .00099
        tests[str(t)] = dict(meshes=n, triangles=tri, zero_area=zeros, lids=lids)
        print('B',t,tests[str(t)],flush=True)
        assert n == 175 and tri == 66916 and zeros == 0
    expressions.select(0,1.)
    for s,d in rays.items():
        print(s,{a:(v['percent'][10],v['percent'][20]) for a,v in d.items()})
        assert d['0']['percent'][10] < 50 and max(d[a]['percent'][20] for a in ('30','-30')) < 2
    return dict(visible_eye=rays,audits=tests)


def b():
    blink()
    save('b.blend')
    report('blink',deformation())


if __name__ == '__main__':
    {'a1':a1, 'a2':a2, 'b':b}[sys.argv[-1]]()
