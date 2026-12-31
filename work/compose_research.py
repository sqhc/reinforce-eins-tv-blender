"""Lay out v6 research contact sheets after research_v6.py -- --shots (Pillow >= 10.1)."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

root = Path(__file__).resolve().parents[1]
src = root / "work/backup/study_frames"
out = root / "reports/research_v6"
data = json.loads((out/"measurements.json").read_text())


def gallery(name, heading, rows, columns, caption):
    with Image.open(src/f"{name}_{rows[0][0]}_{columns[0]}.png") as first:
        w, h = first.size
    width = 40 + (w+10)*len(columns)
    page = Image.new("RGB", (width, 86+(h+86)*len(rows)), "#171a29")
    pen = ImageDraw.Draw(page)
    for x, text, color, size in ((20, heading, "#f5f6ff", 31), (width-236, "EINS    /    V6 STUDY", "#ffda66", 21)):
        pen.text((x, 16), text, fill=color, font=ImageFont.load_default(size=size))
    for row, (key,label) in enumerate(rows):
        y = 76+row*(h+86)
        pen.text((20,y),label,fill="#ffda66",font=ImageFont.load_default(size=21))
        for col, t in enumerate(columns):
            x = 20+col*(w+10)
            with Image.open(src/f"{name}_{key}_{t}.png") as image:
                page.paste(image, (x,y+30))
            pen.text((x+2,y+37+h),caption(key,t),fill="#f5f6ff",font=ImageFont.load_default(size=19))
    page.save(out/f"{name}.jpg",quality=93,subsampling=0)


def iris(angle,t):
    value = data["face"]["visible_eye"][angle]["L"]["percent"][t//5]
    return f"Blink {t/100:.2f}     /     {value:.1f}% visible"


def overlaps(row,t):
    key = "baseline" if row == "base" else "early"
    count = len(data["garments"]["transitions"]["crouch"][key]["limb_pairs"][t])
    return f"Pose {t}%     /     {count} clothing vs. leg or footwear pairs"


gallery("blink","Blink intensity and visible eye area", [("0","FRONT    /    LEFT EYE"),("30","30 DEGREES    /    LEFT EYE")],
        [0,50,75,80,85,100],iris)
gallery("crouch","Crouch transition", [("base","V6    /    ORIGINAL CONTROLS"),("early","TRIAL    /    EARLY PANEL MOTION")],
        [30,70,100],overlaps)
