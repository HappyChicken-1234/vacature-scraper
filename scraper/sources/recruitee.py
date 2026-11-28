"""Carrièresites die op Recruitee draaien (o.a. Transavia, Corendon) via hun openbare JSON-API."""
from ..http import get, html_to_text

EMPLOYMENT = {
    "fulltime": "Fulltime", "fulltime_permanent": "Fulltime, vast", "fulltime_fixed_term": "Fulltime, tijdelijk",
    "parttime": "Parttime", "parttime_permanent": "Parttime, vast", "parttime_fixed_term": "Parttime, tijdelijk",
    "internship": "Stage", "freelance": "Freelance", "temporary": "Tijdelijk", "traineeship": "Traineeship",
}


def fetch(company: str, base_url: str) -> list[dict]:
    data = get(f"{base_url.rstrip('/')}/api/offers/").json()
    jobs = []
    for o in data.get("offers", []):
        if o.get("status") not in (None, "published"):
            continue
        if o.get("country_code") and o["country_code"] not in ("NL", "BE"):
            continue  # bv. Aviapartner heeft ook vacatures in Italië/Spanje
        hours = ""
        if o.get("min_hours_per_week") or o.get("max_hours_per_week"):
            hours = f"{o.get('min_hours_per_week') or ''}-{o.get('max_hours_per_week') or ''} uur".strip("-")
        jobs.append({
            "id": f"recruitee-{company.lower()}-{o['id']}",
            "source": company,
            "company": o.get("company_name") or company,
            "title": o["title"],
            "location": o.get("city") or o.get("location") or "",
            "url": o["careers_url"],
            "posted": (o.get("published_at") or o.get("created_at") or "")[:10] or None,
            "employment": EMPLOYMENT.get(o.get("employment_type_code"), o.get("employment_type_code") or ""),
            "hours": hours,
            "description": html_to_text((o.get("description") or "") + "\n" + (o.get("requirements") or "")),
        })
    return jobs
