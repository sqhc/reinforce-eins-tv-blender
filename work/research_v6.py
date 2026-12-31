"""Blender 5.2 v6 diagnostics. Background process only. Never save the open file."""
import hashlib
from itertools import combinations, product
import json
from math import radians, sin, cos
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "work"))
import expressions
from verify_v6 import snapshot

OUT = ROOT / "reports/research_v6"
SCENE = bpy.context.scene
RIG = bpy.data.objects[expressions.RIG]
BACK = [f"Hair_Back_{i}" for i in range(7)]
GARMENTS = ["Dress_Skirt", "Coat_Back_L", "Coat_Back_R", "Coat_Side_L", "Coat_Side_R"]
LIMBS = ["Leg_L", "Leg_R", "Stocking_Long_R", "Sock_Short_L", "Shoe_L", "Shoe_R"]


def obj(name):
    return bpy.data.objects["GEO-" + name]


def evaluated(name):
    ob = obj(name).evaluated_get(bpy.context.evaluated_depsgraph_get())
    return ([ob.matrix_world @ v.co for v in ob.data.vertices],
            [tuple(t.vertices) for t in ob.data.loop_triangles])


def tree(name):
    points, tris = evaluated(name)
    return BVHTree.FromPolygons(points, tris, all_triangles=True)


def reset(action=None):
    anim = RIG.animation_data
    anim.action = None
    for track in anim.nla_tracks:
        track.mute = True
    for bone in RIG.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    expressions.select(0, 1.0)
    if action:
        anim.action = action
    SCENE.frame_set(1)


def eye_sample(side, azimuth=0):
    # Sample parallel front rays through the v6 eye box every 0.5 mm.
    a = radians(azimuth)
    direction = Vector((-sin(a), cos(a), 0))
    fixed = [tree(n+"_"+side) for n in ("Iris", "Eyeball", "Eyelid_Up", "Eyelid_Dn", "Lash_Up")]
    fixed.append(tree("Head"))
    rays = []
    sign = 1 if side == "L" else -1
    for i, j in product(range(-50, 51), range(-30, 31)):
        origin = Vector((sign*0.04005, -0.0645, 1.548+j*0.0005)) - 0.14*direction
        origin += Vector((cos(a), sin(a), 0))*i*0.0005
        hits = [(dist, k) for k, surface in enumerate(fixed)
                if (dist := surface.ray_cast(origin, direction)[3]) is not None]
        if hits and min(hits)[1] <= 1:
            rays.append((origin, min(hits)[0]))
    visible = []
    for step in range(21):
        expressions.select(1, step/20)
        card = tree("BlinkLid_"+side)
        visible.append(sum((d := card.ray_cast(p, direction)[3]) is None or d > front
                           for p, front in rays))
    expressions.select(0)
    assert visible[0] > 0
    return dict(open_rays=visible[0], percent=[round(100*v/visible[0], 2) for v in visible])


def card_sample(side):
    values = []
    for t in (0, 0.85, 0.9, 0.95, 1):
        expressions.select(1, t)
        pts, tris = evaluated("BlinkLid_"+side)
        doubled = [(pts[b]-pts[a]).cross(pts[c]-pts[a]).length for a,b,c in tris]
        values.append(dict(strength=t, y_span_mm=round(1000*(max(p.y for p in pts)-min(p.y for p in pts)), 5),
                           distinct_points=len(set(tuple(p) for p in pts)),
                           zero_area_triangles=doubled.count(0.0)))
    expressions.select(0)
    return values


def face_study():
    reset()
    keys = {}
    for o in bpy.data.objects:
        if o.type != "MESH" or not o.data.shape_keys:
            continue
        keys[o.name] = {}
        for k in o.data.shape_keys.key_blocks[1:]:
            diff = [(a.co-b.co)*1000 for a,b in zip(k.data,k.relative_key.data)]
            keys[o.name][k.name] = dict(vertices=len(diff), max_mm=round(max(d.length for d in diff), 4),
                                         dz_mm=[round(f(d.z for d in diff), 4) for f in (min,max)])
    mouth = obj("Mouth")
    return dict(keys=keys, blink_strength=[i/20 for i in range(21)],
                visible_eye={str(angle):{s:eye_sample(s, angle) for s in "LR"} for angle in (0,30)},
                card={s:card_sample(s) for s in "LR"},
                mouth_faces=len(mouth.data.polygons), mouth_materials=[m.name for m in mouth.data.materials],
                head_has_keys=bool(obj("Head").data.shape_keys),
                jaw_weights=sorted({round(mouth.vertex_groups["jaw"].weight(v.index),4)
                                    for v in mouth.data.vertices}))


def hair_study():
    reset()
    counts = {}
    for o in bpy.data.objects:
        if o.name.startswith("GEO-Hair_"):
            kind = o.name.split("_")[1]
            counts[kind] = counts.get(kind, 0)+1
    # Work with coordinate arrays only. Preserve all roots and the first two rings.
    coats = [tree(n) for n in GARMENTS[1:]]

    def trial(spread, taper):
        trees, widths, self_hits = [], [], 0
        for i, name in enumerate(BACK):
            pts, tris = evaluated(name)
            assert len(pts) == 90
            for row in range(9):
                ring = pts[10*row:10*row+10]
                cx = sum(p.x for p in ring)/10
                t = max(0, (row-1)/7)
                for p in ring:
                    p.x += t*t*(spread*(i-3)/3/1000 - taper*(p.x-cx))
                if row == 6:
                    widths.append((min(p.x for p in ring), max(p.x for p in ring)))
            trees.append(BVHTree.FromPolygons(pts, tris, all_triangles=True))
            self_hits += sum(a < b and set(tris[a]).isdisjoint(tris[b])
                             for a,b in trees[-1].overlap(trees[-1]))
        hits = [len(a.overlap(b)) for a,b in combinations(trees,2)]
        gaps = [round((b[0]-a[1])*1000, 2) for a,b in zip(widths, widths[1:])]
        return dict(outer_tip_shift_mm=spread, taper=taper, pairs=sum(bool(x) for x in hits),
                    triangle_pairs=sum(hits), ring6_x_gap_mm=gaps, self_hits=self_hits,
                    back_coat_pairs=sum(bool(a.overlap(b)) for a,b in product(trees,coats)))
    weights = {obj(n).vertex_groups[g.group].name for n in BACK for v in obj(n).data.vertices
               for g in v.groups if g.weight > 1e-4}
    return dict(counts=counts, back_groups=sorted(weights),
                trials=[trial(*p) for p in [(0,0),(18,0.18),(36,0.32),(54,0.45)]])


def contacts():
    # No assembly exemptions. Count triangle intersections, not penetration depth.
    surfaces = {n:tree(n) for n in GARMENTS+LIMBS}
    pairs = list(product(GARMENTS, LIMBS)) + list(combinations(GARMENTS, 2))
    return {a+"/"+b: n for a,b in pairs if (n := len(surfaces[a].overlap(surfaces[b])))}


def pose(crouch):
    # Control values from render_ik_tuned.py. The two missing coat_back_L/R
    # targets of its crouch are deliberately excluded from the baseline.
    reset()
    def move(name, xyz):
        pb = RIG.pose.bones[name]
        pb.location = pb.bone.matrix_local.to_3x3().inverted() @ Vector(xyz)
    if crouch:
        move("pelvis", (0,0,-0.16))
    else:
        move("CTRL-foot_IK_L", (0.02,-0.18,0.10))
    for s, sign in zip("LR", (1,-1)):
        move("CTRL-hand_IK_"+s, (0,-0.16,0.06) if crouch else (sign*0.06,-0.02,0.52))
        rotate("wing_up_"+s+"_01", 12 if crouch else -22)
        rotate("wing_low_"+s+"_01", -8 if crouch else 8)
        if not crouch:
            rotate("wing_up_"+s+"_02", 8)
    names = ["spine_01","spine_02","chest","head","skirt_F","skirt_B","skirt_L","skirt_R"]
    angles = [-8,-6,-4,8,-22,14,-10,10] if crouch else [4,0,4,-6,-12,8,-8,8]
    for name, deg in zip(names, angles):
        rotate(name, deg)
    bpy.context.view_layer.update()


def rotate(name, degrees):
    pb = RIG.pose.bones[name]
    assert pb.rotation_mode == 'XYZ'
    pb.rotation_euler.x = radians(degrees)


def offset(side, mm):
    pb = RIG.pose.bones[f"coat_side_{side}_01"]
    assert not pb.bone.use_connect
    dx = (1 if side == "L" else -1)*mm/1000
    pb.location = pb.bone.matrix_local.to_3x3().inverted() @ Vector((dx,0,0))
    bpy.context.view_layer.update()


def capture(name, target, distance, angle, width, height):
    camera = SCENE.camera = bpy.data.objects["CAM_FaceV5"]
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = distance
    view = Vector((sin(radians(angle)), -cos(radians(angle)), 0))
    camera.location = Vector(target) + 2*view
    camera.rotation_euler = (-view).to_track_quat('-Z', 'Y').to_euler()
    SCENE.render.resolution_x, SCENE.render.resolution_y = width, height
    SCENE.eevee.taa_render_samples = 24
    SCENE.render.filepath = str(ROOT / "work/backup/study_frames" / (name+".png"))
    bpy.ops.render.render(write_still=True)


def blink_shots():
    reset()
    for a in (0,30):
        for t in (0,50,75,80,85,100):
            expressions.select(1, t/100)
            capture(f"blink_{a}_{t}", (0.04,-0.065,1.548), 0.075, a, 360, 230)


def transition(crouch, corrected, anticipate=False):
    # Interpolate pose inputs, allowing Blender to solve IK at each sampled step.
    pose(crouch)
    if corrected:
        if crouch:
            for side in "LR":
                rotate("coat_back_"+side+"_01", 16)
                rotate("coat_side_"+side+"_01", -10)
            rotate("skirt_L", 0)
        else:
            RIG.pose.bones["coat_side_L_01"].rotation_euler.z = radians(-15)
    targets = [(b, b.location.copy(), b.rotation_euler.copy()) for b in RIG.pose.bones]
    samples = []
    steps = 100
    cloth_pairs = {}
    for i in range(steps+1):
        t = i/steps
        for b, pos, rot in targets:
            b.location = pos*t
            b.rotation_euler = tuple(t*r for r in rot)
        if corrected:
            offset("R", 15*(1-t) if crouch else 15)
        if anticipate:
            # Trial starts in a ready pose. Open the side panels before the limb arrives.
            up = min(t/0.18, 1)
            down = min((1-t)/0.34, 1)
            left = (4+4*up if crouch else 4)*down
            right = (2+4*up)*down if crouch else 0
            RIG.pose.bones["coat_side_L_01"].rotation_euler.z -= radians(left)
            RIG.pose.bones["coat_side_R_01"].rotation_euler.z += radians(right)
        bpy.context.view_layer.update()
        hits = contacts()
        if "--shots" in sys.argv and crouch and (anticipate or not corrected) and i in (30, 70, 100):
            label = "early" if anticipate else "base"
            capture(f"crouch_{label}_{i}", (0,0,0.61-0.16*t), 1.17, -30, 480, 420)
        for pair in hits:
            if pair.split("/")[1] in GARMENTS:
                cloth_pairs[pair] = cloth_pairs.get(pair, 0)+1
        samples.append([k for k in hits if k.split("/")[1] in LIMBS])
    return dict(limb_pairs=samples, cloth_pair_counts=cloth_pairs,
                hit_samples=sum(bool(h) for h in samples), sample_count=len(samples))


def garment_study():
    actions = {}
    for action in bpy.data.actions:
        reset(action)
        frames = range(int(action.frame_range[0]), int(action.frame_range[1])+1)
        summary = {}
        # Compare a local offset of the existing right panel root. No inserted keys.
        trials = {str(mm):dict(leg=0, stocking=0, back_panel=0) for mm in range(0,41,5)}
        for fr in frames:
            SCENE.frame_set(fr)
            for pair, n in contacts().items():
                entry = summary.setdefault(pair, dict(frames=0, peak=0, first_peak=fr))
                entry["frames"] += 1
                if n > entry["peak"]:
                    entry.update(peak=n, first_peak=fr)
            targets = [tree(n) for n in ("Leg_R", "Stocking_Long_R", "Coat_Back_R")]
            for mm, stats in trials.items():
                offset("R", int(mm))
                side = tree("Coat_Side_R")
                for name, target in zip(stats, targets):
                    stats[name] += int(bool(side.overlap(target)))
            offset("R", 0)
        actions[action.name] = dict(frames=len(frames), overlaps=summary, offset_mm=trials)
    pose(False)
    reach = contacts()
    reach_trials = {}
    for mm in (5,10,15,20,25,30,35,40):
        offset("L", mm)
        reach_trials[str(mm)] = contacts()
    pose(True)
    crouch = contacts()
    sweep = []
    for back, side, left in product((0,-8,8,16), (0,-10), (-10,0)):
        for suffix in "LR":
            rotate(f"coat_back_{suffix}_01", back)
            rotate(f"coat_side_{suffix}_01", side)
        rotate("skirt_L", left)
        bpy.context.view_layer.update()
        hits = contacts()
        sweep.append(dict(back=back, side=side, skirt_L=left, pairs=len(hits),
                          limb_pairs=sum(k.split("/")[1] in LIMBS for k in hits),
                          triangle_pairs=sum(hits.values()), overlaps=hits))
    assert sweep[0]["overlaps"] == crouch
    paths = {name: dict(baseline=transition(flag, False), trial=transition(flag, True),
                        early=transition(flag, True, True))
             for name,flag in [("reach",False), ("crouch",True)]}
    for name, original in [("reach",reach), ("crouch",crouch)]:
        assert paths[name]["baseline"]["limb_pairs"][-1] == [k for k in original if k.split("/")[1] in LIMBS]
    return dict(garments=GARMENTS, limbs=LIMBS, actions=actions, reach=reach, transitions=paths,
                reach_left_offset_mm=reach_trials, crouch=crouch,
                missing_pose_targets=[n for n in ("coat_back_L","coat_back_R") if n not in RIG.pose.bones],
                crouch_trials=sweep)


def main():
    assert bpy.app.background
    path = Path(bpy.data.filepath)
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    assert snapshot() == json.loads((ROOT/"reports/verify_v6.json").read_text())["scene"]
    results = dict(blender=bpy.app.version_string, blend_sha256=sha, face=face_study(),
                   hair=hair_study(), garments=garment_study())
    if "--shots" in sys.argv:
        blink_shots()
    assert hashlib.sha256(path.read_bytes()).hexdigest() == sha
    OUT.mkdir(exist_ok=True)
    (OUT/"measurements.json").write_text(json.dumps(results, indent=2)+"\n")
    print("Completed research on", sha)


if __name__ == "__main__":
    main()
