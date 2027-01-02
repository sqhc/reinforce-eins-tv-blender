extends "res://outline.gd"

# Keep the exact Idle pose, viewport, width formula and depth test from outline.tscn.
const PARTS = ["GEO-Dress_Skirt","GEO-Coat_Back_L","GEO-Coat_Back_R","GEO-Coat_Side_L","GEO-Coat_Side_R"]
const DIR = OUT + "hem/"
var boxes := {}

func histogram(values: Array) -> Dictionary:
    var bins := [0,0,0,0,0]
    for w in values:
        if w == 0.0:
            bins[0] += 1
        elif w < 0.35:
            bins[1] += 1
        elif w <= 0.5:
            bins[2] += 1
        elif w < 1.0:
            bins[3] += 1
        else:
            bins[4] += 1
    return {"n":values.size(),"min":values.min(),"max":values.max(),"bins":bins}

func projected(node: MeshInstance3D, cam: Camera3D) -> Dictionary:
    var posed := node.bake_mesh_from_current_skeleton_pose()
    check(posed!=null and posed.get_surface_count()==node.mesh.get_surface_count(),"Skin bake failed")
    var samples := {"all":[]}
    for key in boxes:
        samples[key] = []
    for i in node.mesh.get_surface_count():
        var colors: PackedColorArray = node.mesh.surface_get_arrays(i)[Mesh.ARRAY_COLOR]
        var positions: PackedVector3Array = posed.surface_get_arrays(i)[Mesh.ARRAY_VERTEX]
        check(positions.size()==colors.size(),"Vertex count mismatch")
        for j in positions.size():
            var uv := cam.unproject_position(node.global_transform * positions[j])
            samples.all.append(colors[j].r)
            for key in boxes:
                if boxes[key].has_point(uv):
                    samples[key].append(colors[j].r)
    var output := {}
    for key in samples:
        output[key] = histogram(samples[key])
    return output

func visible(mask: Image, rect: Rect2i) -> Dictionary:
    var result := {"ink":0,"r_035_050":0,"full":0}
    for y in range(rect.position.y,rect.end.y):
        for x in range(rect.position.x,rect.end.x):
            var px := mask.get_pixel(x,y)
            if px.r8>=128:
                result.ink += 1
                if px.g8>=128:
                    result.r_035_050 += 1
                if px.b8>=128:
                    result.full += 1
    return result

# Adjacent runs must come from distinct garments and have 2–11 empty pixels between them.
# Track the closest edges of the runs, not all pixel combinations.
func adjacent(masks: Dictionary, rect: Rect2i) -> Dictionary:
    var pairs := {}
    for y in range(rect.position.y, rect.end.y):
        var left := ""
        var last := -100
        var prev := Color.BLACK
        for x in range(rect.position.x, rect.end.x):
            var right := ""
            var color := Color.BLACK
            for part in PARTS:
                var pixel: Color = masks[part].get_pixel(x,y)
                if pixel.r8>=128:
                    if not right.is_empty():
                        right = "mixed"
                        break
                    right = part
                    color = pixel
            if right.is_empty():
                continue
            if last>=0 and left!=right and left!="mixed" and right!="mixed" and x-last>=3 and x-last<=12:
                var key := left+" / "+right
                if not pairs.has(key):
                    pairs[key] = {"rows":[],"both_035_050":0,"both_full":0}
                var pair: Dictionary = pairs[key]
                pair.rows.append([y,last,x])
                if prev.g8>=128 and color.g8>=128:
                    pair.both_035_050 += 1
                if prev.b8>=128 and color.b8>=128:
                    pair.both_full += 1
            left = right
            last = x
            prev = color
    return pairs

func capture_outlines(viewport: SubViewport, cam: Camera3D, backdrop: Environment,
        nodes: Array, cameras: Dictionary, glb: String, spec: Dictionary):
    DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(DIR))
    var audit: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(OUT+"audit.json"))
    var exported: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(OUT+"export_check.json"))
    var data := {"godot":Engine.get_version_info().string,"glb_sha256":FileAccess.get_sha256(glb),
        "bins":["0","(0,0.35)","[0.35,0.5]","(0.5,1)","1"],"objects":{},"rect_xywh":{}}
    check(data.glb_sha256==audit.glb_sha256 and data.glb_sha256==exported.copy_sha256,"Wrong GLB")
    for key in audit.ink_pixels.coat:
        var xywh: Array = audit.ink_pixels.coat[key].rect_xywh
        data.rect_xywh[key] = xywh
        boxes[key] = Rect2(xywh[0],xywh[1],xywh[2],xywh[3])
    var c: Dictionary = cameras.coat
    viewport.size = Vector2i(c.width,c.height)
    cam.fov = c.horizontal_fov_deg
    cam.position = vec(c.position)
    cam.look_at(vec(c.target),Vector3.UP)
    for i in range(12):
        await RenderingServer.frame_post_draw
    var control := viewport.get_texture().get_image()
    var reference := Image.load_from_file(ProjectSettings.globalize_path(OUT+"godot_coat.png"))
    control.convert(Image.FORMAT_RGB8)
    reference.convert(Image.FORMAT_RGB8)
    data.rgb_equal = control.get_data()==reference.get_data()
    check(data.rgb_equal,"Camera or pose differs from the archived coat view")

    # The probe changes only color output. Unselected hulls still occlude the selected one.
    var probe := Shader.new()
    probe.code = hull.code.replace("void vertex() {","varying float w;\nvoid vertex() {\n    w = COLOR.r;").replace(
        "ALBEDO = ink_linear;", "ALBEDO = ink_linear * vec3(1.0, step(0.35,w)*step(w,0.5),step(0.99999,w));")
    backdrop.background_color = Color.BLACK
    var inks := {}
    for node in nodes:
        var selected: bool = node.name in PARTS
        if selected:
            var ink := ShaderMaterial.new()
            ink.shader = probe
            ink.set_shader_parameter("base_width",spec[node.name].thickness_m)
            inks[str(node.name)] = ink
            var weights := projected(node,cam)
            var source: Dictionary = exported.objects[node.name]
            check(weights.all.n==source.points and weights.all.bins[4]==source.points-source.below_one,"COLOR_0 mismatch")
            check(absf(weights.all.min-source.minimum)<1.0/255.0,"Minimum deviates from export")
            data.objects[str(node.name)] = {"vertices":weights,"visible":{}}
        for i in node.mesh.get_surface_count():
            var mat: ShaderMaterial = node.get_surface_override_material(i).duplicate(false)
            mat.set_shader_parameter("base_color",Color.BLACK)
            if selected:
                mat.next_pass = inks[str(node.name)]
            elif mat.next_pass:
                mat.next_pass.set_shader_parameter("ink_linear",Vector3.ZERO)
            node.set_surface_override_material(i,mat)
    check(inks.size()==5,"Missing garment")
    var masks := {}
    for part in PARTS:
        for name in inks:
            inks[name].set_shader_parameter("ink_linear",Vector3.ONE if name==part else Vector3.ZERO)
        for i in range(6):
            await RenderingServer.frame_post_draw
        var mask := viewport.get_texture().get_image()
        masks[part] = mask
        check(mask.save_png(DIR+part+".png")==OK,"Failed to save mask")
        for key in boxes:
            data.objects[part].visible[key] = visible(mask,Rect2i(boxes[key]))
    data.neighbors_y_x1_x2 = {}
    for key in boxes:
        data.neighbors_y_x1_x2[key] = adjacent(masks,Rect2i(boxes[key]))
    var file := FileAccess.open(DIR+"diagnostic.json",FileAccess.WRITE)
    file.store_string(JSON.stringify(data,"  ")+"\n")
    file.close()
    print(data.godot," coat identical=",data.rgb_equal," parts=",inks.size())
    done = true
    get_tree().quit()
