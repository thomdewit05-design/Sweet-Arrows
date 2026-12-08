"""Animated ad video for Sweet Arrows (TikTok, Instagram, Meta, YouTube and Apple Search Ads).

Everything is drawn here, frame by frame, in the game's own style: the real 5x5 board, the candy shapes and colors
from CandyShapes.swift and Candy.swift, and moves that follow the game's rules (a candy slides along its arrow until
it hits something; three or more of a color in a row pop; pops within 3 s build a combo; the same praise words and
points as SlideGame). A small simulator below plays the scripted moves and checks that every one of them pops.

  0.0 -  2.7 s  hook: "Tap. Slide. Pop!" while the first move pops
  2.7 -  6.4 s  "Chain combos!": four more pops in a row up to Sugar rush (flash, shake, confetti)
  6.4 -  9.6 s  "How long can you last?": candies arrive faster, a line of four
  9.6 - 12.4 s  three selling points
 12.4 - 18.0 s  end card: icon, name, "Free on the App Store", "Play now" button

Run: python3 Tools/Promo/make_ad.py --out "Sweet Arrows advertentie" [--lang nl] [--format 9x16] [--stills DIR]
Needs numpy, Pillow and ffmpeg.
"""
import argparse
import json
import math
import os
import random
import subprocess
import sys
import tempfile
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
RES = os.path.join(ROOT, "SweetArrows", "Resources")
FONT = os.path.join(RES, "Fonts", "Fredoka-Bold.ttf")
FONT_SEMI = os.path.join(RES, "Fonts", "Fredoka-SemiBold.ttf")
ICON = os.path.join(RES, "Assets.xcassets", "AppIcon.appiconset", "AppIcon.png")
SOUNDS = os.path.join(RES, "Sounds")
MUSIC = os.path.join(RES, "Music", "game_groove.wav")

FPS = 30
DURATION = 18.0
RATE = 44100
FORMATS = {
    "9x16": ("9x16 (1080x1920) TikTok Reels Shorts Stories", 1080, 1920),
    "1x1": ("1x1 (1080x1080) Instagram Facebook feed", 1080, 1080),
    "16x9": ("16x9 (1920x1080) YouTube", 1920, 1080),
}
XCSTRINGS = os.path.join(RES, "Localizable.xcstrings")
GAME_WORDS = {2: "Sweet!", 3: "Tasty!", 4: "Sugar rush!", "combo": "Combo ×%lld", "speed": "Speed %lld!"}


def load_texts():
    """ad_texts.json, plus the praise words, combo and speed lines exactly as the game shows them."""
    with open(os.path.join(HERE, "ad_texts.json"), encoding="utf-8") as f:
        texts = {k: v for k, v in json.load(f).items() if not k.startswith("_")}
    with open(XCSTRINGS, encoding="utf-8") as f:
        strings = json.load(f)["strings"]

    def game(key, lang):
        if lang == "en":
            return key
        return strings[key]["localizations"][lang]["stringUnit"]["value"]

    for lang, t in texts.items():
        t["praise"] = {level: game(GAME_WORDS[level], lang) for level in (2, 3, 4)}
        t["combo"] = game(GAME_WORDS["combo"], lang).replace("%lld", "{}")
        t["speed"] = game(GAME_WORDS["speed"], lang).replace("%lld", "5")
        t.setdefault("joiner", " ")
    return texts


TEXT = load_texts()

# Fredoka has no Cyrillic, Polish, Turkish or Vietnamese letters and no Asian or Arabic script.
FONT_DIRS = ["/usr/share/fonts", "/usr/local/share/fonts", "/System/Library/Fonts", "/Library/Fonts"]
SCRIPT_FONTS = {  # bold file, face index in a .ttc
    "ja": ("NotoSansCJK-Bold.ttc", 0), "ko": ("NotoSansCJK-Bold.ttc", 1), "zh-Hans": ("NotoSansCJK-Bold.ttc", 2),
    "zh-Hant": ("NotoSansCJK-Bold.ttc", 3), "ar": ("NotoSansArabic-Bold.ttf", 0),
    "hi": ("NotoSansDevanagari-Bold.ttf", 0), "th": ("NotoSansThai-Bold.ttf", 0), "he": ("NotoSansHebrew-Bold.ttf", 0),
}
LATIN_FALLBACK = ("NotoSans-Bold.ttf", 0)
LANGUAGE_TAGS = {"pt-BR": "pt"}
LANG = {"bold": None, "semi": None, "index": 0, "opts": {}, "rtl": False, "cmap": None, "fallback": None}  # use_language


def find_font(name):
    import glob
    for folder in FONT_DIRS:
        hits = glob.glob(os.path.join(folder, "**", name), recursive=True)
        if hits:
            return hits[0]
    sys.exit(f"Font {name} not found. Install fonts-noto-core and fonts-noto-cjk.")


def use_language(lang):
    """Picks the fonts and text direction for one language."""
    from fontTools.ttLib import TTFont
    t = TEXT[lang]
    words = [t["combos"], t["last"], t["store"], t["cta"], t["combo"], t["speed"]] + t["hook"] + t["features"] \
        + list(t["praise"].values())
    cmap = TTFont(FONT).getBestCmap()
    rtl = lang in ("ar", "he")
    LANG.update(rtl=rtl, opts={}, cmap=None, fallback=None)
    if lang not in SCRIPT_FONTS and all(ord(ch) in cmap or ch.isspace() for w in words for ch in w):
        LANG.update(bold=FONT, semi=FONT_SEMI, index=0)
        return
    name, index = SCRIPT_FONTS.get(lang, LATIN_FALLBACK)
    path = find_font(name)
    LANG.update(bold=path, semi=path, index=index,
                opts={"direction": "rtl" if rtl else "ltr", "language": LANGUAGE_TAGS.get(lang, lang)})
    # Script fonts (Arabic, Hindi, Thai, Hebrew) lack Latin letters and some signs ("App Store", %, ×):
    # those parts are drawn in Noto Sans.
    if name != LATIN_FALLBACK[0]:
        LANG.update(cmap=set(TTFont(path, fontNumber=index).getBestCmap()), fallback=find_font(LATIN_FALLBACK[0]))


def font(size, semi=False, brand=False):
    if brand:
        return ImageFont.truetype(FONT, size)
    return ImageFont.truetype(LANG["semi" if semi else "bold"], size, index=LANG["index"])


def runs(text, brand=False):
    """The text split into (part, font kind) where the language's font lacks characters; parts in visual order."""
    if brand or not LANG["cmap"] or all(ord(ch) in LANG["cmap"] or ch.isspace() for ch in text):
        return [(text, "brand" if brand else "main")]
    parts = []
    for ch in text:
        kind = "main" if ord(ch) in LANG["cmap"] else "fallback"
        if ch.isspace() and parts:
            kind = parts[-1][1]
        if parts and parts[-1][1] == kind:
            parts[-1][0] += ch
        else:
            parts.append([ch, kind])
    parts = [tuple(p) for p in parts]
    return parts[::-1] if LANG["rtl"] else parts


def run_font(kind, size, semi=False):
    if kind == "fallback":
        return ImageFont.truetype(LANG["fallback"], size), {}
    if kind == "brand":
        return font(size, brand=True), {}
    return font(size, semi), LANG["opts"]


def text_len(text, size, semi=False, brand=False):
    total = 0
    for part, kind in runs(text, brand):
        f, opts = run_font(kind, size, semi)
        total += f.getlength(part, **opts)
    return total


INK = (74, 44, 42)
PINK = (255, 79, 134)
CANDY = {  # color: (rgb, shape), as in Candy.swift
    "H": ((255, 92, 138), "heart"), "S": ((255, 210, 63), "star"), "C": ((61, 220, 151), "circle"),
    "D": ((91, 108, 255), "diamond"), "O": ((255, 159, 28), "drop"), "Q": ((162, 89, 255), "square"),
}
DIRS = {"U": (0, -1), "R": (1, 0), "D": (0, 1), "L": (-1, 0)}
ANGLE = {"U": 0, "R": -90, "D": 180, "L": 90}  # PIL rotates counter-clockwise


# ----------------------------------------------------------------------------------------------- the game

START = {  # (row, col): color + arrow
    (0, 0): "SR", (0, 1): "SD", (0, 3): "DL", (0, 4): "CD", (1, 2): "HD", (1, 3): "DL", (2, 0): "CR",
    (2, 4): "CL", (3, 0): "HU", (3, 1): "HR", (3, 3): "DU", (3, 4): "CU", (4, 0): "HR", (4, 1): "HU",
    (4, 3): "CL", (4, 4): "DU",
}
SCRIPT = [  # (time, "tap", cell) or (time the candy appears, "spawn", cell, color + arrow)
    (0.85, "tap", (1, 2)),
    (2.05, "tap", (0, 4)),
    (2.45, "spawn", (3, 2), "SU"),
    (3.25, "tap", (3, 2)),
    (4.20, "spawn", (3, 4), "HL"),
    (4.45, "tap", (3, 3)),
    (5.65, "tap", (3, 4)),
    (6.70, "spawn", (4, 0), "CU"),
    (6.95, "spawn", (0, 1), "DR"),
    (7.20, "spawn", (4, 1), "CR"),
    (7.40, "spawn", (1, 4), "HL"),
    (7.60, "spawn", (1, 2), "CD"),
    (7.80, "spawn", (0, 3), "SD"),
    (8.00, "spawn", (2, 1), "HU"),
    (8.55, "tap", (1, 2)),
    (8.90, "spawn", (3, 3), "DL"),
    (9.10, "spawn", (1, 0), "SR"),
]
START_SCORE = 2480
SLIDE_PER_CELL = 0.055
WARNING = 1.0       # the shadow shows this long before a candy appears (Settings.warning)
COMBO_WINDOW = 3.0  # Settings.comboWindow


def celebration(combo, popped):
    """SlideGame.Report.celebration (no bombs or board clears in the ad)."""
    if combo >= 5 or popped >= 9:
        return 4
    if combo >= 3 or popped >= 6:
        return 3
    if combo == 2 or popped >= 4:
        return 2
    return 1


def lines(board):
    """Cells in a row or column of three or more of one color."""
    found = set()
    for r in range(5):
        for c in range(5):
            for dr, dc in ((0, 1), (1, 0)):
                if (r - dr, c - dc) in board and board[(r - dr, c - dc)]["color"] == board.get((r, c), {}).get("color"):
                    continue
                run = []
                rr, cc = r, c
                while (rr, cc) in board and board[(rr, cc)]["color"] == board.get((r, c), {}).get("color"):
                    run.append((rr, cc))
                    rr, cc = rr + dr, cc + dc
                if len(run) >= 3:
                    found.update(run)
    return found


def play():
    """Plays SCRIPT on START and returns what to draw: pieces, taps, pops, praise and score changes."""
    pieces, board = [], {}
    for cell, spec in START.items():
        piece = {"id": len(pieces), "color": spec[0], "dir": spec[1], "cell": cell,
                 "appear": 0.08 + 0.025 * len(pieces), "moves": [], "pop": None}
        pieces.append(piece)
        board[cell] = piece
    assert not lines(board), "the start board already has a line"
    taps, pops, praise, scores, shadows = [], [], [], [(0, START_SCORE)], []
    score, combo, last_pop = START_SCORE, 0, -99.0
    for step in SCRIPT:
        t, kind, cell = step[:3]
        if kind == "spawn":
            assert cell not in board, f"spawn on a full cell {cell}"
            piece = {"id": len(pieces), "color": step[3][0], "dir": step[3][1], "cell": cell, "appear": t,
                     "moves": [], "pop": None}
            board[cell] = piece
            assert not lines(board), f"spawn at {cell} makes a line by itself"
            pieces.append(piece)
            shadows.append((t - WARNING, t, cell, piece["color"]))
            continue
        piece = board[cell]
        dr, dc = DIRS[piece["dir"]][1], DIRS[piece["dir"]][0]
        end = cell
        while 0 <= end[0] + dr < 5 and 0 <= end[1] + dc < 5 and (end[0] + dr, end[1] + dc) not in board:
            end = (end[0] + dr, end[1] + dc)
        assert end != cell, f"tap at {cell} cannot slide"
        cells = abs(end[0] - cell[0]) + abs(end[1] - cell[1])
        start = t + 0.06
        land = start + SLIDE_PER_CELL * cells + 0.04
        piece["moves"].append((start, land, cell, end))
        del board[cell]
        board[end] = piece
        piece["cell"] = end
        taps.append((t, cell))
        gone = lines(board)
        assert gone, f"tap at {cell} does not pop"
        at = land + 0.03
        combo = combo + 1 if at - last_pop <= COMBO_WINDOW else 1
        last_pop = at
        score += (10 * len(gone) + 20 * max(len(gone) - 3, 0)) * min(combo, 5)
        scores.append((at, score))
        color = board[end]["color"]
        for g in gone:
            board[g]["pop"] = at
            del board[g]
        pops.append({"t": at, "cells": sorted(gone), "color": color, "land": land, "mover": piece["id"],
                     "dir": piece["dir"]})
        level = celebration(combo, len(gone))
        praise.append((at, level, combo))
    return pieces, taps, pops, praise, scores, shadows


# --------------------------------------------------------------------------------------------- drawing kit

def ease_out_back(t, s=1.9):
    t = min(max(t, 0.0), 1.0) - 1
    return t * t * ((s + 1) * t + s) + 1


def ease_out(t):
    t = min(max(t, 0.0), 1.0)
    return 1 - (1 - t) ** 3


def ease_in_out(t):
    t = min(max(t, 0.0), 1.0)
    return 3 * t * t - 2 * t * t * t


def clamp(t):
    return min(max(t, 0.0), 1.0)


def lighten(c, a):
    return tuple(int(c[i] + (255 - c[i]) * a) for i in range(3))


def darken(c, a):
    return tuple(int(c[i] * (1 - a)) for i in range(3))


def bezier(points, steps=24):
    out = []
    for i in range(steps + 1):
        t = i / steps
        if len(points) == 3:
            p0, p1, p2 = points
            out.append(((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
                        (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]))
        else:
            p0, p1, p2, p3 = points
            out.append(((1 - t) ** 3 * p0[0] + 3 * (1 - t) ** 2 * t * p1[0] + 3 * (1 - t) * t * t * p2[0]
                        + t ** 3 * p3[0],
                        (1 - t) ** 3 * p0[1] + 3 * (1 - t) ** 2 * t * p1[1] + 3 * (1 - t) * t * t * p2[1]
                        + t ** 3 * p3[1]))
    return out


def shape_points(shape):
    """CandyShapes.path, in units of the candy size, y pointing down."""
    if shape == "circle":
        return [(math.cos(a) * 0.46, math.sin(a) * 0.46) for a in np.linspace(0, 2 * math.pi, 90, endpoint=False)]
    if shape == "square":
        pts, r, h = [], 0.2, 0.42
        for cx, cy, a0 in ((h - r, -h + r, -90), (h - r, h - r, 0), (-h + r, h - r, 90), (-h + r, -h + r, 180)):
            for a in np.linspace(a0, a0 + 90, 10):
                pts.append((cx + math.cos(math.radians(a)) * r, cy + math.sin(math.radians(a)) * r))
        return pts
    if shape == "diamond":
        return (bezier([(0, -0.5), (0.28, -0.28), (0.46, 0)]) + bezier([(0.46, 0), (0.28, 0.28), (0, 0.5)])
                + bezier([(0, 0.5), (-0.28, 0.28), (-0.46, 0)]) + bezier([(-0.46, 0), (-0.28, -0.28), (0, -0.5)]))
    if shape == "heart":
        f = lambda p: (p[0], -p[1])  # noqa: E731  (SpriteKit y up -> y down)
        return [f(p) for p in bezier([(0, -0.44), (-0.2, -0.26), (-0.48, -0.12), (-0.48, 0.1)])
                + bezier([(-0.48, 0.1), (-0.48, 0.44), (-0.08, 0.5), (0, 0.28)])
                + bezier([(0, 0.28), (0.08, 0.5), (0.48, 0.44), (0.48, 0.1)])
                + bezier([(0.48, 0.1), (0.48, -0.12), (0.2, -0.26), (0, -0.44)])]
    if shape == "star":
        return [(math.cos(i * math.pi / 5 + math.pi / 2) * (0.5 if i % 2 == 0 else 0.24),
                 -(math.sin(i * math.pi / 5 + math.pi / 2) * (0.5 if i % 2 == 0 else 0.24) - 0.03)) for i in range(10)]
    if shape == "drop":
        pts = bezier([(0, -0.5), (0.32, -0.2), (0.38, 0.08)])
        for a in np.linspace(-0.105, math.pi + 0.105, 30):
            pts.append((math.cos(a) * 0.382, 0.12 + math.sin(a) * 0.382))
        return pts + bezier([(-0.38, 0.08), (-0.32, -0.2), (0, -0.5)])
    raise ValueError(shape)


ARROW = [(0, -0.26), (0.17, -0.06), (0.06, -0.06), (0.06, 0.22), (-0.06, 0.22), (-0.06, -0.06), (-0.17, -0.06)]


def candy_sprite(color, direction, cell, ss=3):
    """One candy as in CandyNode.makeBody: shadow, white rim, belly, shine, glint and the white arrow."""
    rgb, shape = CANDY[color]
    n = int(cell * 1.2) * ss
    size = cell * 0.86 * ss
    c = n / 2
    pts = [(c + x * size, c + y * size) for x, y in shape_points(shape)]
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    mask = Image.new("L", (n, n), 0)
    ImageDraw.Draw(mask).polygon(pts, fill=255)
    shadow = Image.new("L", (n, n), 0)
    ImageDraw.Draw(shadow).polygon([(x, y + cell * 0.05 * ss) for x, y in pts], fill=int(255 * 0.18))
    img.paste(INK + (255,), mask=shadow)
    rim = Image.new("L", (n, n), 0)
    ImageDraw.Draw(rim).polygon(pts, fill=255, outline=255, width=int(cell * 0.05 * ss))
    img.paste((255, 255, 255, 235), mask=rim)
    body = Image.new("RGBA", (n, n), rgb + (255,))
    d = ImageDraw.Draw(body)
    d.ellipse([c + 0.08 * size - 0.65 * size, c + 0.42 * size - 0.45 * size,
               c + 0.08 * size + 0.65 * size, c + 0.42 * size + 0.45 * size], fill=darken(rgb, 0.12) + (255,))
    img.paste(body, mask=mask)
    shine = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    sw, sh = size * 0.32, size * 0.19
    ImageDraw.Draw(shine).ellipse([c - 0.16 * size - sw / 2, c - 0.2 * size - sh / 2,
                                   c - 0.16 * size + sw / 2, c - 0.2 * size + sh / 2], fill=(255, 255, 255, 115))
    shine = shine.rotate(28, center=(c - 0.16 * size, c - 0.2 * size), resample=Image.BICUBIC)
    img.alpha_composite(shine)
    d = ImageDraw.Draw(img)
    g = size * 0.05
    d.ellipse([c - 0.24 * size - g, c - 0.26 * size - g, c - 0.24 * size + g, c - 0.26 * size + g],
              fill=(255, 255, 255, 230))
    if direction:
        a = math.radians(-ANGLE[direction])
        arrow = [(c + (x * math.cos(a) - y * math.sin(a)) * size, c + (x * math.sin(a) + y * math.cos(a)) * size)
                 for x, y in ARROW]
        d.polygon(arrow, fill=(255, 255, 255, 255), outline=INK + (90,), width=max(1, int(ss * 1.2)))
    return img.resize((n // ss, n // ss), Image.LANCZOS)


def with_alpha(img, alpha):
    if alpha >= 0.999:
        return img
    out = img.copy()
    out.putalpha(out.getchannel("A").point(lambda v: int(v * alpha)))
    return out


def text_sprite(text, size, fill=(255, 255, 255), stroke=None, stroke_w=0, shadow=True, semi=False, brand=False):
    """Text in the language's font (brand=True: always Fredoka, for the name and the score)."""
    pieces = []
    x, top, bottom = 0, 0, 0
    for part, kind in runs(text, brand):
        f, opts = run_font(kind, size, semi)
        box = f.getbbox(part, stroke_width=stroke_w, anchor="ls", **opts)
        pieces.append((part, f, opts, x - box[0]))
        top, bottom = min(top, box[1]), max(bottom, box[3])
        x += f.getlength(part, **opts) + (box[2] - box[0] - f.getlength(part, **opts) if len(pieces) == 1 else 0)
    pad = int(size * 0.25)
    img = Image.new("RGBA", (int(x + pad * 2 + stroke_w * 2), int(bottom - top + pad * 2)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    base = pad - top
    for layer in ("shadow", "text") if shadow else ("text",):
        for part, f, opts, px in pieces:
            if layer == "shadow":
                d.text((pad + px, base + size * 0.07), part, font=f, fill=(60, 20, 70, 90), stroke_width=stroke_w,
                       stroke_fill=(60, 20, 70, 90), anchor="ls", **opts)
            else:
                d.text((pad + px, base), part, font=f, fill=fill, stroke_width=stroke_w, stroke_fill=stroke or fill,
                       anchor="ls", **opts)
    return img


def fit_size(text, max_w, start, semi=False, stroke_ratio=0.0):
    size = start
    while size > 20 and text_len(text, size, semi) + 2 * size * stroke_ratio > max_w:
        size -= 2
    return size


def rounded(w, h, r, fill):
    img = Image.new("RGBA", (int(w), int(h)), (0, 0, 0, 0))
    ImageDraw.Draw(img).rounded_rectangle([0, 0, int(w) - 1, int(h) - 1], radius=int(r), fill=fill)
    return img


def paste_center(canvas, sprite, x, y, scale=1.0, alpha=1.0, angle=0.0, sx=None, sy=None):
    if sprite is None or alpha <= 0.01:
        return
    sx = scale if sx is None else sx * scale
    sy = scale if sy is None else sy * scale
    if sx <= 0.01 or sy <= 0.01:
        return
    img = sprite
    if abs(sx - 1) > 0.005 or abs(sy - 1) > 0.005:
        img = img.resize((max(1, int(img.width * sx)), max(1, int(img.height * sy))), Image.BILINEAR)
    if angle:
        img = img.rotate(angle, expand=True, resample=Image.BILINEAR)
    img = with_alpha(img, alpha)
    _composite(canvas, img, int(x - img.width / 2), int(y - img.height / 2))


def _composite(canvas, img, x, y):
    """alpha_composite that clips at the canvas edges."""
    x0, y0 = max(x, 0), max(y, 0)
    x1, y1 = min(x + img.width, canvas.width), min(y + img.height, canvas.height)
    if x1 <= x0 or y1 <= y0:
        return
    canvas.alpha_composite(img.crop((x0 - x, y0 - y, x1 - x, y1 - y)), (x0, y0))


def gradient(w, h, top, bottom):
    t = np.linspace(0, 1, h)[:, None, None]
    arr = (np.array(top)[None, None, :] * (1 - t) + np.array(bottom)[None, None, :] * t)
    arr = np.repeat(arr, w, axis=1).astype(np.uint8)
    return Image.fromarray(arr, "RGB").convert("RGBA")


def star4(cx, cy, r):
    return [(cx + math.cos(i * math.pi / 4 - math.pi / 2) * (r if i % 2 == 0 else r * 0.3),
             cy + math.sin(i * math.pi / 4 - math.pi / 2) * (r if i % 2 == 0 else r * 0.3)) for i in range(8)]


# ------------------------------------------------------------------------------------------------- the ad

class Ad:
    def __init__(self, lang, fmt):
        self.lang, self.text = lang, TEXT[lang]
        use_language(lang)
        _, self.W, self.H = FORMATS[fmt]
        self.fmt = fmt
        W, H = self.W, self.H
        self.wide = W > H
        unit = min(W, H)
        if fmt == "9x16":
            self.board_size, self.board_c = 920, (W / 2, 1080)
            self.head_c, self.head_w, self.head_size = (W / 2, 300), 960, 150
            self.head_bottom = 440
            self.score_c = (W / 2, 495)
            self.brand_c = (W / 2, 1735)
        elif fmt == "1x1":
            self.board_size, self.board_c = 700, (W / 2, 660)
            self.head_c, self.head_w, self.head_size = (W / 2, 125), 980, 110
            self.head_bottom = 200
            self.score_c = (W / 2, 250)
            self.brand_c = None
        else:
            self.board_size, self.board_c = 880, (590, 585)
            self.head_c, self.head_w, self.head_size = (1470, 470), 720, 130
            self.head_bottom = 9999
            self.score_c = (590, 82)
            self.brand_c = (1430, 860)
        self.cell = self.board_size * 0.92 / 5
        self.pieces, self.taps, self.pops, self.praise, self.scores, self.shadows = play()
        self.sprites = {}
        self.bg = gradient(W, H, (255, 92, 138), (162, 89, 255))
        glow = Image.new("L", (W // 4, H // 4), 0)
        ImageDraw.Draw(glow).ellipse([W / 8 - unit / 4, H / 8 - unit / 4, W / 8 + unit / 4, H / 8 + unit / 4], fill=70)
        from PIL import ImageFilter
        glow = glow.filter(ImageFilter.GaussianBlur(unit / 18)).resize((W, H), Image.BILINEAR)
        self.bg.paste((255, 255, 255, 255), mask=glow)
        rnd = random.Random(7)
        self.bubbles = [(rnd.random() * W, rnd.random() * H, rnd.uniform(0.02, 0.11) * unit, rnd.uniform(18, 60),
                         rnd.random() * 6.28, rnd.uniform(0.06, 0.16)) for _ in range(16)]
        self.sparkles = [(rnd.random() * W, rnd.random() * H, rnd.uniform(0.012, 0.025) * unit, rnd.random() * 6.28)
                         for _ in range(12)]
        self.board_img = self.make_board()
        self.dots = self.make_dots()
        icon = Image.open(ICON).convert("RGBA")
        self.icon = icon
        self.end = self.make_end_static()
        self.head_sprites = {}
        self.confetti = [(rnd.random() * W, -rnd.random() * H * 0.5, rnd.uniform(-200, 200), rnd.uniform(500, 900),
                          rnd.random() * 360, rnd.uniform(-500, 500), rnd.choice(list(CANDY.values()))[0],
                          rnd.uniform(0.012, 0.02) * unit) for _ in range(90)]
        self.shards = {}
        for p in self.pops:
            for cell in p["cells"]:
                self.shards[(p["t"], cell)] = [(rnd.uniform(0, 6.28), rnd.uniform(0.6, 1.25), rnd.uniform(0.5, 1.0))
                                               for _ in range(8)]

    # --- static pieces

    def make_board(self):
        s = self.board_size
        img = Image.new("RGBA", (int(s * 1.06), int(s * 1.06)), (0, 0, 0, 0))
        o = s * 0.03
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([o, o + s * 0.018, o + s, o + s + s * 0.018], radius=s * 0.07, fill=(120, 40, 90, 70))
        d.rounded_rectangle([o, o, o + s, o + s], radius=s * 0.07, fill=(233, 185, 138, 255))
        d.rounded_rectangle([o + s * 0.012, o + s * 0.012, o + s - s * 0.012, o + s - s * 0.022], radius=s * 0.062,
                            fill=(246, 215, 176, 255))
        tiles = Image.new("RGBA", img.size, (0, 0, 0, 0))
        td = ImageDraw.Draw(tiles)
        for r in range(5):
            for c in range(5):
                x, y = self.cell_xy_local(r, c)
                h = self.cell * 0.45
                td.rounded_rectangle([x - h, y - h, x + h, y + h], radius=self.cell * 0.14, fill=(255, 255, 255, 56))
        img.alpha_composite(tiles)
        return img

    def cell_xy_local(self, r, c):
        s = self.board_size
        x0 = s * 0.03 + s * 0.04
        return x0 + (c + 0.5) * self.cell, x0 + (r + 0.5) * self.cell

    def cell_xy(self, r, c, shake=(0, 0)):
        lx, ly = self.cell_xy_local(r, c)
        bx = self.board_c[0] - self.board_img.width / 2 + shake[0]
        by = self.board_c[1] - self.board_img.height / 2 + shake[1]
        return bx + lx, by + ly

    def make_dots(self):
        s, (cx, cy) = self.board_size, self.board_c
        half, r = s / 2 + s * 0.045, s * 0.1
        dots = []
        per_side = 9
        for side in range(4):
            for i in range(per_side):
                t = (i + 0.5) / per_side
                v = -half + r + t * (2 * half - 2 * r)
                x, y = [(v, -half), (half, v), (-v, half), (-half, -v)][side]
                dots.append((cx + x, cy + y))
        return dots

    def make_end_static(self):
        W, H = self.W, self.H
        unit = min(W, H)
        bg = gradient(W, H, (120, 70, 235), (255, 92, 138))
        rays = Image.new("L", (int(math.hypot(W, H)) + 4,) * 2, 0)
        d = ImageDraw.Draw(rays)
        R = rays.width / 2
        for i in range(16):
            a0 = 2 * math.pi * i / 16
            a1 = a0 + math.pi / 16
            d.polygon([(R, R), (R + math.cos(a0) * R * 1.5, R + math.sin(a0) * R * 1.5),
                       (R + math.cos(a1) * R * 1.5, R + math.sin(a1) * R * 1.5)], fill=34)
        size = int(unit * (0.46 if self.H > self.W * 1.5 else 0.34))
        icon = self.icon.resize((size, size), Image.LANCZOS)
        mask = Image.new("L", (size * 3, size * 3), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, size * 3, size * 3], radius=size * 3 * 0.225, fill=255)
        icon.putalpha(mask.resize((size, size), Image.LANCZOS))
        framed = Image.new("RGBA", (int(size * 1.2), int(size * 1.25)), (0, 0, 0, 0))
        sh = Image.new("L", framed.size, 0)
        ImageDraw.Draw(sh).rounded_rectangle([size * 0.1, size * 0.16, size * 1.1, size * 1.16], radius=size * 0.225,
                                             fill=90)
        from PIL import ImageFilter
        framed.paste((60, 10, 80, 255), mask=sh.filter(ImageFilter.GaussianBlur(size * 0.04)))
        framed.alpha_composite(icon, (int(size * 0.1), int(size * 0.08)))
        title_size = int(unit * 0.13)
        title_letters = []
        f = font(title_size, brand=True)
        title = "Sweet Arrows"
        total = f.getlength(title)
        for i, ch in enumerate(title):
            if ch == " ":
                continue
            x = f.getlength(title[:i]) + f.getlength(ch) / 2 - total / 2
            title_letters.append((x, text_sprite(ch, title_size, (255, 255, 255), (106, 45, 191), int(title_size * 0.07),
                                                 brand=True)))
        store_size = fit_size(self.text["store"], W * 0.86, int(unit * 0.062), semi=True)
        store = text_sprite(self.text["store"], store_size, (255, 255, 255), semi=True)
        cta_size = fit_size(self.text["cta"], W * 0.6, int(unit * 0.07))
        cta_text = text_sprite(self.text["cta"], cta_size, PINK, shadow=False)
        cw, ch = cta_text.width + cta_size * 1.6, cta_size * 2.0
        cta = Image.new("RGBA", (int(cw), int(ch + cta_size * 0.18)), (0, 0, 0, 0))
        cd = ImageDraw.Draw(cta)
        cd.rounded_rectangle([0, cta_size * 0.18, cw - 1, ch + cta_size * 0.18 - 1], radius=ch / 2, fill=(200, 40, 110, 255))
        cd.rounded_rectangle([0, 0, cw - 1, ch - 1], radius=ch / 2, fill=(255, 255, 255, 255))
        cta.alpha_composite(cta_text, (int((cw - cta_text.width) / 2), int((ch - cta_text.height) / 2)))
        cta_mask = Image.new("L", cta.size, 0)
        ImageDraw.Draw(cta_mask).rounded_rectangle([0, 0, cw - 1, ch - 1], radius=ch / 2, fill=255)
        # stack: icon, title, store line, button
        gap = unit * 0.035
        heights = [framed.height * 0.9, title_size * 1.1, store_size * 1.2, cta.height]
        total_h = sum(heights) + gap * 3
        y = H / 2 - total_h / 2
        ys = []
        for hgt in heights:
            ys.append(y + hgt / 2)
            y += hgt + gap
        return {"bg": bg, "rays": rays, "icon": framed, "letters": title_letters, "store": store, "cta": cta,
                "cta_mask": cta_mask, "ys": ys}

    def sprite(self, color, direction):
        key = (color, direction)
        if key not in self.sprites:
            self.sprites[key] = candy_sprite(color, direction, self.cell)
        return self.sprites[key]

    def headline(self, text, size=None):
        key = (text, size)
        if key not in self.head_sprites:
            size = size or fit_size(text, self.head_w, self.head_size, stroke_ratio=0.06)
            self.head_sprites[key] = text_sprite(text, size, (255, 255, 255), (120, 30, 110), int(size * 0.06))
        return self.head_sprites[key]

    # --- frame

    def background(self, canvas, t):
        d = ImageDraw.Draw(canvas)
        layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        for x, y, r, speed, phase, a in self.bubbles:
            yy = (y - speed * t) % (self.H + 2 * r) - r
            xx = x + math.sin(t * 0.8 + phase) * 18
            ld.ellipse([xx - r, yy - r, xx + r, yy + r], fill=(255, 255, 255, int(255 * a * 0.6)))
        for x, y, r, phase in self.sparkles:
            k = 0.5 + 0.5 * math.sin(t * 3 + phase)
            ld.polygon(star4(x, y, r * (0.6 + 0.5 * k)), fill=(255, 255, 255, int(200 * k)))
        canvas.alpha_composite(layer)
        del d

    def draw_game(self, canvas, t):
        W, H = self.W, self.H
        # board intro and shake
        intro = 0.55 + 0.45 * ease_out_back(t / 0.4, 1.6)
        shake = (0, 0)
        for at, level, _ in self.praise:
            if level >= 4 and 0 <= t - at < 0.45:
                k = (1 - (t - at) / 0.45) * self.cell * 0.12
                shake = (math.sin((t - at) * 90) * k, math.cos((t - at) * 77) * k)
        bx, by = self.board_c[0] + shake[0], self.board_c[1] + shake[1]
        paste_center(canvas, self.board_img, bx, by, scale=max(intro, 0.01) if t < 0.6 else 1.0)
        # marquee lights
        chase = any(0 <= t - at < 0.9 and level >= 2 for at, level, _ in self.praise)
        layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        colors = [(255, 92, 138), (255, 210, 63), (255, 255, 255), (61, 220, 151)]
        if t > 0.35:
            for i, (x, y) in enumerate(self.dots):
                on = (i + int(t * 12)) % 3 == 0 if chase else (i + int(t * 2)) % 2 == 0
                r = self.board_size * (0.011 if on else 0.008)
                col = colors[i % 4] if on else (255, 255, 255)
                ld.ellipse([x + shake[0] - r, y + shake[1] - r, x + shake[0] + r, y + shake[1] + r],
                           fill=col + ((255 if on else 110),))
        # warning shadows of new candies
        for t0, t1, cell, color in self.shadows:
            if t0 <= t < t1:
                x, y = self.cell_xy(*cell, shake)
                k = clamp((t - t0) / 0.25) * (0.75 + 0.25 * math.sin((t - t0) * 12))
                sh = self.sprite(color, None)
                paste_center(layer, with_alpha(sh, 0.3 * k), x, y, scale=0.8)
        canvas.alpha_composite(layer)
        if t < 0.6:
            return shake  # the candies appear just after the board, below
        return shake

    def draw_pieces(self, canvas, t, shake):
        for p in self.pieces:
            if t < p["appear"]:
                continue
            if p["pop"] is not None and t >= p["pop"] + 0.18:
                continue
            cell, sx, sy, alpha, ghosts = p["cell"], 1.0, 1.0, 1.0, []
            pos = None
            # where is it now
            moves = p["moves"]
            current = None
            for start, land, a, b in moves:
                if t < start:
                    current = current or a
                    break
                current = b
                if start <= t < land:
                    u = (t - start) / (land - start)
                    k = u ** 1.5
                    xa, ya = self.cell_xy(*a, shake)
                    xb, yb = self.cell_xy(*b, shake)
                    pos = (xa + (xb - xa) * k, ya + (yb - ya) * k)
                    for g, ga in ((0.025, 0.4), (0.05, 0.25), (0.075, 0.12)):
                        kg = max((t - g - start) / (land - start), 0) ** 1.5
                        ghosts.append(((xa + (xb - xa) * kg, ya + (yb - ya) * kg), ga))
                    horizontal = a[0] == b[0]
                    sx, sy = (1.12, 0.92) if horizontal else (0.92, 1.12)
                elif land <= t < land + 0.2:
                    v = (t - land) / 0.2
                    squash = math.sin(math.pi * v) * (1 - v * 0.3)
                    horizontal = a[0] == b[0]
                    sx, sy = (1 - 0.2 * squash, 1 + 0.12 * squash) if horizontal else (1 + 0.12 * squash, 1 - 0.2 * squash)
                elif start - 0.06 <= t < start:
                    pass
            if current is None:
                current = moves[0][2] if moves and t < moves[0][0] else p["cell"]
            if pos is None:
                pos = self.cell_xy(*current, shake)
            for start, land, a, b in moves:
                if start - 0.06 <= t < start:
                    sx = sy = 0.88
            # appear
            age = t - p["appear"]
            scale = ease_out_back(age / 0.28) if age < 0.28 else 1.0
            if p["pop"] is not None and t >= p["pop"]:
                v = (t - p["pop"]) / 0.18
                scale, alpha = 1 + 0.35 * v, 1 - v
            sprite = self.sprite(p["color"], p["dir"])
            for gp, ga in ghosts:
                paste_center(canvas, sprite, gp[0], gp[1], alpha=ga * alpha, sx=sx, sy=sy, scale=scale)
            paste_center(canvas, sprite, pos[0], pos[1], scale=scale, alpha=alpha, sx=sx, sy=sy)

    def draw_effects(self, canvas, t, shake):
        layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        cell = self.cell
        # taps: a touch dot that presses and a ring
        for at, c in self.taps:
            if -0.25 <= t - at < 0.4:
                x, y = self.cell_xy(*c, shake)
                x += cell * 0.18
                y += cell * 0.22
                if t < at:
                    k = ease_out((t - at + 0.25) / 0.25)
                    r = cell * 0.26
                    d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, int(150 * k)),
                              outline=(255, 255, 255, int(230 * k)), width=int(cell * 0.03))
                else:
                    v = (t - at) / 0.4
                    r = cell * (0.22 + 0.45 * ease_out(v))
                    d.ellipse([x - r, y - r, x + r, y + r], outline=(255, 255, 255, int(255 * (1 - v))),
                              width=max(2, int(cell * 0.06 * (1 - v))))
                    rr = cell * 0.22
                    d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(255, 255, 255, int(170 * (1 - v) ** 2)))
        for p in self.pops:
            dt = t - p["t"]
            if not 0 <= dt < 0.8:
                continue
            rgb = CANDY[p["color"]][0]
            pts = [self.cell_xy(*c, shake) for c in p["cells"]]
            if dt < 0.32:  # streak along the line
                v = dt / 0.32
                w = cell * 0.36 * (1 - v)
                xs, ys = [q[0] for q in pts], [q[1] for q in pts]
                d.line([(min(xs), min(ys)), (max(xs), max(ys))], fill=lighten(rgb, 0.6) + (int(220 * (1 - v)),),
                       width=max(1, int(w)))
            for c, (x, y) in zip(p["cells"], pts):
                if dt < 0.16:
                    v = dt / 0.16
                    r = cell * (0.3 + 0.4 * v)
                    d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, int(200 * (1 - v))))
                for ang, spd, sz in self.shards[(p["t"], c)]:
                    if dt > 0.6:
                        continue
                    dist = cell * 2.6 * spd * dt
                    sxp = x + math.cos(ang) * dist
                    syp = y + math.sin(ang) * dist + cell * 4.5 * dt * dt
                    r = cell * 0.075 * sz * (1 - dt / 0.6)
                    d.ellipse([sxp - r, syp - r, sxp + r, syp + r], fill=rgb + (255,))
                if dt < 0.5:
                    k = dt / 0.5
                    for j in range(2):
                        a = j * 2.6 + c[0]
                        d.polygon(star4(x + math.cos(a) * cell * (0.3 + 0.5 * k), y + math.sin(a) * cell * (0.3 + 0.5 * k),
                                        cell * 0.1 * (1 - k)), fill=(255, 255, 255, 230))
        canvas.alpha_composite(layer)

    def draw_praise(self, canvas, t, shake):
        bx, by = self.board_c
        for i, (at, level, combo) in enumerate(self.praise):
            nxt = self.praise[i + 1][0] if i + 1 < len(self.praise) else 99
            dt = t - at
            if not 0 <= dt < min(1.15, nxt - at):
                continue
            word = self.text["praise"].get(level)
            fade = clamp((1.15 - dt) / 0.25) if nxt - at > 1.15 else clamp((nxt - at - dt) / 0.08)
            rise = ease_in_out((dt - 0.8) / 0.35) * self.cell * 0.4
            if word:
                size = int(self.cell * (0.95 if level < 4 else 1.05))
                key = ("praise", word, size)
                if key not in self.head_sprites:
                    self.head_sprites[key] = text_sprite(word, fit_size(word, self.board_size * 0.9, size, stroke_ratio=0.09),
                                                         (255, 214, 64), (150, 70, 20), int(size * 0.09))
                paste_center(canvas, self.head_sprites[key], bx + shake[0], by - self.cell * 0.25 - rise + shake[1],
                             scale=ease_out_back(dt / 0.28, 2.4), alpha=fade, angle=-4 if level >= 3 else 0)
            if combo >= 2:
                text = self.text["combo"].format(combo)
                size = int(self.cell * 0.5)
                key = ("combo", text, size)
                if key not in self.head_sprites:
                    self.head_sprites[key] = text_sprite(text, size, (255, 255, 255), PINK, int(size * 0.12))
                paste_center(canvas, self.head_sprites[key], bx + shake[0],
                             by + self.cell * (0.62 if word else 0) - rise + shake[1],
                             scale=ease_out_back((dt - 0.08) / 0.25), alpha=fade)

    def draw_score(self, canvas, t):
        value, bump = self.scores[0][1], 0.0
        for i, (at, s) in enumerate(self.scores[1:], 1):
            prev = self.scores[i - 1][1]
            if t >= at:
                k = ease_out((t - at) / 0.4)
                value = int(prev + (s - prev) * k)
                if t - at < 0.25:
                    bump = math.sin(math.pi * (t - at) / 0.25) * 0.14
        size = int(self.cell * 0.62)
        sep = {"nl": ".", "de": ".", "es": ".", "it": ".", "pt-BR": ".", "tr": ".", "id": ".", "vi": ".",
               "fr": " ", "ru": " ", "pl": " "}.get(self.lang, ",")
        label = f"{value:,}".replace(",", sep)
        num = text_sprite(label, size, PINK, shadow=False, brand=True)
        w = max(num.width + size * 0.5, size * 4.2)
        pill = rounded(w, size * 1.45, size * 0.72, (255, 255, 255, 235))
        pill.alpha_composite(num, (int((pill.width - num.width) / 2), int((pill.height - num.height) / 2)))
        appear = ease_out_back((t - 0.25) / 0.4)
        paste_center(canvas, pill, self.score_c[0], self.score_c[1], scale=appear * (1 + bump))
        # speed badge
        st = t - 6.45
        if st >= 0:
            key = ("speed", self.text["speed"])
            if key not in self.head_sprites:
                s2 = int(self.cell * 0.36)
                tx = text_sprite(self.text["speed"], s2, (255, 255, 255), shadow=False)
                badge = rounded(tx.width + s2 * 0.8, s2 * 1.6, s2 * 0.8, PINK + (255,))
                badge.alpha_composite(tx, (int((badge.width - tx.width) / 2), int((badge.height - tx.height) / 2)))
                self.head_sprites[key] = badge
            badge = self.head_sprites[key]
            if self.fmt == "16x9":
                bx, byy = self.score_c[0] + pill.width / 2 + badge.width / 2 + 20, self.score_c[1]
            else:
                bx, byy = self.score_c[0], self.score_c[1] + pill.height / 2 + badge.height / 2 + 6
                if self.fmt == "1x1":
                    bx, byy = self.score_c[0] + pill.width / 2 + badge.width / 2 + 16, self.score_c[1]
            pulse = 1 + 0.06 * math.sin(st * 9) * clamp(1 - st / 1.5)
            paste_center(canvas, badge, bx, byy, scale=ease_out_back(st / 0.3, 2.6) * pulse)

    def draw_headline(self, canvas, t):
        x, y = self.head_c
        hook = self.text["hook"]
        if t < 2.85:
            times = [0.15, 0.8, 1.15]  # with the first tap, slide and pop
            out = ease_in_out((t - 2.6) / 0.25)
            if self.wide:
                # stacked, one word per line
                size = int(self.head_size * 1.3)
                for i, (word, at) in enumerate(zip(hook, times)):
                    if t >= at:
                        spr = self.headline(word, size)
                        yy = y + (i - 1) * size * 1.15
                        paste_center(canvas, spr, x - out * 60, yy, scale=ease_out_back((t - at) / 0.3, 2.2),
                                     alpha=1 - out)
            else:
                joiner = self.text["joiner"]
                full = joiner.join(hook)
                size = fit_size(full, self.head_w, self.head_size, stroke_ratio=0.06)
                total = text_len(full, size)
                for i, (word, at) in enumerate(zip(hook, times)):
                    if t >= at:
                        prefix = joiner.join(hook[:i]) + (joiner if i else "")
                        offset = text_len(prefix, size) + text_len(word, size) / 2
                        cx = x + total / 2 - offset if LANG["rtl"] else x - total / 2 + offset
                        paste_center(canvas, self.headline(word, size), cx, y - out * 40,
                                     scale=ease_out_back((t - at) / 0.3, 2.2), alpha=1 - out)
            return
        for text, t0, t1 in ((self.text["combos"], 2.85, 6.35), (self.text["last"], 6.35, 9.45)):
            if t0 <= t < t1:
                spr = self.headline_wrapped(text)
                if spr.height > self.head_bottom - 20:
                    spr = spr.resize((int(spr.width * (self.head_bottom - 20) / spr.height), self.head_bottom - 20),
                                     Image.LANCZOS)
                y = min(self.head_c[1], self.head_bottom - spr.height / 2)
                k = ease_out_back((t - t0) / 0.35, 1.6)
                out = ease_in_out((t - t1 + 0.22) / 0.22)
                paste_center(canvas, spr, x, y + (1 - k) * 50 - out * 40, scale=0.6 + 0.4 * k, alpha=clamp(k * 2) * (1 - out))

    def headline_wrapped(self, text):
        key = ("wrapped", text)
        if key in self.head_sprites:
            return self.head_sprites[key]
        size = self.head_size
        words = text.split()
        if text_len(text, size) + size * 0.12 <= self.head_w or self.fmt == "1x1" or len(words) < 2:
            size = fit_size(text, self.head_w, size, stroke_ratio=0.06)
            rows = [text]
        else:
            best = None
            for i in range(1, len(words)):
                a, b = " ".join(words[:i]), " ".join(words[i:])
                w = max(text_len(a, size), text_len(b, size))
                if best is None or w < best[0]:
                    best = (w, [a, b])
            rows = best[1]
            while max(text_len(r, size) for r in rows) + size * 0.12 > self.head_w:
                size -= 2
            if self.fmt == "1x1":
                size = min(size, int(self.head_size * 0.8))
        sprites = [text_sprite(r, size, (255, 255, 255), (120, 30, 110), int(size * 0.06)) for r in rows]
        lh = size * 1.08
        img = Image.new("RGBA", (max(s.width for s in sprites), int(lh * (len(rows) - 1) + sprites[0].height)),
                        (0, 0, 0, 0))
        for i, s in enumerate(sprites):
            img.alpha_composite(s, (int((img.width - s.width) / 2), int(i * lh)))
        self.head_sprites[key] = img
        return img

    def draw_brand(self, canvas, t):
        if self.brand_c is None:
            return
        key = "brand"
        if key not in self.head_sprites:
            size = 120 if self.fmt == "9x16" else 104
            icon = self.end["icon"].resize((int(size * 1.2), int(size * 1.25)), Image.LANCZOS)
            name = text_sprite("Sweet Arrows", int(size * 0.62), (255, 255, 255), brand=True)
            img = Image.new("RGBA", (icon.width + name.width, max(icon.height, name.height)), (0, 0, 0, 0))
            img.alpha_composite(icon, (0, (img.height - icon.height) // 2))
            img.alpha_composite(name, (icon.width - int(size * 0.05), (img.height - name.height) // 2))
            self.head_sprites[key] = img
        k = ease_out((t - 0.4) / 0.5)
        paste_center(canvas, self.head_sprites[key], self.brand_c[0], self.brand_c[1] + (1 - k) * 30, alpha=k)

    def draw_confetti(self, canvas, t, start):
        dt = t - start
        if not 0 <= dt < 2.6:
            return
        layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        for x, y, vx, vy, rot, vr, rgb, s in self.confetti:
            px, py = x + vx * dt, y + vy * dt + 300 * dt * dt
            a = math.radians(rot + vr * dt)
            w, h = s, s * 0.55 * abs(math.cos(a * 1.7)) + 1
            pts = [(px + math.cos(a) * dx - math.sin(a) * dy, py + math.sin(a) * dx + math.cos(a) * dy)
                   for dx, dy in ((-w, -h), (w, -h), (w, h), (-w, h))]
            d.polygon(pts, fill=rgb + (int(255 * clamp((2.6 - dt) / 0.5)),))
        canvas.alpha_composite(layer)

    def draw_features(self, canvas, t):
        dt = t - 9.55
        if dt < 0:
            return
        dim = Image.new("RGBA", canvas.size, (70, 20, 90, int(150 * ease_out(dt / 0.35))))
        canvas.alpha_composite(dim)
        unit = min(self.W, self.H)
        size = int(unit * (0.062 if not self.wide else 0.06))
        icons = [("H", None), ("S", None), ("C", None)]
        if "pills" not in self.head_sprites:
            pills = []
            size = min(size, fit_size(max(self.text["features"], key=lambda f: text_len(f, size)),
                                      self.W * 0.9 - size * 3.4, size))
            width = max(text_len(f, size) for f in self.text["features"]) + size * 3.4
            for (color, _), label in zip(icons, self.text["features"]):
                tx = text_sprite(label, size, INK, shadow=False)
                pill = rounded(width, size * 2.1, size * 1.05, (255, 255, 255, 250))
                candy = self.sprite(color, None).resize((int(size * 1.9), int(size * 1.9)), Image.LANCZOS)
                cy, ty = int((pill.height - candy.height) / 2), int((pill.height - tx.height) / 2)
                if LANG["rtl"]:  # candy on the right, text right-aligned
                    pill.alpha_composite(candy, (int(pill.width - size * 0.25 - candy.width), cy))
                    pill.alpha_composite(tx, (int(pill.width - size * 2.25 - tx.width), ty))
                else:
                    pill.alpha_composite(candy, (int(size * 0.25), cy))
                    pill.alpha_composite(tx, (int(size * 2.25), ty))
                pills.append(pill)
            self.head_sprites["pills"] = pills
        pills = self.head_sprites["pills"]
        gap = size * 0.6
        total = sum(p.height for p in pills) + gap * (len(pills) - 1)
        y = self.H / 2 - total / 2
        for i, pill in enumerate(pills):
            at = 0.2 + i * 0.32
            k = ease_out_back((dt - at) / 0.4, 1.5)
            if dt >= at:
                paste_center(canvas, pill, self.W / 2 + (1 - k) * self.W * 0.6, y + pill.height / 2,
                             alpha=clamp((dt - at) / 0.15))
            y += pill.height + gap

    def draw_end(self, t):
        e = self.end
        W, H = self.W, self.H
        dt = t - 12.4
        canvas = e["bg"].copy()
        rays = e["rays"].rotate(dt * 12, resample=Image.BILINEAR)
        self._paste_rays(canvas, rays, W / 2, e["ys"][0])
        self.background(canvas, t)
        # falling candies
        rnd = random.Random(3)
        for i in range(10):
            color = "HSCDOQ"[i % 6]
            x = rnd.random() * W
            speed = rnd.uniform(90, 160) * min(W, H) / 1080
            y = (rnd.random() * H + speed * dt) % (H + 200) - 100
            spr = self.sprite(color, "DURL"[i % 4])
            paste_center(canvas, spr, x, y, scale=0.55, alpha=0.55, angle=(dt * 40 + i * 50) % 360)
        k = ease_out_back((dt - 0.3) / 0.55, 1.7)
        float_y = math.sin(dt * 2.2) * min(W, H) * 0.008
        paste_center(canvas, e["icon"], W / 2, e["ys"][0] + float_y, scale=k)
        for i, (x, spr) in enumerate(e["letters"]):
            at = 0.75 + i * 0.045
            if dt >= at:
                paste_center(canvas, spr, W / 2 + x, e["ys"][1], scale=ease_out_back((dt - at) / 0.35, 2.2))
        ks = ease_out((dt - 1.45) / 0.45)
        paste_center(canvas, e["store"], W / 2, e["ys"][2] + (1 - ks) * 30, alpha=ks)
        kc = ease_out_back((dt - 1.9) / 0.4, 2.0)
        if dt >= 1.9:
            pulse = 1 + 0.045 * math.sin((dt - 1.9) * 2 * math.pi * 1.1) * clamp((dt - 2.3) / 0.3)
            cta = e["cta"]
            sweep = (dt - 2.6) % 1.8
            if dt > 2.6 and sweep < 0.6:
                cta = cta.copy()
                band = Image.new("L", cta.size, 0)
                bx = -cta.height + (cta.width + 2 * cta.height) * sweep / 0.6
                ImageDraw.Draw(band).polygon([(bx, 0), (bx + cta.height * 0.5, 0), (bx, cta.height),
                                              (bx - cta.height * 0.5, cta.height)], fill=120)
                from PIL import ImageChops
                band = ImageChops.multiply(band, e["cta_mask"])
                shine = Image.new("RGBA", cta.size, (255, 230, 240, 255))
                shine.putalpha(band)
                cta.alpha_composite(shine)
            paste_center(canvas, cta, W / 2, e["ys"][3], scale=kc * pulse)
        return canvas

    def _paste_rays(self, canvas, rays, cx, cy):
        x, y = int(cx - rays.width / 2), int(cy - rays.height / 2)
        x0, y0 = max(x, 0), max(y, 0)
        x1, y1 = min(x + rays.width, canvas.width), min(y + rays.height, canvas.height)
        canvas.paste((255, 255, 255, 255), (x0, y0, x1, y1), mask=rays.crop((x0 - x, y0 - y, x1 - x, y1 - y)))

    def frame(self, t):
        if t >= 12.9:
            return self.draw_end(t)
        canvas = self.bg.copy()
        self.background(canvas, t)
        shake = self.draw_game(canvas, t)
        self.draw_pieces(canvas, t, shake)
        self.draw_effects(canvas, t, shake)
        self.draw_praise(canvas, t, shake)
        self.draw_score(canvas, t)
        self.draw_headline(canvas, t)
        self.draw_brand(canvas, t)
        for at, level, _ in self.praise:
            if level >= 4:
                if 0 <= t - at < 0.3:
                    flash = Image.new("RGBA", canvas.size, (255, 255, 255, int(150 * (1 - (t - at) / 0.3))))
                    canvas.alpha_composite(flash)
                self.draw_confetti(canvas, t, at)
        self.draw_features(canvas, t)
        if t >= 12.4:  # iris wipe into the end card
            k = ease_in_out((t - 12.4) / 0.5)
            end = self.draw_end(t)
            mask = Image.new("L", canvas.size, 0)
            r = k * math.hypot(self.W, self.H) / 2
            ImageDraw.Draw(mask).ellipse([self.W / 2 - r, self.H / 2 - r, self.W / 2 + r, self.H / 2 + r], fill=255)
            canvas.paste(end, mask=mask)
            if 0 < k < 1:
                ring = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
                ImageDraw.Draw(ring).ellipse([self.W / 2 - r, self.H / 2 - r, self.W / 2 + r, self.H / 2 + r],
                                             outline=(255, 255, 255, 220), width=int(min(self.W, self.H) * 0.02))
                canvas.alpha_composite(ring)
        return canvas


# ---------------------------------------------------------------------------------------------- the sound

def read_wav(path):
    with wave.open(path) as w:
        data = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
        if w.getnchannels() == 2:
            data = data.reshape(-1, 2).mean(axis=1)
        if w.getframerate() != RATE:
            positions = np.arange(0, len(data), w.getframerate() / RATE)
            data = np.interp(positions, np.arange(len(data)), data)
    return data


def whoosh(length=0.35, rising=True):
    n = int(RATE * length)
    rnd = np.random.default_rng(5)
    noise = rnd.standard_normal(n).astype(np.float32)
    out = np.zeros(n, dtype=np.float32)
    # a one-pole low-pass whose cutoff sweeps up (or down)
    cut = np.linspace(0.02, 0.35, n) if rising else np.linspace(0.35, 0.02, n)
    y = 0.0
    for i in range(n):
        y += cut[i] * (noise[i] - y)
        out[i] = y
    env = np.sin(np.linspace(0, math.pi, n)) ** 1.5
    return out * env * 0.9


def soundtrack(ad, path):
    total = int(RATE * DURATION)
    music = read_wav(MUSIC)
    music = np.tile(music, int(total / len(music)) + 1)[:total] * 0.5
    fade = np.ones(total, dtype=np.float32)
    fade[: int(RATE * 0.15)] = np.linspace(0, 1, int(RATE * 0.15))
    fade[-int(RATE * 1.2):] = np.linspace(1, 0, int(RATE * 1.2))
    mix = music * fade
    sfx = {n: read_wav(os.path.join(SOUNDS, f"{n}.wav")) for n in
           ["tap", "pop", "star", "win", "coin", "squish", "bonk"] + [f"combo{i}" for i in range(1, 9)]}
    swoosh_up, swoosh_down = whoosh(0.35, True), whoosh(0.5, False)

    def add(sound, at, gain=1.0):
        i = int(at * RATE)
        if i >= total:
            return
        seg = sound[: total - i]
        mix[i:i + len(seg)] += seg * gain

    for at in (0.15, 0.8, 1.15):
        add(swoosh_up, at - 0.12, 0.35)
    for at, _ in ad.taps:
        add(sfx["tap"], at, 0.9)
    for p in ad.pops:
        add(sfx["squish"], p["land"], 0.6)
    for p, (at, level, combo) in zip(ad.pops, ad.praise):
        add(sfx["pop"], at, 0.9)
        add(sfx[f"combo{min(combo, 8)}"], at, 0.75)
        if level >= 2:
            add(sfx["star"], at + 0.05, 0.55)
        if level >= 4:
            add(sfx["coin"], at + 0.15, 0.5)
            add(sfx["coin"], at + 0.3, 0.4)
    for p in ad.pieces:
        if p["appear"] > 1.0:
            add(sfx["bonk"], p["appear"], 0.25)
    add(swoosh_up, 2.75, 0.3)
    add(swoosh_up, 6.25, 0.3)
    for i in range(3):
        add(sfx["pop"], 9.75 + i * 0.32, 0.7)
    add(swoosh_down, 12.3, 0.6)
    add(sfx["win"], 13.0, 0.8)
    add(sfx["star"], 14.3, 0.5)
    peak = np.max(np.abs(mix))
    if peak > 0.95:
        mix *= 0.95 / peak
    pcm = (np.clip(mix, -1, 1) * 32767).astype(np.int16)
    stereo = np.repeat(pcm[:, None], 2, axis=1)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(stereo.tobytes())


# --------------------------------------------------------------------------------------------- the output

def render(lang, fmt, out_path, stills=None):
    ad = Ad(lang, fmt)
    with tempfile.TemporaryDirectory() as temp:
        audio = os.path.join(temp, "audio.wav")
        soundtrack(ad, audio)
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{ad.W}x{ad.H}",
               "-r", str(FPS), "-i", "-", "-i", audio, "-c:v", "libx264", "-preset", "slow", "-crf", "17",
               "-profile:v", "high", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest",
               "-movflags", "+faststart", out_path]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        frames = int(DURATION * FPS)
        still_frames = {int(s * FPS): s for s in (stills or {}).get("times", [])}
        for i in range(frames):
            img = ad.frame(i / FPS).convert("RGB")
            proc.stdin.write(img.tobytes())
            if i in still_frames:
                img.save(os.path.join(stills["dir"], f"{lang}-{fmt}-{still_frames[i]:04.1f}s.jpg"), quality=85)
        proc.stdin.close()
        if proc.wait() != 0:
            sys.exit(f"ffmpeg failed for {out_path}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="Sweet Arrows advertentie")
    parser.add_argument("--lang", action="append", choices=list(TEXT))
    parser.add_argument("--format", action="append", choices=list(FORMATS))
    parser.add_argument("--stills", help="folder for a few stills of each video")
    parser.add_argument("--frame", type=float, help="only write this one moment as a PNG (for checking)")
    args = parser.parse_args()
    langs = args.lang or list(TEXT)
    fmts = args.format or list(FORMATS)
    if args.frame is not None:
        os.makedirs(args.out, exist_ok=True)
        for lang in langs:
            for fmt in fmts:
                Ad(lang, fmt).frame(args.frame).convert("RGB").save(
                    os.path.join(args.out, f"{lang}-{fmt}-{args.frame:04.1f}s.png"))
        return
    stills = None
    if args.stills:
        os.makedirs(args.stills, exist_ok=True)
        stills = {"dir": args.stills, "times": [1.3, 4.0, 5.8, 8.8, 11.5, 16.0]}
    for lang in langs:
        folder = os.path.join(args.out, TEXT[lang]["folder"])
        os.makedirs(folder, exist_ok=True)
        for fmt in fmts:
            out = os.path.join(folder, f"Sweet Arrows advertentie {FORMATS[fmt][0]}.mp4")
            render(lang, fmt, out, stills)
            print("written:", out)


if __name__ == "__main__":
    main()
