"""Dagelijkse run: vacatures ophalen, nieuwe scoren, docs/jobs.json bijwerken, eventueel pushmelding.

Gebruik:
    python -m scraper.main                 # normale run
    python -m scraper.main --limit 5       # test: maximaal 5 nieuwe vacatures scoren
    python -m scraper.main --rescore       # alle actieve vacatures opnieuw scoren (bv. na aanpassen profiel)
"""
import argparse
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import re

from . import config, match, notify
from .sources import adzuna, jobbird, klm, nvb, recruitee, schiphol

DATA_FILE = Path(__file__).resolve().parent.parent / "docs" / "jobs.json"

# Brede sites: zoekresultaten wisselen per dag, dus "niet gevonden" betekent niet "vacature gesloten".
BROAD_SOURCES = {"Nationale Vacaturebank", "Jobbird", "Adzuna"}

# Bronnen waarvan we de omschrijving pas ophalen als de vacature nieuw is.
DETAIL_FETCHERS = {"klm-": klm.fetch_details, "jobbird-": jobbird.fetch_details}


def _dedupe_key(job: dict) -> str:
    norm = lambda s: re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip()
    return f"{norm(job['title'])}|{norm(job.get('company'))}"


def collect() -> tuple[list[dict], list[str]]:
    jobs, errors = [], []

    def run(name, fn):
        try:
            found = fn()
            print(f"✓ {name}: {len(found)} vacatures")
            jobs.extend(found)
        except Exception as e:  # één kapotte bron mag de rest niet stoppen
            print(f"✗ {name}: {e}")
            errors.append(f"{name}: {e}")

    # Werkgevers
    run("KLM-groep", klm.fetch)
    run("Schiphol", schiphol.fetch)
    for company, url in config.RECRUITEE_SITES.items():
        run(company, lambda c=company, u=url: recruitee.fetch(c, u))
    # Brede vacaturesites
    run("Nationale Vacaturebank", lambda: nvb.fetch(config.SEARCH_QUERIES, config.NVB_RESULTS_PER_QUERY))
    run("Jobbird", lambda: jobbird.fetch(config.SEARCH_QUERIES))
    if adzuna.enabled():
        run("Adzuna", lambda: adzuna.fetch(config.SEARCH_QUERIES))
    else:
        print("- Adzuna overgeslagen (geen ADZUNA_APP_ID/ADZUNA_APP_KEY)")

    # Dubbele vacatures (zelfde titel + bedrijf op meerdere sites): eerste bron wint,
    # en werkgeverssites staan vooraan, dus die hebben voorrang op de brede sites.
    unique, keys = [], set()
    for job in jobs:
        key = _dedupe_key(job)
        if key in keys:
            continue
        keys.add(key)
        unique.append(job)
    if len(unique) < len(jobs):
        print(f"- {len(jobs) - len(unique)} dubbele vacatures weggelaten")
    return unique, errors


def load_state() -> dict:
    if DATA_FILE.exists():
        return json.loads(DATA_FILE.read_text(encoding="utf-8"))
    return {"jobs": []}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=None, help="max aantal vacatures om te scoren")
    parser.add_argument("--rescore", action="store_true", help="alle actieve vacatures opnieuw scoren")
    args = parser.parse_args()

    now = datetime.now(timezone.utc)
    today = now.date().isoformat()
    state = load_state()
    known = {j["id"]: j for j in state["jobs"]}

    found, errors = collect()
    found_ids = set()
    to_score = []
    for job in found:
        if job["id"] in found_ids:
            continue
        found_ids.add(job["id"])
        if job["id"] in known:
            old = known[job["id"]]
            old.update({k: job[k] for k in ("title", "location", "url", "company") if job.get(k)})
            old["last_seen"] = today
            old["active"] = True
            # Opnieuw scoren als: gevraagd, nog nooit gescoord, of eerder alleen op trefwoorden en nu met Claude.
            upgrade = match.ai_enabled() and old.get("scored_by") == "keywords"
            if args.rescore or not old.get("scored_on") or upgrade:
                to_score.append((old, job))
        else:
            job.update({"first_seen": today, "last_seen": today, "active": True})
            known[job["id"]] = job
            to_score.append((job, job))

    # Vacatures die vandaag niet gevonden zijn: inactief; na DROP_AFTER_DAYS verwijderen.
    # Alleen als hun bron wél gewerkt heeft (anders verdwijnt alles bij een storing).
    failed_sources = {e.split(":")[0] for e in errors}
    cutoff = (now - timedelta(days=config.DROP_AFTER_DAYS)).date().isoformat()
    for jid, job in list(known.items()):
        if jid not in found_ids and job.get("source") not in failed_sources and job.get("source") not in BROAD_SOURCES:
            job["active"] = False
        if job.get("last_seen", today) < cutoff:
            del known[jid]

    if args.limit is not None:
        to_score = to_score[: args.limit]
    print(f"\nScoren: {len(to_score)} vacature(s) ({'Claude' if match.ai_enabled() else 'trefwoorden'})")

    newly_scored = []
    fatal = False
    for target, raw in to_score:
        fetcher = next((f for p, f in DETAIL_FETCHERS.items() if target["id"].startswith(p)), None)
        if fetcher and not raw.get("description") and not match.excluded_by_title(raw):
            try:
                fetcher(raw)
                if raw.get("posted") and not target.get("posted"):
                    target["posted"] = raw["posted"]
            except Exception as e:
                print(f"  ! Omschrijving ophalen mislukt voor {raw['title']}: {e}")
        try:
            result = match.score_job(raw)
        except match.ClaudeUnavailable as e:
            # Stoppen met scoren; de rest wordt bij de volgende run gescoord (scored_on ontbreekt nog).
            print(f"\n✗ Claude niet bruikbaar, scoren gestopt: {e}")
            errors.append(f"Claude: {e}")
            fatal = True
            break
        target.update(result)
        target["scored_on"] = today
        target["scored_by"] = "claude" if match.ai_enabled() and not result["reason"].startswith("Trefwoorden") else "keywords"
        print(f"  {result['score']:>2}/10  {target['title']} — {target['company']}")
        newly_scored.append(target)

    # De volledige omschrijving bewaren we niet in jobs.json (scheelt ruimte; staat op de vacaturepagina).
    jobs_out = []
    for job in known.values():
        job.pop("description", None)
        jobs_out.append(job)
    jobs_out.sort(key=lambda j: (-(j.get("score") or -1), j.get("first_seen", "")), reverse=False)

    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    DATA_FILE.write_text(json.dumps({
        "updated": now.isoformat(timespec="minutes"),
        "ai": match.ai_enabled(),
        "errors": errors,
        "jobs": jobs_out,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\nOpgeslagen: {len(jobs_out)} vacatures in {DATA_FILE.relative_to(DATA_FILE.parent.parent)}")

    if not args.rescore:
        notify.send([j for j in newly_scored if j.get("first_seen") == today], config.NOTIFY_MIN_SCORE)
    if fatal:
        raise SystemExit(1)  # run rood in GitHub Actions (en je krijgt een mail), maar data is wel opgeslagen


if __name__ == "__main__":
    main()
