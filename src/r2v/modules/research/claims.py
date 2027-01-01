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


# -- numbers ---------------------------------------------------------------
# The fabrication the independent audit built passed every check because nothing
# compared the words in the video to the ledger. This does that for the numbers it
# can read unambiguously: digits. A number spelled out ("twenty three") is not
# parsed yet, which is a known limit of this check rather than a reason to trust
# the sentences that use words instead.
import re  # noqa: E402 - kept next to the check that uses it

NUMBER_RE = re.compile(r"(?<![\w.])(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d+))?")
PERCENT = re.compile(r"\s*(%|percent|per cent)", re.IGNORECASE)


def _canonical(value: str) -> str:
    text = str(value).strip().replace(",", "")
    try:
        number = float(text)
    except ValueError:
        return text.lower()
    return f"{number:.10g}"


def _accepted_values(claim: dict) -> list[float]:
    """The claim's value as numbers, in its own scale and in percent form."""
    out: list[float] = []
    raw = claim.get("value")
    if raw is None:
        return out
    for candidate in (raw, *re.findall(r"-?\d+(?:\.\d+)?", str(raw))):
        try:
            number = float(str(candidate).replace(",", ""))
        except ValueError:
            continue
        out.extend([number, number * 100, number / 100])
    return out


def _matches(spoken: str, claim_values: list[float]) -> bool:
    """A number spoken aloud is rounded: 1.177 has to accept a ledger's 1.1774."""
    try:
        value = float(spoken)
    except ValueError:
        return False
    for accepted in claim_values:
        if abs(value - accepted) <= max(abs(accepted) * 0.005, 1e-9):
            return True
    return False


def _accepted_numbers(claim: dict) -> set[str]:
    """Every form a claim's value may legitimately appear in, including percent."""
    out: set[str] = set()
    raw = claim.get("value")
    if raw is None:
        return out
    for candidate in (raw, *re.findall(r"-?\d+(?:\.\d+)?", str(raw))):
        out.add(_canonical(candidate))
        try:
            number = float(str(candidate).replace(",", ""))
        except ValueError:
            continue
        # A ledger value of 0.5073 is spoken as 50.73%, and the reverse, so both
        # directions are accepted. The point is the number, not its notation.
        out.add(_canonical(str(number * 100)))
        out.add(_canonical(str(number / 100)))
    return out


def spoken_numbers(text: str) -> list[str]:
    """The numbers in a sentence, canonicalised, with the percent form kept apart."""
    found = []
    for match in NUMBER_RE.finditer(str(text or "")):
        literal = match.group(0)
        percent = PERCENT.match(str(text or "")[match.end():])
        found.append({"text": literal + (percent.group(1) if percent else ""),
                      "number": _canonical(literal)})
    return found


def _data_claims(value, key: str = "") -> set[str]:
    """Claim ids a picture declares its numbers come from."""
    found: set[str] = set()
    if isinstance(value, dict):
        declared = value.get("data_claim")
        if isinstance(declared, str) and declared.strip():
            found.add(declared.strip())
        for name, item in value.items():
            found |= _data_claims(item, name)
    elif isinstance(value, list):
        for item in value:
            found |= _data_claims(item, key)
    return found


def _walk_data(value, key: str = ""):
    """Like _walk, but a subtree that declares a data_claim is that claim's data."""
    if isinstance(value, dict):
        if isinstance(value.get("data_claim"), str) and value["data_claim"].strip():
            return
        for name, item in value.items():
            yield from _walk_data(item, name)
    elif isinstance(value, list):
        for item in value:
            yield from _walk_data(item, key)
    elif isinstance(value, (str, int, float)) and key not in LAYOUT_KEYS:
        yield value


def number_binding(scenes: list[dict], ledger: dict, storyboard: list[dict] | None = None) -> dict:
    """Which spoken or visible numbers no cited claim can account for."""
    claims = {claim["id"]: claim for claim in ledger.get("claims", [])}
    on_screen = {}
    declared: dict[str, set[str]] = {}
    for scene in storyboard or []:
        # A storyboard scene keeps ``content`` at the top level; a built scene keeps
        # it under ``visual``. Reading only one of them made the submit gate blind.
        content = (scene.get("visual") or {}).get("content") or scene.get("content") or {}
        # A chart plots a computed series: its sixty numbers are one computation,
        # not sixty assertions. The picture declares which claim produced them, and
        # that claim has to be one the scene actually cites.
        on_screen[scene.get("id")] = " ".join(str(value) for value in _walk_data(content))
        declared[scene.get("id")] = _data_claims(content)
    unbound, checked = [], 0
    for scene in scenes:
        cited = [claims[cid] for cid in scene.get("claim_ids") or [] if cid in claims]
        accepted: set[str] = set()
        accepted_values: list[float] = []
        for claim in cited:
            accepted |= _accepted_numbers(claim)
            accepted_values.extend(_accepted_values(claim))
        cited_ids = {claim["id"] for claim in cited}
        for name in sorted(declared.get(scene.get("id"), set()) - cited_ids):
            unbound.append(f"{scene.get('id', '?')}: the picture says its numbers come from "
                           f"{name!r}, which this scene does not cite")
        text = " ".join([str(scene.get("narration", "")), on_screen.get(scene.get("id"), "")])
        candidates = spoken_numbers(text) + word_numbers(text)
        for found in candidates:
            checked += 1
            if found["number"] not in accepted and not _matches(found["number"], accepted_values):
                unbound.append(f"{scene.get('id', '?')}: {found['text']!r} appears in the "
                               f"{'picture' if found['text'] in on_screen.get(scene.get('id'), '') else 'narration'} "
                               f"but no claim it cites carries that value")
    return {"checked": checked, "unbound": unbound,
            "claims": len(claims), "scenes": len(scenes)}


# Keys whose numbers are layout, not data: a node at x 0.3 is not a claim.
LAYOUT_KEYS = {"x", "y", "x1", "y1", "x2", "y2", "cx", "cy", "r", "width", "height",
               "w", "h", "size", "px", "opacity", "scale", "rotation", "stroke",
               "stroke_width", "font_size", "order", "index", "id", "duration_s"}


def _walk(value, key: str = ""):
    if isinstance(value, dict):
        for name, item in value.items():
            yield from _walk(item, name)
    elif isinstance(value, list):
        for item in value:
            yield from _walk(item, key)
    elif isinstance(value, (str, int, float)) and key not in LAYOUT_KEYS:
        yield value


def bind_script(script: dict, visuals: list[dict], ledger: dict) -> dict:
    """Join narration to picture by scene id, then bind their numbers to claims.

    ``visuals`` may be storyboard scenes (which name their script scene) or built
    scenes (which share the id). Either way the claims cited are the script's.
    """
    script_scenes = script.get("scenes") or []
    by_id = {scene.get("id"): scene for scene in script_scenes}
    joined = []
    for visual in visuals or script_scenes:
        script_id = visual.get("script_scene_id") or visual.get("id")
        source = by_id.get(script_id, {})
        joined.append({"id": script_id,
                       "claim_ids": source.get("claim_ids") or visual.get("claim_ids") or [],
                       "narration": source.get("narration", "")})
    return number_binding(joined, ledger, visuals or [])


# -- numbers written as words ---------------------------------------------
# The demo says "twenty three", not "23", so a digit-only check read zero numbers
# and would not have caught the fabrication that started this. These are the words
# an English sentence uses for a number, and the parser below turns a run of them
# into the number it names.
UNITS = {"zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
         "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
         "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17,
         "eighteen": 18, "nineteen": 19}
TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60,
        "seventy": 70, "eighty": 80, "ninety": 90}
SCALES = {"hundred": 100, "thousand": 1000, "million": 1000000}
CONNECTORS = {"and", "a", "an", "point"}
WORD_TOKEN = re.compile(r"[A-Za-z]+")


def _run_value(tokens: list[str]) -> float | None:
    total = 0
    current = 0
    digits = ""
    decimal = False
    seen = False
    for token in tokens:
        if token == "point":
            decimal = True
            continue
        if decimal:
            if token in UNITS and UNITS[token] < 10:
                digits += str(UNITS[token])
            else:
                return None
            continue
        if token in UNITS:
            current += UNITS[token]
            seen = True
        elif token in TENS:
            current += TENS[token]
            seen = True
        elif token in SCALES:
            scale = SCALES[token]
            if scale == 100:
                current = max(current, 1) * 100
            else:
                total += max(current, 1) * scale
                current = 0
            seen = True
        elif token in CONNECTORS:
            continue
        else:
            return None
    if not seen:
        return None
    value = float(total + current)
    if digits:
        value = float(f"{value:.0f}.{digits}")
    return value


def word_numbers(text: str) -> list[dict]:
    """Number phrases written as words, in the order they appear.

    A lone "one" or "a" is not treated as a number: "subtract from one" and "one of
    them" are English, not arithmetic. A run has to be either more than one word or
    a number other than one to count.
    """
    tokens = WORD_TOKEN.findall(str(text or ""))
    found: list[dict] = []
    run: list[str] = []
    for token in tokens + [""]:
        lowered = token.lower()
        if lowered in UNITS or lowered in TENS or lowered in SCALES or (
                lowered in CONNECTORS and (run or lowered in ("a", "an"))):
            run.append(lowered)
            continue
        if run:
            words = [word for word in run if word not in CONNECTORS] or run
            value = _run_value(run)
            # A small cardinal word is usually grammar: "two of them share a
            # birthday" is not an assertion about the number two. A digit is always
            # read, so "2" and "99%" are checked; the words one to ten are not,
            # which is a stated limit of this check rather than a silent exemption.
            single_weak = len(words) == 1 and (
                words[0] in ("one", "a", "an")
                or (value is not None and float(value).is_integer() and value <= 10))
            if value is not None and not single_weak:
                found.append({"text": " ".join(run), "number": _canonical(str(value))})
            run = []
    return found
