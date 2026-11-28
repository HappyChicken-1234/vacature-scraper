"""Pushmelding naar je iPhone via ntfy (gratis app: https://ntfy.sh).

Optioneel. Zet een geheim, moeilijk te raden topic-naam als GitHub secret NTFY_TOPIC
en abonneer je op datzelfde topic in de ntfy-app.
"""
import os

import requests


def send(new_jobs: list[dict], min_score: int) -> None:
    topic = os.environ.get("NTFY_TOPIC")
    if not topic:
        return
    top = sorted((j for j in new_jobs if (j.get("score") or 0) >= min_score), key=lambda j: -j["score"])
    if not top:
        return
    lines = [f"{j['score']}/10 · {j['title']} — {j['company']}" for j in top[:8]]
    if len(top) > 8:
        lines.append(f"… en nog {len(top) - 8} meer")
    headers = {"Title": f"{len(top)} nieuwe passende vacature(s)", "Tags": "airplane"}
    if os.environ.get("PAGES_URL"):
        headers["Click"] = os.environ["PAGES_URL"]
    try:
        requests.post(f"https://ntfy.sh/{topic}", data="\n".join(lines).encode("utf-8"),
                      headers=headers, timeout=20)
    except requests.RequestException as e:
        print(f"! Pushmelding mislukt: {e}")
