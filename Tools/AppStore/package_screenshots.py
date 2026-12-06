#!/usr/bin/env python3
"""Puts the framed App Store screenshots into one folder per language, ready to unzip in Downloads.

  <zip>/Nederlands (nl)/iPhone 6.9 inch/1-game.png ...
                       /iPhone 6.3 inch/...
                       /iPad 13 inch/...
                       /App Store-tekst.txt   (from docs/appstore/listing/<lang>.md, when it exists)

Run: python3 Tools/AppStore/package_screenshots.py --framed DIR --zip "Sweet Arrows App Store"
"""
import argparse
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
LISTINGS = os.path.join(HERE, "..", "..", "docs", "appstore", "listing")

NAMES = {
    "en": "English", "nl": "Nederlands", "de": "Deutsch", "fr": "Français", "es": "Español",
    "it": "Italiano", "pt-BR": "Português (Brasil)", "pl": "Polski", "tr": "Türkçe", "ru": "Русский",
    "ja": "日本語", "ko": "한국어", "zh-Hans": "简体中文", "zh-Hant": "繁體中文", "ar": "العربية",
    "hi": "हिन्दी", "id": "Bahasa Indonesia", "th": "ไทย", "vi": "Tiếng Việt",
}
DEVICES = [("", "iPhone 6.9 inch"), ("-6.3", "iPhone 6.3 inch"), ("-ipad", "iPad 13 inch")]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--framed", required=True)
    parser.add_argument("--zip", required=True, help="folder to fill (the workflow uploads it as one ZIP)")
    args = parser.parse_args()
    shutil.rmtree(args.zip, ignore_errors=True)
    count = 0
    for lang, name in NAMES.items():
        target = os.path.join(args.zip, f"{name} ({lang})")
        for suffix, device in DEVICES:
            source = os.path.join(args.framed, lang + suffix)
            if not os.path.isdir(source):
                continue
            os.makedirs(os.path.join(target, device), exist_ok=True)
            for file in sorted(os.listdir(source)):
                shutil.copy(os.path.join(source, file), os.path.join(target, device, file))
                count += 1
        listing = os.path.join(LISTINGS, f"{lang}.md")
        if os.path.isdir(target) and os.path.exists(listing):
            shutil.copy(listing, os.path.join(target, "App Store-tekst.txt"))
    print(f"packed {count} screenshots")


if __name__ == "__main__":
    main()
