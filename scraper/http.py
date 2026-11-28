import re
import time
from html import unescape

import requests

SESSION = requests.Session()
SESSION.headers.update({
    "User-Agent": "Mozilla/5.0 (compatible; persoonlijke-vacature-scraper/1.0)",
    "Accept-Language": "nl-NL,nl;q=0.9,en;q=0.8",
})


def get(url: str, **kwargs) -> requests.Response:
    """GET met een paar herkansingen en een korte pauze, zodat we sites niet belasten."""
    last_error = None
    for attempt in range(3):
        try:
            resp = SESSION.get(url, timeout=30, **kwargs)
            resp.raise_for_status()
            time.sleep(0.5)
            return resp
        except requests.RequestException as e:
            last_error = e
            time.sleep(2 * (attempt + 1))
    raise last_error


def html_to_text(html: str) -> str:
    text = re.sub(r"<(br|/p|/li|/h\d)[^>]*>", "\n", html or "", flags=re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    text = unescape(text)
    text = re.sub(r"[ \t\xa0]+", " ", text)
    return re.sub(r"\n\s*\n+", "\n", text).strip()
