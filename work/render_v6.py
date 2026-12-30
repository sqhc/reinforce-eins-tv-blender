"""Render the saved EEVEE look and the actual driven presets without saving scene state."""
from math import sin, cos, tau
from mathutils import Vector
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys
import bpy

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "work"))
import expressions

scene = bpy.context.scene
rig = bpy.data.objects[expressions.RIG]
out = root / "render"


def shot(path, camera, width, height, pos=None, target=None, lens=None):
    cam = scene.camera = bpy.data.objects["CAM_" + camera]
    if pos:
        cam.location = pos
        cam.rotation_euler = (Vector(target)-cam.location).to_track_quat('-Z', 'Y').to_euler()
    if lens:
        cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.filepath = str(out / path)
    bpy.ops.render.render(write_still=True)


scene.frame_set(1)
expressions.select(0, 1.0)
shot("final/hero.png", "Hero", 1600, 1600)
shot("final/portrait.png", "Portrait", 1200, 1400, (0.52,-2.17,1.52), (0,0,1.29), 82)
shot("final/lower_body.png", "Lower", 1100, 1100, (0.24,-2.4,0.48), (0,0,0.415), 88)
for label, cam in (("front", "Front"), ("back", "Back"), ("side", "Side"), ("three_quarter", "ThreeQ")):
    shot("qc/" + label + ".png", cam, 1200, 1200, lens=65)
for i, (name, _) in enumerate(expressions.PRESETS):
    expressions.select(i)
    shot("face/v6_"+name.lower()+".png", "FaceV5", 800, 800, (0,-0.72,1.555), (0,-0.02,1.548), 85)
expressions.select(0)
if "--movies" in sys.argv:
    scene.eevee.taa_render_samples = 12
    for clip in ("turntable", "secondary"):
        with TemporaryDirectory() as d:
            if clip == "secondary":
                for track in rig.animation_data.nla_tracks:
                    track.mute = True
                rig.animation_data.action = bpy.data.actions["SecondaryFlow"]
            for i in range(48):
                if clip == "turntable":
                    angle = tau*i/48
                    pos = (5.2*sin(angle), -5.2*cos(angle), 1.1)
                else:
                    scene.frame_set(1+2*i)
                    pos = (3.3,-4.0,1.30)
                shot(Path(d)/f"{i:03d}.png", "Turn", 960, 960, pos, (0,0,1.05), 68)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", "24", "-i", d+"/%03d.png",
                            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", "-movflags", "+faststart",
                            str(out / "anim" / (clip+".mp4"))], check=True)
