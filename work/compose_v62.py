"""Assemble render regressions with scan counts, never score collisions from pixels."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import json
root=Path(__file__).resolve().parents[1]
src=root/'work/backup/v62'
out=root/'render/v62'
reports=root/'reports/v62'
before=json.loads((root/'reports/v61/after.json').read_text())
after=json.loads((reports/'scene.json').read_text())['clothing']
ink='#1b1c2b'
white='#f5f4ff'
gold='#ffda66'
mint='#89edcd'

def title(draw,point,text,size=20,fill=white):
    draw.text(point,text,fill=fill,font=ImageFont.load_default(size=size))

page=Image.new('RGB',(1620,1010),ink)
p=ImageDraw.Draw(page)
title(p,(24,14),'EINS     /     Garment clearance',34)
title(p,(1268,24),'V6.2      /      289 FRAMES',24,gold)
for j,(f,label) in enumerate([(1,'Skirt & side panels'),(39,'Right rear & side'),(45,'Left rear & side')]):
    x=24+j*380
    title(p,(x,76),f'F{f:02}     {label}',21,gold)
    for i,k in enumerate(['old','new']):
        y=116+i*438
        with Image.open(src/f'{k}_{f}.png') as im:
            page.paste(im.resize((366,390),Image.Resampling.LANCZOS),(x,y))
        title(p,(x,y+394),('V6.1','V6.2')[i]+'    /    SecondaryFlow',18)
x=1185
title(p,(x,80),'Intersecting frames',26)
title(p,(x,144),'PAIR',17,gold)
title(p,(1464,144),'V6.1',17,gold)
title(p,(1543,144),'V6.2',17,mint)
pairs=[('Right rear / side','Coat_Back_R/Coat_Side_R'),('Left rear / side','Coat_Back_L/Coat_Side_L')]
pairs += [('Skirt / '+label,'Dress_Skirt/Coat_'+key) for label,key in
          [('left side','Side_L'),('right side','Side_R'),('left rear','Back_L'),('right rear','Back_R')]]
pairs += [('Right side / leg','Coat_Side_R/Leg_R'),('Right side / stocking','Coat_Side_R/Stocking_Long_R')]
for i,(label,key) in enumerate(pairs):
    y=192+i*73
    p.line((x,y-14,1591,y-14),fill='#47495a')
    title(p,(x,y),label,20)
    for j,stats in enumerate((before,after)):
        title(p,(1465+j*80,y),str(sum(len(d.get(key,[])) for d in stats.values())),23,(white,mint)[j])
title(p,(x,820),'5 actions     /     integer frames',21,gold)
title(p,(x,863),'Evaluated triangle intersections',19)
title(p,(x,896),'No assembly exclusions',19)
page.save(out/'garments.png')
page=Image.new('RGB',(1620,460),ink)
p=ImageDraw.Draw(page)
title(p,(22,14),'Blink    /    0.50',28)
for j,a in enumerate((-30,0,30)):
    x=18+532*j
    with Image.open(out/f'half_{a}.png') as im:
        page.paste(im.crop((40,94,1080,788)).resize((520,347),Image.Resampling.LANCZOS),(x,62))
    title(p,(x,418),f'{a:+d} deg',20,gold)
page.save(out/'eyes.png')
