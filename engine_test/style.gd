extends "res://test.gd"

# Inherit only the validated remapping / driver. The measurement scene stays unchanged.
func _ready():
    var root := ProjectSettings.globalize_path("res://").path_join("..")
    var viewport := SubViewport.new()
    viewport.size = Vector2i(1440,1240)
    viewport.own_world_3d = true
    viewport.msaa_3d = Viewport.MSAA_4X
    viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
    add_child(viewport)
    var doc := GLTFDocument.new()
    var state := GLTFState.new()
    check(doc.append_from_file(root.path_join("export/Reinforce_Eins_TV.glb"),state) == OK,"Cannot load GLB")
    var model := doc.generate_scene(state)
    viewport.add_child(model)
    head = model.find_child("GEO-Head",true,false)
    mouth = model.find_child("GEO-Mouth",true,false)
    channel = mouth.find_blend_shape_by_name("open")
    prepare(root.path_join("reports/v7/lip_profile.csv"))
    drive(1.0,true)
    check(mouth.get_blend_shape_value(channel) == 1.0,"Open must be full")
    var shader := Shader.new()
    shader.code = FileAccess.get_file_as_string("res://toon.gdshader")
    var materials := {}
    for node in model.find_children("*","MeshInstance3D",true,false):
        for i in range(node.mesh.get_surface_count()):
            var src: StandardMaterial3D = node.mesh.surface_get_material(i)
            var label := src.resource_name
            if not materials.has(label):
                var mat := ShaderMaterial.new()
                mat.shader = shader
                mat.set_shader_parameter("base_color",src.albedo_color)
                if src.albedo_texture:
                    mat.set_shader_parameter("base_map",src.albedo_texture)
                if label not in ["M_Skin","M_ClosedLash"]:
                    mat.set_shader_parameter("shadow",Vector3(0.34,0.36,0.48))
                    mat.set_shader_parameter("midtone",Vector3(0.67,0.70,0.81))
                materials[label] = mat
            node.set_surface_override_material(i,materials[label])
    check(materials.size()==23,"Unexpected material set")
    var cam := Camera3D.new()
    viewport.add_child(cam)
    cam.keep_aspect = Camera3D.KEEP_WIDTH
    cam.fov = rad_to_deg(2.0*atan(18.0/96.0))
    cam.near = 0.01
    cam.position = Vector3(0,1.513,0.60)
    cam.look_at(Vector3(0,1.52,0.055),Vector3.UP)
    cam.current = true
    for i in range(12):
        await RenderingServer.frame_post_draw
    await capture_style(root,viewport,model,materials)

func capture_style(root: String, viewport: SubViewport, _model: Node, _materials: Dictionary):
    var capture := viewport.get_texture().get_image()
    check(capture.save_png("res://godot_open.png")==OK,"Failed to save viewport")
    print("Open 1.0 / ",_materials.size()," materials / ",capture.get_size()," / ",Engine.get_version_info().string)
    await compare(root,capture)
    done = true
    get_tree().quit()

func compare(root: String, capture: Image):
    var blender := Image.load_from_file(root.path_join("render/v7/open_close.png"))
    check(blender.get_size()==capture.get_size(),"Camera reference must be 1440 x 1240")
    var data := {"version":Engine.get_version_info().string, "open":1.0, "pixels":{}}
    for point in [Vector2i(270,590), Vector2i(1160,590), Vector2i(802,517)]:
        var a := blender.get_pixelv(point)
        var b := capture.get_pixelv(point)
        data.pixels[str(point)] = {"blender":[a.r8,a.g8,a.b8],"godot":[b.r8,b.g8,b.b8]}
    var shade := capture.get_pixel(270,590)
    var lit := capture.get_pixel(1160,590)
    check(shade.get_luminance()<lit.get_luminance() and shade.b>shade.g,"Check the light axis and shadow tint")
    var file := FileAccess.open("res://style_samples.json",FileAccess.WRITE)
    file.store_string(JSON.stringify(data,"  ")+"\n")
    file.close()
    # Render the header as a Godot UI and copy in unscaled native pixels.
    var panel := SubViewport.new()
    panel.size = Vector2i(2944,1392)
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
        label.text = ["Blender 5.2.2   /   EEVEE","Godot "+Engine.get_version_info().string.split("-")[0]+"   /   Toon ramp"][i]
        var tag := Label.new()
        panel.add_child(tag)
        tag.position = Vector2(1168+i*1456,42)
        tag.add_theme_font_size_override("font_size",30)
        tag.modulate = Color("c4c9f9")
        tag.text = "OPEN  1.0     /     V7"
    await RenderingServer.frame_post_draw
    var sheet := panel.get_texture().get_image()
    sheet.convert(Image.FORMAT_RGB8)
    for i in range(2):
        var frame: Image = [blender,capture][i]
        frame.convert(Image.FORMAT_RGB8)
        sheet.blit_rect(frame,Rect2i(Vector2i.ZERO,frame.get_size()),Vector2i(24+i*1456,124))
    check(sheet.save_png("res://open_comparison.png")==OK,"Cannot save comparison")
