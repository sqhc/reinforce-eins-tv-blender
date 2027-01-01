"""Native-pixel comparison of local motion and adjacent-frame luminance change."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageChops
import json
root=Path(__file__).resolve().parents[1]
src=root/'work/backup/v7'
out=root/'render/v7'
page=Image.new('RGB',(1600,1280),'#171926')
draw=ImageDraw.Draw(page)
def label(x,y,txt,size=20,color='#eff1ff'):
    draw.text((x,y),txt,font=ImageFont.load_default(size=size),fill=color)
label(26,20,'EINS   /   V7     +     Lip rim, cheek shadow and silhouette',33)
label(26,76,'01     Native pixels    /    30-frame camera arc    /    1 degree per frame',22,'#ffda66')
for i in range(30):
    x,y=26+258*(i%6),115+150*(i//6)
    im=Image.open(src/f'detail_{i:02d}.png')
    page.paste(im.crop((322,282,574,399)),(x,y))
    label(x,y+120,f'{i+1:02d}',16)
label(26,880,'02     Hair contour and brow    /    Before and after threshold blending',22,'#ffda66')
for j,i in enumerate((0,9,19,29)):
    x=160+355*j
    label(x,920,f'Frame {i+1:02d}',18)
    for k,tag in enumerate(('pre','detail')):
        im=Image.open(src/f'{tag}_{i:02d}.png')
        page.paste(im.crop((277,30,623,178)),(x,950+k*155))
label(26,1002,'0.00',22)
label(26,1157,'0.02',22)
page.save(out/'rotation.png')
# A diagnostic of adjacent-frame luminance changes, including physical motion.
stats={}
for region,box in [('cheek',(360,284,535,340)),('hair',(291,26,540,143))]:
    stats[region]={}
    for tag in ('pre','detail'):
        prev=None
        values=[]
        for i in range(30):
            im=Image.open(src/f'{tag}_{i:02d}.png').convert('L').crop(box)
            if prev:
                hist=ImageChops.difference(im,prev).histogram()
                values.append(sum(hist[32:]))
            prev=im
        stats[region][tag]=dict(pixels_delta_ge_32=sum(values),peak=max(values))
(root/'reports/v7/rotation.json').write_text(json.dumps(stats,indent=2)+'\n')
