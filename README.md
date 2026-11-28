# Vacature-scraper

Haalt elke ochtend vacatures op bij luchtvaartwerkgevers (KLM-groep, Schiphol, Transavia, Corendon, Aviapartner,
dnata, Airborne) en bij brede vacaturesites (Nationale Vacaturebank, Jobbird, optioneel Adzuna).
Claude Haiku scoort elke nieuwe vacature van 0 tot 10 tegen [profile.md](profile.md). Het resultaat verschijnt als
lijst op je telefoon via GitHub Pages.

## Hoe het werkt

```
GitHub Actions (elke dag 06:00/07:00)
  └─ scraper/main.py
       ├─ sources/klm.py        vacancy.klm.com (KLM, Martinair, Cityhopper, Epcor, ...)
       ├─ sources/schiphol.py   schipholcareers.nl
       ├─ sources/recruitee.py  Transavia, Corendon, Aviapartner, dnata, Airborne (JSON-API)
       ├─ sources/nvb.py        Nationale Vacaturebank  ┐ zoektermen uit
       ├─ sources/jobbird.py    Jobbird                 │ SEARCH_QUERIES in
       ├─ sources/adzuna.py     optioneel               ┘ scraper/config.py
       ├─ match.py              Claude Haiku-score + uitleg (alleen voor nieuwe vacatures)
       └─ notify.py             optionele pushmelding via ntfy
  └─ docs/jobs.json  →  docs/index.html (GitHub Pages)  →  je iPhone
```

## Eenmalig instellen

1. **Repository aanmaken** op GitHub (bijv. `vacature-scraper`, **public**: GitHub Pages is gratis voor
   openbare repositories) en deze map pushen.
2. **Claude API-key** maken op <https://console.anthropic.com> → *API keys*, en tegoed toevoegen
   (een paar euro is ruim genoeg voor maanden).
   Zet de key in GitHub: *Settings → Secrets and variables → Actions → New repository secret*,
   naam `ANTHROPIC_API_KEY`.
3. **GitHub Pages aanzetten:** *Settings → Pages → Source: Deploy from a branch → `main` / `/docs`*.
4. **Eerste run:** tabblad *Actions → Dagelijkse vacatures → Run workflow*. Na ±5 minuten staat de lijst op
   `https://<jouw-gebruikersnaam>.github.io/<repo-naam>/`.
5. **Op je iPhone:** open die link in Safari → deelknop → *Zet op beginscherm*.

### Optioneel

- **Pushmelding bij nieuwe toppers:** installeer de app *ntfy* (App Store), abonneer je op een zelfbedacht,
  lastig te raden topic (bijv. `vacatures-x7k2p9q`) en zet die naam als secret `NTFY_TOPIC`.
- **Meer vacatures uit heel Nederland:** maak een gratis account op <https://developer.adzuna.com>
  en zet `ADZUNA_APP_ID` en `ADZUNA_APP_KEY` als secrets. Zoektermen (`SEARCH_QUERIES`) staan in
  [scraper/config.py](scraper/config.py).

## Lokaal draaien

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
export ANTHROPIC_API_KEY=...          # zonder key: grove trefwoordenscore
.venv/bin/python -m scraper.main --limit 5
python3 -m http.server 8765 --directory docs   # open http://localhost:8765
```

## Aanpassen

- **Voorkeuren of CV gewijzigd?** Pas [profile.md](profile.md) aan en start de workflow met de hand.
  Wil je alles opnieuw laten scoren, draai dan lokaal `python -m scraper.main --rescore` en push `docs/jobs.json`.
- **Bedrijf toevoegen** dat Recruitee gebruikt: voeg het toe aan `RECRUITEE_SITES` in `scraper/config.py`.
- **Ander model:** standaard `claude-haiku-5-5` (goedkoopst). Voor scherpere beoordelingen kun je
  `CLAUDE_MODEL` in `scraper/config.py` op `claude-sonnet-5-5` zetten.
- **Zoektermen** voor de brede sites aanpassen: `SEARCH_QUERIES` in `scraper/config.py`.

Niet toegevoegd (blokkeren scrapers of laden vacatures op een manier die niet betrouwbaar uit te lezen is):
Indeed, LinkedIn, Monsterboard, Magnet.me, Werken bij Defensie.

> Let op: in een openbare repository zijn `profile.md` en `docs/jobs.json` (inclusief de uitleg per vacature)
> voor iedereen zichtbaar. Daarom staan er geen naam of contactgegevens in het profiel.
