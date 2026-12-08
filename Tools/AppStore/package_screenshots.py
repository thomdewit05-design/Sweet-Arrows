#!/usr/bin/env python3
"""Puts the framed App Store screenshots into one folder per language, ready to unzip in Downloads.

  <zip>/LEES MIJ.txt                                      which folder goes in which App Store Connect slot
  <zip>/Nederlands (nl)/iPhone 6.9 inch (1320x2868)/1-game.png ...
                       /iPhone 6.1-6.3 inch (1206x2622)/...
                       /iPad 12.9-13 inch (2064x2752)/...
                       /Zoekresultaten (3840x2560)/search.png
                       /App Store-tekst.txt   (from docs/appstore/listing/<lang>.md, when it exists)

Every picture is checked: exact size for its folder and RGB without transparency (App Store Connect
refuses anything else).

Run: python3 Tools/AppStore/package_screenshots.py --framed DIR --zip "Sweet Arrows App Store"
"""
import argparse
import os
import shutil
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
LISTINGS = os.path.join(HERE, "..", "..", "docs", "appstore", "listing")

NAMES = {
    "en": "English", "nl": "Nederlands", "de": "Deutsch", "fr": "Français", "es": "Español",
    "it": "Italiano", "pt-BR": "Português (Brasil)", "pl": "Polski", "tr": "Türkçe", "ru": "Русский",
    "ja": "日本語", "ko": "한국어", "zh-Hans": "简体中文", "zh-Hant": "繁體中文", "ar": "العربية",
    "hi": "हिन्दी", "id": "Bahasa Indonesia", "th": "ไทย", "vi": "Tiếng Việt", "uk": "Українська", "cs": "Čeština",
    "sk": "Slovenčina", "hr": "Hrvatski", "ro": "Română", "sv": "Svenska", "da": "Dansk", "nb": "Norsk", "fi": "Suomi",
    "hu": "Magyar", "el": "Ελληνικά", "he": "עברית", "ms": "Bahasa Melayu", "ca": "Català", "pt-PT": "Português (Portugal)",
}
# (suffix of the framed folder, folder name in the ZIP, exact size)
DEVICES = [
    ("", "iPhone 6.9 inch (1320x2868)", (1320, 2868)),
    ("-6.3", "iPhone 6.1-6.3 inch (1206x2622)", (1206, 2622)),
    ("-ipad", "iPad 12.9-13 inch (2064x2752)", (2064, 2752)),
    ("-search", "Zoekresultaten (3840x2560)", (3840, 2560)),
]
README = """Sweet Arrows - App Store-afbeeldingen

Elke taal heeft een eigen map. Kies in App Store Connect eerst de taal (rechtsboven bij de app-informatie),
en sleep dan per vak de bestanden uit de map met dezelfde naam:

  Vak "iPhone 6.9 inch"             -> map "iPhone 6.9 inch (1320x2868)"
  Vak "iPhone 6.1 inch / 6.3 inch"  -> map "iPhone 6.1-6.3 inch (1206x2622)"
  Vak "iPad 12.9 inch / 13 inch"    -> map "iPad 12.9-13 inch (2064x2752)"
  Vak "Search Results"              -> map "Zoekresultaten (3840x2560)"

Zie je alleen het vak 6.1/6.3 inch en geen 6.9 inch? Gebruik dan de map "iPhone 6.1-6.3 inch (1206x2622)".
Zet ze in deze volgorde: 1-game, 2-home, 3-result, 4-shop, 5-gift.
De teksten per taal staan in "App Store-tekst.txt" in elke taalmap.
"""


def check(path, size):
    """Exact size, RGB, no transparency, or the upload in App Store Connect fails."""
    with Image.open(path) as image:
        if image.size != size or image.mode != "RGB":
            return f"{path}: {image.size[0]}x{image.size[1]} {image.mode}, expected {size[0]}x{size[1]} RGB"
    return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--framed", required=True)
    parser.add_argument("--zip", required=True, help="folder to fill (the workflow uploads it as one ZIP)")
    args = parser.parse_args()
    shutil.rmtree(args.zip, ignore_errors=True)
    os.makedirs(args.zip)
    with open(os.path.join(args.zip, "LEES MIJ.txt"), "w", encoding="utf-8") as readme:
        readme.write(README)
    count, problems = 0, []
    for lang, name in NAMES.items():
        target = os.path.join(args.zip, f"{name} ({lang})")
        for suffix, device, size in DEVICES:
            source = os.path.join(args.framed, lang + suffix)
            if not os.path.isdir(source):
                continue
            os.makedirs(os.path.join(target, device), exist_ok=True)
            for file in sorted(os.listdir(source)):
                problem = check(os.path.join(source, file), size)
                if problem:
                    problems.append(problem)
                shutil.copy(os.path.join(source, file), os.path.join(target, device, file))
                count += 1
        listing = os.path.join(LISTINGS, f"{lang}.md")
        if os.path.isdir(target) and os.path.exists(listing):
            shutil.copy(listing, os.path.join(target, "App Store-tekst.txt"))
    print(f"packed {count} images")
    if problems:
        print("\n".join(problems))
        sys.exit(f"{len(problems)} images have the wrong size or format")


if __name__ == "__main__":
    main()
