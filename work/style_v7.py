"""Feather only the two boundaries of each existing Constant ramp in EEVEE."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from mouth_v7 import bpy,SCENE,OUT,record,save
from verify_v7 import contract,sha,read
import bmesh


def edges():
    objects={}
    for ob in SCENE.objects:
        if 'TV Ink' not in ob.modifiers:
            continue
        bm=bmesh.new()
        bm.from_mesh(ob.data)
        uv=bm.loops.layers.uv.active
        split=0
        for e in bm.edges:
            if uv and any(len({tuple(round(x,6) for x in loop[uv].uv) for loop in v.link_loops
                              if loop.face in e.link_faces})>1 for v in e.verts):
                split+=1
        objects[ob.name]=dict(boundary=sum(e.is_boundary for e in bm.edges),
                              sharp=sum(not e.smooth for e in bm.edges),
                              flat=sum(not f.smooth for f in bm.faces),
                              marked_seams=sum(e.seam for e in bm.edges),split_uv_edges=split,
                              thickness_m=round(abs(ob.modifiers['TV Ink'].thickness),6))
        bm.free()
    return objects


def feather():
    group=bpy.data.node_groups.new('TV | Band edge softness','ShaderNodeTree')
    for label,kind in [('Light','Float'),('Bands','Color'),('Softness','Float'),
                       ('Edge A','Float'),('Mid A','Color'),('Edge B','Float'),('Mid B','Color')]:
        socket=group.interface.new_socket(name=label,in_out='INPUT',socket_type='NodeSocket'+kind)
        if label=='Softness':
            socket.default_value=.02
            socket.min_value=0
            socket.max_value=.1
    group.interface.new_socket(name='Color',in_out='OUTPUT',socket_type='NodeSocketColor')
    link=group.links.new
    def node(t,x,y):
        n=group.nodes.new(t)
        n.location=(x,y)
        return n
    def math(op,x,y,*args,clip=False):
        n=node('ShaderNodeMath',x,y)
        n.operation=op
        n.use_clamp=clip
        for a,s in zip(args,n.inputs):
            if isinstance(a,float):s.default_value=a
            else:link(a,s)
        return n.outputs[0]
    ins=node('NodeGroupInput',-1060,0).outputs
    color=ins['Bands']
    width=math('MAXIMUM',-840,-100,ins['Softness'],1e-7)
    for i,tag in enumerate(('A','B')):
        y=340-650*i
        diff=math('SUBTRACT',-840,y,ins['Light'],ins['Edge '+tag])
        d=math('ABSOLUTE',-650,y,diff)
        relative=math('DIVIDE',-460,y,d,width)
        w=math('MULTIPLY_ADD',-270,y,relative,-2.,1.,clip=True)
        # At the threshold the two sides share their average. Outside half the
        # requested width the original Constant result passes through exactly.
        factor=math('MULTIPLY',-80,y,w,w)
        mix=node('ShaderNodeMixRGB',130+i*200,y)
        link(factor,mix.inputs[0])
        link(color,mix.inputs[1])
        link(ins['Mid '+tag],mix.inputs[2])
        color=mix.outputs[0]
    link(color,node('NodeGroupOutput',580,0).inputs[0])
    return group


def apply():
    assert read('scene')['sha256']==sha()
    for ext in ('glb','fbx'):
        assert not any(row['hits'] for row in read(ext)['scan'].values())
    contract()
    info=edges()
    group=feather()
    colors={}
    for mat in bpy.data.materials:
        nt=mat.node_tree
        if not nt:continue
        for ramp in [n for n in nt.nodes if n.type=='VALTORGB']:
            source=ramp.inputs[0].links[0].from_socket
            assert source.node.type=='SHADERTORGB'
            target,=[l.to_socket for l in ramp.outputs[0].links]
            stops=ramp.color_ramp.elements
            rgb=[round(x,2) for x in stops[0].color[:3]]
            assert rgb==([.74,.66,.88] if mat.name in ('M_Skin','M_ClosedLash') else [.34,.36,.48])
            colors[mat.name]=rgb
            n=nt.nodes.new('ShaderNodeGroup')
            n.node_tree=group
            n.name='TV Edge'
            n.location=(-155,240)
            n.width=190
            n.inputs['Softness'].default_value=.02
            nt.links.new(source,n.inputs['Light'])
            nt.links.new(ramp.outputs[0],n.inputs['Bands'])
            for i,tag in enumerate(('A','B')):
                n.inputs['Edge '+tag].default_value=stops[i+1].position
                n.inputs['Mid '+tag].default_value=[(x+y)*.5 for x,y in zip(stops[i].color,stops[i+1].color)]
            for other in nt.nodes:
                if other!=n and other.location.x>=-120:
                    other.location.x+=240
            nt.links.new(n.outputs[0],target)
    assert len(colors)==23
    record('style',dict(softness_before=0,softness_after=.02,native_softness=False,
                        linear_shadow=colors,outline=info))
    print('UV splits',[(n,d['split_uv_edges']) for n,d in info.items() if d['split_uv_edges']])
    SCENE.render.filepath='//render/v7/neutral.png'
    contract()
    save()


if __name__=='__main__':
    apply()
