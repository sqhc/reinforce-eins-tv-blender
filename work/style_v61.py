"""Render-only inverted hulls and three-tone Standard lighting."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from upgrade_v61 import bpy, SCENE, ROOT, TEMP, STEM, Vector, report,save
from mathutils.bvhtree import BVHTree

GROUP = 'outline-group'
INK = 'TV Ink'
WIDTH = dict(Head=.0024,Hair=.0022,Coat=.0032,Skirt=.0028,Wing=.0025)


def category(o):
    if o.name == 'GEO-Head':
        return 'Head'
    if o.name == 'GEO-Dress_Skirt':
        return 'Skirt'
    for name in ('Hair','Coat','Wing'):
        if o.name.startswith('GEO-'+name+'_'):
            return name


def outlines():
    ink = bpy.data.materials.new(INK)
    ink.use_nodes = True
    ink.use_backface_culling = True
    nt = ink.node_tree
    n = nt.nodes.new('ShaderNodeEmission')
    n.inputs[0].default_value = ink.diffuse_color = (.012,.010,.025,1)
    nt.links.new(n.outputs[0],next(node for node in nt.nodes if node.type=='OUTPUT_MATERIAL').inputs[0])
    main = [o for o in SCENE.objects if category(o)]
    assert all(tuple(o.scale)==(1.,1.,1.) for o in main)
    # Use the unmodified rest surfaces, not the active action. Keep a nonzero floor.
    surfaces = {}
    for o in main:
        pts = [o.matrix_world @ v.co for v in o.data.vertices]
        surfaces[o] = BVHTree.FromPolygons(pts,[p.vertices[:] for p in o.data.polygons])
    for o in main:
        cat = category(o)
        group = o.vertex_groups.new(name=GROUP)
        near = [tree for other,tree in surfaces.items() if other != o and
                (category(other)==cat or {category(other),cat} in
                 ({'Head','Hair'},{'Coat','Hair'},{'Coat','Skirt'},{'Wing','Hair'}))]
        for v in o.data.vertices:
            p = o.matrix_world @ v.co
            d = min((dist for tree in near if (dist:=tree.find_nearest(p,.009)[3]) is not None),default=.009)
            group.add([v.index], min(1,d/.009), 'REPLACE')
        index = len(o.data.materials)
        o.data.materials.append(ink)
        mod = o.modifiers.new(INK,'SOLIDIFY')
        mod.thickness = -WIDTH[cat]
        mod.offset = -1
        mod.use_flip_normals = True
        mod.use_rim = False
        mod.vertex_group = GROUP
        mod.thickness_vertex_group = .35
        mod.material_offset = index
        mod.show_viewport = False


def style():
    SCENE.view_settings.view_transform = 'Standard'
    SCENE.render.filter_size = 2.
    SCENE.eevee.taa_render_samples = 64
    for o in SCENE.objects:
        if o.type == 'LIGHT':
            if o.name == 'LGT_Key':
                o.data.type = 'SUN'
                o.data.energy = 9.5
                o.data.color = (1,1,1)
                o.data.use_shadow = False
                o.rotation_euler = Vector((-.45,.85,-.58)).to_track_quat('-Z','Y').to_euler()
            else:
                o.hide_render = True
                o.data.energy = 0.
    for mat in bpy.data.materials:
        if mat.node_tree:
            for n in mat.node_tree.nodes:
                if n.type == 'VALTORGB':
                    r = n.color_ramp
                    assert len(r.elements)==3 and r.interpolation=='CONSTANT'
                    if mat.name in ('M_Skin','M_ClosedLash'):
                        r.elements[0].color = (.74,.66,.88,1)
                        r.elements[1].color = (.94,.89,.98,1)
    outlines()
    SCENE.render.filepath = '//render/v61/hero.png'
    bpy.context.view_layer.update()


if __name__=='__main__':
    style()
    save(STEM)
