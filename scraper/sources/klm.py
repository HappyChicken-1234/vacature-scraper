"""KLM-groep (KLM, Martinair, KLM Cityhopper, Epcor, KLM Health Services, ...) via vacancy.klm.com.

De zoekpagina toont 10 vacatures per pagina; we lopen alle pagina's af.
Omschrijvingen halen we alleen op voor vacatures die nog niet eerder gezien zijn (zie fetch_details).
"""
import re
from datetime import datetime

from bs4 import BeautifulSoup

from ..http import get, html_to_text

BASE = "https://vacancy.klm.com"
COMPANY_NAMES = {
    "KLM": "KLM",
    "KLM-Cityhopper": "KLM Cityhopper",
    "Martinair": "Martinair",
    "KLM-Flight-Academy": "KLM Flight Academy",
    "KLM-Health-Services": "KLM Health Services",
    "Epcor": "Epcor (KLM)",
    "Cygnific": "Cygnific (KLM)",
    "Regional-Jet-Center": "Regional Jet Center (KLM)",
}


def _parse_date(text: str) -> str | None:
    try:
        return datetime.strptime(text.strip(), "%b %d, %Y").date().isoformat()
    except ValueError:
        return None


def fetch() -> list[dict]:
    jobs, seen, startrow = [], set(), 0
    while True:
        html = get(f"{BASE}/search/?q=&startrow={startrow}").text
        soup = BeautifulSoup(html, "html.parser")
        rows = soup.select("tr.data-row")
        if not rows:
            break
        for row in rows:
            link = row.select_one("a.jobTitle-link")
            href = link["href"]
            m = re.match(r"/([^/]+)/job/.*?/(\d+)/?", href)
            if not m or m.group(2) in seen:
                continue
            brand, job_id = m.groups()
            seen.add(job_id)
            loc = row.select_one("td.colLocation .jobLocation")
            date = row.select_one("td.colDate .jobDate")
            jobs.append({
                "id": f"klm-{job_id}",
                "source": "KLM-groep",
                "company": COMPANY_NAMES.get(brand, brand.replace("-", " ")),
                "title": link.get_text(strip=True),
                "location": loc.get_text(strip=True) if loc else "",
                "url": BASE + href,
                "posted": _parse_date(date.get_text()) if date else None,
            })
        total = re.search(r"Results <b>[^<]*</b> of <b>(\d+)</b>", html)
        startrow += 10
        if not total or startrow >= int(total.group(1)) or startrow > 1000:
            break
    return jobs


def fetch_details(job: dict) -> None:
    """Vult job['description'] aan met de tekst van de vacaturepagina."""
    soup = BeautifulSoup(get(job["url"]).text, "html.parser")
    desc = soup.select_one('[itemprop="description"]') or soup.select_one(".jobdescription")
    job["description"] = html_to_text(str(desc)) if desc else ""
