"""Regression only. Never change any shader, light, filter, sampling or outline setting."""
from pathlib import Path
import sys, subprocess, math
sys.path.insert(0,str(Path(__file__).resolve().parent))
from upgrade_v62 import (ROOT,TEMP,bpy,SCENE,activate,defaults,SWAY,Vector,BASE,expressions)
from verify_v61 import render_contract
import json

assert json.loads(json.dumps(render_contract()))==BASE['style']
OUT=ROOT/'render/v62'
OUT.mkdir(exist_ok=True,parents=True)
pose=defaults()
cam=SCENE.camera=bpy.data.objects['CAM_Turn']
old='--before' in sys.argv


def shot(path,sz,aim,d,angle,z,lens=83):
    r=math.radians(angle)
    cam.location=(d*math.sin(r),-d*math.cos(r),z)
    cam.rotation_euler=(Vector(aim)-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.lens=lens
    SCENE.render.resolution_x,SCENE.render.resolution_y=sz
    SCENE.render.filepath=str(path)
    bpy.ops.render.render(write_still=True)


if not old:
    SCENE.frame_set(1)
    expressions.select(0,1)
    for i in range(30):
        shot(TEMP/f'detail_{i:02d}.png',(896,720),(0,0,1.49),1.24,i-14.5,1.52)
    subprocess.run(['ffmpeg','-loglevel','error','-y','-framerate','15','-i',str(TEMP/'detail_%02d.png'),
                    '-c:v','libx264','-crf','12','-pix_fmt','yuv420p','-movflags','+faststart',
                    str(OUT/'detail.mp4')],check=True)
activate(SWAY,pose)
for f,angle in [(39,132),(45,-132),(1,15)]:
    SCENE.frame_set(f)
    shot(TEMP/f'{"old" if old else "new"}_{f}.png',(620,660),(0,.07,.83),2.35,angle,1.07,76)
SCENE.frame_set(41)
shot(TEMP/('side_old.png' if old else 'side_new.png'),(820,900),(0,.08,1.12),3.42,95,1.16,77)
