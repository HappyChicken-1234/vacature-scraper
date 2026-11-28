"""Nationale Vacaturebank (DPG Media) via de JSON-API die hun eigen zoekpagina gebruikt."""
from ..http import get, html_to_text

API = "https://api.nationalevacaturebank.nl/api/jobs/v3/sites/nationalevacaturebank.nl/jobs"


def fetch(queries: list[str], per_query: int = 25) -> list[dict]:
    jobs, seen = [], set()
    for q in queries:
        data = get(API, params={"page": 1, "limit": per_query, "sort": "date", "query": q},
                   headers={"Accept": "application/json"}).json()
        for j in (data.get("_embedded") or {}).get("jobs", []):
            if j["id"] in seen:
                continue
            seen.add(j["id"])
            loc = j.get("workLocation") or {}
            hours = j.get("workingHours") or {}
            detail = ((j.get("_links") or {}).get("detail") or {}).get("href")
            jobs.append({
                "id": f"nvb-{j['id']}",
                "source": "Nationale Vacaturebank",
                "company": (j.get("company") or {}).get("name", ""),
                "title": j.get("title") or j.get("functionTitle") or "",
                "location": (loc.get("city") or "").title(),
                "url": detail or f"https://www.nationalevacaturebank.nl/vacature/{j['id']}",
                "posted": (j.get("startDate") or "")[:10] or None,
                "employment": j.get("contractType") or "",
                "hours": f"{hours['min']}-{hours['max']} uur" if hours.get("min") and hours.get("max") else "",
                "education": ", ".join(j.get("educationLevels") or []),
                "description": html_to_text((j.get("description") or "") + "\n" + (j.get("requirements") or "")),
            })
    return jobs
