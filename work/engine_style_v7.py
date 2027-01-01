"""Read original material data, never save scene or export."""
import sys,json,struct,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from engine_v7 import bpy,ROOT,OUT,Vector,preflight
from io_scene_fbx import parse_fbx
preflight()
sun=bpy.data.objects['LGT_Key']
d=(sun.matrix_world.to_3x3() @ Vector((0,0,1))).normalized()
data=dict(toward_sun_blender=list(d),toward_sun_godot=[d.x,d.z,-d.y],
          energy=sun.data.energy,color=list(sun.data.color),ramps={})
for m in bpy.data.materials:
    if m.node_tree and 'TV Edge' in m.node_tree.nodes:
        edge=m.node_tree.nodes['TV Edge']
        ramp=edge.inputs['Bands'].links[0].from_node.color_ramp
        data['ramps'][m.name]=dict(stops=[[round(e.position,5),*[round(x,5) for x in e.color[:3]]]
                                         for e in ramp.elements],softness=round(edge.inputs['Softness'].default_value,4))
glb=ROOT/'export/Reinforce_Eins_TV.glb'
b=glb.read_bytes()
doc=json.loads(b[20:20+struct.unpack_from('<I',b,12)[0]])
data['glb']=dict(sha256=hashlib.sha256(b).hexdigest(),extensions=doc['extensionsUsed'],
                 materials=doc['materials'],images=[i.get('name') for i in doc['images']])
fbx=glb.with_suffix('.fbx')
root,version=parse_fbx.parse(str(fbx))
def children(node,key):
    return [c for c in node.elems if c.id==key.encode()]
def name(raw):
    return raw.split(b'\x00')[0].decode()
objects=children(root,'Objects')[0]
mats={}
for m in children(objects,'Material'):
    label=name(m.props[1])
    row=dict(shading=children(m,'ShadingModel')[0].props[0].decode())
    for prop in children(children(m,'Properties70')[0],'P'):
        key=prop.props[0].decode()
        if key in ('DiffuseColor','DiffuseFactor','EmissiveColor','EmissiveFactor','ShadingModel','SpecularColor'):
            row[key]=[name(x) if isinstance(x,bytes) else x for x in prop.props[4:]]
    mats[label]=row
data['fbx']=dict(sha256=hashlib.sha256(fbx.read_bytes()).hexdigest(),version=version,materials=mats,
                 textures=[name(t.props[1]) for t in children(objects,'Texture')])
print(data['toward_sun_godot'],data['energy'],data['color'],len(mats),mats.get('M_Skin'),data['ramps']['M_Skin'])
(OUT/'engine_style.json').write_text(json.dumps(data,indent=2)+'\n')
