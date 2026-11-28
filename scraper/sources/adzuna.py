"""Adzuna: verzamelt vacatures van veel Nederlandse vacaturesites.

Optioneel. Werkt alleen als ADZUNA_APP_ID en ADZUNA_APP_KEY als omgevingsvariabelen (GitHub secrets)
zijn ingesteld. Gratis key aanvragen via https://developer.adzuna.com/.
"""
import os

from ..http import get, html_to_text


def enabled() -> bool:
    return bool(os.environ.get("ADZUNA_APP_ID") and os.environ.get("ADZUNA_APP_KEY"))


def fetch(queries: list[str]) -> list[dict]:
    params_base = {
        "app_id": os.environ["ADZUNA_APP_ID"],
        "app_key": os.environ["ADZUNA_APP_KEY"],
        "results_per_page": 50,
        "max_days_old": 7,
        "full_time": 1,
        "content-type": "application/json",
    }
    jobs, seen = [], set()
    for q in queries:
        data = get("https://api.adzuna.com/v1/api/jobs/nl/search/1", params={**params_base, "what": q}).json()
        for r in data.get("results", []):
            if r["id"] in seen:
                continue
            seen.add(r["id"])
            jobs.append({
                "id": f"adzuna-{r['id']}",
                "source": "Adzuna",
                "company": (r.get("company") or {}).get("display_name", ""),
                "title": html_to_text(r.get("title", "")),
                "location": (r.get("location") or {}).get("display_name", ""),
                "url": r.get("redirect_url"),
                "posted": (r.get("created") or "")[:10] or None,
                "description": html_to_text(r.get("description", "")),
            })
    return jobs
