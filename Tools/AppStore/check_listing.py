#!/usr/bin/env python3
"""Checks the App Store text lengths in docs/appstore/listing/<lang>.md (and docs/appstore/listing.md)."""
import glob
import os
import re
import sys

DOCS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "docs", "appstore")
ok = True
for path in [os.path.join(DOCS, "listing.md")] + sorted(glob.glob(os.path.join(DOCS, "listing", "*.md"))):
    text = open(path, encoding="utf-8").read()
    name = os.path.relpath(path, DOCS)
    for label, limit, block in re.findall(r"\*\*([^*]+)\*\* \((?:max\.? )(\d+)[^)]*\)\n```\n(.*?)\n```", text, re.S):
        length = len(block)
        bad = length > int(limit)
        if label.startswith(("Trefwoorden", "Keywords")) and ", " in block:
            print(f"{name}: {label}: no spaces after commas")
            bad = True
        ok &= not bad
        if bad or "-v" in sys.argv:
            print(f"{'TOO LONG' if bad else 'ok':8} {length:5}/{limit:<5} {name}: {label}")
print("all lengths ok" if ok else "fix the lines above")
sys.exit(0 if ok else 1)
