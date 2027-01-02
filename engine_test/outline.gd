extends "res://test.gd"

const REF = "res://outline/"
const OUT = "res://outline_v2/"
var stats := {"objects":{}, "scales":{}, "materials":{}}
var toon := Shader.new()
var hull := Shader.new()
var materials := {}
var passes := {}

func inspect(node: MeshInstance3D, width_m: float):
    var points := {}
    var splits := 0
    var color_splits := 0
    var low := 1.0
    var high := 0.0
    var attenuated := 0
    var sharp := 0
    var seams := 0
    var surfaces := node.mesh.get_surface_count()
    for s in range(surfaces):
        var arr := node.mesh.surface_get_arrays(s)
        var verts: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
        var normals: PackedVector3Array = arr[Mesh.ARRAY_NORMAL]
        var colors = arr[Mesh.ARRAY_COLOR]
        check(colors != null and colors.size()==verts.size(),"Missing vertex colors on "+str(node.name))
        var uv = arr[Mesh.ARRAY_TEX_UV]
        for i in verts.size():
            var p := verts[i]
            var red: float = colors[i].r
            low = minf(low,red)
            high = maxf(high,red)
            if red < 1.0:
                attenuated += 1
            var tex: Vector2 = uv[i] if uv != null else Vector2.ZERO
            if points.has(p):
                splits += 1
                if red != points[p][2]:
                    color_splits += 1
                if normals[i].dot(points[p][0]) < 0.99999:
                    sharp += 1
                if not tex.is_equal_approx(points[p][1]):
                    seams += 1
            else:
                points[p] = [normals[i],tex,red]
    stats.objects[node.name] = {"width_m":width_m,"surfaces":surfaces,
        "red_min":low,"red_max":high,"attenuated":attenuated,"color_splits":color_splits,
        "duplicate_positions":splits,"normal_splits":sharp,"uv_splits":seams}

func bind_surface(node: MeshInstance3D, i: int, width_m: float):
    var src: StandardMaterial3D = node.mesh.surface_get_material(i)
    var label := src.resource_name
    stats.materials[label] = src.get_class()
    # M_Hair and other source colours can be shared by parts in different width groups.
    var key := "%s@%.5f" % [label,width_m]
    if not materials.has(key):
        var mat := ShaderMaterial.new()
        mat.shader = toon
        mat.set_shader_parameter("base_color",src.albedo_color)
        if src.albedo_texture:
            mat.set_shader_parameter("base_map",src.albedo_texture)
        if label not in ["M_Skin","M_ClosedLash"]:
            mat.set_shader_parameter("shadow",Vector3(0.34,0.36,0.48))
            mat.set_shader_parameter("midtone",Vector3(0.67,0.70,0.81))
        if width_m > 0:
            if not passes.has(width_m):
                var ink := ShaderMaterial.new()
                ink.shader = hull
                ink.set_shader_parameter("base_width",width_m)
                passes[width_m] = ink
            mat.next_pass = passes[width_m]
        materials[key] = mat
    node.set_surface_override_material(i,materials[key])

func _ready():
    var root := ProjectSettings.globalize_path("res://").path_join("..")
    var spec: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(root.path_join("reports/v7/style.json")))["outline"]
    var cameras: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(REF+"cameras.json"))
    var viewport := SubViewport.new()
    viewport.own_world_3d = true
    viewport.msaa_3d = Viewport.MSAA_4X
    viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
    add_child(viewport)
    var doc := GLTFDocument.new()
    var state := GLTFState.new()
    var glb := ProjectSettings.globalize_path(OUT+"Reinforce_Eins_TV_outline.glb")
    check(doc.append_from_file(glb,state) == OK,"Cannot load GLB")
    var model := doc.generate_scene(state)
    viewport.add_child(model)
    var player: AnimationPlayer = model.find_children("*","AnimationPlayer",true,false)[0]
    player.play("Idle")
    player.seek(0,true)
    player.pause()
    await get_tree().process_frame
    head = model.find_child("GEO-Head",true,false)
    mouth = model.find_child("GEO-Mouth",true,false)
    channel = mouth.find_blend_shape_by_name("open")
    prepare(root.path_join("reports/v7/lip_profile.csv"))
    drive(1.0,true)
    var nodes := model.find_children("*","MeshInstance3D",true,false)
    for node in nodes:
        var scale_xyz: Vector3 = node.global_transform.basis.get_scale()
        var scale_key := str(scale_xyz)
        stats.scales[scale_key] = stats.scales.get(scale_key,0)+1
        check(scale_xyz.is_equal_approx(Vector3.ONE),"Non-unit scale on "+str(node.name))
        if spec.has(node.name):
            inspect(node,spec[node.name].thickness_m)
    check(nodes.size()==175 and stats.objects.size()==103,"Check mesh names before applying outlines")
    toon.code = FileAccess.get_file_as_string("res://toon.gdshader")
    hull.code = FileAccess.get_file_as_string("res://outline.gdshader")
    for node in nodes:
        var width_m: float = spec[node.name].thickness_m if spec.has(node.name) else 0.0
        for i in node.mesh.get_surface_count():
            bind_surface(node,i,width_m)
    check(passes.size()==5 and stats.materials.size()==23,"Unexpected material set")
    var cam := Camera3D.new()
    viewport.add_child(cam)
    cam.keep_aspect = Camera3D.KEEP_WIDTH
    cam.near = 0.01
    var backdrop := Environment.new()
    backdrop.background_mode = Environment.BG_COLOR
    backdrop.background_color = Color("b5bdd0")
    cam.environment = backdrop
    cam.current = true
    await capture_outlines(viewport,cam,backdrop,nodes,cameras,glb,spec)

func capture_outlines(viewport: SubViewport, cam: Camera3D, backdrop: Environment,
        nodes: Array, cameras: Dictionary, glb: String, spec: Dictionary):
    var fixed := Shader.new()
    fixed.code = FileAccess.get_file_as_string("res://outline_fixed.gdshader")
    check(hull.code == FileAccess.get_file_as_string("res://outline_v2.gdshader"),"Outline versions differ")
    stats.fixed_rgb = {}
    stats.ink_pixels = {}
    cameras["rear"] = {"width":1440,"height":960,"position":[1.3,1.35,-2.1],
        "target":[0,1.06,0],"horizontal_fov_deg":25.98923358}
    stats.rear_camera = cameras.rear
    for key in ["head","coat","rear"]:
        var c: Dictionary = cameras[key]
        viewport.size = Vector2i(c.width,c.height)
        cam.fov = c.horizontal_fov_deg
        cam.position = vec(c.position)
        cam.look_at(vec(c.target),Vector3.UP)
        # Same copy and camera, changing only the next pass. Preserve the archived renders.
        for width_m in passes:
            passes[width_m].shader = fixed
            passes[width_m].set_shader_parameter("width_m",width_m)
        for i in range(12):
            await RenderingServer.frame_post_draw
        var control := viewport.get_texture().get_image()
        control.convert(Image.FORMAT_RGB8)
        var reference := control
        if key=="rear":
            check(control.save_png(OUT+"fixed_rear.png")==OK,"Could not save rear control")
        else:
            reference = Image.load_from_file(ProjectSettings.globalize_path(REF+"godot_"+key+".png"))
            reference.convert(Image.FORMAT_RGB8)
            stats.fixed_rgb[key] = reference.get_data()==control.get_data()
            print(key," fixed control identical=",stats.fixed_rgb[key])
        for width_m in passes:
            passes[width_m].shader = hull
            passes[width_m].set_shader_parameter("base_width",width_m)
        for i in range(12):
            await RenderingServer.frame_post_draw
        check(mouth.get_blend_shape_value(channel)==1.0,"Open was overwritten")
        var frame := viewport.get_texture().get_image()
        check(frame.save_png(OUT+"godot_"+key+".png")==OK,"Could not save viewport")
        await pair(key,frame,reference)
        await measure_ink(viewport,backdrop,key,fixed)
    check(passes.size()==5,"Missing width groups")
    for node in nodes:
        for surface in node.mesh.get_surface_count():
            var next: ShaderMaterial = node.get_surface_override_material(surface).next_pass
            if spec.has(node.name):
                check(next != null and is_equal_approx(next.get_shader_parameter("base_width"),spec[node.name].thickness_m),"Incorrect outline assignment")
            else:
                check(next==null,"Unexpected outline on "+str(node.name))
    stats.version = Engine.get_version_info().string
    stats.device = RenderingServer.get_video_adapter_name()
    stats.glb_sha256 = FileAccess.get_sha256(glb)
    stats.open = mouth.get_blend_shape_value(channel)
    stats.clip = "Idle @ 0 s"
    stats.shader_sha256 = FileAccess.get_sha256("res://outline.gdshader")
    var file := FileAccess.open(OUT+"audit.json",FileAccess.WRITE)
    file.store_string(JSON.stringify(stats,"  ")+"\n")
    file.close()
    print(stats.version," Open=",stats.open," outlined=",stats.objects.size()," scales=",stats.scales)
    done = true
    get_tree().quit()

func vec(a: Array) -> Vector3:
    return Vector3(a[0],a[1],a[2])

func pair(key: String, capture: Image, reference: Image):
    check(reference.get_size()==capture.get_size(),"Reference size mismatch")
    # Render the header as a Godot UI and copy in unscaled native pixels.
    var panel := SubViewport.new()
    panel.size = Vector2i(2944,capture.get_height()+152)
    panel.disable_3d = true
    panel.render_target_update_mode = SubViewport.UPDATE_ALWAYS
    add_child(panel)
    var bg := ColorRect.new()
    bg.color = Color("161926")
    bg.size = panel.size
    panel.add_child(bg)
    for i in range(2):
        var label := Label.new()
        panel.add_child(label)
        label.position = Vector2(28+i*1456,28)
        label.add_theme_font_size_override("font_size",44)
        label.text = [("Control   /   Fixed width" if key=="rear" else "bb177b1   /   Fixed width"),"Godot "+Engine.get_version_info().string.split("-")[0]+"   /   Vertex weight"][i]
        var tag := Label.new()
        panel.add_child(tag)
        tag.position = Vector2(1060+i*1456,42)
        tag.add_theme_font_size_override("font_size",30)
        tag.modulate = Color("c4c9f9")
        tag.text = key.to_upper()+"     /     OPEN  1.0"
    await RenderingServer.frame_post_draw
    var sheet := panel.get_texture().get_image()
    sheet.convert(Image.FORMAT_RGB8)
    for i in range(2):
        var frame: Image = [reference,capture][i]
        frame.convert(Image.FORMAT_RGB8)
        sheet.blit_rect(frame,Rect2i(Vector2i.ZERO,frame.get_size()),Vector2i(24+i*1456,124))
    check(sheet.save_png(OUT+key+"_comparison.png")==OK,"Cannot save comparison")

# Count visible hull pixels independently of dark albedo and gold trim.
func measure_ink(viewport: SubViewport, backdrop: Environment, key: String, fixed: Shader):
    var boxes := {
        "head":{"bangs":Rect2i(480,300,500,305),"jaw_hair":Rect2i(450,800,540,175)},
        "rear":{"hair_coat":Rect2i(680,650,420,300)},
        "coat":{"skirt_coat":Rect2i(440,205,520,186),
                "hem_legs":Rect2i(450,391,530,405)}
    }
    var saved := {}
    for mat in materials.values():
        saved[mat] = mat.get_shader_parameter("base_color")
        mat.set_shader_parameter("base_color",Color.BLACK)
    var bg := backdrop.background_color
    backdrop.background_color = Color.BLACK
    stats.ink_pixels[key] = {}
    for mode in ["fixed","variable"]:
        for w in passes:
            passes[w].shader = fixed if mode=="fixed" else hull
            passes[w].set_shader_parameter("width_m" if mode=="fixed" else "base_width",w)
            passes[w].set_shader_parameter("ink_linear",Vector3.ONE)
        for i in range(6):
            await RenderingServer.frame_post_draw
        var mask := viewport.get_texture().get_image()
        check(mask.save_png(OUT+key+"_"+mode+"_ink.png")==OK,"Cannot save ink mask")
        for name in boxes[key]:
            var rect: Rect2i = boxes[key][name]
            var count := 0
            for y in range(rect.position.y,rect.end.y):
                for x in range(rect.position.x,rect.end.x):
                    if mask.get_pixel(x,y).r8 >= 128:
                        count += 1
            if mode=="fixed":
                stats.ink_pixels[key][name] = {"rect_xywh":[rect.position.x,rect.position.y,rect.size.x,rect.size.y]}
            stats.ink_pixels[key][name][mode] = count
    for mat in saved:
        mat.set_shader_parameter("base_color",saved[mat])
    for ink in passes.values():
        ink.set_shader_parameter("ink_linear",Vector3(0.012,0.010,0.025))
    backdrop.background_color = bg
