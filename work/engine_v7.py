"""Read-only Blender reference, raw GLB name checks, and modifier-free CPU deformation."""
from pathlib import Path
import json, math, struct, sys, hashlib
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mathutils.kdtree import KDTree
from upgrade_v62 import bpy, RIG, SCENE, Vector, Matrix, BVHTree, expressions, obj, evaluated
from mouth_v7 import OUT, ROOT, record
from verify_v7 import read, preflight
import verify_v6 as v6

WEIGHTS = (0, .25, .5, .75, 1)
LIP = [read('rings')['lip'][i] for i in (10, 30)]
PROFILE = OUT/'lip_profile.csv'


def visible(head, mouth, interior, angle=0):
    """Same 161 x 63 grid and first-hit comparison as verify_v7.rays."""
    a = math.radians(angle)
    d = Vector((-math.sin(a), math.cos(a), 0))
    for i in range(-80, 81):
        for j in range(-38, 25):
            p = Vector((i*.00025, -.0665, 1.4965+j*.00025)) - .15*d
            hit, _, face, h = head.ray_cast(p, d)
            if h is not None and interior[face]:
                m = mouth.ray_cast(p, d)[3]
                if m is None or m > h:
                    yield i, j, hit, d


def bvh(points, faces):
    return BVHTree.FromPolygons(points, faces, all_triangles=True)


def lining(o):
    return [o.data.materials[t.material_index].name in ('M_Mouth', 'M_Lash')
            for t in o.data.loop_triangles]


def measure(h, m, inside, centers):
    rays = list(visible(bvh(*h), bvh(*m), inside))
    top, low = [h[0][k].z*1000 for k in centers]
    return dict(gap_mm=top-low, visible_mm=sum(i == 0 for i, *_ in rays)*.25,
                rays=len(rays), upper_z_mm=top, lower_z_mm=low)


def group(o, v, name):
    return next((g.weight for g in v.groups if o.vertex_groups[g.group].name == name), 0.)


def glb_names():
    raw = (ROOT/'export/Reinforce_Eins_TV.glb').read_bytes()
    magic, version, size, length, tag = struct.unpack_from('<4sIII4s', raw)
    assert (magic, version, size, tag) == (b'glTF', 2, len(raw), b'JSON')
    doc = json.loads(raw[20:20+length])
    result = {}
    for n in doc['nodes']:
        if 'mesh' not in n:
            continue
        mesh = doc['meshes'][n['mesh']]
        counts = [len(p.get('targets', [])) for p in mesh['primitives']]
        if any(counts):
            names = mesh['extras']['targetNames']
            assert len(set(names)) == len(names) and all(c == len(names) for c in counts)
            result[n['name']] = dict(mesh=n['mesh'], targetNames=names, primitive_counts=counts)
    source = {o.name: list(o.data.shape_keys.key_blocks.keys())[1:]
              for o in SCENE.objects if o.type == 'MESH' and o.data.shape_keys}
    assert {k:v['targetNames'] for k,v in result.items()} == source
    return result


def source_data():
    preflight()
    assert SCENE.frame_current == 1 and RIG.animation_data.action.name == 'Idle'
    head = obj('Head')
    rest = [head.matrix_world @ v.co for v in head.data.vertices]
    with PROFILE.open('w') as out:
        out.write('x_m,up_m,front_m,delta_up_m\n')
        for p,v in zip(rest, head.data.vertices):
            delta = .0038*group(head,v,'Open upper') - .0034*group(head,v,'Open lower')
            if abs(delta) > 1e-10:
                out.write(f'{p.x:.10f},{p.z:.10f},{-p.y:.10f},{delta:.10f}\n')
    samples, refs = [], []
    for w in WEIGHTS:
        expressions.select(5,w)
        assert RIG.pose.bones['jaw'].matrix_basis.to_quaternion().angle < 1e-6
        h, m = evaluated('Head'), evaluated('Mouth')
        refs.append(h[0])
        samples.append(dict(open=w, **measure(h,m,lining(head),LIP)))
    assert samples[-1]['rays'] == read('scene')['mouth']['Open']['visible_interior_rays']
    return rest, refs, samples


def match(points, rest):
    kd = KDTree(len(rest))
    for i,p in enumerate(rest):
        kd.insert(p,i)
    kd.balance()
    ids = []
    for p in points:
        near = kd.find_range(p, .00001)
        assert len(near) == 1, (p,near)
        ids.append(near[0][1])
    return ids


def engine(ext, names, rest, refs, samples):
    info = v6.roundtrip(ext)
    assert (info['meshes'],info['bones'],info['actions'],info['morph_objects']) == (175,89,5,7)
    assert info['morphs'] == {k:v['targetNames'] for k,v in names.items()}
    rig, = [o for o in bpy.data.objects if o.type == 'ARMATURE']
    pivot = rig.matrix_world @ rig.data.bones['jaw'].head_local
    h, m = obj('Head'), obj('Mouth')
    # No evaluated_get, modifier or pose solver on the import path.
    hp, mp = [[o.matrix_world @ v.co for v in o.data.vertices] for o in (h,m)]
    hf, mf = [[t.vertices[:] for t in o.data.loop_triangles] for o in (h,m)]
    hw, mw = [[group(o,v,'jaw') for v in o.data.vertices] for o in (h,m)]
    key = m.data.shape_keys.key_blocks['open']
    md = [m.matrix_world.to_3x3() @ (a.co-b.co) for a,b in zip(key.data,key.relative_key.data)]
    inside = lining(h)
    ids = match(hp,rest)
    assert set(ids) == set(range(len(rest)))
    centers = [ids.index(k) for k in LIP]
    rows = [list(map(float,row.split(','))) for row in PROFILE.read_text().splitlines()[1:]]
    # The engine needs only the CSV, never Blender source indices or the full rest mesh.
    table = KDTree(len(rows))
    for k,(x,up,front,_) in enumerate(rows):
        table.insert(Vector((x,-front,up)),k)
    table.balance()
    used, hd = set(), []
    for p in hp:
        found = table.find_range(p,.00001)
        assert len(found) <= 1
        if found:
            used.add(found[0][1])
        hd.append(Vector((0,0,rows[found[0][1]][3] if found else 0)))
    assert len(used) == len(rows)

    def skin(p,wt,rot):
        return p + (rot @ (p-pivot) - (p-pivot))*wt

    def gap(deg):
        rot = Matrix.Rotation(math.radians(deg),3,'X')
        a,b = [skin(hp[i],hw[i],rot) for i in centers]
        return 1000*(a.z-b.z)

    lo, hi = 0., 20.
    assert gap(lo) < samples[-1]['gap_mm'] < gap(hi)
    for _ in range(22):
        mid = (hi+lo)/2
        if gap(mid) < samples[-1]['gap_mm']:
            lo = mid
        else:
            hi = mid
    angle = round((hi+lo)/2,4)
    results = {}
    for mode in ('morph_only','morph_jaw','morph_profile'):
        runs = results[mode] = []
        for w,ref,s in zip(WEIGHTS,refs,samples):
            deg = w*angle if mode == 'morph_jaw' else 0.
            rot = Matrix.Rotation(math.radians(deg),3,'X')
            factor = w if mode == 'morph_profile' else 0.
            head = [skin(p+d*factor,t,rot) for p,d,t in zip(hp,hd,hw)]
            mouth = [skin(p+d*w,t,rot) for p,d,t in zip(mp,md,mw)]
            obs = measure((head,hf),(mouth,mf),inside,centers)
            error = max((p-ref[k]).length*1000 for k,p in zip(ids,head))
            runs.append(dict(open=w,added_jaw_deg=deg,**obs,
                             gap_error_mm=obs['gap_mm']-s['gap_mm'],
                             visible_error_mm=obs['visible_mm']-s['visible_mm'],
                             max_head_error_mm=error))
            if mode == 'morph_profile':
                assert error < .01 and abs(runs[-1]['visible_error_mm']) <= .5
    return dict(sha256=hashlib.sha256((ROOT/f'export/Reinforce_Eins_TV.{ext}').read_bytes()).hexdigest(),
                imported=info, head_vertices=len(hp), mapped=sum(d.z != 0 for d in hd),
                profile_rows=len(rows),jaw_weights=[hw[i] for i in centers],**results)


if __name__ == '__main__':
    names = glb_names()
    v6.hierarchy = v6.parents(RIG.data)
    rest, refs, samples = source_data()
    result = dict(targets=names,blender=samples)
    for ext in ('glb','fbx'):
        result[ext] = engine(ext,names,rest,refs,samples)
    record('engine_drive',result)
