#!/usr/bin/env python3
"""SWAPBACK square logo: two swap arrows around a held unit, dark navy brand."""
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
S = 1024
img = Image.new("RGB", (S, S), (13, 20, 38))
d = ImageDraw.Draw(img)
ACC = (140, 200, 255)
GOLD = (255, 220, 120)
GREEN = (150, 240, 170)
FG = (232, 238, 252)

# rounded square frame
d.rounded_rectangle([70, 70, S - 70, S - 70], radius=90, outline=ACC, width=14)
# swap arrows (two arcs with arrowheads)
d.arc([250, 250, 774, 774], start=300, end=140, fill=GOLD, width=42)
d.arc([250, 250, 774, 774], start=120, end=320, fill=GREEN, width=42)
d.polygon([(790, 330), (700, 260), (690, 380)], fill=GOLD)
d.polygon([(234, 694), (324, 764), (334, 644)], fill=GREEN)
# held unit box in the middle
d.rounded_rectangle([392, 392, 632, 632], radius=36, fill=(24, 38, 70), outline=FG, width=10)
d.line([(392, 470), (632, 470)], fill=FG, width=8)
d.line([(512, 392), (512, 470)], fill=FG, width=8)


def font(sz, bold=True):
    p = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    return ImageFont.truetype(p, sz)


text = "SWAPBACK"
f = font(96)
w = d.textlength(text, font=f)
d.text(((S - w) / 2, 820), text, font=f, fill=FG)
out = os.path.join(ROOT, "swapback-logo.png")
img.save(out)
print(out)
