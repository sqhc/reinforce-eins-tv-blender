"""Render the same 30-frame arc before and after the local threshold treatment."""
from pathlib import Path
import math,sys,subprocess
sys.path.insert(0,str(Path(__file__).resolve().parent))
from mouth_v7 import TEMP,ROOT,bpy,SCENE,Vector,expressions
from verify_v7 import contract

contract()
out=ROOT/'render/v7'
out.mkdir(exist_ok=True,parents=True)
pre='--before' in sys.argv


def shot(path,sz):
    SCENE.render.resolution_x,SCENE.render.resolution_y=sz
    SCENE.render.filepath=str(path)
    bpy.ops.render.render(write_still=True)


def aim(target,distance,angle,height,lens):
    a=math.radians(angle)
    cam.location=(distance*math.sin(a),-distance*math.cos(a),height)
    cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.lens=lens


SCENE.frame_set(1)
expressions.select(0,1)
if '--baseline-arc' in sys.argv:
    cam=SCENE.camera=bpy.data.objects['CAM_Turn']
    for i in range(30):
        aim((0,0,1.49),1.24,i-14.5,1.52,83)
        shot(TEMP/f'detail_{i:02d}.png',(896,720))
    sys.exit(0)
if '--regression' in sys.argv:
    assert SCENE.eevee.taa_render_samples==64
    nodes=[m.node_tree.nodes['TV Edge'] for m in bpy.data.materials
           if m.node_tree and 'TV Edge' in m.node_tree.nodes]
    assert len(nodes)==23 and all(abs(n.inputs['Softness'].default_value-.02)<1e-6 for n in nodes)
    cam=SCENE.camera=bpy.data.objects['CAM_FaceV5']
    for preset,name in ((0,'neutral_close'),(5,'open_close')):
        expressions.select(preset,1)
        aim((0,-.055,1.52),.60,0,1.513,96)
        shot(out/(name+'.png'),(1440,1240))
    expressions.select(0,1)
    cam=SCENE.camera=bpy.data.objects['CAM_Turn']
    for i in range(30):
        aim((0,0,1.49),1.24,i-14.5,1.52,83)
        shot(TEMP/f'regression_{i:02d}.png',(896,720))
    sys.exit(0)
if not pre:
    SCENE.camera=bpy.data.objects['CAM_Hero']
    shot(out/'neutral.png',(1800,1800))
    cam=SCENE.camera=bpy.data.objects['CAM_FaceV5']
    for i,t,name,angle in [(5,1,'open',9),(1,.5,'blink_half',0),(0,1,'rest',0)]:
        expressions.select(i,t)
        aim((0,-.04,1.532),.66,angle,1.521,88)
        shot(out/(name+'.png'),(1344,1140))
    expressions.select(5,1)
    aim((0,-.064,1.496),.56,-16,1.51,172)
    shot(out/'open_detail.png',(1080,640))
    expressions.select(0,1)
cam=SCENE.camera=bpy.data.objects['CAM_Turn']
tag='pre' if pre else 'detail'
for i in range(30):
    aim((0,0,1.49),1.24,i-14.5,1.52,83)
    shot(TEMP/f'{tag}_{i:02d}.png',(896,720))
if not pre:
    for a in [0,90,180,270]:
        aim((0,0,1.04),5.4,a,1.1,68)
        shot(TEMP/f'contour_{a}.png',(1350,1350))
    subprocess.run(['ffmpeg','-loglevel','error','-y','-framerate','15','-i',str(TEMP/'detail_%02d.png'),
                    '-c:v','libx264','-crf','12','-pix_fmt','yuv420p','-movflags','+faststart',
                    str(out/'detail.mp4')],check=True)
