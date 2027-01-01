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
PERCENT = re.compile(r"\s*(%|percent\b|per cent\b)", re.IGNORECASE)


def _canonical(value: str) -> str:
    text = str(value).strip().replace(",", "")
    try:
        number = float(text)
    except ValueError:
        return text.lower()
    return f"{number:.10g}"


# A number on its own is not a claim about a scale. "253 pairs" spoken as "253
# percent" is a hundredfold misreading of what the ledger says, and comparing the bare
# digits cannot see it. Every comparison below is therefore (number, kind), where the
# kind is how the sentence wrote the number - "percent" when a % or the word follows,
# "plain" otherwise - and the claim's unit decides which forms of its own value are
# legitimate.
PERCENT_UNITS = {"percent", "percentage", "%", "per cent"}
PROPORTION_UNITS = {"probability", "fraction", "proportion", "share", "ratio"}


def _unit_kind(unit) -> str:
    """How a claim's unit behaves when its value is spoken."""
    text = str(unit or "").strip().lower()
    if text in PERCENT_UNITS:
        return "percent"
    if text in PROPORTION_UNITS:
        return "proportion"
    return "plain"


def _claim_values(claim: dict) -> list[float]:
    """The claim's own value as numbers, in the claim's own scale."""
    raw = claim.get("value")
    if raw is None:
        return []
    # "1,000" is one number, and so is "1e-5": pick digits out of the text only
    # when the value as a whole is not a number.
    text = re.sub(r"(?<=\d),(?=\d{3})", "", str(raw).strip())
    try:
        return [float(text)]
    except ValueError:
        return [float(found) for found in re.findall(r"-?\d+(?:\.\d+)?", text)]


def _close(spoken: float, literal: str, accepted: float) -> bool:
    """Exact, or an honest rounding of a value that is not a whole number.

    A relative tolerance is not rounding: 0.5% accepted "254 pairs" for 253 and
    "1921" for 1912. A rounded figure has to equal the claim at the precision it was
    spoken with, and needs two significant digits, so that "1" is not 0.5073.
    """
    if abs(spoken - accepted) <= abs(accepted) * 1e-9 + 1e-12:
        return True
    if abs(accepted - round(accepted)) < 1e-9:
        return False
    if len(literal.replace(".", "").lstrip("0")) < 2:
        return False
    decimals = len(literal.partition(".")[2])
    return abs(spoken - accepted) <= 0.5 * 10 ** -decimals + 1e-12


def _claim_accepts(claim: dict, number: float, literal: str, kind: str) -> bool:
    """May this claim's value be spoken as this number, written this way?"""
    unit = _unit_kind(claim.get("unit"))
    for value in _claim_values(claim):
        if unit == "proportion":
            # A proportion is written as a fraction or as a percentage of it.
            forms = {"plain": value, "percent": value * 100}
        elif unit == "percent":
            forms = {"percent": value, "plain": value / 100}
        else:
            # A count, a duration, a multiplier: the plain number and nothing else.
            forms = {"plain": value}
            # With no unit declared, a value strictly between 0 and 1 reads as a
            # fraction, so its percentage is the same number. Nothing else does.
            if not str(claim.get("unit") or "").strip() and 0 < abs(value) < 1:
                forms["percent"] = value * 100
        if kind in forms and _close(number, literal, forms[kind]):
            return True
    return False


def spoken_numbers(text: str) -> list[dict]:
    """The numbers in a sentence, canonicalised, with how each one was written.

    ``kind`` is present only when the number is written as a percentage, so a plain
    number keeps the shape this function has always returned.
    """
    found = []
    for match in NUMBER_RE.finditer(str(text or "")):
        literal = match.group(0)
        percent = PERCENT.match(str(text or "")[match.end():])
        entry = {"text": literal + (percent.group(1) if percent else ""),
                 "literal": literal.replace(",", ""),
                 "number": _canonical(literal)}
        if percent:
            entry["kind"] = "percent"
        found.append(entry)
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


# Inside a picture that declares a data_claim, only the numbers it actually plots
# belong to that claim: the series values and the axis tick labels. A title, an
# eyebrow, a footnote, a line of working or an annotation is a sentence a viewer
# reads, and it is checked like one. Exempting the whole subtree was how "Proven in
# 99% of rooms" passed.
DATA_KEYS = {"values", "labels", "ticks", "tick_labels", "tickvalues", "points"}


def _is_number(value) -> bool:
    try:
        float(str(value).strip().replace(",", "").rstrip("%"))
    except ValueError:
        return False
    return True


def _walk_data(value, key: str = "", declared: bool = False):
    """Like _walk, but the numeric data a picture declares is its claim's, not a claim."""
    if isinstance(value, dict):
        if isinstance(value.get("data_claim"), str) and value["data_claim"].strip():
            declared = True
        for name, item in value.items():
            yield from _walk_data(item, name, declared)
    elif isinstance(value, list):
        for item in value:
            yield from _walk_data(item, key, declared)
    elif isinstance(value, (str, int, float)) and key not in LAYOUT_KEYS:
        if declared and key in DATA_KEYS and _is_number(value):
            return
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
        cited_ids = {claim["id"] for claim in cited}
        for name in sorted(declared.get(scene.get("id"), set()) - cited_ids):
            unbound.append(f"{scene.get('id', '?')}: the picture says its numbers come from "
                           f"{name!r}, which this scene does not cite")
        text = " ".join([str(scene.get("narration", "")), on_screen.get(scene.get("id"), "")])
        candidates = spoken_numbers(text) + word_numbers(text)
        for found in candidates:
            checked += 1
            try:
                number = float(found["number"])
            except ValueError:
                number = None
            if number is None or not any(
                    _claim_accepts(claim, number, found.get("literal", found["number"]),
                                   found.get("kind", "plain"))
                    for claim in cited):
                unbound.append(f"{scene.get('id', '?')}: {found['text']!r} appears in the "
                               f"{'picture' if found['text'] in on_screen.get(scene.get('id'), '') else 'narration'} "
                               f"but no claim it cites carries that value")
    return {"checked": checked, "unbound": unbound,
            "claims": len(claims), "scenes": len(scenes)}


# Keys whose numbers are layout, not data: a node at x 0.3 is not a claim.
LAYOUT_KEYS = {"x", "y", "x1", "y1", "x2", "y2", "cx", "cy", "r", "width", "height",
               "w", "h", "size", "px", "opacity", "scale", "rotation", "stroke",
               "stroke_width", "font_size", "order", "index", "highlight_index", "id",
               "act_spec", "act_narration", "act_file", "act_sha256", "act_spec_sha256",
               "act_narration_sha256",
               "duration_s"}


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


CHECKED_AFTER = {"times", "percent", "fold"}


def word_numbers(text: str) -> list[dict]:
    """Number phrases written as words, in the order they appear.

    A lone "one" or "a" is not treated as a number: "subtract from one" and "one of
    them" are English, not arithmetic. A run has to be either more than one word or
    a number other than one to count.

    A small word is read when the sentence makes it arithmetic rather than grammar:
    "nine times", "eight out of ten", "three-fold". "two of them share a birthday"
    is still left alone. ``kind`` is present only for a percentage.
    """
    tokens = WORD_TOKEN.findall(str(text or ""))
    found: list[dict] = []
    run: list[str] = []
    run_at = -1
    for index, token in enumerate(tokens + [""]):
        lowered = token.lower()
        if lowered in UNITS or lowered in TENS or lowered in SCALES or (
                lowered in CONNECTORS and (run or lowered in ("a", "an"))):
            if not run:
                run_at = index
            run.append(lowered)
            continue
        if run:
            words = [word for word in run if word not in CONNECTORS] or run
            value = _run_value(run)
            after = [word.lower() for word in tokens[index:index + 2]]
            before = [word.lower() for word in tokens[max(0, run_at - 2):run_at]]
            percent = after[:1] == ["percent"] or after == ["per", "cent"]
            arithmetic = percent or (bool(after) and after[0] in CHECKED_AFTER) or (
                after == ["out", "of"]) or before == ["out", "of"]
            # A small cardinal word is usually grammar: "two of them share a
            # birthday" is not an assertion about the number two. A digit is always
            # read, so "2" and "99%" are checked; the words one to ten are read only
            # when the sentence multiplies, divides or compares with them.
            single_weak = len(words) == 1 and (
                words[0] in ("one", "a", "an")
                or (value is not None and float(value).is_integer() and value <= 10))
            if value is not None and not (single_weak and not arithmetic):
                entry = {"text": " ".join(run), "number": _canonical(str(value))}
                if percent:
                    entry["kind"] = "percent"
                found.append(entry)
            run = []
    return found
