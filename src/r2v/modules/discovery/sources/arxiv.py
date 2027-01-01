"""arXiv: the Atom API.

The API is rate-limited and asks clients not to hammer it, so the pipeline sends
one query at a time with a three second gap. Preprints are labelled as such: a
preprint presented as peer reviewed is exactly the kind of error this project
exists to avoid.
"""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET

from ..http import Fetcher, fetch_bytes, quote

ATOM = {"a": "http://www.w3.org/2005/Atom"}
BASE = "http://export.arxiv.org/api/query"


def search(query: str, limit: int = 10, fetch: Fetcher = fetch_bytes) -> list[dict]:
    url = f"{BASE}?search_query=all:{quote(query)}&start=0&max_results={limit}&sortBy=relevance"
    root = ET.fromstring(fetch(url))
    out = []
    for entry in root.findall("a:entry", ATOM):
        url_id = entry.findtext("a:id", "", ATOM)
        # Old identifiers carry their archive: hep-th/9901001, not 9901001.
        arxiv_id = url_id.split("/abs/", 1)[-1] if "/abs/" in url_id else url_id.rsplit("/", 1)[-1]
        out.append({
            "id": f"arxiv:{arxiv_id}",
            "title": re.sub(r"\s+", " ", entry.findtext("a:title", "", ATOM)).strip(),
            "abstract": re.sub(r"\s+", " ", entry.findtext("a:summary", "", ATOM)).strip(),
            "authors": [a.findtext("a:name", "", ATOM) for a in entry.findall("a:author", ATOM)],
            "year": _year(entry.findtext("a:published", "", ATOM)),
            "url": f"https://arxiv.org/abs/{arxiv_id}",
            "pdf_url": f"https://arxiv.org/pdf/{arxiv_id}",
            "doi": entry.findtext("arxiv:doi", "", {"arxiv": "http://arxiv.org/schemas/atom"}),
            "venue": "arXiv",
            "publication_status": "preprint",
            "citations": None,
            "open_access": True,
            "sources": ["arxiv"],
        })
    return out


def _year(stamp: str) -> int | None:
    match = re.match(r"(\d{4})", stamp or "")
    return int(match.group(1)) if match else None
