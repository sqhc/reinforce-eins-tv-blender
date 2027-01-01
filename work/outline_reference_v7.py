"""Render two comparison views without changing any project files or saved cameras."""
from pathlib import Path
import sys,json,math
sys.path.insert(0,str(Path(__file__).resolve().parent))
from verify_v7 import preflight
from upgrade_v62 import bpy,SCENE,expressions,ROOT,Vector

preflight()
SCENE.frame_set(1)
expressions.select(5,1)
cam=SCENE.camera=bpy.data.objects["CAM_FaceV5"]
out=ROOT/'engine_test'/'outline'
out.mkdir(exist_ok=True)
views={}
for key,eye,at,lens,height in [
    ('head',(0,-1.10,1.54),(0,0,1.555),96,1240),
    ('coat',(.73,-3.75,.915),(0,.12,.66),78,960)]:
    cam.location=eye
    cam.rotation_euler=(Vector(at)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
    cam.data.lens=lens
    SCENE.render.resolution_x=1440
    SCENE.render.resolution_y=height
    SCENE.render.filepath=str(out/f'blender_{key}.png')
    bpy.ops.render.render(write_still=True)
    def gltf(p):
        return [p[0],p[2],-p[1]]
    views[key]=dict(position=gltf(eye),target=gltf(at),width=1440,height=height,
                    horizontal_fov_deg=math.degrees(2*math.atan(cam.data.sensor_width/(2*lens))),
                    focal_mm=lens,sensor_mm=cam.data.sensor_width)
(out/'cameras.json').write_text(json.dumps(views,indent=2)+'\n')
