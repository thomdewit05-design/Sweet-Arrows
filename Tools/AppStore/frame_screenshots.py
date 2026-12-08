#!/usr/bin/env python3
"""Turns the raw simulator screenshots into App Store screenshots with a headline, in every language.

Input:  <raw>/<lang>-<n>-<name>.png and <raw>/ipad-<lang>-<n>-<name>.png
        (from the "App Store screenshots" workflow); headlines from Tools/AppStore/headlines.json.
Output: <out>/<lang>/<n>-<name>.png, 1320 x 2868 (6.9-inch iPhone, accepted for all iPhones)
        <out>/<lang>-6.3/<n>-<name>.png, 1206 x 2622 (the 6.1/6.3-inch slot)
        <out>/<lang>-ipad/<n>-<name>.png, 2064 x 2752 (13-inch iPad)
        <out>/<lang>-search/search.png, 3840 x 2560 (the "Search results" image: three phones and the subtitle)
        <out>/preview/*.jpg, contact sheets with every language (with --preview)

Fonts: Fredoka for Latin text it covers; Noto Sans for other Latin and Cyrillic (pl, tr, vi, ru);
Noto Sans CJK / Arabic / Devanagari / Thai for the other scripts (apt: fonts-noto-cjk fonts-noto-core
). Arabic, Hindi and Thai need Pillow with raqm (apt: libraqm0).

Run: python3 Tools/AppStore/frame_screenshots.py [--raw DIR] [--out DIR] [--languages "de fr"] [--preview]
"""
import argparse
import glob
import json
import math
import os
import random
import re

from PIL import Image, ImageDraw, ImageFilter, ImageFont, features

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
FONTS = os.path.join(ROOT, "SweetArrows", "Resources", "Fonts")
SMALL = (1206, 2622)  # iPhone 6.1"/6.3"
SEARCH = (3840, 2560)  # "Search results" image in App Store Connect
ICON = os.path.join(ROOT, "SweetArrows", "Resources", "Assets.xcassets", "AppIcon.appiconset", "AppIcon.png")
LISTINGS = os.path.join(ROOT, "docs", "appstore", "listing")
RAQM = features.check("raqm")

# Order in the App Store, raw file name and background colors. Headlines come from headlines.json.
SHOTS = [
    ("1-game", "1-game-01", (0xFF5C8A, 0xA259FF)),
    ("2-home", "2-home", (0x4CC9F0, 0x5B6CFF)),
    ("3-result", "3-result", (0xA259FF, 0x5B6CFF)),
    ("4-shop", "4-shop", (0x3DDC97, 0x1FA2A8)),
    ("5-gift", "5-gift", (0xFFC93C, 0xFF7A3D)),
]

# Layout per device: canvas, headline area (top, height), title and subtitle font sizes, screen width in the frame.
LAYOUTS = {
    "iphone": dict(size=(1320, 2868), text_top=120, text_h=430, title=128, title_min=80, sub=58, sub_h=72,
                   screen_w=1000, bezel=26, radius=110, bottom=70),
    "ipad": dict(size=(2064, 2752), text_top=90, text_h=520, title=150, title_min=100, sub=72, sub_h=90,
                 screen_w=1440, bezel=36, radius=70, bottom=90),
}
L = LAYOUTS["iphone"]
W, H = L["size"]

FONT_DIRS = ["/usr/share/fonts", "/usr/local/share/fonts", "/System/Library/Fonts", "/Library/Fonts"]
# Per language: (bold file, regular/medium file, face index in a .ttc).
SCRIPT_FONTS = {
    "ja": ("NotoSansCJK-Bold.ttc", "NotoSansCJK-Regular.ttc", 0),
    "ko": ("NotoSansCJK-Bold.ttc", "NotoSansCJK-Regular.ttc", 1),
    "zh-Hans": ("NotoSansCJK-Bold.ttc", "NotoSansCJK-Regular.ttc", 2),
    "zh-Hant": ("NotoSansCJK-Bold.ttc", "NotoSansCJK-Regular.ttc", 3),
    "ar": ("NotoSansArabic-Bold.ttf", "NotoSansArabic-Regular.ttf", 0),
    "hi": ("NotoSansDevanagari-Bold.ttf", "NotoSansDevanagari-Regular.ttf", 0),
    "th": ("NotoSansThai-Bold.ttf", "NotoSansThai-Regular.ttf", 0),
    "he": ("NotoSansHebrew-Bold.ttf", "NotoSansHebrew-Regular.ttf", 0),
}
LATIN_FALLBACK = ("NotoSans-Bold.ttf", "NotoSans-Regular.ttf", 0)
FREDOKA = (os.path.join(FONTS, "Fredoka-Bold.ttf"), os.path.join(FONTS, "Fredoka-Medium.ttf"), 0)
# Scripts written without spaces between words: wrap them between characters.
CHAR_WRAP = {"ja", "zh-Hans", "zh-Hant"}
NO_LINE_START = set("。、，．！？」』）：；…ー")
LANGUAGE_TAGS = {"zh-Hans": "zh-Hans", "zh-Hant": "zh-Hant", "pt-BR": "pt", "pt-PT": "pt"}


def find_font(name):
    if os.path.isabs(name):
        return name if os.path.exists(name) else None
    for folder in FONT_DIRS:
        hits = glob.glob(os.path.join(folder, "**", name), recursive=True)
        if hits:
            return hits[0]
    return None


def fredoka_covers(text):
    try:
        from fontTools.ttLib import TTFont
    except ImportError:
        return all(ord(ch) < 0x250 for ch in text)  # rough guess without fontTools
    cmap = TTFont(FREDOKA[0]).getBestCmap()
    return all(ord(ch) in cmap or ch.isspace() for ch in text)


def fonts_for(lang, texts):
    """(bold path, medium path, index) for a language, checked to exist."""
    if lang in SCRIPT_FONTS:
        choice = SCRIPT_FONTS[lang]
    elif all(fredoka_covers(t) for pair in texts for t in pair):
        choice = FREDOKA
    else:
        choice = LATIN_FALLBACK
    bold, medium = find_font(choice[0]), find_font(choice[1])
    if not bold or not medium:
        raise SystemExit(f"Font for {lang} not found: {choice[:2]}. Install fonts-noto-cjk fonts-noto-core.")
    return bold, medium, choice[2]


class Typesetter:
    """Draws one language's text: font choice, right-to-left and line wrapping."""

    def __init__(self, lang, texts):
        self.lang = lang
        self.bold, self.medium, self.index = fonts_for(lang, texts)
        self.rtl = lang in ("ar", "he")
        if lang in ("ar", "he", "hi", "th") and not RAQM:
            raise SystemExit(f"{lang} needs Pillow with raqm (apt install libraqm0).")
        self.options = {}
        if RAQM:
            self.options = {"direction": "rtl" if self.rtl else "ltr",
                            "language": LANGUAGE_TAGS.get(lang, lang)}

    def font(self, size, bold=True):
        engine = ImageFont.Layout.RAQM if RAQM else ImageFont.Layout.BASIC
        return ImageFont.truetype(self.bold if bold else self.medium, size, index=self.index, layout_engine=engine)

    def length(self, draw, text, font):
        return draw.textlength(text, font=font, **self.options)

    def wrap(self, draw, text, font, width):
        if self.lang in CHAR_WRAP:
            units, joiner = list(text), ""
        else:
            units, joiner = text.split(), " "
        lines, line = [], ""
        for unit in units:
            trial = f"{line}{joiner}{unit}" if line else unit
            if self.length(draw, trial, font) <= width or not line or unit in NO_LINE_START:
                line = trial
            else:
                lines.append(line)
                line = unit
        lines.append(line)
        return lines

    def fit(self, draw, text, size, smallest, width, bold):
        """Largest font size at which the text takes at most two lines that all fit the width."""
        while True:
            font = self.font(size, bold)
            lines = self.wrap(draw, text, font, width)
            fits = len(lines) <= 2 and all(self.length(draw, l, font) <= width for l in lines)
            if fits or size <= smallest:
                return font, lines, size
            size -= 4

    def draw(self, draw, xy, text, font, fill):
        draw.text(xy, text, font=font, fill=fill, **self.options)


def rgb(hex_color):
    return ((hex_color >> 16) & 255, (hex_color >> 8) & 255, hex_color & 255)


def gradient(top, bottom):
    image = Image.new("RGB", (W, H))
    draw = ImageDraw.Draw(image)
    a, b = rgb(top), rgb(bottom)
    for y in range(H):
        t = y / (H - 1)
        draw.line([(0, y), (W, y)], fill=tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3)))
    return image.convert("RGBA")


def sprinkles(image, seed):
    """Soft bubbles and little sparkles in the background."""
    layer = Image.new("RGBA", image.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    rnd = random.Random(seed)
    for _ in range(14):
        r = rnd.randint(60, 180)
        x, y = rnd.randint(-r, W + r), rnd.randint(-r, H + r)
        draw.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, rnd.randint(18, 40)))
    for _ in range(26):
        x, y, s = rnd.randint(30, W - 30), rnd.randint(30, L["text_top"] + L["text_h"] + 170), rnd.randint(8, 20)
        points = []
        for k in range(8):
            radius = s if k % 2 == 0 else s * 0.35
            angle = math.pi / 4 * k
            points.append((x + radius * math.cos(angle), y + radius * math.sin(angle)))
        draw.polygon(points, fill=(255, 255, 255, rnd.randint(120, 220)))
    layer = layer.filter(ImageFilter.GaussianBlur(1))
    return Image.alpha_composite(image, layer)


def text_block(image, setter, title, subtitle):
    draw = ImageDraw.Draw(image)
    title_font, lines, size = setter.fit(draw, title, L["title"], L["title_min"], W - 140, bold=True)
    sub_font, sub_lines, sub_size = setter.fit(draw, subtitle, L["sub"], int(L["sub"] * 0.7), W - 160, bold=False)
    line_h, sub_h = int(size * 1.18), int(L["sub_h"] * sub_size / L["sub"])
    total = line_h * len(lines) + 30 + sub_h * len(sub_lines)
    y = L["text_top"] + (L["text_h"] - total) // 2

    shadow = Image.new("RGBA", image.size, (0, 0, 0, 0))
    shadow_draw = ImageDraw.Draw(shadow)
    for i, line in enumerate(lines):
        x = (W - setter.length(draw, line, title_font)) / 2
        setter.draw(shadow_draw, (x, y + i * line_h + 8), line, title_font, (60, 20, 70, 110))
    shadow = shadow.filter(ImageFilter.GaussianBlur(6))
    image.alpha_composite(shadow)
    draw = ImageDraw.Draw(image)
    for i, line in enumerate(lines):
        x = (W - setter.length(draw, line, title_font)) / 2
        setter.draw(draw, (x, y + i * line_h), line, title_font, "white")
    y += line_h * len(lines) + 30
    for i, line in enumerate(sub_lines):
        x = (W - setter.length(draw, line, sub_font)) / 2
        setter.draw(draw, (x, y + i * sub_h), line, sub_font, (255, 255, 255, 235))


def phone(image, shot):
    """The screenshot in a dark rounded phone frame with a soft shadow."""
    inner_w = L["screen_w"]
    inner_h = round(shot.height * inner_w / shot.width)
    bezel, radius = L["bezel"], L["radius"]
    shot = shot.convert("RGBA").resize((inner_w, inner_h), Image.LANCZOS)
    frame_w, frame_h = inner_w + 2 * bezel, inner_h + 2 * bezel
    x, y = (W - frame_w) // 2, H - frame_h - L["bottom"]

    shadow = Image.new("RGBA", image.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle(
        [x, y + 30, x + frame_w, y + frame_h + 30], radius + bezel, fill=(40, 10, 60, 120))
    image.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(40)))

    ImageDraw.Draw(image).rounded_rectangle([x, y, x + frame_w, y + frame_h], radius + bezel, fill=(28, 24, 34, 255))
    mask = Image.new("L", shot.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, inner_w, inner_h], radius, fill=255)
    image.paste(shot, (x + bezel, y + bezel), mask)


def listing_subtitle(lang):
    """The App Store subtitle of a language, from docs/appstore/listing/<lang>.md."""
    path = os.path.join(LISTINGS, f"{lang}.md")
    if not os.path.exists(path):
        return None
    match = re.search(r"\*\*Subtitel\*\*[^\n]*\n```\n(.*?)\n```", open(path, encoding="utf-8").read(), re.S)
    return match.group(1).strip() if match else None


def framed_phone(shot, screen_w, bezel=34, radius=120):
    """A screenshot in a dark rounded phone frame, on a transparent canvas with room for its shadow."""
    inner_h = round(shot.height * screen_w / shot.width)
    shot = shot.convert("RGBA").resize((screen_w, inner_h), Image.LANCZOS)
    frame_w, frame_h = screen_w + 2 * bezel, inner_h + 2 * bezel
    pad = 140
    canvas = Image.new("RGBA", (frame_w + 2 * pad, frame_h + 2 * pad), (0, 0, 0, 0))
    shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle(
        [pad, pad + 40, pad + frame_w, pad + frame_h + 40], radius + bezel, fill=(40, 10, 60, 130))
    canvas.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(50)))
    ImageDraw.Draw(canvas).rounded_rectangle(
        [pad, pad, pad + frame_w, pad + frame_h], radius + bezel, fill=(28, 24, 34, 255))
    mask = Image.new("L", shot.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, screen_w, inner_h], radius, fill=255)
    canvas.paste(shot, (pad + bezel, pad + bezel), mask)
    return canvas


def search_banner(lang, raw_dir, subtitle):
    """Landscape image for "Search results": icon, name and subtitle on one side, three phones on the other."""
    files = [os.path.join(raw_dir, f"{lang}-{name}.png") for name in ("2-home", "1-game-01", "4-shop")]
    if not all(os.path.exists(f) for f in files):
        return None
    w, h = SEARCH
    image = Image.new("RGB", (w, h))
    draw = ImageDraw.Draw(image)
    a, b = rgb(0xFF5C8A), rgb(0xA259FF)
    for y in range(h):
        t = y / (h - 1)
        draw.line([(0, y), (w, y)], fill=tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3)))
    image = image.convert("RGBA")
    layer = Image.new("RGBA", image.size, (0, 0, 0, 0))
    layer_draw = ImageDraw.Draw(layer)
    rnd = random.Random(7)
    for _ in range(22):
        r = rnd.randint(120, 360)
        x, y = rnd.randint(-r, w + r), rnd.randint(-r, h + r)
        layer_draw.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, rnd.randint(16, 36)))
    image.alpha_composite(layer.filter(ImageFilter.GaussianBlur(2)))

    rtl = lang in ("ar", "he")
    text_w = 1400
    text_x = w - 160 - text_w if rtl else 160
    phones_center = 1150 if rtl else w - 1150

    # Three phones: the game in front, home and shop tilted behind it.
    for path, dx, angle, screen_w in ((files[0], -560, 7, 640), (files[2], 560, -7, 640), (files[1], 0, 0, 760)):
        phone_img = framed_phone(Image.open(path), screen_w)
        if angle:
            phone_img = phone_img.rotate(angle, resample=Image.BICUBIC, expand=True)
        cy = h // 2 + (60 if angle else 0)
        image.alpha_composite(phone_img, (phones_center + dx - phone_img.width // 2, cy - phone_img.height // 2))

    # Icon, name and subtitle.
    icon_size = 560
    icon = Image.open(ICON).convert("RGBA").resize((icon_size, icon_size), Image.LANCZOS)
    mask = Image.new("L", icon.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, icon_size, icon_size], int(icon_size * 0.225), fill=255)
    name_font = ImageFont.truetype(FREDOKA[0], 230)
    setter = Typesetter(lang, [("Sweet Arrows", subtitle)]) if subtitle else None
    sub_font, sub_lines, sub_size = (setter.fit(draw, subtitle, 150, 96, text_w, bold=True)
                                     if setter else (None, [], 0))
    sub_h = int(sub_size * 1.3)
    total = icon_size + 90 + 300 + 40 + sub_h * len(sub_lines)
    y = (h - total) // 2
    icon_x = text_x + (text_w - icon_size if rtl else 0)
    shadow = Image.new("RGBA", image.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle([icon_x, y + 30, icon_x + icon_size, y + icon_size + 30],
                                             int(icon_size * 0.225), fill=(40, 10, 60, 120))
    image.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(40)))
    image.paste(icon, (icon_x, y), mask)
    y += icon_size + 90
    draw = ImageDraw.Draw(image)

    def place(width):
        return text_x + text_w - width if rtl else text_x

    for dy, fill in ((10, (60, 20, 70, 110)), (0, "white")):
        draw.text((place(draw.textlength("Sweet Arrows", font=name_font)), y + dy), "Sweet Arrows",
                  font=name_font, fill=fill)
    y += 300 + 40
    for i, line in enumerate(sub_lines):
        setter.draw(draw, (place(setter.length(draw, line, sub_font)), y + i * sub_h), line, sub_font,
                    (255, 255, 255, 240))
    return image.convert("RGB")


def contact_sheet(paths, out_path, columns=7, thumb_w=300):
    """One small picture per language, to look at all of them at once."""
    if not paths:
        return
    thumbs = []
    for lang, path in paths:
        img = Image.open(path).convert("RGB")
        img = img.resize((thumb_w, round(img.height * thumb_w / img.width)), Image.LANCZOS)
        thumbs.append((lang, img))
    th = thumbs[0][1].height
    rows = math.ceil(len(thumbs) / columns)
    sheet = Image.new("RGB", (columns * (thumb_w + 20) + 20, rows * (th + 60) + 20), (250, 245, 238))
    draw = ImageDraw.Draw(sheet)
    label_font = ImageFont.truetype(FREDOKA[0], 30)
    for i, (lang, img) in enumerate(thumbs):
        x, y = 20 + (i % columns) * (thumb_w + 20), 20 + (i // columns) * (th + 60)
        sheet.paste(img, (x, y + 44))
        draw.text((x, y), lang, font=label_font, fill=(70, 40, 60))
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    sheet.save(out_path, quality=85)


def main():
    global W, H, L
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw", default=os.path.join(ROOT, "docs", "appstore", "raw"))
    parser.add_argument("--out", default=os.path.join(ROOT, "docs", "appstore"))
    parser.add_argument("--languages", default="", help='e.g. "de fr ja"; default: every language in headlines.json')
    parser.add_argument("--preview", action="store_true", help="also write contact sheets to <out>/preview")
    args = parser.parse_args()

    headlines = {k: v for k, v in json.load(open(os.path.join(HERE, "headlines.json"), encoding="utf-8")).items()
                 if not k.startswith("_")}
    languages = args.languages.split() or list(headlines)
    made, sheets = 0, {}
    for device in ("iphone", "ipad"):
        L = LAYOUTS[device]
        W, H = L["size"]
        prefix = "ipad-" if device == "ipad" else ""
        for lang in languages:
            texts = headlines[lang]
            setter = None
            out_dir = os.path.join(args.out, f"{lang}-ipad" if device == "ipad" else lang)
            for index, (name, raw, colors) in enumerate(SHOTS):
                source = os.path.join(args.raw, f"{prefix}{lang}-{raw}.png")
                if not os.path.exists(source):
                    continue
                setter = setter or Typesetter(lang, texts)
                os.makedirs(out_dir, exist_ok=True)
                image = sprinkles(gradient(*colors), seed=index)
                text_block(image, setter, *texts[index])
                phone(image, Image.open(source))
                image = image.convert("RGB")
                path = os.path.join(out_dir, f"{name}.png")
                image.save(path)
                sheets.setdefault((device, name), []).append((lang, path))
                if device == "iphone":
                    # The same picture for the iPhone 6.1"/6.3" slot (App Store Connect takes 1206 x 2622 there).
                    small_dir = os.path.join(args.out, f"{lang}-6.3")
                    os.makedirs(small_dir, exist_ok=True)
                    image.resize(SMALL, Image.LANCZOS).save(os.path.join(small_dir, f"{name}.png"))
                made += 1
    searches = []
    for lang in languages:
        image = search_banner(lang, args.raw, listing_subtitle(lang))
        if image is None:
            continue
        out_dir = os.path.join(args.out, f"{lang}-search")
        os.makedirs(out_dir, exist_ok=True)
        path = os.path.join(out_dir, "search.png")
        image.save(path)
        searches.append((lang, path))
    if args.preview:
        contact_sheet(searches, os.path.join(args.out, "preview", "search.jpg"), columns=4, thumb_w=480)
        for (device, name), paths in sheets.items():
            contact_sheet(paths, os.path.join(args.out, "preview", f"{device}-{name}.jpg"))
    print(f"made {made} screenshots and {len(searches)} search images (raqm: {RAQM})")


if __name__ == "__main__":
    main()
