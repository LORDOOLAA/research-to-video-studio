"""A scene as a declaration: collections, bindings, derived forms.

The point of this module is arithmetic. Almost all of a hand-written act is
arithmetic over collections - column heights, cell coordinates, stagger times, which
cell belongs to which column - and arithmetic typed per scene is arithmetic typed
wrong. Here it is written once, in the spec, as a name.

Three ideas, and nothing else:

* **A collection** is a list of contexts: ``{"repeat": {"count": 14}, "as": "col"}``
  or ``{"over": "heights", "as": "col"}``. An object template with ``in: cells`` is
  expanded once per context.
* **A binding** is a string expression evaluated in a namespace of numbers, data and
  other bindings: ``"grid.x + col * (grid.cell + grid.gap)"``. The evaluator accepts
  arithmetic and a handful of pure functions, and refuses everything else - there are
  no statements, no control flow and no imports, so a spec cannot carry code.
* **A derived form** is a named list computed from a collection or the data:
  ``boundary`` (the top of each column), ``running_total``, ``prefix``. These are the
  shapes that would otherwise be a loop in a builder.

Timing is not declared. The spec carries the narration artifact and a policy - lead,
dwell, frames per second, fade - and the clock is derived from the measured read, so
re-recording the voice re-times the act.
"""
from __future__ import annotations

import ast
import hashlib
import math
import operator
from pathlib import Path

SPEC_VERSION = 2


_NUMERIC_FIELDS = {"x", "y", "w", "h", "r", "x1", "y1", "x2", "y2", "size", "rx",
                   "width", "opacity", "from_at", "to_at", "born", "dies", "from_r",
                   "to_r", "from_width", "to_width"}


class SpecError(RuntimeError):
    """A spec that cannot be expanded, with the field that is wrong."""


_BINOPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
           ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv,
           ast.Mod: operator.mod, ast.Pow: operator.pow}
_CMPOPS = {ast.Lt: operator.lt, ast.LtE: operator.le, ast.Gt: operator.gt,
           ast.GtE: operator.ge, ast.Eq: operator.eq, ast.NotEq: operator.ne}
_FUNCS = {"round": round, "min": min, "max": max, "abs": abs, "len": len,
          "int": int, "float": float, "str": str}


def evaluate(expression: str, names: dict):
    """Evaluate a binding. Arithmetic, comparisons and pure functions only."""
    try:
        tree = ast.parse(str(expression), mode="eval")
    except SyntaxError as error:
        raise SpecError(f"{expression!r} is not an expression: {error.msg}") from None

    def walk(node):
        if isinstance(node, ast.Expression):
            return walk(node.body)
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.Name):
            if node.id not in names:
                raise SpecError(f"{expression!r} names {node.id!r}, which is not defined")
            return names[node.id]
        if isinstance(node, ast.BinOp) and type(node.op) in _BINOPS:
            return _BINOPS[type(node.op)](walk(node.left), walk(node.right))
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
            value = walk(node.operand)
            return -value if isinstance(node.op, ast.USub) else value
        if isinstance(node, ast.BoolOp):
            values = [walk(value) for value in node.values]
            return all(values) if isinstance(node.op, ast.And) else any(values)
        if isinstance(node, ast.Compare):
            left = walk(node.left)
            for op, comparator in zip(node.ops, node.comparators):
                right = walk(comparator)
                if type(op) not in _CMPOPS or not _CMPOPS[type(op)](left, right):
                    return False
                left = right
            return True
        if isinstance(node, ast.IfExp):
            return walk(node.body) if walk(node.test) else walk(node.orelse)
        if isinstance(node, ast.Subscript):
            container, index = walk(node.value), walk(node.slice)
            try:
                return container[index]
            except (IndexError, KeyError, TypeError):
                raise SpecError(f"{expression!r} asks for {index!r} of {container!r}, which has "
                                f"no such element") from None
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            name = node.func.id
            args = [walk(arg) for arg in node.args]
            if node.keywords:
                raise SpecError(f"{expression!r} passes keyword arguments, which a spec may not")
            if name in _FUNCS:
                return _FUNCS[name](*args)
            # The builder may supply a few named functions of its own - cue and word -
            # and they are the only other callables an expression can reach.
            supplied = names.get(name)
            if callable(supplied):
                return supplied(*args)
            raise SpecError(f"{expression!r} calls {name!r}, which is not allowed")
        if isinstance(node, ast.Attribute):
            # Dotted access is for the spec's own tables (``palette.ink``, ``grid.x``)
            # and nothing else. ``getattr`` here reached Python's internals.
            value = walk(node.value)
            if isinstance(value, dict) and not node.attr.startswith("_") and node.attr in value:
                return value[node.attr]
            raise SpecError(f"{expression!r} reads .{node.attr}, which is not a key of a "
                            f"declared table")
        raise SpecError(f"{expression!r} uses {type(node).__name__}, which a spec may not")

    return walk(tree)


def is_binding(value: str, names: dict) -> bool:
    """A string is a binding only if it parses and mentions a name we know.

    Without this, every literal string in a spec - "screen", "600", "cells lit" -
    would be evaluated as an expression, and a spec would need quoting rules that a
    non-programmer should never have to learn.
    """
    try:
        tree = ast.parse(str(value), mode="eval")
    except SyntaxError:
        return False
    return any(isinstance(node, ast.Name) and node.id in names for node in ast.walk(tree))


CROSSING_KEYS = ("crossing", "threshold", "direction", "field")
CROSSING_FIELDS = ("x", "y", "index")
CROSSING_DIRECTIONS = ("above", "below")


def crossing_of(points: list, threshold: float, direction: str) -> dict | None:
    """The first place a series passes a threshold: its index, and the point it passes at.

    The index is the first sample past the threshold - "four thousand five hundred steps" -
    and x and y are where the segment actually crosses, so a mark sits on the curve rather
    than on the sample after it.
    """
    values = [point[1] for point in points]
    for index in range(1, len(points)):
        before, after = values[index - 1], values[index]
        crossed = (before <= threshold < after) if direction == "above" \
            else (before >= threshold > after)
        if not crossed:
            continue
        span = after - before
        share = 0.0 if span == 0 else (threshold - before) / span
        return {"index": index,
                "x": points[index - 1][0] + (points[index][0] - points[index - 1][0]) * share,
                "y": points[index - 1][1] + (points[index][1] - points[index - 1][1]) * share}
    return None


def _resolve_crossings(objects: list) -> dict:
    """Turn every crossing declaration into a number, once the series exist.

    A series that never crosses refuses and names the value it did reach, because the
    alternative - marking the end of the curve as if it were a crossing - is a frame that
    says something the data does not.
    """
    series = {obj["id"]: obj for obj in objects if obj.get("points")}
    found: dict = {}
    for obj in objects:
        for key, declared in list(obj.items()):
            if not isinstance(declared, dict) or "crossing" not in declared:
                continue
            name = declared["crossing"]
            if name not in series:
                raise SpecError(f"{obj['id']}.{key}: {name!r} is not a series in this act. A "
                                f"crossing is measured on a polyline.")
            if "points" in (series[name].get("keys") or {}):
                raise SpecError(f"{obj['id']}.{key}: {name!r} moves, and a crossing of a series "
                                f"that moves has no spelling yet. This refuses rather than "
                                f"marking where the shape started.")
            points = series[name].get("points") or []
            if len(points) < 2:
                raise SpecError(f"{obj['id']}.{key}: {name!r} has fewer than two points, so it "
                                f"has no crossing.")
            threshold = declared.get("threshold")
            if isinstance(threshold, bool) or not isinstance(threshold, (int, float)):
                raise SpecError(f"{obj['id']}.{key}: the threshold {threshold!r} is not a "
                                f"number. It is the value the series has to pass.")
            direction = declared.get("direction", "above")
            if direction not in CROSSING_DIRECTIONS:
                raise SpecError(f"{obj['id']}.{key}: direction {direction!r} is not a "
                                f"direction. It is: {', '.join(CROSSING_DIRECTIONS)}")
            field = declared.get("field", "x")
            if field not in CROSSING_FIELDS:
                raise SpecError(f"{obj['id']}.{key}: field {field!r} is not part of a crossing. "
                                f"A crossing gives: {', '.join(CROSSING_FIELDS)}")
            crossing = crossing_of(points, float(threshold), direction)
            if crossing is None:
                reached = max(point[1] for point in points) if direction == "above" \
                    else min(point[1] for point in points)
                raise SpecError(
                    f"{obj['id']}.{key}: {name!r} never passes {threshold} going {direction}. "
                    f"The furthest it reached was {reached}. A mark at the end of the curve "
                    f"would say it crossed when it did not.")
            found.setdefault(name, crossing)
            obj[key] = crossing[field]
    return found


RAMP_KEYS = ("ramp", "of", "domain", "direction", "outside")
RAMP_DIRECTIONS = ("ascending", "descending")
RAMP_OUTSIDE = ("refuse", "clamp")
_HEX = __import__("re").compile(r"#[0-9A-Fa-f]{6}$")


def _rgb(colour) -> tuple | None:
    if not isinstance(colour, str) or not _HEX.match(colour):
        return None
    return tuple(int(colour[index:index + 2], 16) for index in (1, 3, 5))


def ramp_colour(stops: list, fraction: float) -> str:
    """A datum through a ramp: linear between adjacent stops, evenly spaced.

    A cell's colour is "this number, through this scale" rather than a hex code written
    per cell. The ends of the ramp are the ends of the domain, and nothing beyond them.
    """
    position = min(1.0, max(0.0, float(fraction))) * (len(stops) - 1)
    index = min(int(position), len(stops) - 2)
    local = position - index
    low, high = _rgb(stops[index]), _rgb(stops[index + 1])
    return "#" + "".join(f"{round(low[channel] + (high[channel] - low[channel]) * local):02X}"
                         for channel in range(3))


def check_ramps(spec: dict) -> list[str]:
    """A ramp is declared once and named where it is used, and its domain has to be one.

    C01 is 9,409 cells coloured by the magnitude of a weight. A hex per cell would be a
    generated file nobody can read; a ramp is a spec a person can check. The failures that
    would otherwise paint something plausible are refused here: a ramp that is not
    declared, a domain that is empty or inverted, a direction or an outside rule that is
    not one of the declared ones.
    """
    problems: list[str] = []
    ramps = spec.get("ramps") or {}
    if not isinstance(ramps, dict):
        return [f"ramps: {ramps!r} is not a set of ramps. It is {{'name': ['#000000', '#FFFFFF']}}."]
    for name, stops in ramps.items():
        if not isinstance(stops, list) or len(stops) < 2:
            problems.append(f"ramps.{name}: {stops!r} is not a ramp. A ramp is a list of at "
                            f"least two colours, from one end to the other.")
            continue
        for stop in stops:
            if _rgb(stop) is None:
                problems.append(f"ramps.{name}: {stop!r} is not a colour. A stop is #RRGGBB.")
    for index, template in enumerate(spec.get("objects") or []):
        if not isinstance(template, dict):
            continue
        where = str(template.get("id", f"objects[{index}]"))
        for key, value in template.items():
            if not isinstance(value, dict) or "ramp" not in value:
                continue
            for inner in value:
                if inner not in RAMP_KEYS:
                    problems.append(f"{where}.{key}: {inner!r} is not part of a ramp. A ramp "
                                    f"has: {', '.join(RAMP_KEYS)}")
            if value["ramp"] not in ramps:
                declared = ", ".join(sorted(ramps)) or "none"
                problems.append(f"{where}.{key}: {value['ramp']!r} is not a declared ramp. "
                                f"Declared: {declared}")
            if not isinstance(value.get("of"), str) or not value["of"].strip():
                problems.append(f"{where}.{key}: a ramp needs 'of', the datum it colours.")
            direction = value.get("direction", "ascending")
            if direction not in RAMP_DIRECTIONS:
                problems.append(f"{where}.{key}: direction {direction!r} is not a direction. "
                                f"It is: {', '.join(RAMP_DIRECTIONS)}")
            outside = value.get("outside", "refuse")
            if outside not in RAMP_OUTSIDE:
                problems.append(f"{where}.{key}: outside {outside!r} is not a rule. It is: "
                                f"{', '.join(RAMP_OUTSIDE)}")
            domain = value.get("domain")
            if not isinstance(domain, list) or len(domain) != 2:
                problems.append(f"{where}.{key}: domain {domain!r} is not a domain. It is two "
                                f"numbers, low then high.")
    return problems


def _ramp_fill(declared: dict, scope: dict, obj_id: str, key: str, ramps: dict,
               clamped: list) -> str:
    stops = ramps[declared["ramp"]]
    domain = declared.get("domain")
    try:
        low = evaluate(domain[0], scope) if isinstance(domain[0], str) else float(domain[0])
        high = evaluate(domain[1], scope) if isinstance(domain[1], str) else float(domain[1])
    except (TypeError, ValueError, SpecError) as error:
        raise SpecError(f"{obj_id}.{key}: the domain {domain!r} is not two numbers: {error}")
    if not high > low:
        raise SpecError(f"{obj_id}.{key}: the domain {domain!r} is empty or inverted. A ramp "
                        f"runs from a low number to a higher one.")
    datum = evaluate(str(declared["of"]), scope)
    if isinstance(datum, bool) or not isinstance(datum, (int, float)) or datum != datum:
        raise SpecError(f"{obj_id}.{key}: 'of' came out as {datum!r}, which is not a number "
                        f"to colour by.")
    fraction = (float(datum) - low) / (high - low)
    if not 0.0 <= fraction <= 1.0:
        if declared.get("outside", "refuse") == "refuse":
            raise SpecError(
                f"{obj_id}.{key}: {datum} is outside the domain {domain!r}, so there is no "
                f"colour for it. Widen the domain, or write 'outside': 'clamp' to paint the "
                f"end of the ramp and have the render report how many it clamped.")
        fraction = min(1.0, max(0.0, fraction))
        clamped.append(obj_id)
    if declared.get("direction", "ascending") == "descending":
        fraction = 1.0 - fraction
    return ramp_colour(stops, fraction)


def _text_value(value: str, scope: dict, obj_id: str) -> str:
    """A text field is a literal unless it is written as a binding, with a leading =.

    The rule used to be "a string binds if it mentions a name in scope", so a scene label
    whose text was "loss" rendered the whole loss array: a word the writer typed was
    replaced by a datum that happened to share its name. Now the marker decides. The one
    case that is still ambiguous - a label that is exactly the name of a datum - refuses
    and names both ways out, so it is settled at build time rather than at 390 px.
    """
    if value.startswith("="):
        return evaluate(value[1:], scope)
    name = value.strip()
    if name in scope:
        raise SpecError(
            f"{obj_id}.text: {value!r} is the name of a datum, so a label and a value "
            f"cannot be told apart. Write '={name}' if you meant the value, or "
            f"'=\"{name}\"' if you meant the word.")
    return value


def _track_value(amount, field: str, obj_id: str):
    """A track value is a binding already, because a track is data by definition.

    A static text needs its leading = to be a binding, so a writer who has just learned
    that rule writes one on a track too - and the track then holds the string "=rate[0]",
    which reaches the page and formats to NaN. One field with two rules is a trap, so the
    marker on a track refuses and says which spelling works.
    """
    if isinstance(amount, str) and amount.startswith("="):
        raise SpecError(
            f"{obj_id}.{field}: a track value is a binding already, so {amount!r} would be "
            f"drawn as the string. Write {amount[1:]!r}: a track is data by definition and "
            f"needs no =.")
    return amount


_PLACEHOLDER = __import__("re").compile(r"\{([A-Za-z_][A-Za-z0-9_]*)\}")


def _interpolate(text: str, context: dict) -> str:
    """Fill a name template - node_{k} - with the names the text actually uses.

    This used to walk the whole scope for every object and substitute each name, so one
    object over a grid of n cells cost n string replacements: expanding C01's 9,409 cells
    took 95 s, almost all of it here, while the frame itself rendered in 3. A placeholder
    naming a list is left in place, and the id check then refuses it by name.
    """
    def fill(match):
        key = match.group(1)
        value = context.get(key)
        if isinstance(value, (list, tuple, dict, set)) or value is None:
            return match.group(0)
        return str(value)

    return _PLACEHOLDER.sub(fill, str(text))


def _interpolate_expr(text: str, context: dict) -> str:
    """Fill a name template whose holes may be expressions: node_{k+1} as well as node_{k}.

    An edge that runs from node k to node k+1 is the ordinary case in a network, and a
    template that only substitutes a bare name cannot say it.
    """
    import re

    def fill(match: re.Match) -> str:
        inner = match.group(1)
        try:
            return str(evaluate(inner, context))
        except Exception:
            return match.group(0)

    return re.sub(r"\{([^{}]+)\}", fill, str(text))


def _collection(spec: dict, name: str, names: dict) -> list[dict]:
    entry = spec["collections"][name]
    if "repeat" in entry:
        count = int(evaluate(entry["repeat"]["count"], names))
        items = [{"index": index} for index in range(count)]
    elif "over" in entry:
        source = names[entry["over"]]
        items = [{"index": index, "value": value} for index, value in enumerate(source)]
    else:
        raise SpecError(f"collection {name!r} has neither repeat nor over")
    alias = entry.get("as", "item")
    pair = entry.get("as_pair")
    if pair is not None and (not isinstance(pair, list) or len(pair) != 2
                             or not all(isinstance(name, str) and name for name in pair)):
        raise SpecError(f"collection {name!r}: as_pair takes two names, one for each number of "
                        f"a pair, and got {pair!r}")
    contexts = []
    for item in items:
        context = {alias: item["index"], alias + "_value": item.get("value"),
                   alias + "_index": item["index"]}
        if pair is not None:
            # A scatter's points are two numbers in one row. The shape binds scalars, so
            # the row is split into two names here rather than reached for with an index
            # at every use.
            member = item.get("value")
            if not isinstance(member, (list, tuple)) or len(member) != len(pair):
                raise SpecError(
                    f"collection {name!r}: as_pair names {pair[0]!r} and {pair[1]!r}, so every "
                    f"member has to be a pair of two numbers. Member {item['index']} is "
                    f"{member!r}.")
            for position, field in enumerate(pair):
                if not isinstance(member[position], (int, float)):
                    raise SpecError(
                        f"collection {name!r}: member {item['index']}[{position}] is "
                        f"{member[position]!r}, which is not a number, so {field!r} has no value")
                context[field] = member[position]
        if entry.get("where"):
            if not evaluate(entry["where"], {**names, **context}):
                continue
        # A collection of collections: "one cell per row of each column" is the shape
        # that otherwise forces a nested loop into a builder.
        if entry.get("rows"):
            row_alias = entry.get("as_row", "row")
            rows = int(evaluate(entry["rows"], {**names, **context}))
            for row in range(rows):
                row_context = {**context, row_alias: row}
                # A member filter is a different question from a collection filter: "the
                # row that comes round and meets itself" is one row of ninety-seven, not
                # one cell of nine thousand. It is named for what it filters - the members
                # of the nested collection, with both aliases in scope - because
                # "where_row" read like "filter a row" and every reader had to work that
                # out before they could use it. where_row is kept as an alias.
                if entry.get("where_member") is not None and entry.get("where_row") is not None:
                    raise SpecError(f"collection {name!r} has both where_member and where_row; "
                                    f"they are the same filter, so declare one. where_row is an "
                                    f"alias for where_member.")
                member_filter = entry.get("where_member", entry.get("where_row"))
                if member_filter and not evaluate(member_filter, {**names, **row_context}):
                    continue
                contexts.append(row_context)
        else:
            contexts.append(context)
    return contexts


def _derived(spec: dict, names: dict) -> dict:
    """Named lists: the shapes that would otherwise be a loop in a builder."""
    out: dict = {}
    for name, entry in (spec.get("derived") or {}).items():
        kind = entry.get("kind")
        alias = entry.get("as", "i")
        source = entry.get("over")
        scope = {**names, **out}
        if source and source in scope and isinstance(scope[source], list):
            # "over" may name the data itself: a derived form over a column of numbers
            # is the common case, and it does not need a collection declared for it.
            alias = entry.get("as", "i")
            contexts = [{alias: index, alias + "_value": value, alias + "_index": index}
                        for index, value in enumerate(scope[source])]
        else:
            contexts = _collection(spec, source, scope) if source else []
        if kind == "each":
            out[name] = [evaluate(entry["value"], {**names, **out, **context}) for context in contexts]
        elif kind == "running_total":
            total, values = 0, []
            for context in contexts:
                total += int(evaluate(entry["value"], {**names, **out, **context}))
                values.append(total)
            out[name] = values
        elif kind == "plateau":
            # The index of the last item whose value equals the first: "how long the
            # flat part lasts" is a shape a builder computes by hand today.
            values = names[entry["over"]]
            last = 0
            for index, value in enumerate(values):
                if value == values[0]:
                    last = index
            out[name] = last
        elif kind == "count":
            out[name] = len(contexts)
        else:
            raise SpecError(f"derived form {name!r} has unknown kind {kind!r}")
    return out


def check_data_provenance(spec: dict) -> list[str]:
    """Every number a scene puts on screen must say where it came from.

    A spec is where a value becomes traceable: the declaration names the datum, and the
    datum names its class and its locator. A number with no provenance is the failure
    this whole pipeline exists to prevent, so it is refused at expansion rather than
    discovered in a frame.
    """
    problems = []
    data = spec.get("data") or {}
    provenance = spec.get("provenance") or {}
    for key, value in data.items():
        if key in ("rows", "synthetic", "note"):
            continue
        entry = provenance.get(key)
        if entry is None:
            problems.append(f"data {key!r} has no provenance entry")
            continue
        if entry.get("class") not in ("established", "authors_claim", "reproduced",
                                      "original_experiment", "interpretation",
                                      "hypothesis", "synthetic", "derived"):
            problems.append(f"data {key!r} has provenance class {entry.get('class')!r}")
        if not entry.get("locator"):
            problems.append(f"data {key!r} has no locator")
    return problems


def check_narration(spec: dict, narration: dict) -> None:
    """A cue must resolve against the take it was written for, or refuse.

    A spec that carries dwell times and no narration identity can resolve a cue against
    a different take silently - the stale-artifact failure the clock exists to refuse,
    one level up.
    """
    declared = spec.get("narration") or {}
    uses_cues = "cue(" in __import__("json").dumps(spec)
    if not declared:
        if uses_cues:
            raise SpecError("the spec calls cue() but names no narration artifact, so a cue "
                            "cannot be bound to a take")
        return
    import hashlib
    import json as _json

    digest = hashlib.sha256(_json.dumps(narration, sort_keys=True).encode("utf-8")).hexdigest()
    if declared.get("sha256") and declared["sha256"] != digest:
        raise SpecError(
            f"the narration artifact does not match the spec: spec says {declared['sha256'][:12]}, "
            f"this file is {digest[:12]}")


DESIGN_FIELDS = ("x", "y", "w", "h", "r", "rx", "size", "width", "opacity", "weight",
                 # a line's endpoints are a position, like x and y: a diagram that places
                 # an arrow at a chosen point is geometry, not a figure about the subject
                 "x1", "y1", "x2", "y2",
                 "stroke-width", "from_at", "to_at", "born", "dies", "zoom", "t",
                 "from_r", "to_r", "from_width", "to_width", "points",
                 # where on a series a sample sits, and how far along its tangent a
                 # mark reaches: geometry the scene chooses, like a stroke width
                 "at", "along", "turn")


def check_literals(spec: dict) -> list[str]:
    """A number on screen is either derived from traced data or it names a ledger row.

    The data block is traceable; the literals in a scene were not, so a declaration could
    assert a figure from memory and nothing refused it until a claims check ran after the
    render. The line is drawn at the purpose of the number, not its type: a figure about
    the subject needs a ledger row, and geometry the designer chose - a stroke width, a
    type size, a camera zoom - does not, because a rule that demands a ledger row for a
    stroke width is a rule that gets switched off.
    """
    problems = []
    design = set(DESIGN_FIELDS) | set(spec.get("design_fields") or [])
    claims = spec.get("claims") or {}

    def walk(value, field, where):
        if isinstance(value, dict) and "keys" in value:
            # A keyframe's value belongs to the property that holds the track, so the
            # field name travels down with it: a position is geometry, a figure is not.
            for point in value["keys"]:
                if isinstance(point, dict) and "v" in point:
                    walk(point["v"], field, where)
            return
        if isinstance(value, dict):
            # A head is two numbers of design - how long the sides are and how wide they
            # open - and both belong to the kind that draws it, not to the subject.
            if value and set(value) <= {"length", "angle"}:
                return
            # A format is how a number is written, not a figure about the subject: a
            # scale, a decimal count and a suffix are design, like a stroke width.
            if value and set(value) <= set(FORMAT_KEYS):
                return
            # A ramp names a scale and the domain it covers: geometry of the picture,
            # like a colour, not a figure the scene asserts about its subject.
            if value and set(value) <= set(RAMP_KEYS):
                return
            if "value" in value and "claim" in value:
                if value["claim"] not in claims:
                    problems.append(f"{where}.{field}: cites claim {value['claim']!r}, which is not declared")
                return
            for key, inner in value.items():
                walk(inner, key, where)
            return
        if isinstance(value, list):
            for inner in value:
                walk(inner, field, where)
            return
        if isinstance(value, (int, float)) and field not in design:
            problems.append(f"{where}.{field}: the literal {value!r} is not derived from data "
                            f"and names no ledger row")
        if isinstance(value, str):
            try:
                number = float(value)
            except ValueError:
                return
            if field not in design:
                problems.append(f"{where}.{field}: the literal {value!r} is not derived from "
                                f"data and names no ledger row")

    for template in spec.get("objects") or []:
        where = template.get("id", "?")
        for field, value in template.items():
            if field in ("id", "kind", "in", "source", "text", "stagger", "keys"):
                continue
            walk(value, field, where)
    return problems


DEFORMATIONS = {
    # The closed set. A name here is a deformation the renderer implements; a name that
    # is not here is refused, and so is a parameter the deformation does not take.
    "wrap": {"axis", "centre", "radius", "span", "amount"},
}


def _track(value, scope) -> list[list[float]]:
    """A keyframe track as [[time, value], ...], with either side allowed to bind."""
    points = []
    for point in value["keys"]:
        when = point["t"]
        amount = point["v"]
        points.append([
            round(float(evaluate(when, scope)), 3) if isinstance(when, str) and is_binding(when, scope)
            else round(float(when), 3),
            round(float(evaluate(amount, scope)), 4) if isinstance(amount, str) and is_binding(amount, scope)
            else (round(float(amount), 4) if isinstance(amount, str) else amount)])
    return points


def check_wrap_geometry(name: str, resolved: dict, width: float) -> list[str]:
    """span, radius and the sheet's width have to agree, or the tube is not the tube.

    The two implementations read "radius 1326" differently and neither complained: one
    took it as the radius of the arc the sheet bends onto, the other as the size of the
    finished cylinder. Naming all three quantities is only safe if the build checks they
    are consistent.
    """
    span = float(resolved.get("span", 1.0))
    radius = float(resolved["radius"])
    circumference = span * 2.0 * 3.141592653589793 * radius
    if not width:
        return []
    if abs(circumference - width) / width > 0.05:
        return [f"deformation {name!r}: span {span:g} turn(s) at radius {radius:g} covers "
                f"{circumference:.1f} of sheet, but the collection is {width:.1f} wide - "
                f"for a closed tube at this width the radius is {width / (2 * 3.141592653589793):.1f}"]
    return []


def resolve_deformations(spec: dict, names: dict) -> dict:
    """Turn the declared deformations into what the renderer applies, or refuse."""
    out = {}
    for name, entry in (spec.get("deformations") or {}).items():
        kind = entry.get("kind")
        if kind not in DEFORMATIONS:
            raise SpecError(f"deformation {name!r} has kind {kind!r}; the deformations are: "
                            f"{', '.join(sorted(DEFORMATIONS))}")
        unknown = sorted(set(entry) - DEFORMATIONS[kind] - {"kind", "over"})
        if unknown:
            raise SpecError(f"deformation {name!r}: a {kind} does not take "
                            f"{', '.join(unknown)}. It takes: "
                            f"{', '.join(sorted(DEFORMATIONS[kind]))}")
        resolved = {"kind": kind}
        for parameter in DEFORMATIONS[kind]:
            if parameter not in entry:
                raise SpecError(f"deformation {name!r}: a {kind} needs {parameter!r}")
            value = entry[parameter]
            if isinstance(value, dict) and "keys" in value:
                resolved[parameter] = _track(value, names)
            elif isinstance(value, str) and is_binding(value, names):
                resolved[parameter] = evaluate(value, names)
            else:
                resolved[parameter] = value
        out[name] = resolved
    return out


def check_followers(objects: list[dict]) -> list[str]:
    """A thing that follows another must have one keyframe per thing to follow.

    The descent declared fourteen word-keyed positions for a curve of twelve points, so
    the weight walked past the end of its own path and nothing noticed: a follower with
    more keyframes than there are things to follow is not obviously wrong to read.
    """
    by_id = {obj["id"]: obj for obj in objects}
    problems = []
    for obj in objects:
        target_id = obj.get("_follows")
        if not target_id:
            continue
        target = by_id.get(target_id)
        if target is None:
            problems.append(f"{obj['id']}: follows {target_id!r}, which is not an object in this act")
            continue
        points = len(target.get("points") or [])
        if not points:
            problems.append(f"{obj['id']}: follows {target_id!r}, which has no points to follow")
            continue
        keys = obj.get("keys") or {}
        for prop in ("x", "y"):
            track = keys.get(prop)
            if not track:
                continue
            if len(track) != points:
                problems.append(
                    f"{obj['id']}: {len(track)} keyframes on {prop} following {target_id!r}, "
                    f"which has {points} points - a follower has one keyframe per point and no more")
    return problems


def check_data_is_used(spec: dict) -> list[str]:
    """Data that a scene declares and never reads is data the scene has drifted from."""
    import json as _json

    problems = []
    # A datum read by a collection definition is read: "rows": "cols" is a use.
    text = (_json.dumps(spec.get("objects") or []) + _json.dumps(spec.get("camera") or [])
            + _json.dumps(spec.get("collections") or {}) + _json.dumps(spec.get("derived") or {})
            + _json.dumps(spec.get("deformations") or {}))
    for key in (spec.get("data") or {}):
        if key in ("synthetic", "note", "rows"):
            continue
        if key not in text:
            problems.append(f"data {key!r} is declared and never read by the scene")
    return problems


def check_claims(spec: dict) -> list[str]:
    """A number on screen needs a ledger row, synthetic or not."""
    problems = []
    claims = spec.get("claims") or {}
    for name, rule in (spec.get("behaviours") or {}).items():
        if rule.get("kind") not in ("live_count", "value_of"):
            continue
        claim = rule.get("claim")
        if not claim:
            problems.append(f"behaviour {name!r} puts a number on screen with no claim")
        elif claim not in claims:
            problems.append(f"behaviour {name!r} cites claim {claim!r}, which is not declared")
        elif not claims[claim].get("locator"):
            problems.append(f"claim {claim!r} has no locator")
    return problems


def check_plateau(spec: dict, heights: list, plateau: int) -> list[str]:
    """The plateau is a claim about the data: every column in it is the same height."""
    first = heights[0]
    wrong = [index for index in range(min(plateau + 1, len(heights))) if heights[index] != first]
    if wrong:
        return [f"the plateau runs to column {plateau} but column(s) {wrong} are not {first} high"]
    return []


def _timing(spec: dict, narration: dict) -> dict:
    """Scene windows from the measured read, quantised to frames."""
    from ..adapters.clock import build_clock

    policy = spec.get("timing") or {}
    lead = float(policy.get("lead_s", 0.4))
    fps = float(policy.get("fps", 30))
    scenes, at = [], 0.0
    for segment in narration.get("scenes") or []:
        dwell = float((policy.get("dwell_s") or {}).get(segment["id"], 1.0))
        speech = float(segment.get("speech_s") or 0.0)
        frames = int(round((lead + speech + dwell) * fps))
        scenes.append({"id": segment["id"], "start_s": round(at, 4),
                       "end_s": round(at + frames / fps, 4), "frames": frames,
                       "lead_s": lead, "speech_s": speech, "text": segment.get("text", ""),
                       "words": segment.get("words") or []})
        at += frames / fps
    plan = {"scenes": scenes, "duration_s": round(at, 4), "fps": fps}
    act = {"duration_s": plan["duration_s"],
           "scenes": [{"id": s["id"], "start_s": s["start_s"], "end_s": s["end_s"]} for s in scenes]}
    plan["clock"] = build_clock({"scenes": [{"id": s["id"], "text": s["text"], "words": s["words"]}
                                            for s in scenes]}, act)
    return plan


def word_time(plan: dict, scene_id: str, word: str, occurrence: int = 1) -> float:
    """The n-th time a word is spoken, because a repeated word is two moments.

    "the" appears twice in the descent's narration and the two are different instants; a
    cue with no occurrence would silently land on the first, which is the stale-artifact
    failure in miniature.
    """
    for scene in plan["scenes"]:
        if scene["id"] != scene_id:
            continue
        matches = [entry for entry in scene["words"] if entry["word"] == word]
        if not matches:
            raise SpecError(f"{word!r} is not spoken in {scene_id}")
        if occurrence < 1 or occurrence > len(matches):
            raise SpecError(f"{word!r} is spoken {len(matches)} time(s) in {scene_id}, not {occurrence}")
        return round(scene["start_s"] + scene["lead_s"] + float(matches[occurrence - 1]["start_s"]), 3)
    raise SpecError(f"no scene {scene_id!r}")


def check_anchors(objects: list[dict]) -> list[str]:
    """An anchor is a property that resolves to another object's position.

    A line whose endpoints are another object's position is the first scene of the film,
    so it is not a decoration. The three ways it can be wrong are all checkable on the
    declaration: the target is not an object in this act, the field is not one that kind
    has, or the anchors point at each other in a circle so nothing can be resolved first.
    """
    from ..adapters.act import KIND_FIELDS

    problems: list[str] = []
    by_id = {obj.get("id"): obj for obj in objects}
    anchors: dict[tuple[str, str], tuple[str, str]] = {}
    for obj in objects:
        for key, value in obj.items():
            if not (isinstance(value, dict) and "anchor" in value):
                continue
            target_name, field = value.get("anchor"), value.get("field")
            target = by_id.get(target_name)
            if target is None:
                problems.append(f"{obj.get('id')}.{key}: anchors {target_name!r}, which is not an "
                                f"object in this act")
                continue
            if field not in KIND_FIELDS.get(target.get("type"), set()) | {"opacity"}:
                problems.append(f"{obj.get('id')}.{key}: anchors {target_name!r}.{field}, but a "
                                f"{target.get('type')} has no {field!r}. It has: "
                                f"{', '.join(sorted(KIND_FIELDS.get(target.get('type'), set())))}")
                continue
            anchors[(obj.get("id"), key)] = (target_name, field)

    # A chain is fine, a circle is not: nothing in it can be resolved first.
    for start in anchors:
        seen, node = set(), start
        while node in anchors:
            if node in seen:
                problems.append(f"{start[0]}.{start[1]}: the anchors form a circle "
                                f"({node[0]}.{node[1]} is reached twice), so no object in it "
                                f"has a position to give")
                break
            seen.add(node)
            node = anchors[node]
    return problems


def check_resolves(spec: dict, objects: list[dict]) -> list[str]:
    """A resolve names what it resolves: one object growing out of a collection of others.

    The act model's rule is that a resolve keeps its ground - the source stays on screen
    and the two share an edge - and until now the spec had no way to say that a thing
    resolves anything. The declaration says which collection it resolves; the build turns
    that into the members' ids so the renderer-side check can measure the relationship
    without knowing about collections.
    """
    problems: list[str] = []
    names = set((spec.get("collections") or {}))
    for obj in objects:
        target = obj.get("resolves")
        if target is None:
            continue
        members = [other["id"] for other in objects if other.get("_collection") == target]
        if not members:
            if target in names:
                problems.append(f"{obj.get('id')}.resolves: the collection {target!r} produced no "
                                f"objects, so there is nothing to resolve")
            else:
                problems.append(f"{obj.get('id')}.resolves: {target!r} is not a collection in this "
                                f"spec. A resolve names the collection it grows out of.")
            continue
        obj["resolves"] = members
    return problems


def check_samples(objects: list[dict]) -> list[str]:
    """A sample names a series and a place on it, and both have to exist.

    The tangent at a sample of a traced curve is a line whose four numbers come from one
    place on one polyline. The ways it can be wrong are all on the declaration: the series
    is not there, it is not a series, the place is outside it, or the series itself moves
    and this shape has no spelling yet for sampling something that moves.
    """
    problems: list[str] = []
    by_id = {obj.get("id"): obj for obj in objects}
    for obj in objects:
        for key, value in obj.items():
            if not (isinstance(value, dict) and "sample" in value):
                continue
            name = value.get("sample")
            series = by_id.get(name)
            if series is None:
                problems.append(f"{obj.get('id')}.{key}: samples {name!r}, which is not an object "
                                f"in this act")
                continue
            points = series.get("points")
            if not points or len(points) < 2:
                problems.append(f"{obj.get('id')}.{key}: samples {name!r}, which is a "
                                f"{series.get('type')} with no points to sample. A sample needs a "
                                f"polyline of at least two points.")
                continue
            if "points" in (series.get("keys") or {}):
                problems.append(f"{obj.get('id')}.{key}: samples {name!r}, whose points are keyed. "
                                f"Sampling a series that moves has no spelling yet, so this refuses "
                                f"rather than sampling the shape it started as.")
                continue
            at = value.get("at")
            if not isinstance(at, (int, float)):
                problems.append(f"{obj.get('id')}.{key}: samples {name!r} at {at!r}, which is not a "
                                f"place on it. 'at' is a fraction of the series' length, 0 to 1.")
                continue
            if not 0.0 <= float(at) <= 1.0:
                problems.append(f"{obj.get('id')}.{key}: samples {name!r} at {at}, which is outside "
                                f"it. 'at' is a fraction of the series' length, 0 to 1.")
            field = value.get("field", "x")
            if field not in ("x", "y", "slope"):
                problems.append(f"{obj.get('id')}.{key}: samples {name!r} for {field!r}. A sample "
                                f"gives x, y or slope.")
    return problems


FORMAT_KEYS = ("scale", "decimals", "suffix")


def check_formats(spec: dict) -> list[str]:
    """A format says how a number is written: a scale, a decimal count, a suffix.

    A17 shows two rates from the ledger as 99.6% and 49.7%. A text track could only round
    to an integer, so the choices were a wrong figure or a typed string that lost its link
    to the ledger. A format is the third option, and a bad one refuses here rather than
    rendering something that looks deliberate.
    """
    problems: list[str] = []

    def one(fmt, where):
        if not isinstance(fmt, dict):
            problems.append(
                f"{where}.format: {fmt!r} is not a format. It is "
                f"{{\"scale\": 100, \"decimals\": 1, \"suffix\": \"%\"}}.")
            return
        for key in fmt:
            if key not in FORMAT_KEYS:
                problems.append(f"{where}.format: {key!r} is not a format. A format has: "
                                f"{', '.join(FORMAT_KEYS)}")
        decimals = fmt.get("decimals", 0)
        if isinstance(decimals, bool) or not isinstance(decimals, int) or not 0 <= decimals <= 6:
            problems.append(f"{where}.format.decimals: {decimals!r} is not a decimal count. "
                            f"It is a whole number from 0 to 6.")
        scale = fmt.get("scale", 1)
        if isinstance(scale, bool) or not isinstance(scale, (int, float)):
            problems.append(f"{where}.format.scale: {scale!r} is not a number to multiply by.")
        suffix = fmt.get("suffix", "")
        if not isinstance(suffix, str):
            problems.append(f"{where}.format.suffix: {suffix!r} is not text to put after "
                            f"the number.")

    for index, template in enumerate(spec.get("objects") or []):
        if isinstance(template, dict) and "format" in template:
            one(template["format"], str(template.get("id", f"objects[{index}]")))
    return problems


def expand(spec: dict, narration: dict) -> dict:
    """Turn a declaration into an act, with every number resolved."""
    from ..adapters.act import FADE_S, cue_onset, source_hash

    if int(spec.get("spec_version", 0)) != SPEC_VERSION:
        raise SpecError(f"spec_version {spec.get('spec_version')!r} is not {SPEC_VERSION}")
    problems = check_data_provenance(spec)
    if problems:
        raise SpecError("the spec's data is not traceable:\n  " + "\n  ".join(problems))
    problems = check_claims(spec)
    if problems:
        raise SpecError("the spec shows numbers that are not in the ledger:\n  " + "\n  ".join(problems))
    problems = check_ramps(spec)
    if problems:
        raise SpecError("the spec's ramps do not run:\n  " + "\n  ".join(problems))
    problems = check_formats(spec)
    if problems:
        raise SpecError("the spec's formats do not format:\n  " + "\n  ".join(problems))
    problems = check_literals(spec)
    if problems:
        raise SpecError("the spec asserts numbers it cannot trace:\n  " + "\n  ".join(problems))
    problems = check_data_is_used(spec)
    if problems:
        raise SpecError("the spec does not use its own data:\n  " + "\n  ".join(problems))
    check_narration(spec, narration)
    plan = _timing(spec, narration)
    duration = plan["duration_s"]
    fps = plan["fps"]

    names: dict = {"data": spec.get("data") or {}, "grid": spec.get("grid") or {},
                   "palette": spec.get("palette") or {}, "duration": duration, "fps": fps,
                   "fade": FADE_S, "cue": lambda scene, word: cue_onset(word_time(plan, scene, word)),
                   "word": lambda scene, word: word_time(plan, scene, word),
                   "scenes": {scene["id"]: scene for scene in plan["scenes"]}}
    # Data is flattened into the namespace, so a binding says "heights[col]" rather
    # than "data.heights[col]": the shortest readable form wins.
    names.update(spec.get("data") or {})
    names.update(_derived(spec, names))
    if "plateau" in names and isinstance(spec.get("data", {}).get("heights"), list):
        wrong = check_plateau(spec, spec["data"]["heights"], int(names["plateau"]))
        if wrong:
            raise SpecError("the spec's plateau does not match its data:\n  " + "\n  ".join(wrong))

    ramps = spec.get("ramps") or {}
    ramps_clamped: list[str] = []
    objects: list[dict] = []
    for name in (spec.get("collections") or {}):
        names[name] = None  # declared, expanded on demand below
    for template in spec.get("objects") or []:
        contexts = _collection(spec, template["in"], {**names}) if template.get("in") else [{}]
        if template.get("kind") == "polyline":
            # One object, many points: the curve is a thing, not eleven things. Its
            # points come from a collection so the declaration never carries a literal
            # coordinate list.
            points = []
            for position, context in enumerate(contexts):
                scope = {**names, **context, "position": position, "count": len(contexts)}
                points.append([evaluate(template["x"], scope), evaluate(template["y"], scope)])
            plain = {k: v for k, v in template.items() if k not in ("x", "y")}
            produced = _object({**plain, "points": points}, {**names}, plan, duration,
                               ramps, ramps_clamped)
            produced["_collection"] = template.get("in")
            objects.append(produced)
            continue
        total = len(contexts)
        # A stagger can follow the collection or a group inside it: a column of cells
        # arrives together, so the stagger is over columns, not over cells.
        stagger = template.get("stagger") or {}
        # A stagger must say what it staggers over. The absent case used to mean "over
        # the whole collection", which is the same thing as giving every member its own
        # time by accident - a default that does the wrong thing quietly.
        if stagger and "stagger_by" not in stagger:
            raise SpecError(
                f"{template.get('id', '?')}: a stagger must say stagger_by - name a key "
                f"(\"col\") or say \"self\" for one step per member")
        by = stagger.get("stagger_by")
        if by == "self":
            by = None
        if by:
            order: list = []
            for context in contexts:
                value = context.get(by)
                if value not in order:
                    order.append(value)
            rank = {value: index for index, value in enumerate(order)}
            for context in contexts:
                index = rank[context[by]]
                scope = {**names, **context, "position": index, "count": len(order),
                         "fraction": (index / (len(order) - 1)) if len(order) > 1 else 0.0}
                produced = _object(template, scope, plan, duration, ramps, ramps_clamped)
                produced["_collection"] = template.get("in")
                objects.append(produced)
            continue
        for position, context in enumerate(contexts):
            scope = {**names, **context, "position": position, "count": total,
                     "fraction": (position / (total - 1)) if total > 1 else 0.0}
            try:
                obj = _object(template, scope, plan, duration, ramps, ramps_clamped)
            except SpecError as error:
                raise SpecError(f"{template.get('id', '?')}: {error}") from None
            obj["_collection"] = template.get("in")
            objects.append(obj)

    # Behaviours are resolved once the whole act exists, because a live count is a
    # fact about other objects: "cells lit" is the number of cells that exist now.
    behaviours = (spec.get("behaviours") or {})
    for position, obj in enumerate(objects):
        if obj.pop("_dies_next", None):
            following = [other for other in objects[position + 1:]
                         if other.get("_run") == obj.get("_run")]
            obj["dies"] = round(following[0]["born"], 3) if following else round(duration, 3)
    for obj in objects:
        # Spec-only keys do not belong in an act: the renderer refuses names it does not
        # understand, and these are the expander's own bookkeeping.
        name = obj.pop("_live_of", None)
        if not name:
            continue
        rule = behaviours.get(name)
        if rule is None:
            raise SpecError(f"{obj['id']}: {name!r} is not a declared behaviour")
        if rule.get("kind") == "live_count":
            # "Lit" is a fact about time, not about an id: the count is the objects of
            # that collection that exist at this moment, which is what is on screen.
            collection = rule.get("collection")
            if not collection:
                raise SpecError(f"{obj['id']}: live_count {name!r} names no collection to count")
            wanted = [collection] if isinstance(collection, str) else list(collection)
            count = 0
            for other in objects:
                if other.get("_collection") not in wanted:
                    continue
                if other.get("born", 0.0) > obj["born"] + 1e-6:
                    continue
                if other.get("dies") is not None and other["dies"] <= obj["born"] + 1e-6:
                    continue
                count += 1
            obj["text"] = rule.get("format", "{value}").format(value=count)
        elif rule.get("kind") == "value_of":
            # The counter shows the datum itself, through the same format, so a reader
            # can check the number on screen against the data in the spec.
            value = names.get(rule["name"])
            if value is None:
                raise SpecError(f"{obj['id']}: behaviour {name!r} names {rule['name']!r}, "
                                f"which is not in the data")
            obj["text"] = rule.get("format", "{value}").format(value=value)
        else:
            raise SpecError(f"{obj['id']}: behaviour {name!r} has unknown kind {rule.get('kind')!r}")
    deformations = resolve_deformations(spec, {**names, **spec.get("data", {})})
    for name, resolved in deformations.items():
        if resolved.get("kind") != "wrap":
            continue
        members = [obj for obj in objects if obj.get("_deform") == name]
        if not members:
            continue
        xs = [float(obj.get("x", 0)) for obj in members if isinstance(obj.get("x"), (int, float))]
        if not xs:
            continue
        widths = max(xs) - min(xs)
        steps = sorted({round(b - a, 4) for a, b in zip(sorted(set(xs)), sorted(set(xs))[1:])})
        pitch = steps[0] if steps else 0.0
        problems = check_wrap_geometry(name, resolved, widths + pitch)
        if problems:
            raise SpecError("\n  ".join(problems))
        resolved["width"] = round(widths + pitch, 3)
    for obj in objects:
        name = obj.pop("_deform", None)
        if not name:
            continue
        if name not in deformations:
            raise SpecError(f"{obj['id']}: deform {name!r} is not declared. Declared: "
                            f"{', '.join(sorted(deformations)) or 'none'}")
        obj["deform"] = deformations[name]
    problems = check_anchors(objects)
    if problems:
        raise SpecError("the act's anchors do not resolve:\n  " + "\n  ".join(problems))
    problems = check_resolves(spec, objects)
    if problems:
        raise SpecError("the act's resolves do not resolve:\n  " + "\n  ".join(problems))
    problems = check_samples(objects)
    if problems:
        raise SpecError("the act's samples do not resolve:\n  " + "\n  ".join(problems))
    camera = _camera(spec, names, plan, duration)
    depth_centre = _depth_centre(objects)
    for key in camera:
        key["aim_z"] = depth_centre
    problems = check_camera(camera, objects)
    if problems:
        raise SpecError("the camera cannot be where it says it is:\n  " + "\n  ".join(problems))
    problems = check_followers(objects)
    if problems:
        raise SpecError("the spec's followers do not match what they follow:\n  "
                        + "\n  ".join(problems))
    crossings = _resolve_crossings(objects)
    # Spec-only bookkeeping leaves once the behaviours have read it.
    for obj in objects:
        for key in ("_run", "_collection", "_follows", "in", "stagger", "run", "dies_next",
                    "live_count_of", "follows"):
            obj.pop(key, None)
    act = {
        "id": spec["id"], "duration_s": duration,
        "world": spec.get("world") or {"width": 2400, "height": 1500},
        "synthetic_data": bool((spec.get("data") or {}).get("synthetic", False)),
        "palette": spec.get("palette") or {},
        "scenes": [{"id": scene["id"], "start_s": scene["start_s"], "end_s": scene["end_s"],
                    "idea": (spec.get("ideas") or {}).get(scene["id"], ""), "frames": scene["frames"]}
                   for scene in plan["scenes"]],
        "camera": camera,
        "narration": {"scenes": [{"id": s["id"], "text": s["text"], "words": s["words"]}
                                 for s in plan["scenes"]]},
        "objects": objects,
    }
    if ramps_clamped:
        # A clamped colour is a decision, not a silence: the act carries the ids and the
        # page and the capture report them.
        act["ramp_clamped"] = ramps_clamped
    if crossings:
        # What each series crossed and where, so a label can read the index rather than
        # repeat a figure typed from the ledger.
        act["crossings"] = crossings
    from ..adapters.act import check_measures

    problems = check_measures(act)
    if problems:
        raise SpecError("the spec's measures are not numbers:\n  " + "\n  ".join(problems))
    return act


def _object(template: dict, scope: dict, plan: dict, duration: float,
            ramps: dict | None = None, clamped: list | None = None) -> dict:
    from ..adapters.act import source_hash

    obj_id = _interpolate(template["id"], scope)
    if "{" in obj_id:
        # An id template naming a placeholder the collection does not provide used to
        # come out literally, so one object called "unit_{col}" stood in for the whole
        # group and nothing said so.
        names = ", ".join(sorted(scope)) or "nothing"
        raise SpecError(f"{obj_id}: the id still has a placeholder in it. This object is in "
                        f"a scope that provides {names}, and an id may only use those.")
    obj: dict = {"id": obj_id, "type": template["kind"]}
    for key, value in template.items():
        if key in ("id", "kind", "in", "born", "dies", "source", "live_count_of",
                   "resolves"):
            # resolves names a collection, and a collection name is also a name in scope,
            # so taking it through the binding path would evaluate it to nothing.
            continue
        if isinstance(value, dict) and "keys" in value:
            # The shape the other implementation wrote: a property is an object holding a
            # keyframe list, and a keyframe is a named time and a named value. Accepting
            # both spellings costs nothing and keeps one mechanism in the act.
            track = []
            for point in value["keys"]:
                when = point["t"]
                if isinstance(when, str):
                    when = evaluate(when, scope) if is_binding(when, scope) else float(when)
                amount = _track_value(point["v"], key, obj_id)
                if isinstance(amount, str) and is_binding(amount, scope):
                    amount = evaluate(amount, scope)
                elif isinstance(amount, str):
                    # A keyframe holds a number or a word. A colour or a label is a
                    # discrete swap: the renderer steps a non-numeric track at the
                    # midpoint, which is what "one cell accented on a hard cut" is -
                    # two keyframes at the same time, no fade between them.
                    try:
                        amount = float(amount)
                    except ValueError:
                        pass
                track.append([round(float(when), 3), amount])
            obj.setdefault("keys", {})[key] = track
            continue
        if key == "keys":
            # A property as a list of keyframes: [[time, value], ...], where either side
            # may be a binding. A from/to pair is the two-keyframe case, so a spec may
            # write either and the act carries one mechanism.
            tracks = {}
            for field, track in (value or {}).items():
                points = []
                for point in track:
                    when = point[0]
                    amount = _track_value(point[1], field, obj_id)
                    points.append([round(float(evaluate(when, scope)), 3) if isinstance(when, str)
                                   and is_binding(when, scope) else round(float(when), 3),
                                   evaluate(amount, scope) if isinstance(amount, str)
                                   and is_binding(amount, scope) else amount])
                tracks[field] = points
            obj["keys"] = tracks
            continue
        if isinstance(value, dict) and "anchor" in value:
            # An anchor is a property that resolves to another object's position at render
            # time: "the point of node k". Its target id is a name in this scope, so a
            # collection may write node_{k} and get one edge per node.
            anchor = dict(value)
            anchor["anchor"] = _interpolate_expr(str(anchor["anchor"]), scope)
            obj[key] = anchor
            continue
        if isinstance(value, dict) and "sample" in value:
            # A value at a point on a series: "the tangent at this sample of the curve".
            # The series is named like an anchor's target, so a collection may write it.
            sample = dict(value)
            sample["sample"] = _interpolate_expr(str(sample["sample"]), scope)
            if isinstance(sample.get("at"), str) and is_binding(sample["at"], scope):
                sample["at"] = evaluate(sample["at"], scope)
            # How far along the tangent the mark reaches, and which way it turns, are
            # measures like at: an expression is allowed and has to come out as a number,
            # which check_measures enforces once the act exists.
            for measure in ("along", "turn"):
                if isinstance(sample.get(measure), str) and is_binding(sample[measure], scope):
                    sample[measure] = evaluate(sample[measure], scope)
            obj[key] = sample
            continue
        if isinstance(value, dict) and "crossing" in value:
            # A crossing is resolved once every series exists, at the end of the expansion.
            crossing = dict(value)
            for inner in crossing:
                if inner not in CROSSING_KEYS:
                    raise SpecError(f"{obj_id}.{key}: {inner!r} is not part of a crossing. A "
                                    f"crossing has: {', '.join(CROSSING_KEYS)}")
            crossing["crossing"] = _interpolate_expr(str(crossing["crossing"]), scope)
            threshold = crossing.get("threshold")
            if isinstance(threshold, str) and is_binding(threshold, scope):
                crossing["threshold"] = evaluate(threshold, scope)
            elif isinstance(threshold, str):
                try:
                    crossing["threshold"] = float(threshold)
                except ValueError:
                    raise SpecError(f"{obj_id}.{key}: the threshold {threshold!r} is not a "
                                    f"number and does not name one.") from None
            obj[key] = crossing
            continue
        if isinstance(value, dict) and "ramp" in value:
            # A colour is "this datum, through this scale", not a hex code per cell.
            obj[key] = _ramp_fill(value, scope, obj_id, key, ramps or {},
                                  clamped if clamped is not None else [])
            continue
        if key == "text" and isinstance(value, str):
            # A word is a word. Only a marked binding is evaluated, and the ambiguous
            # case - a label that is a datum's name - refuses by name.
            obj[key] = _text_value(value, scope, obj_id)
            continue
        if isinstance(value, str) and is_binding(value, scope):
            obj[key] = evaluate(value, scope)
        elif isinstance(value, str) and key in _NUMERIC_FIELDS:
            # A field's type decides: a numeric field takes a number or an expression,
            # a text field is a literal unless it names a binding.
            try:
                obj[key] = float(value)
            except ValueError:
                obj[key] = value
        else:
            obj[key] = value
    if template.get("resolves"):
        obj["resolves"] = template["resolves"]
    if template.get("stagger"):
        # "born between this moment and that moment" is how a group arrives; the
        # windows are usually words, so a re-recorded read moves the whole group.
        start = evaluate(template["stagger"]["from"], scope)
        end = evaluate(template["stagger"]["to"], scope)
        share = scope["position"] / (scope["count"] - 1) if scope["count"] > 1 else 0.0
        ease = template["stagger"].get("ease", "linear")
        if ease == "in":
            share = share * share
        elif ease == "out":
            share = 1 - (1 - share) ** 2
        elif ease == "inout":
            share = share * share * (3 - 2 * share)
        elif ease != "linear":
            raise SpecError(f"stagger ease {ease!r} is not linear, in, out or inout")
        obj["born"] = round(start + share * (end - start), 3)
    else:
        born = template.get("born", 0.0)
        obj["born"] = round(evaluate(born, scope), 3) if isinstance(born, str) else round(float(born), 3)
    if template.get("dies") is not None:
        dies = template["dies"]
        obj["dies"] = round(evaluate(dies, scope), 3) if isinstance(dies, str) else round(float(dies), 3)
    # A behaviour is named after the rule it enforces, so a reader of the spec learns
    # the rule by reading the scene: this counter shows the number of cells that exist
    # at this moment, which is what is on screen, rather than a number computed ahead.
    if template.get("live_count_of"):
        obj["_live_of"] = template["live_count_of"]
    if template.get("deform"):
        obj["_deform"] = template["deform"]
    if template.get("follows"):
        obj["_follows"] = template["follows"]
    if template.get("dies_next"):
        # A run of labels that replaces itself: each one dies when the next in the same
        # run arrives, so one is alive at a time - even when the run is built from two
        # collections, which is how a counter follows a schedule split by a cue.
        obj["_dies_next"] = template["dies_next"]
        obj["_run"] = template.get("run") or template.get("in")
    source = template.get("source") or obj["id"]
    obj["source"] = _interpolate(source, scope)
    obj["source_sha256"] = source_hash(obj["source"])
    return obj


# What a camera key can say. The page reads these and nothing else, so a field
# outside this list is a bookkeeping word that would reach the act and be ignored
# there - the same defect the object property map exists to stop.
CAMERA_FIELDS = ("t", "x", "y", "zoom", "azimuth", "elevation", "perspective",
                 "distance")
CAMERA_WORDS = ("t_word", "occurrence", "scene")


def _depth_centre(objects: list[dict]) -> float:
    """The middle of the scene's depth, which is what a camera's distance is measured from."""
    deepest = 0.0
    for obj in objects:
        deform = obj.get("deform") or {}
        if deform.get("kind") != "wrap":
            continue
        amounts = [float(value) for _, value in (deform.get("amount") or [])]
        deepest = max(deepest, 2.0 * float(deform["radius"]) * max(amounts or [0.0]))
    return round(deepest / 2.0, 3)


def check_camera(keys: list[dict], objects: list[dict]) -> list[str]:
    """distance, perspective and zoom are three ways of saying how big things appear.

    They are not independent. The scale at the aim point is the focal length over the
    distance, so a key that declares all three without that relation is a camera that
    cannot exist - the same class of defect as a radius and a span that do not close.
    The check names the value that would work.

    The other impossibility is geometric: a point at or behind the camera plane has no
    image. The camera may be inside the object, so there is no floor on the distance
    other than this one, and when a key breaks it the build names the distance that
    would keep every point in front of the lens.
    """
    problems: list[str] = []
    if not keys:
        return problems
    ys = [float(o.get("y", 0)) for o in objects if isinstance(o.get("y"), (int, float))]
    y_lo, y_hi = (min(ys), max(ys)) if ys else (0.0, 0.0)
    z_hi = 0.0
    for obj in objects:
        deform = obj.get("deform") or {}
        if deform.get("kind") != "wrap":
            continue
        amounts = [float(value) for _, value in (deform.get("amount") or [])]
        z_hi = max(z_hi, 2.0 * float(deform["radius"]) * max(amounts or [0.0]))
    for key in keys:
        where = f"camera key at t={key.get('t')}"
        sees_depth = bool(key.get("azimuth")) or bool(key.get("elevation")) or z_hi > 0
        distance = key.get("distance")
        if distance is None:
            if sees_depth:
                problems.append(f"{where}: this camera sees depth, so it has to say how far "
                                f"away it is. Declare 'distance' in world units; zoom then "
                                f"means the scale at the aim point.")
            continue
        distance = float(distance)
        zoom = float(key.get("zoom", 1.0))
        perspective = float(key.get("perspective", 9000))
        wanted = zoom * distance
        if wanted and abs(perspective - wanted) > 0.02 * abs(wanted):
            problems.append(f"{where}: zoom {zoom:g} at distance {distance:g} puts the aim "
                            f"point at {wanted:.0f} on screen, but perspective is "
                            f"{perspective:g}. The focal length that agrees is "
                            f"{wanted:.0f}.")
        elevation = float(key.get("elevation") or 0.0)
        sin, cos = math.sin(elevation), math.cos(elevation)
        centre = float(key.get("aim_z") or 0.0)
        corners = [y * sin + (z - centre) * cos
                   for y in (y_lo, y_hi) for z in (0.0, z_hi)]
        deepest = min(corners)
        if distance <= 0:
            problems.append(f"{where}: distance {distance:g} is not a distance. It is measured "
                            f"from the object's centre on the view axis, so the smallest value "
                            f"that means anything is greater than zero.")
            continue
        # A camera inside the object legitimately has part of it behind the lens - that is
        # what an inside shot is. A camera outside the object that still cuts it is a
        # declaration that cannot be true.
        inside = distance < -deepest
        if distance + deepest < 1.0 and not inside:
            problems.append(f"{where}: at distance {distance:g} and elevation {elevation:g}, "
                            f"{abs(distance + deepest):.0f} of the scene falls at or behind "
                            f"the camera plane. The nearest distance that keeps every point "
                            f"in front is {1.0 - deepest:.0f}.")
    return problems


def _camera(spec: dict, names: dict, plan: dict, duration: float) -> list[dict]:
    from ..adapters.act import cue_onset

    keys = []
    for key in spec.get("camera") or []:
        unknown = sorted(set(key) - set(CAMERA_FIELDS) - set(CAMERA_WORDS))
        if unknown:
            raise SpecError(f"camera key at t={key.get('t')}: the camera does not take "
                            f"{', '.join(unknown)}. It takes: "
                            f"{', '.join(CAMERA_FIELDS)}")
        key_scene = key.get("scene") or (plan["scenes"][0]["id"] if plan["scenes"] else "")
        entry = {}
        word = key.get("t_word")
        if word:
            # One mechanism in the act: t_word is rewritten into a cue rather than kept
            # as a second way for the page to place a camera key.
            key = {k: v for k, v in key.items() if k not in ("t_word", "scene")}
            entry["t"] = round(cue_onset(word_time(plan, key_scene, word,
                                                   int(key.get("occurrence", 1)))), 3)
        key_scene = key.get("scene")
        for field, value in key.items():
            if field == "scene":
                continue
            entry[field] = evaluate(value, names) if isinstance(value, str) and is_binding(value, names) else value
        keys.append(entry)
    return keys


def load(path: str | Path) -> dict:
    import json

    return json.loads(Path(path).read_text())
