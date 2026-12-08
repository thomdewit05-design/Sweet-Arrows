#!/usr/bin/env python3
"""ASO check for docs/appstore/listing/<lang>.md: field lengths, and keywords that repeat a word from name or subtitle.

Run: python3 Tools/AppStore/check_aso.py [-v] [lang ...]
"""
import glob
import os
import re
import sys

DOCS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "docs", "appstore", "listing")
LIMITS = {"Naam": 30, "Subtitel": 30, "Promotietekst": 170, "Beschrijving": 4000, "Trefwoorden": 100}
FILLER = {"app", "game", "games", "free", "gratis", "the", "de", "het", "een", "for", "voor", "and", "en"}
CATEGORY = {"puzzle", "casual", "games"}  # English category words, indexed already


def words(text):
    return {w for w in re.split(r"[\s,&:!.\-–—、，・]+", text.lower()) if w}


def check(path, verbose):
    lang = os.path.basename(path)[:-3]
    text = open(path, encoding="utf-8").read()
    found = {k.split(" ")[0]: v for k, v in re.findall(r"\*\*([^*]+)\*\* \([^)]*\)\n```\n(.*?)\n```", text, re.S)}
    problems = []
    for field, limit in LIMITS.items():
        if field not in found:
            problems.append(f"no field {field}")
            continue
        n = len(found[field])
        if n > limit:
            problems.append(f"{field} too long: {n}/{limit}")
    kw = found.get("Trefwoorden", "")
    if ", " in kw or kw.endswith(","):
        problems.append("keywords: no spaces after commas, no trailing comma")
    title = words(found.get("Naam", "") + " " + found.get("Subtitel", ""))
    seen = set()
    for item in kw.split(","):
        for w in words(item):
            if w in title:
                problems.append(f"keyword word '{w}' already in name/subtitle")
            if w in seen:
                problems.append(f"keyword word '{w}' repeated")
            if w in FILLER or (lang.startswith("en") and w in CATEGORY):
                problems.append(f"keyword word '{w}' is a filler or category word")
            seen.add(w)
    if not found.get("Naam", "").startswith("Sweet Arrows"):
        problems.append("name must start with Sweet Arrows")
    counts = " ".join(f"{f[:4]}={len(found.get(f, ''))}" for f in LIMITS)
    if problems or verbose:
        print(f"{lang:8} {counts}" + "".join(f"\n         ! {p}" for p in problems))
    return not problems


if __name__ == "__main__":
    verbose = "-v" in sys.argv
    langs = [a for a in sys.argv[1:] if a != "-v"]
    paths = [os.path.join(DOCS, f"{l}.md") for l in langs] or sorted(glob.glob(os.path.join(DOCS, "*.md")))
    ok = all([check(p, verbose) for p in paths])
    print("ASO check ok" if ok else "fix the lines above")
    sys.exit(0 if ok else 1)
