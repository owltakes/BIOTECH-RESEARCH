"""Web search helper — optional Google (Serper) or Custom Search JSON API.

Set SERPER_API_KEY (https://serper.dev) or GOOGLE_CSE_API_KEY + GOOGLE_CSE_CX
to enable. Returns empty list if not configured or on error, so agents degrade
gracefully to SEC/ClinicalTrials.gov-only data.
"""

from __future__ import annotations

import os
from typing import Any

import httpx

SERPER_API_KEY = os.getenv("SERPER_API_KEY")
GOOGLE_CSE_API_KEY = os.getenv("GOOGLE_CSE_API_KEY")
GOOGLE_CSE_CX = os.getenv("GOOGLE_CSE_CX")


async def web_search(query: str, num: int = 5) -> list[dict[str, Any]]:
    """Search the web for a query. Returns list of {title, link, snippet}. Empty if unavailable."""
    # Serper (Google search gl)
    if SERPER_API_KEY:
        try:
            async with httpx.AsyncClient(timeout=12.0) as client:
                r = await client.post(
                    "https://google.serper.dev/search",
                    headers={"X-API-KEY": SERPER_API_KEY, "Content-Type": "application/json"},
                    json={"q": query, "num": num},
                )
                r.raise_for_status()
                data = r.json()
                out = []
                for item in data.get("organic", [])[:num]:
                    out.append({
                        "title": item.get("title", ""),
                        "link": item.get("link", ""),
                        "snippet": item.get("snippet", ""),
                    })
                return out
        except Exception:
            return []

    # Google Custom Search JSON API
    if GOOGLE_CSE_API_KEY and GOOGLE_CSE_CX:
        try:
            async with httpx.AsyncClient(timeout=12.0) as client:
                r = await client.get(
                    "https://www.googleapis.com/customsearch/v1",
                    params={
                        "key": GOOGLE_CSE_API_KEY,
                        "cx": GOOGLE_CSE_CX,
                        "q": query,
                        "num": num,
                    },
                )
                r.raise_for_status()
                data = r.json()
                out = []
                for item in data.get("items", [])[:num]:
                    out.append({
                        "title": item.get("title", ""),
                        "link": item.get("link", ""),
                        "snippet": item.get("snippet", ""),
                    })
                return out
        except Exception:
            return []

    return []
