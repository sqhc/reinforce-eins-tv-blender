"""Lay out native-size crops of the slow camera arc with the frame numbers intact."""
from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageFont

root = Path(__file__).resolve().parents[1]
version = 'v62' if '--v62' in sys.argv else 'v61'
src = root/'work/backup'/version
out = root/'render'/version
page = Image.new('RGB',(1572,1150),'#161725')
pen = ImageDraw.Draw(page)
def label(x,y,text,size,color='#eeeffb'):
    pen.text((x,y),text,font=ImageFont.load_default(size=size),fill=color)

label(25,18,'EINS     /     Outline & cel edges',33)
label(1215,23,f'V6.{version[-1]}     +     30 FRAMES',24,'#ffda66')
label(25,72,'01     Hair silhouette     /     Native pixels     /     1 degree per frame',21,'#bfc4e6')
for i in range(30):
    with Image.open(src/f'detail_{i:02d}.png') as im:
        x,y = 24+255*(i%6),110+149*(i//6)
        page.paste(im.crop((291,26,540,143)),(x,y))
        label(x,y+119,f'{i+1:02d}',17)
label(25,867,'02     Cheek shadow, collar & shoulder     /     Standard     /     EEVEE     /     2.00 px',21,'#ffda66')
for j,i in enumerate((0,9,19,29)):
    with Image.open(src/f'detail_{i:02d}.png') as im:
        x = 24+j*383
        page.paste(im.crop((113,335,490,537)),(x,906))
        label(x,1113,f'{i+1:02d}',17)
page.save(out/'rotation.png')
