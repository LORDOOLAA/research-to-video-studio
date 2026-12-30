"""Crossref: DOI registration metadata, strongest for published venues."""
from __future__ import annotations

from ..http import Fetcher, fetch_json, quote

BASE = "https://api.crossref.org/works"
SELECT = "DOI,title,author,issued,container-title,type,is-referenced-by-count,abstract"


def search(query: str, limit: int = 10, fetch: Fetcher = fetch_json) -> list[dict]:
    url = f"{BASE}?query={quote(query)}&rows={max(1, min(limit, 50))}&select={SELECT}"
    data = fetch(url)
    out = []
    for work in (data.get("message") or {}).get("items", []):
        doi = work.get("DOI", "")
        authors = [f"{a.get('given', '')} {a.get('family', '')}".strip()
                   for a in work.get("author", [])]
        out.append({
            "id": f"doi:{doi}" if doi else "",
            "title": (work.get("title") or [""])[0],
            "abstract": _strip_tags(work.get("abstract", "")),
            "authors": authors,
            "year": ((work.get("issued") or {}).get("date-parts") or [[None]])[0][0],
            "url": f"https://doi.org/{doi}" if doi else "",
            "pdf_url": "",
            "doi": doi,
            "venue": (work.get("container-title") or [""])[0],
            "publication_status": "peer_reviewed" if work.get("type") == "journal-article" else "unknown",
            "citations": work.get("is-referenced-by-count"),
            "open_access": None,
            "sources": ["crossref"],
        })
    return out


def _strip_tags(text: str) -> str:
    out, depth = [], 0
    for char in text or "":
        if char == "<":
            depth += 1
        elif char == ">":
            depth = max(0, depth - 1)
        elif depth == 0:
            out.append(char)
    return " ".join("".join(out).split())
