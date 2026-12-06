#!/usr/bin/env python3
"""Turns the autoplay recordings into the App Store preview videos and short clips for TikTok/Reels/Shorts.

Input (from the preview-video workflow), per device folder <raw>/<iphone|ipad>/:
  raw.mov        simulator screen recording (no sound)
  start.txt      Unix time at which the recording started
  autoplay.log   one line per tap of the demo player: "<unix time> <slide|turn|none> <combo> <celebration>"

Output in <out>:
  App Store preview/iPhone 6.1-6.9 inch (886x1920).mp4   28 s, 30 fps, H.264 + AAC stereo
  App Store preview/iPad 12.9-13 inch (1200x1600).mp4
  TikTok Reels Shorts/<Nederlands|English>/<n>-<name>.mp4   1080 x 1920, about 9 s, hook text on top
  TikTok Reels Shorts/Bijschriften.txt                       caption and hashtags per clip
  preview/*.jpg                                              stills to check the result (with --preview)

The sound is rebuilt from the tap log with the game's own sounds and music, because simulator recordings are silent.
Needs ffmpeg, numpy and Pillow. Run: python3 Tools/Promo/make_videos.py --raw DIR --out DIR [--preview]
"""
import argparse
import os
import subprocess
import tempfile
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
SOUNDS = os.path.join(ROOT, "SweetArrows", "Resources", "Sounds")
MUSIC = os.path.join(ROOT, "SweetArrows", "Resources", "Music", "game_groove.wav")
FONT = os.path.join(ROOT, "SweetArrows", "Resources", "Fonts", "Fredoka-Bold.ttf")
FONT_MEDIUM = os.path.join(ROOT, "SweetArrows", "Resources", "Fonts", "Fredoka-Medium.ttf")
RATE = 44100
PREVIEW_SECONDS = 28.0
PREVIEWS = {"iphone": ("iPhone 6.1-6.9 inch (886x1920).mp4", 886, 1920),
            "ipad": ("iPad 12.9-13 inch (1200x1600).mp4", 1200, 1600)}

# Short clips: (file name, hook per language). The order follows the best moments of the recording.
CLIPS = [
    ("1-combo", {"nl": "Alleen 1% haalt deze combo", "en": "Only 1% can hit this combo"}),
    ("2-satisfying", {"nl": "Het meest bevredigende spelletje van vandaag",
                      "en": "The most satisfying game you'll play today"}),
    ("3-tap-slide-pop", {"nl": "Tik. Glijd. Plop.", "en": "Tap. Slide. Pop."}),
    ("4-how-long", {"nl": "Hoe lang hou jij het vol?", "en": "How long can you keep up?"}),
    ("5-record", {"nl": "Kun jij mijn record verslaan?", "en": "Can you beat my high score?"}),
]
LANGUAGES = {"nl": ("Nederlands", "Gratis in de App Store"), "en": ("English", "Free on the App Store")}
CAPTIONS = {
    "nl": "Tik, glijd en plop! Zet 3 snoepjes van een kleur op een rij voordat het bord vol is. "
          "Sweet Arrows is gratis in de App Store (link in bio).\n"
          "#puzzelspel #satisfying #snoep #iphonegames #mobilegame #fyp #voorjou",
    "en": "Tap, slide and pop! Line up 3 candies of a color before the board fills up. "
          "Sweet Arrows is free on the App Store (link in bio).\n"
          "#puzzlegame #satisfying #candy #iphonegames #mobilegames #fyp #oddlysatisfying",
}


def read_wav(path):
    with wave.open(path) as w:
        data = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
        if w.getnchannels() == 2:
            data = data.reshape(-1, 2).mean(axis=1)
        if w.getframerate() != RATE:
            positions = np.arange(0, len(data), w.getframerate() / RATE)
            data = np.interp(positions, np.arange(len(data)), data)
    return data


def load_take(folder):
    start = float(open(os.path.join(folder, "start.txt")).read().strip())
    events = []
    for line in open(os.path.join(folder, "autoplay.log")):
        parts = line.split()
        if len(parts) == 4:
            events.append((float(parts[0]) - start, parts[1], int(parts[2]), int(parts[3])))
    return os.path.join(folder, "raw.mov"), events


def best_window(events, length):
    """Start time of the stretch with the most (and biggest) pops, beginning just before a tap."""
    if not events:
        return 0.0
    weights = [(t, (2 + 3 * celebration) if combo > 0 else 0) for t, _, combo, celebration in events]
    best, best_start = -1, max(events[0][0] - 0.6, 0)
    for t, _ in weights:
        start = max(t - 0.6, 0)
        score = sum(w for s, w in weights if start <= s <= start + length - 1.5)
        if score > best:
            best, best_start = score, start
    return best_start


def pop_moments(events, count, length):
    """The biggest pops, at least a clip apart, as clip start times."""
    pops = sorted((e for e in events if e[2] > 0), key=lambda e: (-e[3], -e[2], e[0]))
    chosen = []
    for t, _, _, _ in pops:
        start = max(t - 3.0, 0)
        if all(abs(start - other) >= length for other in chosen):
            chosen.append(start)
        if len(chosen) == count:
            break
    # Too few separate pops: let clips overlap rather than leave hooks out.
    for t, _, _, _ in pops:
        if len(chosen) == count:
            break
        start = max(t - 3.0, 0)
        if all(abs(start - other) >= 2 for other in chosen):
            chosen.append(start)
    return sorted(chosen)


def soundtrack(events, start, length, path):
    """Music plus the game's sounds at the logged taps, written as a stereo WAV."""
    total = int(length * RATE)
    music = read_wav(MUSIC)
    track = np.resize(music, total) * 0.35
    sounds = {}

    def add(name, at, gain):
        sounds.setdefault(name, read_wav(os.path.join(SOUNDS, f"{name}.wav")))
        sound = sounds[name] * gain
        begin = int((at - start) * RATE)
        if begin >= total or begin + len(sound) <= 0:
            return
        clip = sound[max(-begin, 0):total - begin]
        track[max(begin, 0):max(begin, 0) + len(clip)] += clip

    for t, kind, combo, celebration in events:
        if kind == "slide":
            add("squish", t, 0.7)
        elif kind == "turn":
            add("tap", t, 0.6)
        if combo > 0:
            # The pop lands when the candy stops sliding, a moment after the tap.
            add("pop", t + 0.15, 0.9)
            add(f"combo{min(combo, 8)}", t + 0.15, 0.8)
            if celebration >= 3:
                add("star", t + 0.3, 0.6)
    fade = int(0.8 * RATE)
    track[-fade:] *= np.linspace(1, 0, fade)
    track = np.clip(track, -1, 1)
    stereo = (np.repeat(track[:, None], 2, axis=1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(stereo.tobytes())


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], check=True)


def preview_video(raw, events, width, height, out_path, temp):
    start = best_window(events, PREVIEW_SECONDS)
    audio = os.path.join(temp, f"preview-{width}.wav")
    soundtrack(events, start, PREVIEW_SECONDS, audio)
    ffmpeg("-ss", f"{start:.2f}", "-t", f"{PREVIEW_SECONDS}", "-i", raw, "-i", audio,
           "-vf", f"fps=30,scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height},"
                  "setsar=1,format=yuv420p",
           "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-profile:v", "high", "-level", "4.0",
           "-b:v", "10M", "-maxrate", "12M", "-bufsize", "20M", "-c:a", "aac", "-b:a", "256k", "-ar", "44100",
           "-ac", "2", "-t", f"{PREVIEW_SECONDS}", "-movflags", "+faststart", out_path)


def wrap(draw, text, font, width):
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if draw.textlength(trial, font=font) <= width or not line:
            line = trial
        else:
            lines.append(line)
            line = word
    return lines + [line]


# Short clip layout: 1080 x 1920, hook on top, the phone screen below.
CLIP_W, CLIP_H = 1080, 1920
SCREEN = (195, 380, 690, 1500)  # x, y, width, height of the game picture
RADIUS, BEZEL = 70, 22


def clip_overlay(hook, footer, path):
    """Background, hook text and phone bezel, with a transparent hole where the game plays."""
    image = Image.new("RGB", (CLIP_W, CLIP_H))
    draw = ImageDraw.Draw(image)
    for y in range(CLIP_H):
        t = y / (CLIP_H - 1)
        a, b = (0xFF, 0x5C, 0x8A), (0xA2, 0x59, 0xFF)
        draw.line([(0, y), (CLIP_W, y)], fill=tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3)))
    image = image.convert("RGBA")
    size = 96
    while True:
        font = ImageFont.truetype(FONT, size)
        lines = wrap(draw, hook, font, CLIP_W - 120)
        if len(lines) <= 2 or size <= 64:
            break
        size -= 6
    small = ImageFont.truetype(FONT_MEDIUM, 46)
    line_h = int(size * 1.15)
    total = line_h * len(lines) + 24 + 56
    y = 40 + (300 - total) // 2
    shadow = Image.new("RGBA", image.size, (0, 0, 0, 0))
    shadow_draw = ImageDraw.Draw(shadow)
    for i, line in enumerate(lines):
        x = (CLIP_W - draw.textlength(line, font=font)) / 2
        shadow_draw.text((x, y + i * line_h + 6), line, font=font, fill=(60, 20, 70, 120))
    image.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(5)))
    draw = ImageDraw.Draw(image)
    for i, line in enumerate(lines):
        draw.text(((CLIP_W - draw.textlength(line, font=font)) / 2, y + i * line_h), line, font=font, fill="white")
    footer_y = y + line_h * len(lines) + 24
    draw.text(((CLIP_W - draw.textlength(footer, font=small)) / 2, footer_y), footer, font=small,
              fill=(255, 255, 255, 230))

    x, y, w, h = SCREEN
    bezel = Image.new("RGBA", image.size, (0, 0, 0, 0))
    ImageDraw.Draw(bezel).rounded_rectangle([x - BEZEL, y + 24 - BEZEL, x + w + BEZEL, y + h + 24 + BEZEL],
                                            RADIUS + BEZEL, fill=(40, 10, 60, 130))
    image.alpha_composite(bezel.filter(ImageFilter.GaussianBlur(30)))
    ImageDraw.Draw(image).rounded_rectangle([x - BEZEL, y - BEZEL, x + w + BEZEL, y + h + BEZEL],
                                            RADIUS + BEZEL, fill=(28, 24, 34, 255))
    hole = Image.new("L", image.size, 0)
    ImageDraw.Draw(hole).rounded_rectangle([x, y, x + w, y + h], RADIUS, fill=255)
    alpha = image.getchannel("A")
    alpha.paste(0, mask=hole)
    image.putalpha(alpha)
    image.save(path)


def short_clip(raw, events, start, length, overlay, out_path, temp):
    audio = os.path.join(temp, f"clip-{start:.1f}.wav")
    soundtrack(events, start, length, audio)
    x, y, w, h = SCREEN
    ffmpeg("-loop", "1", "-i", overlay, "-ss", f"{start:.2f}", "-t", f"{length}", "-i", raw, "-i", audio,
           "-filter_complex",
           f"color=c=black:s={CLIP_W}x{CLIP_H}:r=30:d={length}[bg];"
           f"[1:v]fps=30,scale={w}:{h},setsar=1[game];[bg][game]overlay={x}:{y}[base];"
           f"[base][0:v]overlay=0:0:shortest=1,format=yuv420p[v]",
           "-map", "[v]", "-map", "2:a", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
           "-c:a", "aac", "-b:a", "192k", "-t", f"{length}", "-movflags", "+faststart", out_path)


def still(video, at, path):
    ffmpeg("-ss", f"{at}", "-i", video, "-frames:v", "1", "-q:v", "3", path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args()
    store = os.path.join(args.out, "App Store preview")
    social = os.path.join(args.out, "TikTok Reels Shorts")
    stills = os.path.join(args.out, "preview")
    for folder in (store, social, stills):
        os.makedirs(folder, exist_ok=True)

    with tempfile.TemporaryDirectory() as temp:
        for device, (name, width, height) in PREVIEWS.items():
            folder = os.path.join(args.raw, device)
            if not os.path.exists(os.path.join(folder, "raw.mov")):
                continue
            raw, events = load_take(folder)
            path = os.path.join(store, name)
            preview_video(raw, events, width, height, path, temp)
            print(f"{name}: {len(events)} taps, {sum(1 for e in events if e[2] > 0)} pops")
            if args.preview:
                for at in (1, 10, 20):
                    still(path, at, os.path.join(stills, f"{device}-preview-{at:02d}s.jpg"))

        iphone = os.path.join(args.raw, "iphone")
        if os.path.exists(os.path.join(iphone, "raw.mov")):
            raw, events = load_take(iphone)
            length = 9.0
            starts = pop_moments(events, len(CLIPS), length)
            captions = []
            for lang, (language, footer) in LANGUAGES.items():
                folder = os.path.join(social, language)
                os.makedirs(folder, exist_ok=True)
                for (name, hooks), start in zip(CLIPS, starts):
                    overlay = os.path.join(temp, f"overlay-{lang}-{name}.png")
                    clip_overlay(hooks[lang], footer, overlay)
                    path = os.path.join(folder, f"{name}.mp4")
                    short_clip(raw, events, start, length, overlay, path, temp)
                    if args.preview and lang == "nl":
                        still(path, 3.5, os.path.join(stills, f"clip-{name}.jpg"))
                captions.append(f"=== {language} ===\n{CAPTIONS[lang]}\n")
            with open(os.path.join(social, "Bijschriften.txt"), "w", encoding="utf-8") as f:
                f.write("Bijschrift en hashtags om onder elke video te zetten.\n\n" + "\n".join(captions))
            print(f"{len(starts)} clips per language")


if __name__ == "__main__":
    main()
