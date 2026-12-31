"""The claims ledger.

The rule the whole project rests on: every number or factual assertion that
reaches the script exists in the ledger, with a provenance class and a locator
(section, table, figure, page). The classes are not decoration:

  established        textbook knowledge, true independently of this paper
  authors_claim      the paper says so; it has not been independently checked
  reproduced         someone re-ran it and got the same answer (needs an artifact)
  original_experiment produced by this studio, not by the authors
  interpretation     an explanatory reading, not a result
  hypothesis         a conjecture, presented as one

Presenting an ``authors_claim`` as ``established``, or an ``original_experiment``
as the authors' result, is the failure this module exists to prevent.
"""
from __future__ import annotations

PROVENANCE = ["established", "authors_claim", "reproduced", "original_experiment",
              "interpretation", "hypothesis"]

# Classes that assert someone actually ran something, and therefore need a record
# of that run to point at.
NEEDS_ARTIFACT = {"reproduced": {"reproduced"}, "original_experiment": {"attempted", "reproduced"}}


# A reproduction record is a claim that someone ran something. A status field is
# not evidence of that, so a record that says "reproduced" must carry what was
# run, where, and what came out. This is what the independent audit walked
# through: {"status": "reproduced"} alone was enough to pass a fabricated video.
REPRODUCTION_REQUIRED = {
    "reproduced": ("code", "command", "environment", "output"),
    "attempted": ("code", "command", "environment"),
    "failed": ("code", "command", "environment"),
}
# A stochastic result needs its seed; a deterministic one may say so instead.
SEED_FIELD = "seed"
DETERMINISTIC_FIELD = "deterministic"


def check_reproduction(record: dict) -> list[str]:
    """Everything wrong with one reproduction record, as sentences."""
    rid = record.get("id", "?")
    status = record.get("status", "not_attempted")
    problems = []
    for field in REPRODUCTION_REQUIRED.get(status, ()):
        value = record.get(field)
        if not (isinstance(value, str) and value.strip()) and not isinstance(value, dict):
            problems.append(
                f"reproduction {rid!r} is {status!r} but has no {field}: a status field is not "
                f"evidence that anything ran"
            )
    if status in REPRODUCTION_REQUIRED and not (
            str(record.get(SEED_FIELD, "")).strip() or record.get(DETERMINISTIC_FIELD) is True):
        problems.append(
            f"reproduction {rid!r} is {status!r} but records neither a seed nor "
            f'"deterministic": true'
        )
    return problems


def verify(ledger: dict, analysis: dict | None = None) -> list[str]:
    problems: list[str] = []
    claims = ledger.get("claims") or []
    if not claims:
        problems.append("the ledger has no claims: a script written from it would be unsourced")

    reproductions = {}
    for item in (analysis or {}).get("reproductions", []):
        reproductions[item.get("id")] = item.get("status", "not_attempted")
        # Checked whether or not a claim points at it: an unclaimed record of work
        # that never happened is still a false statement in the artifact.
        problems.extend(check_reproduction(item))

    seen: set[str] = set()
    for claim in claims:
        cid = claim.get("id", "?")
        if cid in seen:
            problems.append(f"{cid}: duplicate claim id")
        seen.add(cid)
        if claim.get("provenance") not in PROVENANCE:
            problems.append(f"{cid}: provenance {claim.get('provenance')!r} is not one of {PROVENANCE}")
        if not str(claim.get("source_locator", "")).strip():
            problems.append(f"{cid}: no source_locator (which section, table, figure or page?)")
        if claim.get("value") in (None, "") and claim.get("provenance") in (
                "established", "authors_claim", "reproduced", "original_experiment"):
            problems.append(f"{cid}: no value, yet it is classed {claim['provenance']!r}")
        wanted = NEEDS_ARTIFACT.get(claim.get("provenance", ""))
        if wanted:
            repro_id = claim.get("reproduction_id")
            if not repro_id:
                problems.append(
                    f"{cid}: classed {claim['provenance']!r} but names no reproduction_id"
                )
            elif repro_id not in reproductions:
                problems.append(
                    f"{cid}: reproduction_id {repro_id!r} is not in the analysis's reproductions"
                )
            elif reproductions[repro_id] not in wanted:
                problems.append(
                    f"{cid}: reproduction {repro_id!r} has status {reproductions[repro_id]!r}, "
                    f"which does not support {claim['provenance']!r}"
                )
    return problems


def traceability(scenes: list[dict], ledger: dict) -> dict:
    """Which claims the script uses, which it invents, and which it never uses."""
    known = {claim["id"] for claim in ledger.get("claims", [])}
    referenced: list[str] = []
    unknown: list[str] = []
    for scene in scenes:
        for cid in scene.get("claim_ids") or []:
            if cid not in known:
                unknown.append(f"{scene.get('id', '?')} references unknown claim {cid!r}")
            if cid not in referenced:
                referenced.append(cid)
    unused = sorted(known - set(referenced))
    return {
        "referenced": sorted(referenced),
        "unknown": unknown,
        "unused": unused,
        "coverage": round(len(referenced) / len(known), 3) if known else 0.0,
    }


def by_provenance(ledger: dict) -> dict[str, int]:
    counts: dict[str, int] = {}
    for claim in ledger.get("claims", []):
        key = claim.get("provenance", "unknown")
        counts[key] = counts.get(key, 0) + 1
    return counts
