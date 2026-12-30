"""The scoring rubric: arithmetic here, judgement written down by a person or an agent.

The script deliberately refuses to invent scores. Every axis must arrive with a
``why``, because a number with no reason cannot be audited later, and the whole
point of the ledger is that a claim about "a good episode" can be checked.

A hard rejection overrides the total: a well-scoring paper that cannot be shown
without misrepresenting it is still rejected.
"""
from __future__ import annotations

AXES = [
    "scientific_significance",
    "educational_value",
    "originality",
    "mathematical_depth",
    "visual_explanation_potential",
    "accessibility",
    "prerequisite_load",
    "curriculum_relevance",
    "storytelling_potential",
    "material_availability",
]

AXIS_HELP = {
    "scientific_significance": "Does it matter to the field, and can that be said without hype?",
    "educational_value": "Does understanding it teach something that transfers?",
    "originality": "Is it a new idea, or a new presentation of an old one?",
    "mathematical_depth": "How much real structure is there to explain?",
    "visual_explanation_potential": "Can a scene make it clearer than a paragraph would?",
    "accessibility": "Can a motivated newcomer follow it with the stated prerequisites?",
    "prerequisite_load": "How much must the viewer already know? (5 = almost nothing)",
    "curriculum_relevance": "Does it fit the channel's existing journey?",
    "storytelling_potential": "Is there a question, a turn, and a payoff?",
    "material_availability": "Are the paper, figures and code available and reusable?",
}

DEFAULT_WEIGHTS = {
    "scientific_significance": 1.2,
    "educational_value": 1.6,
    "originality": 1.0,
    "mathematical_depth": 1.0,
    "visual_explanation_potential": 1.6,
    "accessibility": 1.4,
    "prerequisite_load": 0.8,
    "curriculum_relevance": 1.4,
    "storytelling_potential": 1.3,
    "material_availability": 0.6,
}

REJECTION_REASONS = [
    "too narrow to sustain an episode",
    "claims unsupported by its own evidence",
    "cannot be shown without misrepresenting it",
    "no accessible full text",
    "misleading framing in the paper itself",
    "licence does not permit reuse of the needed figures",
]

ACCEPT_THRESHOLD = 62.0


def evaluate(
    scored: dict[str, dict],
    weights: dict[str, float] | None = None,
    threshold: float = ACCEPT_THRESHOLD,
) -> dict:
    """Score candidates.

    ``scored`` maps paper id to ``{"title": str, "scores": {axis: {"score": int,
    "why": str}}, "rejections": [reason], "summary": str}``.
    """
    weights = weights or DEFAULT_WEIGHTS
    missing_weights = [a for a in AXES if a not in weights]
    if missing_weights:
        raise ValueError(f"weights are missing axes: {missing_weights}")

    ranked = []
    for paper_id, entry in scored.items():
        problems = validate_scores(entry.get("scores") or {})
        if problems:
            raise ValueError(f"{paper_id}: " + "; ".join(problems))
        rejections = list(entry.get("rejections") or [])
        bad = [r for r in rejections if r not in REJECTION_REASONS]
        if bad:
            raise ValueError(
                f"{paper_id}: unknown rejection reason(s) {bad}. "
                f"Allowed reasons are fixed so they stay comparable: {REJECTION_REASONS}"
            )
        total = sum(entry["scores"][axis]["score"] * weights[axis] for axis in AXES)
        ceiling = 5 * sum(weights.values())
        percent = round(100.0 * total / ceiling, 2)
        verdict = "reject" if rejections else ("accept" if percent >= threshold else "hold")
        ranked.append({
            "paper_id": paper_id,
            "title": entry.get("title", ""),
            "scores": {axis: {"score": entry["scores"][axis]["score"],
                              "why": entry["scores"][axis]["why"]} for axis in AXES},
            "total": round(total, 3),
            "percent": percent,
            "verdict": verdict,
            "rejections": rejections,
            "summary": entry.get("summary", ""),
        })

    ranked.sort(key=lambda item: (item["verdict"] != "accept", -item["percent"], item["paper_id"]))
    winner = next((item["paper_id"] for item in ranked if item["verdict"] == "accept"), None)
    return {"axes": AXES, "weights": weights, "ranked": ranked, "winner": winner}


def validate_scores(scores: dict) -> list[str]:
    problems = []
    for axis in AXES:
        if axis not in scores:
            problems.append(f"missing axis {axis}")
            continue
        entry = scores[axis]
        if not isinstance(entry, dict):
            problems.append(f"{axis} must be an object with score and why")
            continue
        value = entry.get("score")
        if not isinstance(value, int) or isinstance(value, bool) or not 0 <= value <= 5:
            problems.append(f"{axis}.score must be an integer 0..5, got {value!r}")
        if not str(entry.get("why", "")).strip():
            problems.append(f"{axis} has no written justification")
    extra = [key for key in scores if key not in AXES]
    if extra:
        problems.append(f"unknown axes {extra}; the axis list is fixed so scores stay comparable")
    return problems


def explain(evaluation: dict, paper_id: str) -> str:
    """One readable paragraph: why this paper, in the rubric's own terms."""
    entry = next((r for r in evaluation["ranked"] if r["paper_id"] == paper_id), None)
    if entry is None:
        return f"{paper_id} is not in this evaluation"
    strong = sorted(entry["scores"].items(), key=lambda kv: -kv[1]["score"])[:2]
    weak = sorted(entry["scores"].items(), key=lambda kv: kv[1]["score"])[:1]
    lines = [f"{entry['title'] or paper_id}: {entry['percent']}% ({entry['verdict']})"]
    for axis, detail in strong:
        lines.append(f"  strong on {axis} ({detail['score']}/5): {detail['why']}")
    for axis, detail in weak:
        lines.append(f"  weak on {axis} ({detail['score']}/5): {detail['why']}")
    for reason in entry["rejections"]:
        lines.append(f"  rejected: {reason}")
    return "\n".join(lines)
