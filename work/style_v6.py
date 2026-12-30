"""TV costume and three-tone EEVEE materials. All edits use the existing vertices."""
import math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import bpy
import numpy as np
from lib import hex_lin

PALETTE = {
    "Hair": "e2e4f6", "HeadFeather": "f5f3ff", "Brow": "82778c", "Skin": "ffe6d7",
    "EyeWhite": "fffafa", "Iris": "a31c2d", "Pupil": "280d1a", "Lash": "221827",
    "Mouth": "803b48", "Dress": "212339", "Dress2": "343855", "White": "f2f3ff",
    "Gold": "ffda66", "CoatLining": "151426", "Stocking": "242437", "Boot": "24263f",
    "Wing": "19182a", "WingCovert": "26253b", "AntiqueGold": "9d682a",
}


def mesh(name):
    return bpy.data.objects["GEO-" + name].data


def paint(name, material):
    mesh(name).materials[0] = bpy.data.materials["M_" + material]


def fabric(name, regions):
    """A packed sRGB cloth print shared by the cel shader and export Principled shader."""
    mat = bpy.data.materials["M_Dress"].copy()
    mat.name = "M_" + name
    n = 1024
    u, v = np.meshgrid((np.arange(n) + 0.5) / n, (np.arange(n) + 0.5) / n)
    rgba = np.ones((n, n, 4), dtype=np.float32)
    for mask, color in regions(u, v):
        rgba[mask, :3] = np.array(list(bytes.fromhex(color))) / 255
    image = bpy.data.images.new(name + ".png", width=n, height=n, alpha=False)
    image.pixels.foreach_set(rgba.ravel())
    image.update()
    image.pack()
    tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = image
    tex.extension = 'EXTEND'
    tex.location = (-850, 420)
    return mat


def uv_map(me, coords):
    uv = me.uv_layers.new(name="TV")
    for loop in me.loops:
        uv.data[loop.index].uv = coords[loop.vertex_index]


def bodice(u, v):
    # Planar coordinates in mm. White bolero piping, tapered gold inlay and waist chevron.
    x, z = abs(u - 0.5)*400, v*450 + 975
    edge = 56 + (1380-z)*0.26
    hem = 1164 - 0.16*x
    cape = (x > edge) & (z > hem)
    yield u >= 0, "1d1d2d"
    yield cape, "363a5b"
    yield cape & ((x < edge + 7) | (z < hem + 8)), "f5f4ff"
    yield (x < (z-1250)*0.28) & (z > 1250), "121322"
    yield (abs(x-(z-1250)*0.28) < 4) & (z > 1246), "feda64"
    yield (abs(z - (1128 - 0.23*x)) < 5) & (x > 34), "feda64"


def peplum(u, v):
    x, z = abs(u-0.5)*480, v*260 + 760
    edge = (1012-z)*0.46
    hem = 908 + 0.15*x
    panel = (x > edge) & (z > hem)
    yield u >= 0, "252537"
    yield panel, "333755"
    yield panel & ((x < edge + 8) | (z < hem + 11)), "ffdb66"
    yield z < 796, "151525"


def coat(u, v):
    yield u >= 0, "313551"
    yield (u > 0.56 + 0.27*v), "252740"
    yield (u < 0.06) | (v < 0.023), "ffdb66"
    yield (u < 0.012) | (v < 0.004), "bb8036"


def closed_lash(u, v):
    # Project the same line onto both surfaces of the original v5 blink card.
    x = abs(u-0.5)*2
    yield u >= 0, "ffe6d7"
    yield (x < 0.79) & (abs(v - 0.435 - 0.16*x*x) < 0.05*(1-(x/0.79)**4)), "221827"


def face_detail():
    bpy.data.objects["GEO-Mouth"].location.y -= 0.003
    lid = fabric("ClosedLash", closed_lash)
    for side in ("L", "R"):
        card = mesh("BlinkLid_"+side)
        uv_map(card, [(0.5+(abs(v.co.x)-0.04005)/0.054, 0.5+(v.co.z-1.548)/0.031)
                      for v in card.vertices])
        card.materials[0] = lid
        for poly in card.polygons:
            poly.material_index = 0
        for row in ("Up", "Dn"):
            obj = bpy.data.objects[f"GEO-Eyelid_{row}_{side}"]
            obj.location.y -= 0.003
            # The separate upper lash already supplies the dark contour.
            for poly in obj.data.polygons:
                poly.material_index = 0


def tailor():
    body = mesh("Dress_Bodice")
    for vert in body.vertices:
        p = vert.co
        # Bring the neckline over the torso and under the standing collar.
        t = max(0, min(1, (p.z-1.26)/0.09))
        p.x *= 1 + 0.19*t
        p.y *= 1 + 0.14*t
    body.update()
    uv_map(body, [(0.5+p.co.x/0.4, (p.co.z-0.975)/0.45) for p in body.vertices])
    body.materials[0] = fabric("Bolero", bodice)
    shell = BVHTree.FromPolygons([p.co for p in body.vertices], [p.vertices[:] for p in body.polygons])

    # Each of the existing gold cords has 11 rings. Drape both around a long diamond.
    for line in range(3):
        me = mesh(f"Dress_TrimX_{line}")
        for vert in me.vertices:
            j = vert.index
            if line == 2:
                k = j % 22 // 2
                x, z = vert.co.x * 1.22, 1.407 - 0.0159*k
                depth = 0 if j < 22 else 0.0013
            else:
                k, a = j // 8, j % 8 * math.tau / 8
                z = 1.251 - 0.0205*k
                x = (2*line-1) * (0.038 * min(k/6, (10-k)/4) + 0.002)
                x += 0.0048*math.cos(a)
                depth = 0.0022*math.sin(a)
            hit = shell.ray_cast((x, -0.35, z), (0, 1, 0))[0]
            vert.co = (x, hit.y - 0.004 + depth, z)
        me.update()
    skirt = mesh("Dress_Skirt")
    for vert in skirt.vertices:
        p = vert.co
        t = (1.005 - p.z)/0.22
        fold = 1 + 0.029*t*math.cos(10*math.atan2(p.y, p.x))
        p.x *= fold * (1 + 0.06*t)
        p.y *= fold
    uv_map(skirt, [(0.5+p.co.x/0.48, (p.co.z-0.760)/0.26) for p in skirt.vertices])
    skirt.materials[0] = fabric("Peplum", peplum)
    paint("Belt", "Gold")
    for i in range(6):
        paint(f"Belt_Stud_{i}", "AntiqueGold")
    hem = fabric("Mantle", coat)
    for side, sign in (("L", 1), ("R", -1)):
        # Outer face of each side panel sweeps from the waist towards the ankle.
        for section, cols, rows in (("Side", 2, 10), ("Back", 6, 12)):
            me = mesh(f"Coat_{section}_{side}")
            coords = []
            for vert in me.vertices:
                p = vert.co
                row, col = divmod(vert.index % (cols*rows), cols)
                t, u = row/(rows-1), col/(cols-1)
                if section == "Side":
                    p.x += sign * (0.145*t*t + (0.10*t + 0.035)*u - 0.007*(1-t))
                    p.y += -0.055*(1-u) + t*(0.085+0.11*u)
                    p.z += 0.122*t*u
                else:
                    p.x += sign * (0.19*t*t*u - 0.016*(1-u))
                    p.y += t*(0.09+0.035*math.sin(2*math.pi*u))
                    p.z += t*(0.16 - 0.115*math.sin(math.pi*u))
                coords.append((u, 1-t))
            me.update()
            uv_map(me, coords)
            # Material assignment in v5 differs by panel winding.
            for poly in me.polygons:
                poly.material_index = int(poly.normal.y > 0) if section == "Side" else int(poly.normal.y < 0)
            me.materials[0] = hem
        paint("Dress_Sleeve_"+side, "Dress2")
        paint("Dress_Shoulder_"+side, "Dress2")
        glove = mesh("Hand_"+side)
        glove.materials.append(bpy.data.materials["M_Gold"])
        for poly in glove.polygons:
            if 0.842 < poly.center.z < 0.865:
                poly.material_index = 1
        paint("Glove_Trim_"+side, "White")
        sleeve = mesh("Dress_Sleeve_"+side)
        sleeve.materials.append(bpy.data.materials["M_White"])
        for poly in sleeve.polygons:
            if min((j % 120)//20 for j in poly.vertices) >= 4:
                poly.material_index = 1
        for v in mesh("Dress_Shoulder_"+side).vertices:
            p = v.co
            p.x = sign*0.153 + (p.x-sign*0.165)*1.16
            p.z = 1.335 + (p.z-1.344)*0.88
            p.y *= 1.40
        # Follow the cheek and arc around the shoulder instead of ending inside it.
        for v in mesh("Hair_Front_"+side).vertices:
            t = (1.60-v.co.z)/0.44
            v.co.x += sign*(0.024*math.sin(t*math.pi) - 0.021)
            v.co.y -= 0.072*math.sin(t*2.4)+0.014
            v.co.z += 0.041*max(0, 1-t)**3
        for j in range(2):
            for v in mesh(f"Hair_Side_{side}_{j}").vertices:
                t = (1.61-v.co.z)/0.46
                v.co.x += sign*(-0.035*(1-t)**3 + 0.04*math.sin(3.4*t))
                v.co.y += 0.058*t
                v.co.z += 0.022*max(0, 1-t)**3
        # Pull the membranes inside the feather silhouette.
        for tag, x, z in (("Upper", 0.07, 1.29), ("Lower", 0.08, 1.18)):
            for v in mesh(f"Wing_{tag}_{side}_Backing").vertices:
                p = v.co
                p.x = sign*x + (p.x-sign*x)*0.68
                p.z = z + (p.z-z)*0.68
                p.y = 0.09 + (p.y-0.09)*0.78
    for i in range(7):
        for v in mesh(f"Hair_Back_{i}").vertices:
            t = (1.655-v.co.z)/0.7
            v.co.x *= 1 - 0.49*(1-t)**4 + 0.42*math.sin(t*3.14)
            v.co.z -= 0.20*t
    for i in range(3):
        for v in mesh(f"Hair_Feather_{i}").vertices:
            t = (v.co.z-1.642)/0.13
            v.co.x -= (i-1)*0.055*t
            v.co.z -= (0.012 + i*0.026)*t


def cel(mat, color):
    tree = mat.node_tree
    nodes, link = tree.nodes, tree.links.new
    def node(kind, x, y):
        n = nodes.new("ShaderNode" + kind)
        n.location = (x, y)
        return n
    bs = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
    bs.location = (-450, -200)
    base = (*hex_lin(color), 1)
    mat.diffuse_color = base
    bs.inputs["Base Color"].default_value = base
    bs.inputs["Metallic"].default_value = 0.28 if mat.name == "M_Gold" else 0
    bs.inputs["Roughness"].default_value = 0.73
    bs.inputs["Specular IOR Level"].default_value = 0.05
    tex = next((n for n in nodes if n.type == 'TEX_IMAGE'), None)
    if tex:
        link(tex.outputs[0], bs.inputs["Base Color"])
    diffuse = node("BsdfDiffuse", -850, 100)
    diffuse.inputs[0].default_value = (1, 1, 1, 1)
    light = node("ShaderToRGB", -650, 100)
    link(diffuse.outputs[0], light.inputs[0])
    diffuse.inputs[0].default_value = (0.30, 0.30, 0.30, 1)
    ramp = node("ValToRGB", -440, 200)
    link(light.outputs[0], ramp.inputs[0])
    r = ramp.color_ramp
    r.interpolation = 'CONSTANT'
    r.elements[0].color = (0.34, 0.36, 0.48, 1)
    r.elements[1].position = 0.72
    r.elements[1].color = (1, 1, 1, 1)
    r.elements.new(0.36).color = (0.67, 0.70, 0.81, 1)
    if mat.name in ("M_Skin", "M_ClosedLash"):
        r.elements[0].color = (0.83, 0.60, 0.57, 1)
        r.elements[1].color = (0.96, 0.87, 0.83, 1)
    mix = node("MixRGB", -120, 240)
    mix.blend_type = 'MULTIPLY'
    mix.inputs[0].default_value = 1
    mix.inputs[1].default_value = base
    if tex:
        link(tex.outputs[0], mix.inputs[1])
    link(ramp.outputs[0], mix.inputs[2])
    emit = node("Emission", 110, 240)
    link(mix.outputs[0], emit.inputs[0])
    output = next(n for n in nodes if n.type == 'OUTPUT_MATERIAL')
    output.location = (340, 240)
    link(emit.outputs[0], output.inputs[0])


def apply():
    bpy.data.materials["M_Gold"].copy().name = "M_AntiqueGold"
    tailor()
    face_detail()
    for mat in bpy.data.materials:
        if mat.name[2:] in PALETTE or mat.name in ("M_Bolero", "M_Peplum", "M_Mantle", "M_ClosedLash"):
            cel(mat, PALETTE.get(mat.name[2:], "ffffff"))
    for ob in bpy.data.objects:
        if ob.name.startswith("GEO-Wing_") and "_F" in ob.name:
            me = ob.data
            me.materials.append(bpy.data.materials["M_WingCovert"])
            for p in me.polygons:
                if p.index % 12 in (0, 1, 10, 11):
                    p.material_index = 1
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.view_settings.view_transform = "Standard"
    sc.eevee.taa_render_samples = 32
    sc.render.image_settings.file_format = 'PNG'
    sc.render.film_transparent = False
    sc.world.node_tree.nodes.get("Background").inputs[0].default_value = (0.58, 0.64, 0.79, 1)
    sc.world.node_tree.nodes.get("Background").inputs[1].default_value = 0.8
    cam = bpy.data.objects["CAM_Hero"]
    cam.location = (1.35, -5.35, 1.25)
    cam.rotation_euler = (Vector((0, 0, 1.06))-cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = 74
    sc.camera = cam
    sc.render.resolution_x = sc.render.resolution_y = 1600
    sc.render.resolution_percentage = 100
    sc.render.filepath = "//render/final/hero.png"
