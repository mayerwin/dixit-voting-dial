"""Comparison sheet of the layout options: rows = options, columns = window close-ups + disc."""
from PIL import Image, ImageDraw, ImageFont
import os

OPTS = [
    ("opt_A", "A  as sliced: gap 0.6", "digits 8.4 mm, '10' 8.6 mm"),
    ("opt_B", "B  '10' kerned tight (gap 0)", "digits 8.6 mm, '10' 8.8 mm"),
    ("opt_C", "C  tight + '10' 10% narrower", "digits 9.3 mm, '10' 9.5 mm"),
    ("opt_D", "D  '10' at 85% size", "digits 10.0 mm, '10' 8.7 mm"),
    ("opt_E", "E  '10' 90% size, 8% narrower, tight", "digits 10.2 mm, '10' 9.3 mm"),
]
NUMS = [1, 6, 8, 10]
S, D, LW = 300, 300, 400
font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 22)
small = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 18)
W = LW + S * len(NUMS) + D
sheet = Image.new("RGB", (W, 40 + S * len(OPTS)), (255, 255, 255))
dr = ImageDraw.Draw(sheet)
for j, n in enumerate(NUMS):
    dr.text((LW + j * S + S // 2 - 30, 8), f"window: {n}", fill=(0, 0, 0), font=small)
dr.text((LW + len(NUMS) * S + 90, 8), "disc", fill=(0, 0, 0), font=small)
for i, (d, t1, t2) in enumerate(OPTS):
    y = 40 + i * S
    dr.text((12, y + S // 2 - 30), t1, fill=(0, 0, 0), font=font)
    dr.text((12, y + S // 2 + 5), t2, fill=(80, 80, 80), font=small)
    for j, n in enumerate(NUMS):
        im = Image.open(os.path.join(d, f"render_window_{n}.png")).convert("RGB").resize((S, S))
        sheet.paste(im, (LW + j * S, y))
    im = Image.open(os.path.join(d, "render_disc_top.png")).convert("RGB").resize((D, D))
    sheet.paste(im, (LW + len(NUMS) * S, y))
    dr.line((0, y, W, y), fill=(200, 200, 200))
sheet.save("options_sheet.png")
print(sheet.size)
