"""Render 30 frames for the full orbit and a slower native-resolution contour check."""
from pathlib import Path
import math,sys,subprocess
sys.path.insert(0,str(Path(__file__).resolve().parent))
from upgrade_v61 import bpy, SCENE, expressions, ROOT, TEMP, Vector

OUT = ROOT/'render/v61'
OUT.mkdir(exist_ok=True,parents=True)


def shot(path,size):
    SCENE.render.resolution_x,SCENE.render.resolution_y = size
    SCENE.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def aim(cam,target,distance,angle,height):
    cam.location = (distance*math.sin(angle),-distance*math.cos(angle),height)
    cam.rotation_euler = (Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()


SCENE.frame_set(1)
expressions.select(0,1)
shot(OUT/'hero.png',(1800,1800))
cam = SCENE.camera = bpy.data.objects['CAM_FaceV5']
aim(cam,(0,-.02,1.55),.76,0,1.555)
cam.data.lens = 81
for strength,name in [(.5,'blink_half'),(1,'blink_full'),(0,'neutral')]:
    expressions.select(1,strength)
    shot(OUT/(name+'.png'),(1200,1080))
expressions.select(0,1)
cam = SCENE.camera = bpy.data.objects['CAM_Turn']
TEMP.mkdir(exist_ok=True,parents=True)
for clip in ('orbit','detail'):
    for i in range(30):
        if clip=='orbit':
            cam.data.lens = 68
            aim(cam,(0,0,1.05),5.2,math.tau*i/30,1.13)
            size = (960,960)
        else:
            cam.data.lens = 83
            aim(cam,(0,0,1.49),1.24,math.radians(i-14.5),1.52)
            size = (896,720)
        shot(TEMP/f'{clip}_{i:02d}.png',size)
    subprocess.run(['ffmpeg','-loglevel','error','-y','-framerate','15','-i',str(TEMP/(clip+'_%02d.png')),
                    '-c:v','libx264','-crf','12','-pix_fmt','yuv420p','-movflags','+faststart',
                    str(OUT/(clip+'.mp4'))],check=True)
