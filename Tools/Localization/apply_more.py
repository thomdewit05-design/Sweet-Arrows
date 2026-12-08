#!/usr/bin/env python3
"""Writes the languages in Tools/Localization/more/<lang>.json into the app and the marketing tools.

Each file holds, for one language:
  strings    every key of Localizable.xcstrings (English) -> translation
  tracking   the App Tracking Transparency prompt (InfoPlist.xcstrings)
  headlines  the 5 [headline, line below] pairs of the App Store screenshots (Tools/AppStore/headlines.json)
  ad         the texts of the animated ad (Tools/Promo/ad_texts.json)
The App Store page itself is docs/appstore/listing/<lang>.md.

Run: python3 Tools/Localization/apply_more.py   (checks every key and placeholder; exits 1 on a problem)
"""
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
RES = os.path.join(ROOT, "SweetArrows", "Resources")
PLACEHOLDER = re.compile(r"%(?:lld|@|d)")


def unit(value):
    return {"stringUnit": {"state": "translated", "value": value}}


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save(path, data, indent=2):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=indent, ensure_ascii=False)
        f.write("\n")


def main():
    files = sorted(glob.glob(os.path.join(HERE, "more", "*.json")))
    languages = {os.path.splitext(os.path.basename(p))[0]: load(p) for p in files}
    problems = []

    catalog_path = os.path.join(RES, "Localizable.xcstrings")
    catalog = load(catalog_path)
    for key, entry in catalog["strings"].items():
        if entry.get("shouldTranslate") is False or "localizations" not in entry:
            continue
        for lang, data in languages.items():
            value = data["strings"].get(key)
            if not value:
                problems.append(f"{lang}: missing {key!r}")
                continue
            if sorted(PLACEHOLDER.findall(key)) != sorted(PLACEHOLDER.findall(value)):
                problems.append(f"{lang}: placeholders differ in {key!r}")
                continue
            entry["localizations"][lang] = unit(value)
    save(catalog_path, catalog)

    info_path = os.path.join(RES, "InfoPlist.xcstrings")
    info = load(info_path)
    for lang, data in languages.items():
        info["strings"]["NSUserTrackingUsageDescription"]["localizations"][lang] = unit(data["tracking"])
    save(info_path, info)

    # headlines.json keeps one line per screenshot, like the existing file
    headlines_path = os.path.join(ROOT, "Tools", "AppStore", "headlines.json")
    headlines = load(headlines_path)
    for lang, data in languages.items():
        if len(data["headlines"]) != 5:
            problems.append(f"{lang}: needs 5 headlines")
        headlines[lang] = data["headlines"]
    lines = ["{"]
    items = list(headlines.items())
    for i, (lang, value) in enumerate(items):
        end = "," if i < len(items) - 1 else ""
        if lang.startswith("_"):
            lines.append(f"  {json.dumps(lang)}: {json.dumps(value, ensure_ascii=False)}{end}")
            continue
        rows = [f"    {json.dumps(pair, ensure_ascii=False)}" for pair in value]
        lines.append(f"  {json.dumps(lang)}: [\n" + ",\n".join(rows) + f"\n  ]{end}")
    lines.append("}")
    with open(headlines_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    ad_path = os.path.join(ROOT, "Tools", "Promo", "ad_texts.json")
    ads = load(ad_path)
    for lang, data in languages.items():
        ads[lang] = data["ad"]
    lines = ["{"]
    items = list(ads.items())
    for i, (lang, value) in enumerate(items):
        end = "," if i < len(items) - 1 else ""
        lines.append(f"  {json.dumps(lang)}: {json.dumps(value, ensure_ascii=False)}{end}")
    lines.append("}")
    with open(ad_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    for lang in languages:
        if not os.path.exists(os.path.join(ROOT, "docs", "appstore", "listing", f"{lang}.md")):
            problems.append(f"{lang}: no App Store text in docs/appstore/listing/{lang}.md")
    if problems:
        print("\n".join(problems))
        sys.exit(1)
    print(f"wrote {', '.join(languages)}")


if __name__ == "__main__":
    main()
