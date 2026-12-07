"""Draws the Sweet Arrows profile picture for TikTok, Instagram and YouTube: the app icon's star and arrow,
rearranged so everything sits inside the circle those apps crop to.

Run: python3 Tools/Icon/make_profile.py
Writes docs/promo/profile.png (1080 x 1080) and docs/promo/profile-preview.png (how it looks as a circle).
"""
import os

from PIL import Image, ImageDraw

HERE = os.path.dirname(__file__)
with open(os.path.join(HERE, "make_icon.py")) as f:
    source = f.read()
exec(source.split("img = D().resize")[0])  # the icon's helpers, without writing the icon

OUT = 1080


def profile():
    img = sky((61, 200, 170), (160, 120, 255), cx=0.5, cy=0.5)
    d = ImageDraw.Draw(img)
    long_arrow(d, (W * 0.18, W * 0.78), (W * 0.84, W * 0.2), W * 0.052)
    candy(img, 'star', COL['lemon'], W * 0.44, W * 0.57, W * 0.225, face=True)
    for (k, c, x, y, rr) in [('circle', COL['pink'], 0.24, 0.27, 0.065), ('diamond', COL['blue'], 0.84, 0.6, 0.055),
                             ('drop', COL['orange'], 0.5, 0.86, 0.055), ('circle', COL['mint'], 0.74, 0.82, 0.06)]:
        candy(img, k, c, W * x, W * y, W * rr)
    d = ImageDraw.Draw(img)
    sparkles(d, [(0.52, 0.13, 0.028), (0.14, 0.5, 0.024), (0.3, 0.9, 0.02)])
    return img.resize((OUT, OUT), Image.LANCZOS)


img = profile()
out = os.path.join(ROOT, "docs", "promo")
os.makedirs(out, exist_ok=True)
img.save(os.path.join(out, "profile.png"))

preview = Image.new("RGB", (OUT, OUT), (255, 255, 255))
mask = Image.new("L", (OUT * 2, OUT * 2), 0)
ImageDraw.Draw(mask).ellipse([0, 0, OUT * 2, OUT * 2], fill=255)
preview.paste(img, mask=mask.resize((OUT, OUT), Image.LANCZOS))
preview.save(os.path.join(out, "profile-preview.png"))
print("profile picture written:", os.path.abspath(os.path.join(out, "profile.png")))
