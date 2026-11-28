"""Scoort vacatures tegen het kandidaatprofiel (profile.md).

Met ANTHROPIC_API_KEY: Claude geeft een score 0-10 plus een korte uitleg in het Nederlands.
Zonder key: eenvoudige trefwoordenscore als noodoplossing.
"""
import json
import os
import time
from pathlib import Path

from . import config

PROFILE = (Path(__file__).resolve().parent.parent / "profile.md").read_text(encoding="utf-8")

SYSTEM = f"""Je beoordeelt vacatures voor één specifieke kandidaat. Dit is het profiel van de kandidaat:

<profiel>
{PROFILE}
</profiel>

Geef per vacature een score van 0 tot 10 voor hoe goed de vacature past:
- 9-10: past uitstekend bij opleiding, ervaring én wensen; kandidaat zou meteen moeten solliciteren.
- 7-8: goede match, het overwegen waard.
- 4-6: deels passend (bv. ander niveau, ander vakgebied, of geen fulltime).
- 0-3: past niet (bv. MBO/licentie vereist, senior met veel jaren ervaring, cabinepersoneel, stage, bijbaan,
  of een vacature voor een ervaren piloot die al een vliegbrevet/vlieguren vereist).
Een pilotenopleiding of cadet-/traineeprogramma voor beginners zonder vliegervaring past juist wél goed
bij de wensen van de kandidaat: geef die 7-9 (tag "Pilotenopleiding").
Schrijf `reden` in één of twee korte Nederlandse zinnen, gericht aan de kandidaat ("je"),
en noem concreet welke ervaring aansluit of wat ontbreekt. `tags` zijn 1-3 korte labels
zoals "Power BI", "Reliability", "Junior", "Stage", "Senior"."""

SCHEMA = {
    "type": "object",
    "properties": {
        "score": {"type": "integer", "description": "0 t/m 10"},  # min/max niet toegestaan in structured outputs
        "reden": {"type": "string"},
        "tags": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["score", "reden", "tags"],
    "additionalProperties": False,
}

_client = None


def _get_client():
    global _client
    if _client is None:
        import anthropic
        # .strip(): een spatie of enter die per ongeluk mee is geplakt in de GitHub-secret
        # maakt de HTTP-header ongeldig (de SDK meldt dat als "Connection error").
        _client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"].strip())
    return _client


def ai_enabled() -> bool:
    return bool(os.environ.get("ANTHROPIC_API_KEY", "").strip())


class ClaudeUnavailable(Exception):
    """Claude is niet bruikbaar (verkeerde key, geen tegoed, geen verbinding): stop met scoren."""


_connection_failures = 0


PILOT_WORDS = ("piloot", "pilot", "first officer")


def excluded_by_title(job: dict) -> bool:
    title = job["title"].lower()
    if any(p in title for p in PILOT_WORDS) and any(w in title for w in config.OPLEIDING_WORDS):
        return False  # pilotenopleiding / cadet-programma: wél beoordelen
    return any(word in title for word in config.EXCLUDE_TITLE_WORDS)


def score_job(job: dict) -> dict:
    """Geeft {'score': int, 'reason': str, 'tags': [...]} terug."""
    if excluded_by_title(job):
        return {"score": 0, "reason": "Automatisch overgeslagen op basis van de functietitel.", "tags": []}
    if not ai_enabled():
        return keyword_score(job)

    job_text = "\n".join(filter(None, [
        f"Functie: {job['title']}",
        f"Bedrijf: {job.get('company', '')}",
        f"Locatie: {job.get('location', '')}",
        f"Dienstverband: {job.get('employment', '')} {job.get('hours', '')}".strip(),
        f"Opleidingsniveau: {job['education']}" if job.get("education") else "",
        "Omschrijving:",
        (job.get("description") or "(geen omschrijving beschikbaar)")[:6000],
    ]))

    import anthropic
    global _connection_failures
    request = dict(
        model=config.CLAUDE_MODEL,
        max_tokens=4000,  # ruimte voor (korte) thinking + het JSON-antwoord
        system=SYSTEM,
        messages=[{"role": "user", "content": job_text}],
        output_config={"effort": "low", "format": {"type": "json_schema", "schema": SCHEMA}},
    )
    try:
        try:
            response = _get_client().messages.create(**request)
        except anthropic.RateLimitError:
            time.sleep(60)  # nieuwe accounts hebben lage limieten: even wachten en nog één keer proberen
            response = _get_client().messages.create(**request)
        _connection_failures = 0
    except (anthropic.AuthenticationError, anthropic.PermissionDeniedError) as e:
        raise ClaudeUnavailable(f"API-key geweigerd ({e.status_code}): controleer de secret ANTHROPIC_API_KEY") from e
    except anthropic.RateLimitError as e:
        raise ClaudeUnavailable("rate limit / tegoed op: probeer het later of voeg tegoed toe") from e
    except anthropic.APIStatusError as e:
        if e.status_code == 400 and "credit" in str(e.message).lower():
            raise ClaudeUnavailable("tegoed op: voeg tegoed toe op console.anthropic.com") from e
        print(f"  ! Claude-fout bij '{job['title']}': {e.status_code} {e.message}")
        _connection_failures += 1  # telt ook als "fout op rij": dezelfde fout bij elke vacature = stoppen
        if _connection_failures >= 5:
            raise ClaudeUnavailable(f"5x achter elkaar een fout van de API: {e.status_code} {e.message}") from e
        return keyword_score(job)
    except anthropic.APIConnectionError as e:
        _connection_failures += 1
        print(f"  ! Geen verbinding met Claude: {e} ({e.__cause__!r})")
        if _connection_failures >= 5:
            raise ClaudeUnavailable(f"5x geen verbinding met Claude: {e.__cause__!r}") from e
        return keyword_score(job)

    if response.stop_reason in ("refusal", "max_tokens"):
        return keyword_score(job)
    text = next((b.text for b in response.content if b.type == "text"), "")
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return keyword_score(job)
    score = max(0, min(10, int(data["score"])))
    return {"score": score, "reason": data["reden"], "tags": data.get("tags", [])[:3]}


POSITIVE = {
    "engineer": 2, "engineering": 2, "reliability": 3, "maintenance": 2, "aircraft": 2, "aviation": 2,
    "luchtvaart": 2, "power bi": 3, "data analyst": 2, "analist": 1, "technical": 1, "technisch": 1,
    "junior": 2, "starter": 2, "trainee": 2, "hbo": 1, "bachelor": 1, "airworthiness": 2, "quality": 1,
    "planning": 1, "systems": 1, "structures": 1,
    "pilotenopleiding": 6, "cadet": 5, "pilot program": 5, "flight academy": 4,
}
NEGATIVE = {"senior": -3, "lead": -2, "manager": -2, "director": -4, "stage": -4, "intern": -4,
            "monteur": -3, "mechanic": -3, "b1": -2, "b2": -2, "technician": -2}


def keyword_score(job: dict) -> dict:
    """Grove noodscore op basis van vooral de functietitel."""
    title = job["title"].lower()
    desc = (job.get("description") or "").lower()
    score = 2 + sum(w for k, w in POSITIVE.items() if k in title)
    score += sum(w for k, w in NEGATIVE.items() if k in title)
    if any(k in desc for k in ("hbo", "bachelor", "wo-niveau", "university of applied")):
        score += 1
    if any(k in title for k in ("medewerker", "bankwerker", "schilder", "spuiter", "logistiek", "operator")):
        score -= 2
    return {"score": max(0, min(10, score)), "reason": "Trefwoordenscore (geen AI-beoordeling).", "tags": []}
