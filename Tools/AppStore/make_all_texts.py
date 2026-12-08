#!/usr/bin/env python3
"""Builds docs/appstore/App-Store-teksten-alle-talen.md (and the same text as .txt) from docs/appstore/listing/*.md.

One file with every language, for filling in App Store Connect by hand or with Claude in Chrome.
Run: python3 Tools/AppStore/make_all_texts.py
"""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(HERE, "..", "..", "docs", "appstore")
URL = "https://thomdewit05-design.github.io/Sweet-Arrows/"
VERSION = "1.0.1"
# Order of the file and the Dutch name of each language.
LANGUAGES = [
    ("nl", "Nederlands"), ("en", "English (U.S.)"), ("en-GB", "English (U.K.)"), ("de", "Duits"), ("fr", "Frans"), ("es", "Spaans (Spanje)"), ("es-MX", "Spaans (Mexico)"),
    ("it", "Italiaans"), ("pt-BR", "Portugees (Brazilië)"), ("pl", "Pools"), ("tr", "Turks"), ("ru", "Russisch"),
    ("ja", "Japans"), ("ko", "Koreaans"), ("zh-Hans", "Chinees (vereenvoudigd)"),
    ("zh-Hant", "Chinees (traditioneel)"), ("ar", "Arabisch"), ("hi", "Hindi"), ("id", "Indonesisch"),
    ("th", "Thai"), ("vi", "Vietnamees"), ("uk", "Oekraïens"), ("cs", "Tsjechisch"), ("sk", "Slowaaks"),
    ("hr", "Kroatisch"), ("ro", "Roemeens"), ("sv", "Zweeds"), ("da", "Deens"), ("nb", "Noors"), ("fi", "Fins"),
    ("hu", "Hongaars"), ("el", "Grieks"), ("he", "Hebreeuws"), ("ms", "Maleis"), ("ca", "Catalaans"),
    ("pt-PT", "Portugees (Portugal)"),
]
FIELDS = [  # label in the listing file, label here, limit
    ("Naam", "Naam (Name)", 30), ("Subtitel", "Subtitel (Subtitle)", 30),
    ("Promotietekst", "Promotietekst (Promotional Text)", 170), ("Beschrijving", "Beschrijving (Description)", 4000),
    ("Trefwoorden", "Trefwoorden (Keywords)", 100), ("Nieuw in versie", "Nieuw in deze versie (What's New in This Version)", 0),
]

HEADER = f"""# Sweet Arrows — alle App Store-teksten ({{count}} talen)

## Opdracht voor Claude in Chrome

Open App Store Connect op de app Sweet Arrows, open Claude in Chrome, voeg dit bestand toe en plak dit bericht:

```
Vul in App Store Connect (appstoreconnect.apple.com, app "Sweet Arrows") de productpagina in voor elke taal
in het bijgevoegde bestand "App-Store-teksten-alle-talen.md". Werk per taal, in de volgorde van het bestand:
1. Kies de taal in het taalmenu rechtsboven. Staat hij er nog niet, voeg hem dan toe via dat menu.
   De taal staat boven elke sectie (bijv. "Duits (de)" = German / Deutsch).
2. Ga naar "App-informatie" (App Information) en vul "Naam" (Name) en "Subtitel" (Subtitle) in. Klik op Bewaar (Save).
3. Ga naar de iOS-versie {VERSION} en vul in: "Promotietekst" (Promotional Text), "Beschrijving" (Description),
   "Trefwoorden" (Keywords), "Support-URL" (Support URL), "Marketing-URL" (Marketing URL) en
   "Nieuw in deze versie" (What's New in This Version). Klik op Bewaar (Save).
Neem elke tekst exact over uit het grijze blok onder de veldnaam en vervang wat er al staat.
Upload geen screenshots en klik NIET op "Ter beoordeling indienen" (Submit for Review); dat doe ik zelf.
Meld na elke taal of het gelukt is. Stop en vraag het mij als een veld of taal er niet is of als je een foutmelding ziet.
```


## Zelf invullen

Zo vul je het in, per taal (rechtsboven in App Store Connect kies je de taal; een nieuwe taal voeg je toe met het taalmenu):

1. **App-informatie** (links in het menu): *Naam* en *Subtitel*.
2. **Versie {VERSION}** (onder iOS-app): *Promotietekst*, *Beschrijving*, *Trefwoorden*, *Support-URL*,
   *Marketing-URL* en *Nieuw in deze versie*.
3. De screenshots staan in de map van dezelfde taal in de ZIP.

Support-URL en Marketing-URL zijn in elke taal hetzelfde:
- Support-URL: `{URL}`
- Marketing-URL: `{URL}`

De promotietekst kun je altijd aanpassen zonder nieuwe versie; de rest wijzigt alleen bij een update.
Alle teksten passen binnen Apple's limieten (naam en subtitel 30 tekens, promotietekst 170, trefwoorden 100).

"""


def fields(lang):
    with open(os.path.join(DOCS, "listing", f"{lang}.md"), encoding="utf-8") as f:
        text = f.read()
    found = {label: block for label, block in re.findall(r"\*\*([^*]+)\*\* \([^)]*\)\n```\n(.*?)\n```", text, re.S)}
    out = {}
    for key, _, _ in FIELDS:
        match = [v for k, v in found.items() if k.startswith(key)]
        if not match:
            raise SystemExit(f"{lang}: no field {key}")
        out[key] = match[0]
    return out


def block(label, value, limit):
    count = f" ({len(value)}/{limit})" if limit else ""
    return f"**{label}**{count}\n```\n{value}\n```\n"


def main():
    present = [(c, n) for c, n in LANGUAGES if os.path.exists(os.path.join(DOCS, "listing", f"{c}.md"))]
    parts = [HEADER.replace("{count}", str(len(present))), "## Inhoud\n"]
    parts += [f"- {name} ({code})\n" for code, name in present]
    parts.append("\n")
    for code, name in present:
        f = fields(code)
        parts.append(f"\n---\n\n## {name} ({code})\n\n*App-informatie (App Information)*\n\n")
        parts.append(block("Naam (Name)", f["Naam"], 30) + "\n")
        parts.append(block("Subtitel (Subtitle)", f["Subtitel"], 30) + "\n")
        parts.append(f"*Versie {VERSION} (iOS-app → {VERSION})*\n\n")
        parts.append(block("Promotietekst (Promotional Text)", f["Promotietekst"], 170) + "\n")
        parts.append(block("Beschrijving (Description)", f["Beschrijving"], 4000) + "\n")
        parts.append(block("Trefwoorden (Keywords)", f["Trefwoorden"], 100) + "\n")
        parts.append(block("Support-URL (Support URL)", URL, 0) + "\n")
        parts.append(block("Marketing-URL (Marketing URL)", URL, 0) + "\n")
        parts.append(block("Nieuw in deze versie (What's New in This Version)", f["Nieuw in versie"], 0) + "\n")
    text = "".join(parts)
    for name in ("App-Store-teksten-alle-talen.md", "Sweet-Arrows-App-Store-teksten.txt"):
        with open(os.path.join(DOCS, name), "w", encoding="utf-8") as out:
            out.write(text)
    print(f"{len(present)} languages written")


if __name__ == "__main__":
    main()
