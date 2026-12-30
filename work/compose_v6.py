"""Lay out the rendered stills using the same Pillow workflow as compose.py."""
from pathlib import Path
from shutil import copyfile
from PIL import Image, ImageDraw, ImageFont

root = Path(__file__).resolve().parents[1]
render = root / "render"
final = render / "final"


def sheet(path, title, files, names, cols, size):
    gap = 16
    rows = (len(files) + cols - 1) // cols
    w = cols*(size+gap)+gap
    h = 86 + rows*(size+65)
    page = Image.new("RGB", (w, h), "#111321")
    draw = ImageDraw.Draw(page)
    draw.text((gap+4, 22), title, font=ImageFont.load_default(size=32), fill="#fff6e8")
    for i, (file, label) in enumerate(zip(files, names, strict=True)):
        x, y = gap+(i%cols)*(size+gap), 86+(i//cols)*(size+65)
        with Image.open(file) as src:
            im = src.convert("RGB")
            im.thumbnail((size, size), Image.Resampling.LANCZOS)
            page.paste(im, (x+(size-im.width)//2, y+(size-im.height)//2))
        draw.text((x+3, y+size+10), f"{i:02d}", font=ImageFont.load_default(size=22), fill="#ffda66")
        draw.text((x+46, y+size+10), label, font=ImageFont.load_default(size=22), fill="#f5f3ff")
    page.save(path)


presets = ["Neutral", "Blink", "Squint", "Wide", "Smile", "Open", "Joy", "Surprise"]
sheet(final/"expression_sheet_v6.png", "REINFORCE EINS    /    Expressions     +     Intensity 1.0",
      [render/"face"/f"v6_{k.lower()}.png" for k in presets], presets, 4, 420)
copyfile(render/"face/v6_neutral.png", final/"expression.png")
views = ["front", "three_quarter", "side", "back"]
sheet(final/"contact_sheet.png", "REINFORCE EINS    /    TV     +     EEVEE",
      [render/"qc"/(k+".png") for k in views], ["Front", "Three-quarter", "Side", "Back"], 2, 720)
sheet(final/"compare_ref.png", "REINFORCE EINS    /    Costume",
      [root/"ca43c8f8d8527eaec30a053605c2027d.jpg", render/"qc/front.png"],
      ["Supplied reference", "v6   /   Front"], 2, 840)
sheet(render/"rig/pose_sheet.png", "REINFORCE EINS    /    Rig",
      sorted((render/"rig").glob("pose_[1-8]_*.png")),
      ["Rest", "Arms up", "Crouch", "Wing flap", "IK", "Hands & skirt", "IK crouch", "IK reach"], 4, 420)
