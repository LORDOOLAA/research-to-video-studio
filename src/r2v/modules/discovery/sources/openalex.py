"""OpenAlex: broad coverage, open metadata, and a "polite pool" that asks for an address.

The polite pool is not a paywall and not a bypass: OpenAlex simply asks API users
to identify themselves. ``R2V_OPENALEX_MAILTO`` is that address, and the source
works without it at a lower priority.
"""
from __future__ import annotations

import os

from ..http import Fetcher, fetch_json, quote

BASE = "https://api.openalex.org/works"


def search(query: str, limit: int = 10, fetch: Fetcher = fetch_json) -> list[dict]:
    mailto = os.environ.get("R2V_OPENALEX_MAILTO") or os.environ.get("OPENALEX_MAILTO")
    url = f"{BASE}?search={quote(query)}&per-page={max(1, min(limit, 50))}"
    if mailto:
        url += f"&mailto={quote(mailto)}"
    data = fetch(url)
    out = []
    for work in data.get("results", []):
        doi = (work.get("doi") or "").replace("https://doi.org/", "")
        location = work.get("primary_location") or {}
        out.append({
            "id": f"doi:{doi}" if doi else (work.get("id") or ""),
            "title": work.get("title") or "",
            "abstract": _abstract(work.get("abstract_inverted_index")),
            "authors": [a.get("author", {}).get("display_name", "") for a in work.get("authorships", [])],
            "year": work.get("publication_year"),
            "url": work.get("doi") or work.get("id") or "",
            "pdf_url": location.get("pdf_url") or "",
            "doi": doi,
            "venue": (location.get("source") or {}).get("display_name", ""),
            "publication_status": "peer_reviewed" if work.get("type") == "article" else "unknown",
            "citations": work.get("cited_by_count"),
            "open_access": (work.get("open_access") or {}).get("is_oa"),
            "sources": ["openalex"],
        })
    return out


def _abstract(inverted: dict | None) -> str:
    """OpenAlex stores abstracts as an inverted index; rebuild the sentence."""
    if not inverted:
        return ""
    positions: list[tuple[int, str]] = []
    for word, places in inverted.items():
        for place in places:
            positions.append((place, word))
    return " ".join(word for _, word in sorted(positions))
