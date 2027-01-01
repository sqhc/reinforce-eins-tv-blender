extends "res://style.gd"

const OUTPUT = "res://cheek/"
const CENTER = Vector2(1080,615)
const RADII = Vector2(127,78)

func read_frame(viewport: SubViewport) -> Image:
    for i in range(5):
        await RenderingServer.frame_post_draw
    var frame := viewport.get_texture().get_image()
    frame.convert(Image.FORMAT_RGB8)
    return frame

func measure_cheek(frame: Image) -> Dictionary:
    var counts := {"shadow":0,"mid":0,"light":0,"other":0}
    for y in range(537,694):
        for x in range(953,1208):
            if ((Vector2(x,y)-CENTER)/RADII).length_squared()>1.0:
                continue
            var pixel := frame.get_pixel(x,y)
            if pixel.r8>maxi(pixel.g8,pixel.b8) and mini(pixel.g8,pixel.b8)<10:
                counts.shadow += 1
            elif pixel.g8>=pixel.b8 and pixel.g8>pixel.r8 and pixel.r8<10:
                counts.mid += 1
            elif pixel.b8>maxi(pixel.g8,pixel.r8) and pixel.r8<10:
                counts.light += 1
            else:
                counts.other += 1
    var total: int = counts.mid+counts.light+counts.shadow
    check(total>30000 and counts.other==0,"Cheek mask includes non-skin samples")
    counts.mid_pct = 100.0*counts.mid/total
    return counts

func capture_style(root: String, viewport: SubViewport, model: Node, materials: Dictionary):
    var sun: Array = JSON.parse_string(FileAccess.get_file_as_string(root.path_join("reports/v7/engine_style.json"))).toward_sun_blender
    var expected := Vector3(sun[0],sun[2],-sun[1]).normalized()
    var skin: ShaderMaterial = materials.M_Skin
    var direction: Vector3 = RenderingServer.shader_get_parameter_default(skin.shader.get_rid(),"toward_sun")
    check(direction.normalized().distance_to(expected)<0.000002,"Check Blender to Godot axis mapping")
    var lamps := model.find_children("*","DirectionalLight3D",true,false)
    check(lamps.is_empty(),"Unexpected lamp")
    var report := {"version":Engine.get_version_info().string,"open":1,"material":"M_Skin",
        "center":[CENTER.x,CENTER.y],"radii":[RADII.x,RADII.y],"directional_lights":lamps.size(),
        "sun":[direction.x,direction.y,direction.z],"samples":{}}
    var frames := [Image.load_from_file(root.path_join("render/v7/open_close.png"))]
    # Blender is a finished sRGB image, so estimate its midtone by nearest palette.
    var middle := 0
    var total := 0
    for y in range(537,694):
        for x in range(953,1208):
            if ((Vector2(x,y)-CENTER)/RADII).length_squared()>1.0:
                continue
            var c: Color = frames[0].get_pixel(x,y)
            var rgb := Vector3(c.r8,c.g8,c.b8)
            if rgb.distance_squared_to(Vector3(248,218,213)) < rgb.distance_squared_to(Vector3(255,230,215)):
                middle += 1
            total += 1
    report.blender_palette_mid_pct = 100.0*middle/total
    var reference := Image.load_from_file(ProjectSettings.globalize_path("res://godot_open.png"))
    reference.convert(Image.FORMAT_RGB8)
    for edge in [0.72,0.70,0.68,0.66,0.64,0.63,0.62]:
        skin.set_shader_parameter("light_edge",edge)
        skin.set_shader_parameter("classify",false)
        var frame := await read_frame(viewport)
        if edge==0.72:
            report.baseline_rgb_equal = frame.get_data()==reference.get_data()
        frames.append(frame)
        skin.set_shader_parameter("classify",true)
        var diagnostic := await read_frame(viewport)
        var row := measure_cheek(diagnostic)
        var point := frame.get_pixel(1160,590)
        row.pixel_1160_590 = [point.r8,point.g8,point.b8]
        report.samples["%.2f"%edge] = row
        check(diagnostic.get_region(Rect2i(920,510,320,220)).save_png(OUTPUT+"bands_%02d.png"%roundi(edge*100))==OK,"Mask save failed")
    skin.set_shader_parameter("classify",false)
    skin.set_shader_parameter("light_edge",0.72)
    await sheet(frames,report.samples)
    var file := FileAccess.open(OUTPUT+"results.json",FileAccess.WRITE)
    file.store_string(JSON.stringify(report,"  ")+"\n")
    file.close()
    print(JSON.stringify(report))
    done = true
    get_tree().quit()

func sheet(frames: Array, samples: Dictionary):
    var panel := SubViewport.new()
    panel.size = Vector2i(1524,540)
    panel.disable_3d = true
    panel.render_target_update_mode = SubViewport.UPDATE_ALWAYS
    add_child(panel)
    var bg := ColorRect.new()
    bg.color = Color("161926")
    bg.size = panel.size
    panel.add_child(bg)
    for i in range(4):
        var key: String = ["","0.72","0.70","0.63"][i]
        var label := Label.new()
        panel.add_child(label)
        label.position = Vector2(24+i*376,15)
        label.add_theme_font_size_override("font_size",24)
        label.text = "Blender   /   0.72" if i==0 else "Godot   /   "+key
        var tag := Label.new()
        panel.add_child(tag)
        tag.position = Vector2(24+i*376,54)
        tag.modulate = Color("c4c9f9")
        tag.add_theme_font_size_override("font_size",18)
        tag.text = "Open 1.0    /    Reference" if i==0 else "Midtone    %.2f%%"%samples[key].mid_pct
    await RenderingServer.frame_post_draw
    var page := panel.get_texture().get_image()
    page.convert(Image.FORMAT_RGB8)
    for i in range(4):
        var chosen: Image = frames[[0,1,2,6][i]]
        chosen.convert(Image.FORMAT_RGB8)
        page.blit_rect(chosen,Rect2i(922,355,356,420),Vector2i(20+i*376,98))
    check(page.save_png(OUTPUT+"comparison.png")==OK,"Cheek sheet save failed")
