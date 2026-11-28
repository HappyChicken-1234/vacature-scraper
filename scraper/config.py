"""Instellingen van de vacature-scraper. Pas hier gerust dingen aan."""

# Claude-model voor de CV-matching. Haiku is snel en goedkoop (±$0,10 per miljoen input-tokens).
# Wil je scherpere beoordelingen, probeer dan "claude-sonnet-5-5" of "claude-opus-5-5".
CLAUDE_MODEL = "claude-haiku-5-5"

# Pushmelding (ntfy) alleen voor nieuwe vacatures met minimaal deze score (0-10).
NOTIFY_MIN_SCORE = 7

# Vacatures die langer dan zoveel dagen niet meer gezien zijn worden uit de lijst gehaald.
DROP_AFTER_DAYS = 14

# --- Werkgevers (eigen carrièresites) -------------------------------------------------------------

# Recruitee-carrièresites (openbare JSON-API: <url>/api/offers/). Alleen vacatures in NL/BE.
RECRUITEE_SITES = {
    "Transavia": "https://werkenbijtransavia.com",
    "Corendon": "https://corendon.recruitee.com",
    "Aviapartner": "https://aviapartner.recruitee.com",
    "dnata": "https://dnata.recruitee.com",
    "Airborne": "https://airborne.recruitee.com",
}

# --- Brede vacaturesites --------------------------------------------------------------------------

# Zoektermen voor de brede sites (Nationale Vacaturebank, Jobbird en optioneel Adzuna).
SEARCH_QUERIES = [
    "aviation engineer",
    "aircraft engineer",
    "luchtvaart engineer",
    "aerospace engineer",
    "maintenance engineer",
    "reliability engineer",
    "airworthiness",
    "power bi analist",
    "technical data analyst",
    "junior engineer luchtvaart",
    "pilotenopleiding",
    "cadet pilot",
]

# Hoeveel resultaten per zoekterm (nieuwste eerst).
NVB_RESULTS_PER_QUERY = 25

# Titels met deze woorden worden direct overgeslagen (scheelt API-kosten).
# "piloot"/"first officer" staan erin voor vacatures voor ervaren piloten; pilotenopleidingen
# komen er toch door dankzij OPLEIDING_WORDS hieronder.
EXCLUDE_TITLE_WORDS = [
    "cabin attendant", "cabinepersoneel", "purser", "captain", "first officer", "piloot", "pilot",
    "type rated", "type-rated", "instructor", "examiner",
    "klantenservice", "customer service", "exterior cleaner", "schoonmaak", "cleaner",
    "uitzendbureau", "bijbaan", "vakantiekracht", "reisleiding", "chauffeur",
    "bagage", "baggage", "ramp agent", "check-in", "passenger service", "beveiliger",
    "internship", "stagiair", "meewerkstage", "afstudeerstage", "werkstudent",
]

# Uitzondering: een titel met piloot/pilot/first officer wordt NIET overgeslagen als er ook een van
# deze woorden in staat (pilotenopleidingen, cadet- en traineeprogramma's voor beginners).
OPLEIDING_WORDS = [
    "opleiding", "training", "trainee", "cadet", "academy", "program", "ab initio", "ab-initio",
    "mpl", "selectie", "student", "word piloot", "become a pilot", "zero to",
]
