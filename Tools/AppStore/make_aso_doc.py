#!/usr/bin/env python3
"""Builds docs/appstore/ASO-teksten.md: the ASO overview (assumptions, strategy, per language a table with counts).

Source: docs/appstore/listing/<lang>.md. Run after editing a listing: python3 Tools/AppStore/make_aso_doc.py
"""
import os

from make_all_texts import DOCS, LANGUAGES, fields

NATIVE_CHECKED = {"nl", "en", "en-GB", "de", "fr", "es", "es-MX"}

HEAD = """# Sweet Arrows — ASO-teksten App Store

Gemaakt met de ASO-skill. Per taal de vijf velden met het gemeten aantal tekens. De velden staan ook, klaar om te
plakken, in `App-Store-teksten-alle-talen.md` (opnieuw maken: `python3 Tools/AppStore/make_all_texts.py`).
Controle: `python3 Tools/AppStore/check_aso.py` (lengtes, en geen trefwoord dat al in naam of ondertitel staat).

## Aannames (controleren vóór indienen)

1. De naam wordt **"Sweet Arrows: <zoekterm>"** in plaats van alleen "Sweet Arrows" (zoals gepland in docs/PLAN.md).
   Een nieuwe naam gaat pas mee met een nieuwe versie en moet vrij zijn in de App Store.
2. Alle genoemde functies zitten in de huidige build: combo's en sugar rush, bommen, regenboogsnoepjes en stenen,
   drie dagopdrachten, dagelijks cadeau, reeks, boosters (hint, hamer, slowmo), munten voor snoepstijlen, borden en
   achtergronden, Game Center, kleurenblindstand, offline spelen, iPhone en iPad, 34 talen.
3. Verdienmodel: gratis met advertenties, geen in-app-aankopen.
4. Categorieën blijven Games → Puzzel (primair) en Casual (secundair); die woorden staan daarom niet in de Engelse trefwoorden.

## Zoekwoordstrategie

- De top van "candy puzzle" en "match 3" is vol met grote titels (vooral swap-match-3). Sweet Arrows kiest daarom de
  combinatie **snoep + puzzel** in de naam en de eigen handeling **tikken, glijden, 3 op een rij** in de ondertitel.
- Onderscheid in ondertitel en promotietekst: één tik, het snoepje volgt zijn pijl, geen slepen, geen tijdslimiet
  (de snelheid van nieuwe snoepjes is de klok), offline.
- Geen namen van andere apps of merken, ook niet in de trefwoorden.
- **Extra ruimte:** English (U.K.) telt mee in onder meer de Nederlandse store en Spaans (Mexico) in de Amerikaanse.
  Daarom hebben die twee een andere ondertitel en andere trefwoorden dan English (U.S.) en Spaans (Spanje).
  **Voeg English (U.K.) en Spaans (Mexico) toe in App Store Connect**; ze staan nog niet in de app-talenlijst
  (dat hoeft ook niet: de app valt dan terug op Engels en Spaans).

"""

TAIL = """
---

## Nog niet opgenomen

- Teksten op de screenshots (die komen uit de screenshotworkflow en staan al per taal in de ZIP).
- "Nieuw in deze versie": ongewijzigd overgenomen uit de vorige teksten. Werk die bij voor de volgende versie
  (bijv. de taalkeuze in Instellingen en 15 nieuwe talen).
- Toetsing op zoekvolume: de trefwoorden zijn een inschatting. Kijk na 2 à 4 weken in App Store Connect
  (Analytics → bronnen, zoekopdrachten) welke termen downloads opleveren en vervang de rest.
- Talen die niet door een moedertaalspreker zijn nagelezen: alle talen behalve Nederlands, Engels, Duits, Frans en Spaans.
"""


def main():
    parts = [HEAD, "## Inhoud\n\n"]
    present = [(c, n) for c, n in LANGUAGES if os.path.exists(os.path.join(DOCS, "listing", f"{c}.md"))]
    parts += [f"- {n} ({c})\n" for c, n in present]
    for code, name in present:
        f = fields(code)
        note = "" if code in NATIVE_CHECKED else " · *niet nagelezen door moedertaalspreker*"
        parts.append(f"\n---\n\n## {name} ({code}){note}\n\n| Veld | Tekst | Tekens |\n|---|---|---|\n")
        for key, label, limit in (("Naam", "Naam", 30), ("Subtitel", "Ondertitel", 30),
                                  ("Trefwoorden", "Keywords", 100), ("Promotietekst", "Promotietekst", 170)):
            value = f[key].replace("|", "\\|")
            parts.append(f"| {label} | {value} | {len(f[key])}/{limit} |\n")
        parts.append(f"\n**Beschrijving** ({len(f['Beschrijving'])}/4000)\n```\n{f['Beschrijving']}\n```\n")
    parts.append(TAIL)
    with open(os.path.join(DOCS, "ASO-teksten.md"), "w", encoding="utf-8") as out:
        out.write("".join(parts))
    print(f"ASO-teksten.md: {len(present)} languages")


if __name__ == "__main__":
    main()
