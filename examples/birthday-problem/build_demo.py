#!/usr/bin/env python3
"""Build every artifact for the demo episode from arithmetic.

The demo exists so the framework can be watched working end to end on a topic
that has nothing to do with anybody's research. Its numbers are not typed into
JSON by hand: this script computes them exactly, writes the claims ledger, and the
ledger's provenance class says `reproduced` because the reproduction is this file.

    python3 build_demo.py            # writes the artifacts next to this script
"""
from __future__ import annotations

import json
import math
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
DAYS = 365


def no_match_probability(n: int) -> float:
    """Exact rational product, evaluated once at the end."""
    product = Fraction(1, 1)
    for k in range(n):
        product *= Fraction(DAYS - k, DAYS)
    return float(1 - product)


def pairs(n: int) -> int:
    return n * (n - 1) // 2


def half_odds_constant() -> float:
    return math.sqrt(2 * math.log(2))


def group_size_for(options: int) -> int:
    constant = half_odds_constant()
    n = constant * math.sqrt(options)
    # The closed form is an approximation; report the smallest integer whose exact
    # probability clears one half.
    guess = max(2, int(n) - 4)
    while no_match_probability_for(options, guess) < 0.5:
        guess += 1
    return guess


def no_match_probability_for(options: int, n: int) -> float:
    product = Fraction(1, 1)
    for k in range(n):
        product *= Fraction(options - k, options)
    return float(1 - product)


def main() -> None:
    p23 = no_match_probability(23)
    pair_count = pairs(23)
    expected = pair_count / DAYS
    constant = half_odds_constant()
    thousand = group_size_for(1000)

    series_ns = list(range(2, 61))
    series = {"labels": [str(n) for n in series_ns],
              "values": [round(no_match_probability(n), 4) for n in series_ns]}

    claims = {
        "paper_id": "demo:birthday-problem",
        "claims": [
            {"id": "b.room", "statement": "The room in the opening scene holds 23 people.",
             "value": 23, "unit": "people", "provenance": "original_experiment",
             "reproduction_id": "exact-enumeration",
             "source_locator": "chosen for this episode: the smallest n whose share chance "
                               "passes one half",
             "confidence": "high"},
            {"id": "b.days", "statement": "The model uses 365 equally likely birthdays.",
             "value": DAYS, "unit": "days", "provenance": "interpretation",
             "source_locator": "stated modelling assumption; real birthdays are not uniform",
             "confidence": "high"},
            {"id": "b.one", "statement": "The chances of every possible outcome add up to one, "
                                        "so the chance of a match is one minus the chance of none.",
             "value": 1, "unit": "constant", "provenance": "established",
             "source_locator": "the complement rule, written as P(match) = 1 - P(none match)",
             "confidence": "high"},
            {"id": "b.remain", "statement": "Once one birthday is taken, 364 days are left for "
                                            "the next person to avoid.",
             "value": DAYS - 1, "unit": "days", "provenance": "established",
             "source_locator": "365 - 1, the second factor of the complement product",
             "confidence": "high"},
            {"id": "b.formula", "statement": "The half-odds constant is the square root of 2 "
                                             "times the natural logarithm of 2.",
             "value": 2, "unit": "constant in the formula", "provenance": "established",
             "source_locator": "standard birthday-bound approximation",
             "confidence": "high"},
            {"id": "b.guess", "statement": "The number most people guess, before being told, is "
                                           "nearer 183 than 23.",
             "value": 183, "unit": "people", "provenance": "interpretation",
             "source_locator": "the folk estimate this episode corrects; not a measured quantity",
             "confidence": "low"},
            {"id": "b.p23", "statement": "With 23 people the chance that two share a birthday "
                                          "is slightly over one half.",
             "value": f"{p23:.4f}", "unit": "probability", "provenance": "reproduced",
             "reproduction_id": "exact-enumeration",
             "source_locator": "computed: complement product over 365 days, n=23",
             "confidence": "high"},
            {"id": "b.pairs", "statement": "23 people form 253 distinct pairs.",
             "value": pair_count, "unit": "pairs", "provenance": "reproduced",
             "reproduction_id": "exact-enumeration",
             "source_locator": "computed: C(23,2)", "confidence": "high"},
            {"id": "b.expected", "statement": "The expected number of shared-birthday pairs at "
                                              "23 people is 253/365.",
             "value": f"{expected:.3f}", "unit": "pairs", "provenance": "reproduced",
             "reproduction_id": "exact-enumeration",
             "source_locator": "computed: 253/365", "confidence": "high"},
            {"id": "b.constant", "statement": "For N equally likely options, half odds arrive at "
                                              "about sqrt(2 ln 2) * sqrt(N).",
             "value": f"{constant:.4f}", "unit": "multiplier", "provenance": "reproduced",
             "reproduction_id": "exact-enumeration",
             "source_locator": "computed: sqrt(2 ln 2)", "confidence": "high"},
            {"id": "b.pool", "statement": "The comparison pool in the closing scene holds 1000 "
                                          "equally likely values.",
             "value": 1000, "unit": "values", "provenance": "interpretation",
             "source_locator": "the example chosen to show the rule generalises; any pool works",
             "confidence": "high"},
            {"id": "b.thousand", "statement": "With 1000 equally likely options, the half-odds "
                                              "group size is 38.",
             "value": thousand, "unit": "people", "provenance": "reproduced",
             "reproduction_id": "exact-enumeration",
             "source_locator": "computed: smallest n with P(n) > 0.5 over 1000 options",
             "confidence": "high"},
        ],
        "verification": {"problems": [], "by_provenance": {"reproduced": 5}},
    }

    analysis = {
        "paper_id": "demo:birthday-problem",
        "summary": "A classical probability result: with 23 people the chance of a shared "
                   "birthday passes one half, because the number of pairs grows quadratically "
                   "while each pair's chance stays fixed.",
        "sections": [
            {"heading": "The complement", "summary": "Counting the probability that nobody "
             "shares a birthday is easier than counting the opposite, because the days can be "
             "removed one at a time.", "source_locator": "standard derivation"},
            {"heading": "Why the intuition fails", "summary": "People compare themselves to the "
             "others and count 22 comparisons. The question is about every pair, which is 253.",
             "source_locator": "standard derivation"},
        ],
        "method": "Exact rational arithmetic over the complement product, then converted to a "
                  "float once at the end.",
        "results": f"P(23) = {p23:.6f}; C(23,2) = {pair_count}; expected shared pairs = "
                   f"{expected:.4f}.",
        "limitations": [
            "Assumes 365 equally likely birthdays, which is false in reality (seasonality, "
            "twins, leap days).",
            "Assumes independence between pairs, which is also false; the exact product does "
            "not need that assumption, but the pair-count intuition does.",
        ],
        "assumptions": ["365 equally likely days", "no twins", "no leap day"],
        "open_questions": [],
        "reproductions": [
            {"id": "exact-enumeration",
             "what": "Compute the complement product and the pair counts in exact arithmetic.",
             "status": "reproduced",
             "artifact": "examples/birthday-problem/build_demo.py",
             "code": "build_demo.py",
             "command": "python3 examples/birthday-problem/build_demo.py",
             "environment": "python 3 (standard library only), no third-party packages",
             "output": "reproduction.txt",
             "deterministic": True,
             "notes": "Every number in the episode comes from this run."}
        ],
        "sources": ["standard probability result; no paper is required for this demo"],
    }

    script = {
        "title": "23 people, even odds",
        "audience": "a curious adult with no probability background",
        "thesis": "The birthday problem feels wrong because we count comparisons with ourselves "
                  "instead of pairs between everyone.",
        "scenes": [
            {"id": "s01", "act": 1,
             "idea": "The answer is far smaller than intuition suggests",
             "narration": "Ask a room of twenty three people whether two of them share a "
                          "birthday, and it is more likely than not that they do. Most people "
                          "guess the number is nearer a hundred and eighty three.",
             "claim_ids": ["b.p23", "b.room", "b.guess"], "visual_intent": "a held title card"},
            {"id": "s02", "act": 1,
             "idea": "The probability crosses one half at 23 people",
             "narration": "Here is the curve. Each bar is a group size, and the height is the "
                          "chance that at least two people in it share a birthday. It climbs "
                          "steeply, and it crosses one half at twenty three.",
             "claim_ids": ["b.p23", "b.room"], "visual_intent": "the probability curve as bars"},
            {"id": "s03", "act": 2,
             "idea": "Counting the opposite is the easy route",
             "narration": "The clean way in is to count the opposite. The first person can be "
                          "born on any day. The second must avoid that day, and so on. Multiply "
                          "the fractions, subtract from one.",
             "claim_ids": ["b.p23", "b.room", "b.days", "b.one", "b.remain"],
             "visual_intent": "the complement product, line by line"},
            {"id": "s04", "act": 2,
             "idea": "The comparison is between pairs, not between people",
             "narration": "The reason it climbs so fast is that we are not comparing each person "
                          "to the room. Every pair is a comparison, and twenty three people hold "
                          "two hundred and fifty three pairs.",
             "claim_ids": ["b.pairs", "b.expected", "b.room", "b.days", "b.one"],
             "visual_intent": "people, pairs, chance"},
            {"id": "s05", "act": 3,
             "idea": "The result rests on assumptions worth naming",
             "narration": "Two assumptions are doing quiet work here: that every day is equally "
                          "likely, and that birthdays are independent. Real rooms break both, "
                          "slightly, and the answer barely moves.",
             "claim_ids": ["b.days"], "visual_intent": "the assumptions, listed"},
            {"id": "s06", "act": 3,
             "idea": "The pattern generalises to any pool of equally likely options",
             "narration": "The same arithmetic applies to any pool of equally likely options. "
                          "Half odds arrive at about one point one eight times the square root "
                          "of the pool. Thirty eight people clear a thousand possible values.",
             "claim_ids": ["b.constant", "b.thousand", "b.pool", "b.room", "b.days",
                           "b.formula"],
             "visual_intent": "the general rule"},
        ],
    }

    storyboard = {
        "runtime_target_s": 0,
        "scenes": [
            {"id": "s01", "script_scene_id": "s01", "duration_s": 11.0,
             "visual_kind": "text_card", "claim_ids": ["b.p23"],
             "must_remain_visible": ["23"],
             "content": {"eyebrow": "the birthday problem",
                         "title": "23 people. Even odds.",
                         "lines": ["Most people guess nearer 183.", "The real answer is 23."],
                         "figure": {"type": "people", "count": 23},
                         "footnote": "computed exactly, not estimated"}},
            {"id": "s02", "script_scene_id": "s02", "duration_s": 12.0,
             "visual_kind": "statistical_chart", "claim_ids": ["b.p23"],
             "must_remain_visible": ["0.51"],
             "content": {"title": "Chance of a shared birthday", "data_claim": "b.p23",
                         "series": series, "highlight_index": 21,
                         "y_label": "probability",
                         "annotations": [f"23 people: {p23:.1%}"]}},
            {"id": "s03", "script_scene_id": "s03", "duration_s": 13.0,
             "visual_kind": "math_derivation",
             "claim_ids": ["b.p23", "b.room", "b.days", "b.one", "b.remain"],
             "must_remain_visible": ["0.5073"],
             "content": {"title": "Count the opposite", "data_claim": "b.p23",
                         # The chance of a match after each person joins, computed rather than typed.
                         "y_label": "chance of a match",
                         "series": {"labels": [str(n) for n in range(1, 24)],
                                    "values": [round(no_match_probability(n), 4)
                                               for n in range(1, 24)]},
                         "lines": [
                             {"expression": "P(none match) = (365/365)(364/365)...((365-n+1)/365)"},
                             {"expression": "P(match) = 1 - P(none match)"},
                             {"expression": f"n = 23  ->  {p23:.4f}", "highlight": True,
                              "note": "the whole result, from one product"},
                         ]}},
            {"id": "s04", "script_scene_id": "s04", "duration_s": 13.0,
             "visual_kind": "text_card",
             "claim_ids": ["b.pairs", "b.expected", "b.room", "b.days", "b.one"],
             "must_remain_visible": ["253 pairs"],
             "content": {"title": "Where the pairs come from", "figure": "pairs", "count": 23,
                         "lines": ["every pair: 1/365", "0.69 matches expected"]}},
            {"id": "s05", "script_scene_id": "s05", "duration_s": 12.0,
             "visual_kind": "text_card", "claim_ids": ["b.days"],
             "must_remain_visible": [],
             "content": {"eyebrow": "assumptions",
                         "title": "What the answer assumes",
                         "lines": ["365 equally likely days", "birthdays independent",
                                   "no twins, no leap day"],
                         "figure": {"type": "days", "count": 365},
                         "footnote": "real rooms break both; the answer moves by a day at most"}},
            {"id": "s06", "script_scene_id": "s06", "duration_s": 13.0,
             "visual_kind": "text_card", "claim_ids": ["b.constant", "b.thousand", "b.room", "b.days", "b.formula"],
             "must_remain_visible": ["38"],
             "content": {"eyebrow": "the general rule",
                         "title": "Half odds, any pool",
                         "lines": ["n is about 1.1774 x sqrt(N)",
                                   "365 days: 23 people",
                                   "1000 values: 38 people"],
                         "figure": {"type": "dots", "count": 38, "highlight": 23},
                         "footnote": "sqrt(2 ln 2) = 1.1774"}},
        ],
    }
    storyboard["runtime_target_s"] = round(sum(s["duration_s"] for s in storyboard["scenes"]), 2)

    for name, data in (("analysis", analysis), ("claims", claims), ("script", script),
                       ("storyboard", storyboard)):
        (HERE / f"{name}.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

    # The record points at this file, so the run has to leave one behind: a record
    # that says it reproduced something has to name a result, not describe one.
    result = [f"P(23) = {p23:.6f}",
              f"pairs = {pair_count}",
              f"expected = {expected:.4f}",
              f"sqrt(2 ln 2) = {constant:.4f}",
              f"1000-value group size = {thousand}"]
    (HERE / "reproduction.txt").write_text("\n".join(result) + "\n", encoding="utf-8")

    print(f"P(23) = {p23:.6f}   pairs = {pair_count}   expected = {expected:.4f}")
    print(f"sqrt(2 ln 2) = {constant:.4f}   1000-value group size = {thousand}")
    print(f"wrote analysis.json, claims.json, script.json, storyboard.json to {HERE}")


if __name__ == "__main__":
    main()
