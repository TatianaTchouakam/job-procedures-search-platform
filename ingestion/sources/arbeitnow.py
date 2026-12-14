"""Client for the free public Arbeitnow job board API (no key needed).

Docs: https://www.arbeitnow.com/api/job-board-api
"""
import time

import requests

API_URL = "https://www.arbeitnow.com/api/job-board-api"


def fetch_jobs(max_pages: int = 1, session: requests.Session | None = None) -> list[dict]:
    """Return the raw job items of the first `max_pages` pages."""
    http = session or requests.Session()
    items: list[dict] = []
    for page in range(1, max_pages + 1):
        response = http.get(API_URL, params={"page": page}, timeout=30)
        response.raise_for_status()
        payload = response.json()
        page_items = payload.get("data", [])
        items.extend(page_items)
        has_next = bool(payload.get("links", {}).get("next"))
        if not page_items or not has_next:
            break
        time.sleep(1)  # be polite with a free public API
    return items
