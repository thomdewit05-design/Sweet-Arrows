# Status & keuzes

Stand van de bouw per fase uit [PLAN.md](PLAN.md), plus de keuzes die tijdens het bouwen gemaakt zijn.

> **November 2026:** het spel is omgebouwd. Het hoofdspel is nu **Glijden & matchen** (zie hieronder).
> De pijlpuzzels met levels, de kaart, de dagpuzzel, de levelgenerator en de solver zijn op verzoek van de
> eigenaar verwijderd. Ook **alle in-app-aankopen** zijn eruit (Remove Ads, VIP, muntenpakketten, starterspakket):
> de app verdient alleen aan advertenties. Waar de fasentabel nog over levels of aankopen spreekt, beschrijft
> hij hoe het eerst gebouwd was.

## Fasen

| Fase | Stand |
|---|---|
| 1. Fundament | ✅ CI groen (Linux + iOS-simulator op Xcode 26). XcodeGen-project, SwiftUI-navigatie (home, kaart, level, winkel, instellingen), thema + Fredoka, services met protocollen, NL/EN String Catalog, SwiftLint, GitHub Actions (Linux: regels/solver/levels, macOS: iOS-build + tests). Google Mobile Ads, UMP en Firebase zijn als packages gekoppeld. |
| 2. Kernmechaniek | ✅ Regels in `SweetArrowsCore` (pure Swift, getest), SpriteKit-bord met snoepbak, hartjes, tikbediening, ongedaan maken, 10 handgemaakte tutoriallevels. Basale animaties (wegschieten, boog naar de pot, stuiteren, plop) zodat je kunt zien wat er gebeurt. |
| 3. Generator + solver | ✅ `swift run levelgen`: 300 levels, allemaal door de solver goedgekeurd, rapport in [level-report.md](level-report.md). CI controleert elk level opnieuw. |
| 4. Game feel | 🚧 Gebouwd, nog te testen op een iPhone: gummy-wiebel bij elke tik, ease-out-slide (150–250 ms) en boog naar de pot, pot toont de drie dezelfde en plopt ze met een suikerwolkje in hun kleur, oplopende xylofoontonen per plop op rij, zachte bonk bij een botsing, Core Haptics (met UIKit-terugval), confetti + sterren één voor één + munten die naar de teller vliegen, waarschuwing bij nog één vrij vakje, tutorial levels 1–3 met Jelly en een wijzende hand (de hand wijst altijd een veilige zet aan, via de solver). Snoepjes en pijlen worden als gecachete texturen getekend voor 60 fps; in Debug staan FPS en aantal nodes in beeld. Geluiden en de achtergrondmuziek (ukulele-lounge-loop van 42 s, laag volume, los uit te zetten) zijn zelf gesynthetiseerd (`Tools/Sounds`). Nog niet: echte artwork, meting met Instruments op een iPhone 11. |
| 5. Meta-laag | 🚧 Gebouwd, nog te testen op een iPhone: munten (10 per level + sterrenbonus + win-streak-bonus vanaf 3 op rij), boosters (hint 60, snoepje weg 90, extra vakje 120 munten — of met een advertentie), dagbeloning met 7-dagenreeks (verdubbelen met een advertentie), dagpuzzel (365 door de solver goedgekeurde puzzels, dezelfde voor iedereen, met reeks en deelbare uitslag), winkel met boosters en cosmetica (4 toonbanken, 3 snoepstijlen), introkaart per nieuw wereldelement, voortgang met iCloud-sync, Game Center (prestaties + ranglijst dagpuzzel). Winkel, dagbeloning en dagpuzzel verschijnen pas na level 5. Alles werkt offline. |
| 6. Toestemming & advertenties | 🚧 Gebouwd: Google UMP bij eerste start (pas daarna laden advertenties), ATT na level 3 met eigen voorscherm, AdMob met rewarded, interstitial, banner (kaart + winkel, nooit tijdens het spelen) en app-open. Alle regels in `AdPolicy` (kern, getest): interstitial vanaf level 8, max 1 per 2 levels, ≥ 90 s ertussen, nooit na verlies of vlak na een rewarded; rewarded max 20/dag; geen advertenties vóór level 3; app-open pas na 4 uur weg vanaf dag 2 en standaard uit. Test-ID's in Debug. |
| 7. Aankopen, analytics, Remote Config | 🚧 Gebouwd: StoreKit 2 met Remove Ads, VIP (week/maand, 3 dagen gratis, via `SubscriptionStoreView`), 4 muntenpakketten, starterspakket (vanaf level 15, eenmalig), Aankopen herstellen; StoreKit-configuratiebestand voor lokaal testen; alle analytics-events; Crashlytics (dSYM-upload in Release); Remote Config met de sleutels uit het plan (incl. `level_overrides`); debugmenu in Instellingen (alleen Debug). |
| 8. Afwerking & release | 🚧 Gebouwd: 6 extra talen (de, fr, es, pt-BR, tr, id) voor alle teksten, Dynamic Type in menu's (Fredoka schaalt mee), instellingen (geluid, muziek, trillen, kleurenblind, privacy), privacybeleid/voorwaarden/contact in de app, website + `app-ads.txt` (`docs/site`, GitHub Pages), launch screen met icoon, reviewvraag na een gewonnen moeilijk level, TestFlight-upload via GitHub Actions (`.github/workflows/testflight.yml`), screenshots van de hoofdschermen in de UI-tests. iPhone-only; op iPad draait de app in iPhone-modus. |

## Zo test je het op je iPhone

1. Op je Mac: `brew install xcodegen swiftlint`
2. In de repo: `xcodegen generate && open SweetArrows.xcodeproj`
3. Zet in `Config/Shared.xcconfig` je eigen `DEVELOPMENT_TEAM` (zelfde account als Skipilot) en eventueel
   je eigen bundle-id, kies je iPhone als doel en druk op Run.
4. In Debug geven de "advertentie"-knoppen (extra vakje, 3 hartjes, hint) direct de beloning, zodat je
   die flows kunt testen. In Release staan ze uit tot fase 6.

## Fase 5: wat je zelf nog moet instellen

- **iCloud**: de app gebruikt iCloud key-value-opslag (`NSUbiquitousKeyValueStore`), een onderdeel van iCloud
  dat genoeg is voor de voortgang (enkele kB) en geen CloudKit-schema nodig heeft. Bij automatisch
  ondertekenen zet Xcode de iCloud-capability aan zodra je `DEVELOPMENT_TEAM` hebt ingevuld.
  Samenvoegen: beste score, aantal potjes en cosmetica worden samengevoegd; munten, boosters en
  instellingen komen van het toestel dat het laatst iets veranderde.
- **Game Center**: maak in App Store Connect aan:
  - Prestaties: `sweetarrows.first_pop`, `sweetarrows.score_1000`, `sweetarrows.score_5000`,
    `sweetarrows.combo_5`, `sweetarrows.speed_10`, `sweetarrows.runs_50`.
  - Ranglijst `sweetarrows.endless_score`: altijd, "hoog naar laag", score = punten.
  - Ranglijsten voor de spelmodi (allemaal "hoog naar laag", score = punten):
    `sweetarrows.daily_challenge` (terugkerend, elke dag opnieuw), `sweetarrows.weekly_tournament`
    (terugkerend, elke maandag opnieuw), `sweetarrows.zen_score` en `sweetarrows.blitz_score` (altijd).
  - De oude prestaties (werelden, sterren, dagpuzzel) en de ranglijst `sweetarrows.daily_time` zijn niet meer nodig.

## Fase 6–7: wat je zelf nog moet instellen

- **AdMob**: maak de app aan in AdMob en vier ad units (rewarded, interstitial, banner, app-open). Kopieer
  `Config/Secrets.example.xcconfig` naar `Config/Secrets.xcconfig` en vul de ID's in (alleen Release leest ze).
  Zet bij meer netwerken (mediation) hun SKAdNetwork-ID's in `project.yml` onder `SKAdNetworkItems`.
- **Firebase**: maak een project, voeg de iOS-app toe met je bundle-ID en zet `GoogleService-Info.plist` in
  `SweetArrows/App/` (staat in `.gitignore`). Daarmee gaan Analytics, Crashlytics en Remote Config aan.
  Maak in Remote Config de sleutels uit PLAN.md aan (behalve `level_overrides`, die bestaat niet meer).
  "Level" in de sleutelnamen betekent nu een gespeeld potje: `interstitial_min_level` (standaard 4),
  `interstitial_level_gap` (2). `starter_pack_level` is niet meer nodig.
- **App Store Connect – aankopen**: niet nodig, de app heeft geen in-app-aankopen. Heb je daar al producten
  aangemaakt (Remove Ads, VIP, munten, starterspakket), dan kun je die verwijderen of laten staan; dien ze niet
  mee in ter beoordeling.

## Afwijkingen van het plan

- **iCloud key-value-opslag** in plaats van een CloudKit-database: eenvoudiger, zelfde resultaat voor deze hoeveelheid data.
- **CI via GitHub Actions** in plaats van Xcode Cloud (Xcode Cloud kan later nog naast of in plaats van).
- **SwiftLint draait in CI** (en lokaal via een build-fase als het geïnstalleerd is), niet in de CI-build van Xcode zelf.
- **Lettertype**: Fredoka (OFL) staat in `SweetArrows/Resources/Fonts`, licentie in `docs/licenses/`.
- **App-icoon** (keuze van de eigenaar, ontwerp D): een lachend geel sterretje-snoepje op een grote witte pijl,
  voor een groen-paarse snoephemel met stralen, glitters en een paar snoepjes in de vormen uit het spel;
  gemaakt door `Tools/Icon/make_icon.py`. De mascotte in de app (`JellyView`) is hetzelfde sterretje.
  Vrolijk en speels, maar bewust niet kinderachtig: de app blijft voor algemeen publiek (geen Kids-categorie).

## Hoofdspel: Glijden & matchen

De eigenaar vond het wegschieten met pijlen niet leuk genoeg en koos een nieuw spel dat erop lijkt
(`SlideGame` in SweetArrowsCore, `SlideSession`/`SlideScene` in de app, scherm `EndlessView`).
De pijlpuzzels zijn daarna helemaal verwijderd.

- **Tik** op een snoepje: het glijdt in de richting van zijn pijl tot de rand of een ander snoepje.
  Kan het niet bewegen, dan draait de pijl een kwartslag (met de klok mee). Elke tik doet dus iets; geen hartjes.
- **3 of meer** van dezelfde kleur op een rij (horizontaal of verticaal) ploppen. Er valt niets; het bord is een tafel.
- Bord van **5×5** (keuze van de eigenaar; eerst 7×8, toen 6×6), start met 5 snoepjes. Elke 3,6 s komt er een snoepje bij (eerst 1 s een schaduw);
  elke "snelheid" (10 snoepjes geplopt) 6% sneller, tot één per 1,3 s (iets makkelijker gemaakt op verzoek van de eigenaar). Een nieuw snoepje maakt nooit zelf een rij.
- Eerst 3 kleuren, daarna 4 (op het kleine bord nooit meer dan 4, anders zijn rijtjes bijna onmogelijk). Speciaal: **bom** (vanaf snelheid 2, popt 3×3),
  **steen** (vanaf 3, kan niet bewegen, breekt als ernaast iets popt), **regenboog** (vanaf 4, telt als elke kleur).
- **Af:** geen vrij vakje voor een nieuw snoepje. Eén keer per potje doorgaan met een beloningsvideo:
  een derde van de snoepjes verdwijnt.
- **Punten:** 10 per gepopt snoepje, +20 per snoepje boven de 3 in een rij, 5 per gebroken steen, alles × combo
  (ploppen binnen 3 s na elkaar, max. ×5), +100 voor een leeg bord. Munten: score ÷ 25. Record en Game Center-ranglijst
  `sweetarrows.endless_score` zoals voorheen.
- Simulatie op 5×5 (20 potjes, speler die één zet vooruit kijkt, een tik per 0,8–1,2 s): potjes duren gemiddeld ongeveer 4 minuten; met 4 kleuren gaan ze langer en scoren ze beter dan met 5 of 6.
- Eerste twee potjes: uitleg bovenin en een handje dat een snoepje aanwijst dat meteen een rij maakt.
- **Boosters** (onder het bord; uit voorraad, voor munten of met een beloningsvideo):
  *Tip* (60) laat een snoepje knipperen dat meteen een rij maakt (je betaalt alleen als er zo'n zet is),
  *Hamer* (90) tik daarna een snoepje of steen weg, *Slowmo* (120) 15 s lang komen nieuwe snoepjes half zo snel.
  In oude saves heten ze nog `removeCandy` en `extraSlot`; die voorraad blijft dus bewaard.
- **Game feel** (op verzoek van de eigenaar, naar voorbeeld van een opname; eigen stijl): bij elke plop flitst
  het vakje wit op, schiet er een gloeiende streep langs de rij en spatten snoepstukjes met zwaartekracht weg;
  lof-woorden groeien mee met de zet (*Lekker!*, *Heerlijk!*, *Suikerfeest!*, *Bord leeg!*, plus "Combo ×N");
  het bord schudt harder bij grotere zetten en bommen (schokgolf); vanaf combo 3 gloeit er een rand in
  wisselende snoepkleuren om het bord en kleurt de achtergrond roze; de score pompt op en kleurt mee.
  Trillingen groeien mee (1–5 tikken, met een doorlopende tril bij grote zetten, een rommel bij bommen).
  Met "Beweging verminderen" aan: geen schudden en minder stukjes.
- **Arcade-gevoel** (op verzoek: "zoals een casino, maar iets minder"): lampjes rond het bord die bij elke goede
  zet een rondje knipperen en tijdens combo-koorts blijven lopen; gouden muntjes die in een boog naar de score
  vliegen (3–12, met rinkel en tikje); draaiende gouden stralen achter de grote lof-woorden; de woorden komen letter
  voor letter binnen en huppelen, vanaf "Suikerfeest!" lopen de kleuren door de letters; gouden, grotere punten bij
  grote zetten; twinkelsterretjes bij elke plop en af en toe op een stilliggend snoepje; een korte witte flits bij
  de allergrootste zetten. Met "Beweging verminderen" aan blijft het rustig.
- **Banner onder het spelbord** (keuze van de eigenaar, wijkt af van het plan "nooit tijdens het spelen"):
  onder de boosterbalk, met ruimte ertussen. Op verzoek van de eigenaar vaak zichtbaar: vanaf het eerste potje
  (zodra de toestemmingsvraag is afgerond), ook onderin het startscherm en de winkel. Remote Config-sleutel
  `banner_from_level` (standaard 0) en `banner_enabled` om hem op afstand te regelen.
- **Meta:** winkel (alleen munten: boosters, toonbanken en snoepstijlen, ook "Goud" voor 1500) en dagbeloning
  na 3 potjes, ATT-vraag na 2, advertenties na 2 potjes,
  interstitial pas vanaf potje 4, hooguit om de 2 potjes, alleen bij "Opnieuw spelen".

## Doorspelen en uitstraling (november 2026)

Op verzoek van de eigenaar ("alles mag") zodat spelers blijven terugkomen:

- **Spelersniveau met XP** (`PlayerLevel`): elk potje geeft 20 XP + score/25 + 15 per leeg bord. Een niveau kost
  100 XP, daarna 40 meer per niveau. Elk niveau geeft 40 + 10×niveau munten; elk 5e niveau 1 van elke booster;
  niveau 3, 6, 10 en 15 geven een nieuwe **achtergrond** (Snoepweide, IJsjesbaai, Chocoladerivier,
  Suikerspinlucht, Sterrennacht). Achtergronden kies je in de winkel.
- **3 dagopdrachten** (`DailyMissions`): elke dag andere, voor iedereen met hetzelfde niveau gelijk, doelen
  groeien met je niveau (bijv. "Haal 1500 punten in één potje", "Laat 50 snoepjes ploppen", "Haal combo ×4").
  Munten per opdracht en een bonuscadeau (munten + tip) als alle drie klaar zijn.
- **Speelreeks** (`PlayStreak`): dagen op rij met minstens één potje, met vlammetje op het startscherm.
- **Na een potje:** eerst het doorspeel-aanbod (filmpje), pas daarna wordt het potje geteld (dus nooit dubbel).
  De uitslagkaart toont de XP-balk die vol loopt, level-ups met beloning, gehaalde opdrachten, alle munten
  en "nog X punten tot je record".
- **Startscherm:** snoephemel met zwevende snoepjes, niveau + XP-balk, munten, record en speelreeks,
  een grote kloppende Speel-knop, de dagopdrachten en knoppen voor winkel en cadeau (met stip als het klaarstaat).
- **Eén stijl:** glanzende 3D-knoppen, witte kaarten op de snoephemel (startscherm en winkel), score en
  boosters op een lichte ondergrond zodat ze op elke achtergrond leesbaar zijn.
- **Snoepjes:** donkerdere onderkant en extra glimlichtje voor meer diepte, en een zachte "ademhaling" als ze
  stilliggen (uit met Beweging verminderen). Combo-koorts kleurt nu de achtergrond roze in plaats van de kleur te wisselen.

- **Animaties in de menu's** (`App/Animations.swift`): onderdelen poppen na elkaar binnen (startscherm,
  winkel, uitslag, dagbeloning); er strijkt een glimlicht over de grote knoppen; de score en munten tellen op
  op de uitslagkaart; konfetti bij een record, een level-up en een geclaimde dagbeloning; de munt draait en de
  teller wipt als je munten krijgt; het niveausterretje draait bij een nieuw niveau; de XP- en opdrachtbalken
  lopen vloeiend vol; een vinkje springt bij een gehaalde opdracht; het cadeau en de beloning van vandaag
  bewegen tot je ze ophaalt; boosterpictogrammen springen als je voorraad verandert; kaarten en tegels geven
  mee als je erop drukt. Het sterretje knippert met zijn ogen en wiebelt als je erop tikt.
  Met "Beweging verminderen" aan staat dit allemaal stil.

- **Muziek die meegroeit** (`Tools/Sounds/make_music.py`, numpy): vijf zelf gesynthetiseerde loops van 30–42 s,
  elk met een A- en B-deel. Menu: ukulele-lounge (92 BPM). In het spel per twee snelheden een levendiger stuk:
  *Rustig* (marimba, 96 BPM), *Groove* (funky bas en klappen, 108 BPM), *Vrolijk* (8-bit, 120 BPM) en
  *Sprint* (snelle arpeggio's en beat, 132 BPM). Wisselen gaat met een overgang van 1,2 s; terug naar het menu
  speelt weer de lounge. Alle stukken even hard (RMS genormaliseerd), samen ongeveer 7,5 MB.

### Echte illustraties later toevoegen

Alles is nu met code getekend. Komen er later echte tekeningen (bijv. van een illustrator), zet ze dan als
afbeelding in `SweetArrows/Resources/Assets.xcassets` met precies deze namen; de app gebruikt ze dan vanzelf:

| Wat | Naam in de asset catalog | Formaat |
|---|---|---|
| Snoepje per kleur | `candy-strawberry`, `candy-lemon`, `candy-mint`, `candy-blueberry`, `candy-orange`, `candy-grape` | vierkant, transparant, 256×256 |
| Snoepje per kleur en stijl (optioneel) | bijv. `candy-lemon-pastelCandy`, `candy-mint-goldenCandy` | idem |
| Mascotte (sterretje) | `mascot` | vierkant, transparant, 512×512 |
| Achtergrond | `backdrop-candyMeadow`, `backdrop-iceCreamBay`, `backdrop-chocolateRiver`, `backdrop-cottonSky`, `backdrop-starryNight` | staand, 1290×2796 |

De witte pijl wordt altijd door de app over het snoepje heen getekend; teken die dus niet in de afbeelding.

## Live in de App Store (december 2026)

Versie 1.0 (build 23) staat in de App Store. AdMob: GDPR-bericht gepubliceerd, `app-ads.txt` staat in de
hoofdmap (`thomdewit05-design.github.io`), app gekoppeld aan de App Store.

Versie 1.0.1 (in de maak), stap 1 van het verbeterplan:
- Banner probeert opnieuw als Google geen advertentie heeft (30 s, 60 s, daarna elke 2 minuten).
  Op het hoofdscherm en in de winkel neemt de strook pas ruimte in als er een advertentie is; in het spel
  blijft de ruimte gereserveerd, zodat het bord niet verspringt.
- Gouden munten in winkel en cadeau, en het supportadres in Instellingen → Contact (stonden al in `main`).
- **iPad** (verzoek eigenaar): `TARGETED_DEVICE_FAMILY` 1,2, staand en volledig scherm (`UIRequiresFullScreen`).
  Op een iPad worden de vakjes groter (maximaal een tiende van de schermbreedte in plaats van 64 pt), en
  blijven menu's, winkel en spelknoppen in een kolom van maximaal 600–640 pt (`readableWidth()`).
  De screenshot-workflow maakt nu ook iPad-shots (13 inch); `frame_screenshots.py` zet ze in `docs/appstore/<taal>-ipad/` (2064 × 2752).

Let op: een merge via de GitHub-API start geen push-workflows op `main` (CI, Website). Na een merge die
`docs/site` raakt de workflow "Website" met de hand starten (`workflow_dispatch`).

Volgende stappen: Crashlytics controleren (secret `GOOGLE_SERVICE_INFO`), daarna de extra's uit
PR #9–#12 één voor één terug (tutorial, pauze, beoordelingsvraag, geluksrad en herinnering, spelmodi, widget),
elk met een eigen TestFlight-test.

## Terug naar build 13 (14 november 2026)
Builds 16 t/m 19 crashten bij het opstarten op de iPhone van de eigenaar. In de simulator gebeurde dat niet,
ook niet met de echte advertentie-ID's of bovenop de opgeslagen gegevens van build 13. Er is geen crashrapport
gedeeld. Op verzoek van de eigenaar is de **app zelf teruggezet naar build 13** (commit a69ebf5): code, spelregels,
tests en `project.yml`. De extra's hieronder (spelmodi, Prijzen, widget, gelukswiel, uitleg, pauze enz.) zitten
dus niet meer in de app; ze staan nog in de git-geschiedenis (PR #9 t/m #12) en kunnen stap voor stap terugkomen.

Wat wel is gebleven, want het raakt de app niet: de TestFlight-workflow (opruimen van certificaten, controle van
de advertentie-ID's, keuze `ads: real|test`), de workflows "Launch check" en "Crash reports", `Tools/CI`,
de App Store-teksten en -screenshots (`docs/appstore`, let op: die tonen nog de extra's) en `app-ads.txt`.

Aanpak om de oorzaak te vinden, telkens één ding tegelijk:
1. Build 13-code met test-advertenties (precies zoals build 13).
2. Dezelfde code met de echte advertentie-ID's.
3. Daarna de extra's per onderdeel terug, met na elke stap een TestFlight-build.

## Extra's (november 2026, "voeg dat allemaal toe")
- **Pauze** met hervatten; een onderbroken potje (Klassiek en Zen) wordt bewaard, ook als de app sluit.
- **Recordmelding** tijdens het spel, **score delen** (kaartje als afbeelding) en een **beoordelingsvraag**
  na een nieuw record (na 3+ potjes, hooguit elke 60 dagen; iOS beperkt het zelf ook).
- **Herinneringen**: hooguit één per dag (dag 1, 2 en 4 na het laatste potje), pas na toestemming;
  aan/uit in Instellingen.
- **Gelukswiel**: elke dag 1 gratis draai en 2 extra via een rewarded ad.
- **Interactieve uitleg** bij het allereerste potje (glijden, draaien, matchen).
- **Spelmodi**: Dagelijkse uitdaging (zelfde bord voor iedereen per dag), Zen (geen klok, na elke zet
  een nieuw snoepje) en Blitz (60 seconden). Doorspelen na een vol bord kan alleen in Klassiek en Zen.
- **Ranglijsten en vrienden**: via Game Center (bekerknop op het hoofdscherm).
- **Prijzen-scherm**: stickeralbum (24 stickers, cadeau per volle pagina), seizoenspad (4 weken,
  20 gratis treden, gevuld met XP) en weektoernooi (bekers brons/zilver/goud/diamant voor Klassiek-scores).
- **Widget** voor het beginscherm (klein en middel): dagelijkse uitdaging en hoeveel dagen het seizoen
  en het weektoernooi nog lopen. De widget gebruikt alleen de datum, dus er is geen App Group nodig.
  Tikken opent de app via `sweetarrows://play/daily` of `sweetarrows://prizes`.
  Bij de eerste TestFlight-upload maakt Xcode de bundle-ID `<app-ID>.widget` automatisch aan.
- Echte illustraties en een promovideo kan ik niet maken; de plekken voor eigen afbeeldingen staan hierboven.

## Website (voorwaarden en privacybeleid)

`docs/site` wordt via GitHub Pages gepubliceerd op **https://thomdewit05-design.github.io/Sweet-Arrows/**
(keuze van de eigenaar: gratis GitHub-adres, geen eigen domein). Pagina's in het Engels en Nederlands:
`index`, `privacy`, `terms` (+ `-nl`). De app opent de Nederlandse pagina's als de telefoon in het Nederlands staat.

Zelf nog doen:
1. GitHub → repository → Settings → Pages → Build and deployment → Source: **GitHub Actions**. Daarna
   Actions → Website → Run workflow (of wacht op de volgende merge met een wijziging in `docs/site`).
2. ✅ Supportadres: op verzoek van de eigenaar staat zijn eigen Gmail-adres op de site en in de app
   (`Links.supportAddress`).
3. In App Store Connect: Privacybeleid-URL = `…/Sweet-Arrows/privacy.html`, Support-URL = `…/Sweet-Arrows/`.
4. `app-ads.txt`: AdMob zoekt dit bestand in de hoofdmap van je website-domein. Op een projectadres
   (`/Sweet-Arrows/`) vindt AdMob het niet; daarvoor is later een repository `thomdewit05-design.github.io` of een
   eigen domein nodig. Advertenties werken zonder, maar AdMob raadt het sterk aan.

## Talen

34 talen, alle talen van de App Store (op verzoek van de eigenaar, voor zoveel mogelijk bereik): Engels,
Nederlands, Duits, Frans, Spaans, Portugees (Brazilië), Turks, Indonesisch, Chinees (vereenvoudigd en traditioneel),
Japans, Koreaans, Russisch, Arabisch, Hindi, Italiaans, Pools, Vietnamees en Thais, en sinds december 2026 ook
Oekraïens, Tsjechisch, Slowaaks, Kroatisch, Roemeens, Zweeds, Deens, Noors, Fins, Hongaars, Grieks, Hebreeuws
(rechts naar links, net als Arabisch), Maleis, Catalaans en Portugees (Portugal). De laatste 15 staan per taal in
`Tools/Localization/more/<taal>.json` (app-teksten, trackingvraag, screenshotkoppen, advertentieteksten);
`python3 Tools/Localization/apply_more.py` zet ze erin. De App Store-teksten staan in `docs/appstore/listing/`;
`python3 Tools/AppStore/make_all_texts.py` maakt daar het verzameldocument van. Vertalingen staan in `Tools/Localization/translations.py`
en `translations_world.py`; `python3 Tools/Localization/apply.py` zet ze in de String Catalogs en controleert dat
elke vertaling dezelfde `%lld`/`%@` heeft als het Engels. Fredoka heeft geen Chinese, Japanse, Koreaanse,
Arabische, Hindi- of Thaise tekens; iOS valt daar vanzelf terug op het systeemlettertype. Arabisch wordt door
SwiftUI automatisch van rechts naar links gezet (het spelbord zelf niet). Laat de vertalingen bij voorkeur nog
door moedertaalsprekers nalezen voor de lancering.

## Besluiten van de eigenaar

- **Geluid ook als de iPhone op stil staat** (november 2026): audiosessie `.playback` met `.mixWithOthers`, zodat muziek van andere apps blijft doorspelen. Uitzetten kan in Instellingen (Geluid / Muziek).
- Uitgeven onder **eigen naam**: bundle-ID `com.lucthomasdewit.sweetarrows.com` (zo staat de app in App Store Connect;
  een bundle-ID kan daar niet meer veranderen). Team-ID `7BDZ6994AD`. Beide in `Config/Shared.xcconfig`.
- Hoofdspel **Glijden & matchen**; de pijlpuzzels met levels zijn verwijderd.
- **Geen in-app-aankopen**; alleen advertenties.

## Checklist: klaar voor lancering (uit PLAN.md)

| Punt | Stand |
|---|---|
| Eerste potjes getest door 5 mensen zonder uitleg | ❌ jij — nog niemand heeft het gespeeld |
| 60 fps oud toestel, koude start < 3 s, download < 80 MB | 🟡 voorbereid (texturen, FPS-teller in Debug); meten op een iPhone 11 met Instruments |
| Speelbaar zonder internet | ✅ in code; testen op toestel |
| UMP- en ATT-flow; advertenties pas daarna | ✅ in code; testen op toestel in de EU |
| Advertentieregels getest | ✅ unit tests (`AdPolicyTests`) |
| Remote Config met lokale standaardwaarden | ✅ |
| Analytics-events in Firebase DebugView | 🟡 `GoogleService-Info.plist` nodig |
| Crashlytics actief | 🟡 `GoogleService-Info.plist` nodig |
| Kleurenblind-modus, geluid/muziek/trillen los | ✅ |
| Alle teksten vertaald (min. EN en NL) | ✅ 34 talen |
| Privacybeleid, voorwaarden, `app-ads.txt` online | 🟡 klaar in `docs/site` (EN + NL); GitHub Pages aanzetten, supportadres en publisher-id invullen |
| Privacylabels, leeftijdsclassificatie, handelaarsstatus | ❌ jij, in App Store Connect |
| Echte advertentie-ID's alleen in Release | ✅ via `Config/Secrets.xcconfig` |
| Store-pagina: icoon, screenshots, video, teksten per taal | 🟡 icoon klaar; screenshots uit de UI-test als basis |
| KvK en belastinggegevens | ❌ jij |
| Naam vrij, domein, geen merkconflict | ❌ jij (App Store, sweetarrowsgame.com, EUIPO/BOIP) |
| Snoepthema doorgevoerd | 🟡 in code-tekeningen; echte artwork nog niet |
| Licenties in `docs/licenses/` | ✅ Fredoka (OFL); geluid en muziek zelf gemaakt |
| Cloud-save via iCloud (twee toestellen) | 🟡 gebouwd; testen met twee toestellen |
| Website met support-mailadres | 🟡 klaar; publiceren |
| Concurrentiecheck met 5 testspelers | ❌ jij |

## Open vragen

1. Hoeveel uur per week en streefdatum soft launch?
