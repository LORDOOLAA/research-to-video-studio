"""Discovery: several sources, one deduplicated list, provenance kept.

Three rules that matter:

* A paper found by three sources is one candidate that names all three, not three
  candidates. Duplicates are matched on normalised title and on DOI.
* Citation counts are recorded and never used to rank. Popularity is not quality,
  and a discovery stage that ranks by citations quietly turns the channel into a
  chart of what is already famous.
* A dead source does not kill discovery. It is recorded and the run continues,
  because a network problem is not a reason to lose the other two sources.
"""
from __future__ import annotations

import re
import sys
import unicodedata
from typing import Callable

from .http import RateLimiter, fetch_bytes, fetch_json
from .sources import SOURCES

# Seconds between requests, per source. arXiv publishes a limit; the others are
# set generously because discovery is a batch job, not an interactive one.
RATE_LIMITS = {"arxiv": 3.0, "openalex": 1.0, "crossref": 1.0}


def normalise_title(title: str) -> str:
    """Letters and digits of any script, so that two Chinese titles stay two titles."""
    text = unicodedata.normalize("NFKC", title or "").casefold()
    return "".join(char for char in text
                   if char.isalnum() or unicodedata.category(char).startswith("M"))[:90]


def discover(
    query: str,
    sources: list[str] | None = None,
    limit: int = 15,
    mode: str = "research",
    fetch_json_fn: Callable = fetch_json,
    fetch_bytes_fn: Callable = fetch_bytes,
    sleep: Callable[[float], None] | None = None,
    log: Callable[[str], None] | None = None,
) -> dict:
    sources = sources or ["arxiv", "openalex", "crossref"]
    unknown = [s for s in sources if s not in SOURCES]
    if unknown:
        raise ValueError(f"unknown source(s) {unknown}; known: {sorted(SOURCES)}")
    log = log or (lambda message: print(message, file=sys.stderr))

    queries = [query]
    if mode == "teaching":
        # A teaching search also wants the explanatory literature, which the
        # primary query rarely surfaces.
        queries += [f"{query} survey", f"{query} introduction tutorial"]

    limiter = RateLimiter(RATE_LIMITS, sleep=sleep) if sleep else RateLimiter(RATE_LIMITS)
    hits: list[dict] = []
    failures: list[dict] = []
    for one_query in queries:
        for source in sources:
            limiter.wait(source)
            fetch = fetch_json_fn if source in ("openalex", "crossref") else fetch_bytes_fn
            try:
                for rank, hit in enumerate(SOURCES[source](one_query, limit, fetch)):
                    hit["_rank"] = (queries.index(one_query), rank, sources.index(source))
                    hits.append(hit)
            except Exception as exc:  # noqa: BLE001 - a dead source must not end the run
                # A failed request can quote its URL, key and all.
                error = re.sub(r"api_key=[^&\s'\"]+", "api_key=***", f"{type(exc).__name__}: {exc}")
                failures.append({"source": source, "query": one_query, "error": error})
                log(f"[{source}] {one_query!r} failed: {error}")

    merged: dict[str, dict] = {}
    # Each source's best hits first, in turn. Never by citations.
    for hit in sorted(hits, key=lambda h: h["_rank"]):
        hit.pop("_rank")
        if not hit.get("title"):
            continue
        keys = [normalise_title(hit["title"]) or f"raw:{hit['title']}"]
        if hit.get("doi"):
            keys.append(f"doi:{hit['doi'].lower()}")
        existing = next((merged[k] for k in keys if k in merged), None)
        if existing:
            existing["sources"] = sorted(set(existing["sources"]) | set(hit["sources"]))
            for field in ("abstract", "pdf_url", "venue", "doi", "year", "citations"):
                if not existing.get(field) and hit.get(field):
                    existing[field] = hit[field]
            continue
        record = dict(hit)
        record["sources"] = sorted(set(record.get("sources", [])))
        for key in keys:
            merged[key] = record

    candidates = list({id(record): record for record in merged.values()}.values())
    return {
        "query": query,
        "mode": mode,
        "sources": sources,
        "count": len(candidates),
        "candidates": candidates,
        "failures": failures,
    }
