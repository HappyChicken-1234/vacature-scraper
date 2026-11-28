"""Royal Schiphol Group via schipholcareers.nl.

De site laadt de vacatures niet via een API, maar zet ze als JSON in een base64-gecodeerd script
op de pagina 'alle vacatures' (options.items). Dat object bevat ook de omschrijving.
"""
import base64
import json
import re

from ..http import get, html_to_text

URL = "https://www.schipholcareers.nl/vacatures/alle-vacatures"


def _find_items(html: str) -> list[dict]:
    for m in re.finditer(r'src="?data:text/javascript;base64,([A-Za-z0-9+/=]+)', html):
        script = base64.b64decode(m.group(1)).decode("utf-8", "ignore")
        if "ListDataID" not in script:
            continue
        start = script.find("[", script.find("items:"))
        items, _ = json.JSONDecoder().raw_decode(script[start:])
        return items
    raise ValueError("vacaturedata niet gevonden; is de Schiphol-site veranderd?")


def fetch() -> list[dict]:
    jobs = []
    for it in _find_items(get(URL).text):
        cf = it.get("CustomFields") or {}
        if str(cf.get("DisplayInList", "True")).lower() == "false":  # ("Visible" is altijd False)
            continue
        group = (cf.get("groupName") or "").replace("-en-", " & ").replace("-", " ")
        hours = ""
        if cf.get("minHours") or cf.get("maxHours"):
            hours = f"{cf.get('minHours') or ''}-{cf.get('maxHours') or ''} uur".strip("-")
        title = it["Title"]
        jobs.append({
            "id": f"schiphol-{it['ListDataID']}",
            "source": "Schiphol",
            "company": "Royal Schiphol Group",
            "title": title,
            "location": "Lelystad" if "lelystad" in title.lower() else "Schiphol",
            "url": it["NavigateUrl"],
            "posted": (it.get("PublishDate") or "")[:10] or None,
            "employment": group.capitalize(),
            "hours": hours,
            "description": html_to_text((cf.get("intro") or "") + "\n" + (cf.get("description") or "")),
        })
    return jobs
