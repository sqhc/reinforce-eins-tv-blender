extends Node3D
# This scene runs from the repository, loading the original GLB and CSV read-only.
const WIDTH := 161
const HEIGHT := 63
const STEP := 0.00025
const ORIGIN_Y := 1.4965
var head: MeshInstance3D
var mouth: MeshInstance3D
var skeleton: Skeleton3D
var jaw: int
var channel: int
var rows := []
var bases := []
var offsets := []
var mapped := 0
var centers := {}
var report := {}
var done := false

func check(condition: bool, message: String):
    if not condition:
        push_error(message)
        get_tree().quit(1)
        assert(condition, message)

func _process(_dt):
    if Engine.get_process_frames() > 600 and not done:
        push_error("Measurement did not complete")
        get_tree().quit(1)

func prepare(csv: String):
    var file := FileAccess.open(csv, FileAccess.READ)
    file.get_csv_line()
    while not file.eof_reached():
        var c := file.get_csv_line()
        if c.size() == 4:
            rows.append([Vector3(float(c[0]),float(c[1]),float(c[2])),float(c[3])])
    var used := {}
    for s in range(head.mesh.get_surface_count()):
        var fmt: int = head.mesh.surface_get_format(s)
        check((fmt & Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES) == 0, "Compressed positions")
        var v: PackedVector3Array = head.mesh.surface_get_arrays(s)[Mesh.ARRAY_VERTEX]
        var delta := PackedFloat32Array()
        delta.resize(v.size())
        for i in range(v.size()):
            for k in range(rows.size()):
                if v[i].distance_to(rows[k][0]) <= 0.00001:
                    delta[i] = rows[k][1]
                    used[k] = true
                    mapped += 1
                    # At the lip rim, not the inner ring. Record surface and vertex.
                    if abs(v[i].x) < 0.00001 and abs(v[i].z-0.0665) < 0.00001:
                        centers["top" if delta[i] > 0 else "bottom"] = Vector2i(s,i)
                    break
        bases.append(v)
        offsets.append(delta)
    check(centers.size() == 2 and used.size() == rows.size() and used.size() == 266, "Incomplete lip mapping")
    report.profile_rows = used.size()
    report.mapped_vertices = mapped

func drive(w: float, compensate: bool):
    mouth.set_blend_shape_value(channel,w)
    for s in range(bases.size()):
        var v: PackedVector3Array = bases[s].duplicate()
        if compensate:
            for i in range(v.size()):
                v[i] += Vector3.UP * offsets[s][i] * w
        head.mesh.surface_update_vertex_region(s,0,v.to_byte_array())

# Orthographic ray intersections. Keep nearest +Z for head and mouth together.
func trace(mesh: ArrayMesh, is_head: bool, depth: PackedFloat64Array, inside: PackedByteArray):
    for s in range(mesh.get_surface_count()):
        var material := head.mesh.surface_get_material(s).resource_name if is_head else ""
        var lining := int(material in ["M_Mouth","M_Lash"])
        var arrays := mesh.surface_get_arrays(s)
        var v: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
        var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
        if indices.is_empty():
            indices = PackedInt32Array(range(v.size()))
        for t in range(0,indices.size(),3):
            var p := v[indices[t]]
            var q := v[indices[t+1]]
            var r := v[indices[t+2]]
            var u := q-p
            var b := r-p
            var det := u.x*b.y-u.y*b.x
            if abs(det) < 1e-14:
                continue
            var x0 := maxi(0,80+floori(min(p.x,q.x,r.x)/STEP))
            var x1 := mini(WIDTH-1,80+ceili(max(p.x,q.x,r.x)/STEP))
            var y0 := maxi(0,38+floori((min(p.y,q.y,r.y)-ORIGIN_Y)/STEP))
            var y1 := mini(HEIGHT-1,38+ceili((max(p.y,q.y,r.y)-ORIGIN_Y)/STEP))
            for y in range(y0,y1+1):
                var dy := ORIGIN_Y+(y-38)*STEP-p.y
                for x in range(x0,x1+1):
                    var dx := (x-80)*STEP-p.x
                    var h := (dx*b.y-dy*b.x)/det
                    var k := (dy*u.x-dx*u.y)/det
                    if min(h,k,1-h-k) < -0.000001:
                        continue
                    var z := p.z+h*u.z+k*b.z
                    var at := y*WIDTH+x
                    if z > depth[at]:
                        depth[at] = z
                        inside[at] = lining

func measure(w: float, compensate: bool) -> Dictionary:
    var before := skeleton.get_bone_pose_rotation(jaw)
    drive(w,compensate)
    await RenderingServer.frame_post_draw
    var readback := mouth.get_blend_shape_value(channel)
    var after := skeleton.get_bone_pose_rotation(jaw)
    check(abs(readback-w) < 0.00001 and before.is_equal_approx(after), "Driver changed jaw or weight")
    var h := head.bake_mesh_from_current_skeleton_pose()
    # Godot exposes morph and skeleton baking separately. Preserve original
    # bone indices and weights when feeding the mixed position into the latter.
    var original := mouth.mesh
    var mixed := mouth.bake_mesh_from_current_blend_shape_mix()
    var tmp := ArrayMesh.new()
    for s in range(original.get_surface_count()):
        var arr := original.surface_get_arrays(s)
        arr[Mesh.ARRAY_VERTEX] = mixed.surface_get_arrays(s)[Mesh.ARRAY_VERTEX]
        tmp.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arr)
    mouth.mesh = tmp
    await RenderingServer.frame_post_draw
    var m := mouth.bake_mesh_from_current_skeleton_pose()
    mouth.mesh = original
    mouth.set_blend_shape_value(channel,readback)
    var a: Vector2i = centers.top
    var b: Vector2i = centers.bottom
    var upper: Vector3 = h.surface_get_arrays(a.x)[Mesh.ARRAY_VERTEX][a.y]
    var lower: Vector3 = h.surface_get_arrays(b.x)[Mesh.ARRAY_VERTEX][b.y]
    var depth := PackedFloat64Array()
    var inside := PackedByteArray()
    depth.resize(WIDTH*HEIGHT)
    depth.fill(-INF)
    inside.resize(depth.size())
    trace(h,true,depth,inside)
    trace(m,false,depth,inside)
    var center := 0
    for y in range(HEIGHT):
        center += inside[y*WIDTH+80]
    var result := {"open":readback, "jaw_xyzw":[after.x,after.y,after.z,after.w],
        "profile":compensate, "gap_mm":(upper.y-lower.y)*1000.0,
        "visible_mm":center*0.25, "interior_rays":inside.count(1)}
    print("EINS ",result)
    return result

func _ready():
    var root := ProjectSettings.globalize_path("res://").path_join("..")
    var glb := root.path_join("export/Reinforce_Eins_TV.glb")
    var csv := root.path_join("reports/v7/lip_profile.csv")
    var doc := GLTFDocument.new()
    var state := GLTFState.new()
    check(doc.append_from_file(glb,state) == OK,"GLB load failed")
    var model := doc.generate_scene(state)
    add_child(model)
    await get_tree().process_frame
    await RenderingServer.frame_post_draw
    skeleton = model.find_children("*","Skeleton3D",true,false)[0]
    jaw = skeleton.find_bone("jaw")
    head = model.find_child("GEO-Head",true,false)
    mouth = model.find_child("GEO-Mouth",true,false)
    channel = mouth.find_blend_shape_by_name("open")
    check(jaw >= 0 and channel >= 0 and skeleton.get_bone_count() == 89,"Unexpected skeleton or mouth")
    for ob in [head,mouth]:
        check(ob.global_transform.is_equal_approx(Transform3D.IDENTITY),"Unexpected mesh space")
    report = {"godot":Engine.get_version_info().string, "device":RenderingServer.get_video_adapter_name(),
        "glb_sha256":FileAccess.get_sha256(glb), "csv_sha256":FileAccess.get_sha256(csv),
        "bones":skeleton.get_bone_count(), "open_index":channel, "samples":[]}
    prepare(csv)
    var passed := true
    for w in [0.5,1.0]:
        report.samples.append(await measure(w,false))
        var sample := await measure(w,true)
        var target := Vector2(5.56,3.00) if w == 0.5 else Vector2(9.16,6.75)
        sample.gap_error_mm = sample.gap_mm-target.x
        sample.visible_error_mm = sample.visible_mm-target.y
        passed = passed and abs(sample.gap_error_mm)<0.5 and abs(sample.visible_error_mm)<0.5
        report.samples.append(sample)
    report.passed = passed
    var file := FileAccess.open("res://results.json",FileAccess.WRITE)
    file.store_string(JSON.stringify(report,"  ")+"\n")
    file.close()
    done = true
    get_tree().quit(0 if passed else 1)
