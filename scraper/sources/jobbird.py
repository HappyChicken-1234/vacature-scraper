"""Jobbird: zoekresultaten staan in de HTML; omschrijving via JSON-LD op de vacaturepagina."""
import json
import re

from bs4 import BeautifulSoup

from ..http import get, html_to_text

SEARCH = "https://www.jobbird.com/nl/vacature"


def fetch(queries: list[str]) -> list[dict]:
    jobs, seen = [], set()
    for q in queries:
        soup = BeautifulSoup(get(SEARCH, params={"s": q, "ot": "date"}).text, "html.parser")
        for card in soup.select(".job-search__job-card"):
            link = card.select_one("a.job-search__result-list__result__title")
            if not link:
                continue
            m = re.search(r"/vacature/(\d+)", link["href"])
            if not m or m.group(1) in seen:
                continue
            seen.add(m.group(1))
            company = card.select_one(".cro-recruiter-name")
            location = card.select_one(".cro-job-location")
            jobs.append({
                "id": f"jobbird-{m.group(1)}",
                "source": "Jobbird",
                "company": company.get_text(strip=True) if company else "",
                "title": link.get_text(strip=True),
                "location": location.get_text(strip=True) if location else "",
                "url": link["href"],
            })
    return jobs


def fetch_details(job: dict) -> None:
    """Vult description (en posted) aan uit de JobPosting JSON-LD van de vacaturepagina."""
    soup = BeautifulSoup(get(job["url"]).text, "html.parser")
    for tag in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(tag.string or "")
        except json.JSONDecodeError:
            continue
        if isinstance(data, dict) and data.get("@type") == "JobPosting":
            job["description"] = html_to_text(data.get("description", ""))
            job.setdefault("posted", (data.get("datePosted") or "")[:10] or None)
            return
    job["description"] = ""
