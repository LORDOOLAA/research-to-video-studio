"""Scholarly sources. Each returns a list of normalised candidate records."""
from . import arxiv, crossref, openalex  # noqa: F401

SOURCES = {"arxiv": arxiv.search, "openalex": openalex.search, "crossref": crossref.search}
