"""Curriculum intelligence.

A curriculum is a directed graph of concepts. An episode may introduce a concept
only when every prerequisite has been introduced by an earlier, finished episode.
That single rule is what turns a pile of videos into a course, and it is checked
rather than assumed.

The graph is data (one JSON artifact per channel), so a channel can keep its own
curriculum outside this repository and two channels never share one.
"""
from __future__ import annotations


def validate(graph: dict) -> list[str]:
    problems: list[str] = []
    concepts = graph.get("concepts") or {}
    for name, node in concepts.items():
        for prereq in node.get("prereq", []):
            if prereq not in concepts:
                problems.append(f"{name}: prerequisite {prereq!r} is not a concept in this graph")
            if prereq == name:
                problems.append(f"{name}: depends on itself")
    cycle = check_cycle(concepts)
    if cycle:
        problems.append("dependency cycle: " + " -> ".join(cycle))
    for episode in graph.get("episodes") or []:
        for name in episode.get("concepts_introduced", []):
            if name not in concepts:
                problems.append(
                    f"episode {episode.get('episode')}: introduces {name!r}, which is not in the graph"
                )
    return problems


def check_cycle(concepts: dict) -> list[str] | None:
    WHITE, GREY, BLACK = 0, 1, 2
    colour = {name: WHITE for name in concepts}
    stack: list[str] = []

    def visit(node: str) -> list[str] | None:
        colour[node] = GREY
        stack.append(node)
        for prereq in concepts.get(node, {}).get("prereq", []):
            if prereq not in concepts:
                continue
            if colour[prereq] == GREY:
                start = stack.index(prereq)
                return stack[start:] + [prereq]
            if colour[prereq] == WHITE:
                found = visit(prereq)
                if found:
                    return found
        stack.pop()
        colour[node] = BLACK
        return None

    for name in concepts:
        if colour[name] == WHITE:
            found = visit(name)
            if found:
                return found
    return None


def prereq_closure(concepts: dict, names: list[str]) -> list[str]:
    """Every concept needed to understand ``names``, in a teachable order."""
    seen: set[str] = set()
    order: list[str] = []

    def visit(name: str) -> None:
        if name in seen:
            return
        seen.add(name)
        for prereq in concepts.get(name, {}).get("prereq", []):
            visit(prereq)
        order.append(name)

    for name in names:
        visit(name)
    return order


def unknown_concepts(concepts: dict, names: list[str]) -> list[str]:
    return [name for name in names if name not in concepts]


def _introduced(graph: dict) -> dict[str, str]:
    """concept -> episode, for episodes that are finished."""
    out: dict[str, str] = {}
    for episode in graph.get("episodes") or []:
        if episode.get("status", "planned") in ("produced", "published"):
            for name in episode.get("concepts_introduced", []):
                out[name] = episode["episode"]
    return out


def place(graph: dict, paper_id: str, concepts_introduced: list[str],
          episode: str | None = None) -> dict:
    """Decide whether these concepts may be taught now, and what must come first.

    ``blocked`` lists concepts whose prerequisites are not yet taught anywhere.
    A placement with an empty ``blocked`` list is the only one that may be
    produced; anything else is a note for a future episode.
    """
    concepts = graph.get("concepts") or {}
    introduced = _introduced(graph)
    problems = unknown_concepts(concepts, concepts_introduced)
    blocked: list[str] = []
    met_by: dict[str, str] = {}
    for name in concepts_introduced:
        if name in problems:
            continue
        for prereq in concepts[name].get("prereq", []):
            if prereq in concepts_introduced:
                continue  # taught in the same episode, earlier in its own arc
            if prereq in introduced:
                met_by[prereq] = introduced[prereq]
            else:
                blocked.append(f"{name} needs {prereq}")

    depths = [len(prereq_closure(concepts, [n])) for n in concepts_introduced if n in concepts]
    difficulty = max((concepts[n].get("difficulty", 1) for n in concepts_introduced
                      if n in concepts), default=None)
    return {
        "paper_id": paper_id,
        "episode": episode,
        "season": (concepts.get(concepts_introduced[0], {}).get("season")
                   if concepts_introduced else None),
        "concepts_introduced": concepts_introduced,
        "prerequisites_met_by": met_by,
        "blocked": blocked,
        "difficulty": difficulty,
        "notes": (f"needs {max(depths)} concepts in total" if depths else ""),
    }


def next_ready(graph: dict) -> list[tuple[int, str, list[str]]]:
    """Concepts whose prerequisites are all taught, in season order."""
    concepts = graph.get("concepts") or {}
    introduced = _introduced(graph)
    ready = []
    for name, node in concepts.items():
        if name in introduced:
            continue
        if all(p in introduced for p in node.get("prereq", [])):
            ready.append((int(node.get("season", 1)), name, list(node.get("prereq", []))))
    return sorted(ready)


def coverage(graph: dict) -> dict:
    concepts = graph.get("concepts") or {}
    introduced = _introduced(graph)
    by_season: dict[int, dict[str, int]] = {}
    for name, node in concepts.items():
        season = int(node.get("season", 1))
        bucket = by_season.setdefault(season, {"taught": 0, "total": 0})
        bucket["total"] += 1
        bucket["taught"] += 1 if name in introduced else 0
    return {
        "concepts_total": len(concepts),
        "concepts_taught": len(introduced),
        "by_season": {season: by_season[season] for season in sorted(by_season)},
    }
