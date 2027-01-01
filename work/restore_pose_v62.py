"""Optional Blender Text Editor utility. Restore only six v6.2 unkeyed pose offsets."""
import bpy
from mathutils import Vector

rig = bpy.data.objects['RIG-Reinforce']
settings = {'coat_side_L_01':(165,0,0),'coat_side_L_02':(-140,0,0),
            'coat_side_R_02':(140,0,0),'coat_back_L_01':(0,28,0),
            'coat_back_R_01':(0,28,0),'hair_back_01':(0,130,0)}
for name, mm in settings.items():
    pb = rig.pose.bones[name]
    pb.location = pb.bone.matrix_local.to_3x3().inverted() @ Vector(mm)*.001
bpy.context.scene.frame_set(bpy.context.scene.frame_current)
bpy.context.view_layer.update()
