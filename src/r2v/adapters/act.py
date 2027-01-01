"""An act: one continuous visual world, and a camera moving through it.

The scene model this replaces drew one page per scene, captured it, and cut to the
next page. Every scene therefore started from nothing, and the result was a slide
deck however good each slide was. An act is the unit instead:

* objects persist. An object exists from ``born`` until ``dies`` (or the end), and a
  scene boundary is a time on the clock, not a new picture;
* the camera is explicit and moves. Zoom, pan and follow are keyframes on the world,
  so the frame is a choice rather than a fixed 16:9 window;
* text is anchored. A label names an object and inherits its position, so a word
  arrives attached to the thing it names instead of sitting on a blank field;
* transitions are transformations. Because objects outlive scenes, what changes
  between two scenes is a property of an object, not a replacement of the picture.
* a resolve keeps its ground. When one object resolves into another, the thing it
  came from stays as the ground: the curve comes down onto the cells it grew from
  and shares an edge with them. A resolve is a claim about a relationship, and a
  frame that shows two layers with a gap makes the opposite claim.
* the camera answers a question. After a camera move, something is in the frame
  that was not there, or something left it - or the emptiness is the point and the
  act says so. A push that decides only where the camera looks leaves the rest of
  the frame to chance.
* a summarising mark differs from its body in tone. A traced curve in the same red
  as the cells it traces is invisible, and coverage, quadrants and object share
  are all unchanged by a mark that is not there; ``mark_contrast`` refuses it.

Every object carries its source and that source's hash. The page refuses to build if
a hash does not match, which is the same rule as a stale artifact, enforced where it
can actually be enforced: at the object.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from ..core.util import read_json
from .svg import _js_json

KINDS = ("circle", "line", "rect", "text", "polyline")

# How long an object takes to fade in. The page reads this value rather than
# carrying its own copy, because the difference between an object's arithmetic
# onset and its perceived onset is half of it (see ``cue_onset``).
FADE_S = 0.6


def visible_onset(born_s: float, fade_s: float = FADE_S) -> float:
    """When a viewer sees an object arrive, not when it starts arriving.

    An object fades in over ``fade_s``, so it is not *there* at ``born``: it is half
    present halfway through the fade, which is the moment the eye reads as the
    arrival. Every transition in this language has this gap, and a cue set to the
    arithmetic onset therefore lands late.
    """
    return round(born_s + fade_s / 2.0, 4)


def cue_onset(word_s: float, fade_s: float = FADE_S) -> float:
    """The ``born`` time that makes an object's arrival land on a spoken word.

    This is the compensation as a computed property of the fade rather than a number
    typed into a build script: change the fade and every cue that uses this follows.
    """
    return round(word_s - fade_s / 2.0, 4)


class ActError(RuntimeError):
    """An act that cannot be drawn as written."""


def source_hash(source: str) -> str:
    return hashlib.sha256(str(source).encode("utf-8")).hexdigest()


def check_provenance(act: dict) -> list[str]:
    """Every object must carry the hash of the source it was derived from."""
    problems = []
    for obj in act.get("objects", []):
        source = obj.get("source")
        claimed = obj.get("source_sha256")
        if not source or not claimed:
            problems.append(f"{obj.get('id', '?')}: no source or no source_sha256")
        elif source_hash(source) != claimed:
            problems.append(
                f"{obj.get('id', '?')}: source hash {claimed[:12]} does not match the "
                f"source it carries ({source_hash(source)[:12]})"
            )
    return problems


def _interp(keys: list[dict], t: float, fields: tuple[str, ...]) -> dict:
    """Linear interpolation of the camera between keyframes."""
    if not keys:
        return {field: 0.0 for field in fields}
    ordered = sorted(keys, key=lambda key: float(key.get("t", 0.0)))
    if t <= float(ordered[0].get("t", 0.0)):
        return {field: float(ordered[0].get(field, 0.0)) for field in fields}
    if t >= float(ordered[-1].get("t", 0.0)):
        return {field: float(ordered[-1].get(field, 0.0)) for field in fields}
    for before, after in zip(ordered, ordered[1:]):
        start, end = float(before.get("t", 0.0)), float(after.get("t", 0.0))
        if start <= t <= end:
            span = max(1e-6, end - start)
            frac = (t - start) / span
            frac = frac * frac * (3 - 2 * frac)  # ease both ends
            return {field: float(before.get(field, 0.0))
                    + (float(after.get(field, 0.0)) - float(before.get(field, 0.0))) * frac
                    for field in fields}
    return {field: float(ordered[-1].get(field, 0.0)) for field in fields}


def _text_box(obj: dict) -> tuple[float, float, float, float]:
    size = float(obj.get("size", 24))
    text = str(obj.get("text", ""))
    width = size * 0.62 * max(1, len(text))
    height = size * 1.1
    x = float(obj.get("x", 0))
    y = float(obj.get("y", 0)) - height * 0.78
    return x, y, width, height


def screen_overlap(act: dict, width: int, height: int, samples: int = 12,
                   sliver: float = 0.005) -> list[str]:
    """Screen-space text without a backing must not sit on top of the world.

    The rule the act model needs: what must stay legible is in screen space and
    never enters the camera transform, and what is being examined is in world space.
    A camera can then push to 2.6x without the counter landing on the object. This
    check is what makes the rule enforceable rather than a habit: an unbacked
    screen-space label that the world runs underneath fails the build.
    """
    duration = float(act.get("duration_s") or 0.0)
    camera = act.get("camera") or []
    problems: list[str] = []
    screen_text = [obj for obj in act.get("objects", [])
                   if obj.get("type") == "text" and obj.get("space") == "screen"
                   and obj.get("backing") is False]
    if not screen_text:
        return problems
    world = [obj for obj in act.get("objects", []) if obj.get("space") != "screen"]
    for index in range(samples):
        when = duration * (index + 0.5) / samples
        cam = _interp(camera, when, ("x", "y", "zoom"))
        zoom = cam.get("zoom", 1.0) or 1.0
        tx = width / 2 - cam.get("x", 0.0) * zoom
        ty = height / 2 - cam.get("y", 0.0) * zoom
        boxes = []
        for obj in world:
            if obj.get("born", 0) > when or obj.get("dies", duration) <= when:
                continue
            if obj.get("type") == "circle":
                cx, cy = float(obj.get("x", 0)) * zoom + tx, float(obj.get("y", 0)) * zoom + ty
                r = float(obj.get("r", 6)) * zoom
                boxes.append((cx - r, cy - r, 2 * r, 2 * r))
            elif obj.get("type") == "line":
                x1, y1 = float(obj.get("x1", 0)) * zoom + tx, float(obj.get("y1", 0)) * zoom + ty
                x2, y2 = float(obj.get("x2", 0)) * zoom + tx, float(obj.get("y2", 0)) * zoom + ty
                boxes.append((min(x1, x2), min(y1, y2), abs(x2 - x1) + 2, abs(y2 - y1) + 2))
            elif obj.get("type") == "rect":
                boxes.append((float(obj.get("x", 0)) * zoom + tx, float(obj.get("y", 0)) * zoom + ty,
                              float(obj.get("w", 0)) * zoom, float(obj.get("h", 0)) * zoom))
        for label in screen_text:
            lx, ly, lw, lh = _text_box(label)
            covered = 0.0
            for bx, by, bw, bh in boxes:
                ox = max(0.0, min(lx + lw, bx + bw) - max(lx, bx))
                oy = max(0.0, min(ly + lh, by + bh) - max(ly, by))
                covered += ox * oy
            share = min(1.0, covered / max(1.0, lw * lh))
            if share > sliver:
                problems.append(
                    f"{label.get('id', '?')}: screen-space text is {share:.0%} covered by world "
                    f"objects at t={when:.1f}s - give it a backing plate or move it into the world"
                )
                break
    return problems


def _luminance(colour: str) -> float:
    """Relative luminance of a #RGB or #RRGGBB colour, WCAG form."""
    text = str(colour or "").strip().lstrip("#")
    if len(text) == 3:
        text = "".join(char * 2 for char in text)
    if len(text) not in (6, 8):
        raise ActError(f"{colour!r} is not a hex colour")
    channels = []
    for index in range(0, 6, 2):
        value = int(text[index:index + 2], 16) / 255.0
        channels.append(value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4)
    return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]


def contrast_ratio(one: str, other: str) -> float:
    """WCAG contrast ratio between two colours, 1.0 when they are the same tone."""
    first, second = _luminance(one), _luminance(other)
    lighter, darker = max(first, second), min(first, second)
    return (lighter + 0.05) / (darker + 0.05)


def _num(value, default: float = 0.0) -> float:
    """A declared value as a number. An anchored property has none until the frame is drawn,
    so the element is built at the default and the resolver writes the real one."""
    if isinstance(value, dict):
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _static_number(by_id: dict, value, default: float = 0.0) -> float:
    """A number for a build-time check, following an anchor to the value it names.

    An anchored endpoint has no position of its own, but the object it points at has a
    declared one, and that is enough to ask where the mark sits for a tone check.
    """
    seen = set()
    while isinstance(value, dict) and value.get("anchor"):
        name = value.get("anchor")
        if name in seen or name not in by_id:
            return default
        seen.add(name)
        value = by_id[name].get(value.get("field"), default)
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _mark_samples(obj: dict, by_id: dict | None = None) -> list[tuple[float, float]]:
    by_id = by_id or {}
    if obj.get("type") == "circle":
        return [(_static_number(by_id, obj.get("x")), _static_number(by_id, obj.get("y")))]
    if obj.get("type") == "line":
        x1, y1 = _static_number(by_id, obj.get("x1")), _static_number(by_id, obj.get("y1"))
        x2, y2 = _static_number(by_id, obj.get("x2")), _static_number(by_id, obj.get("y2"))
        steps = 12
        return [(x1 + (x2 - x1) * i / steps, y1 + (y2 - y1) * i / steps) for i in range(steps + 1)]
    return []


def mark_contrast(act: dict, min_ratio: float = 3.0, edge: float = 3.0) -> list[str]:
    """A mark that summarises a body must differ from that body in tone.

    The rule this check exists for: a traced curve drawn in the same red as the
    cells it traces is invisible in the frame and invisible to every other gate -
    coverage, quadrants and object share are unchanged by a mark that is not
    there. Tone is the only thing that separates a summary from its body, so the
    build refuses a mark whose contrast against any body it sits on (or shares an
    edge with) falls below ``min_ratio``.
    """
    problems: list[str] = []
    bodies = [obj for obj in act.get("objects", [])
              if obj.get("type") == "rect" and obj.get("space") != "screen"]
    marks = [obj for obj in act.get("objects", [])
             if obj.get("type") in ("line", "circle") and obj.get("space") != "screen"]
    for mark in marks:
        tone = mark.get("stroke") if mark.get("type") == "line" else mark.get("fill")
        if not tone:
            continue
        samples = _mark_samples(mark, {obj.get("id"): obj for obj in act.get("objects", [])})
        worst = None
        for body in bodies:
            fill = body.get("fill")
            if not fill:
                continue
            bx, by = float(body.get("x", 0)), float(body.get("y", 0))
            bw, bh = float(body.get("w", 0)), float(body.get("h", 0))
            touches = any(bx - edge <= x <= bx + bw + edge and by - edge <= y <= by + bh + edge
                          for x, y in samples)
            if not touches:
                continue
            ratio = contrast_ratio(tone, fill)
            if worst is None or ratio < worst[0]:
                worst = (ratio, body.get("id", "?"), fill)
        if worst is not None and worst[0] < min_ratio:
            problems.append(
                f"{mark.get('id', '?')}: {mark.get('type')} in {tone} sits on "
                f"{worst[1]} in {worst[2]} at {worst[0]:.2f}:1 contrast - a mark that "
                f"summarises a body must differ from it in tone (needs {min_ratio:.1f}:1)"
            )
    return problems


ANIMATED = ("x", "y", "r", "text", "fill", "stroke-width", "x1", "y1", "x2", "y2")

# Every property a kind understands. An unknown name is a build failure rather than a
# name the renderer silently ignores: a circle given `x` was drawn at the origin and
# nothing complained, which cost a scene and two reviews.
COMMON_FIELDS = {"id", "type", "born", "dies", "source", "source_sha256", "space",
                 "keys", "opacity", "backing", "deform"}
KIND_FIELDS = {
    "circle": {"x", "y", "r", "fill", "stroke", "stroke-width"},
    "rect": {"x", "y", "w", "h", "rx", "fill", "stroke", "stroke-width"},
    "line": {"x1", "y1", "x2", "y2", "stroke", "width", "head"},
    "text": {"x", "y", "size", "fill", "weight", "text", "format"},
    "polyline": {"points", "stroke", "width", "fill", "resolves"},
}


# What the camera's projection can carry. Everything else a kind owns - a width, a
# height, a line's endpoints, a polyline's points - is a size or a pair of points, and
# the projection has nowhere to put it. A keyed property outside this set in an act with
# a projecting camera used to be read and dropped, so the element kept its built size and
# a growing bar rendered as a stub that looked deliberate.
PROJECTED = ("x", "y", "r")


def act_is_three_d(act: dict) -> bool:
    for key in act.get("camera") or []:
        if key.get("azimuth") or key.get("elevation"):
            return True
    return any(obj.get("deform") for obj in act.get("objects") or [])


def check_fields(act: dict) -> list[str]:
    """A property the kind does not know is a failure, with the valid names listed."""
    problems = []
    three_d = act_is_three_d(act)
    for obj in act.get("objects", []):
        kind = obj.get("type")
        allowed = COMMON_FIELDS | KIND_FIELDS.get(kind, set())
        unknown = sorted(key for key in obj
                         if key not in allowed and not key.startswith(("from_", "to_")))
        if unknown:
            problems.append(
                f"{obj.get('id', '?')}: a {kind} does not have {', '.join(unknown)}. "
                f"It has: {', '.join(sorted(allowed))}")
        keyable = KIND_FIELDS.get(kind, set()) | {"opacity"}
        for name in sorted(obj.get("keys") or {}):
            if name not in keyable:
                problems.append(
                    f"{obj.get('id', '?')}: a {kind} cannot be keyed on {name!r}. "
                    f"It can be keyed on: {', '.join(sorted(keyable))}")
            elif name == "points" and any(isinstance(value, (int, float))
                                          for _, value in (obj["keys"][name] or [])):
                problems.append(
                    f"{obj.get('id', '?')}: a polyline's 'points' is a list of points, and this "
                    f"track holds numbers. A keyed points track has to hold point lists.")
            elif three_d and name not in PROJECTED:
                problems.append(
                    f"{obj.get('id', '?')}: {name!r} is keyed, but this act has a camera that "
                    f"projects, and the projection carries only {', '.join(PROJECTED)}. A keyed "
                    f"{name} would be read and dropped, and the element would keep the size it "
                    f"was built with.")
    return problems


MEASURES = ("at", "along", "turn")


def check_measures(act: dict) -> list[str]:
    """at, along and turn are geometry: a place on a series and a reach along it.

    A tangent declared "along": "tangent_len" - a string naming a data key - expanded to
    the datum, reached the page as a string, and the multiply turned every coordinate
    into NaN. The line drew nothing, nothing clipped, nothing was refused, and the frame
    looked like a design choice. So a measure that is not a finite number is a build
    failure here, and the message says it is geometry rather than a binding.
    """
    problems = []

    def one(where: str, key: str, value) -> None:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            problems.append(
                f"{where}.{key}: {value!r} is not a number. {key} is geometry - a place on "
                f"a series or a reach along it - rather than a binding: write a number, or "
                f"an expression that comes out as one.")
        elif value != value or value in (float("inf"), float("-inf")):
            problems.append(f"{where}.{key}: {value!r} is not a finite number.")

    for obj in act.get("objects") or []:
        oid = obj.get("id", "?")
        for key in MEASURES:
            if key in obj:
                one(oid, key, obj[key])
        # A sample carries its own measures: where on the series, how far along its
        # tangent, and which way the mark turns. That is where a string naming a datum
        # reached the renderer and turned every coordinate into NaN.
        for key, value in obj.items():
            if isinstance(value, dict) and "sample" in value:
                for measure in MEASURES:
                    if measure in value:
                        one(f"{oid}.{key}", measure, value[measure])
    return problems


def check_resolves(act: dict) -> list[str]:
    """A resolve keeps its ground: the source is still there and the two share an edge.

    ADR 0006 states the rule and nothing has ever checked it; the learning act was fixed
    by hand. The declaration says which objects a thing resolves, so the relationship is
    measurable: every point of the resolver has to touch one of them, and none of them may
    be gone by the time the resolver arrives. Two layers with a gap between them make the
    opposite claim - that the curve is a separate thing that happens to be nearby.
    """
    problems: list[str] = []
    by_id = {obj.get("id"): obj for obj in act.get("objects", [])}
    for obj in act.get("objects", []):
        members = obj.get("resolves")
        if not members:
            continue
        where = obj.get("id", "?")
        gone = [name for name in members
                if float((by_id.get(name) or {}).get("dies", act.get("duration_s", 0.0)))
                <= float(obj.get("born", 0.0))]
        if gone:
            problems.append(f"{where}: resolves {', '.join(sorted(gone)[:3])}, which is gone by "
                            f"{obj.get('born', 0.0)}s. A resolve keeps its ground: the source is "
                            f"still on screen when the thing that grew from it arrives.")
            continue
        points = obj.get("points") or []
        if not points:
            continue
        worst = None
        for index, point in enumerate(points):
            nearest = None
            for name in members:
                member = by_id.get(name)
                if not member:
                    continue
                gap = _distance_to_box(float(point[0]), float(point[1]), member)
                if nearest is None or gap < nearest:
                    nearest = gap
            if nearest is not None and (worst is None or nearest > worst[1]):
                worst = (index, nearest)
        if worst and worst[1] > _RESOLVE_GAP:
            problems.append(f"{where}: point {worst[0]} is {worst[1]:.1f} from the nearest of the "
                            f"{len(members)} objects it resolves, so the two do not share an edge. "
                            f"A resolve keeps its ground: the thing it came from stays on screen "
                            f"and the two touch.")
    return problems


# How far a resolving point may sit from the object it resolves and still be touching it.
_RESOLVE_GAP = 2.0


def _distance_to_box(x: float, y: float, obj: dict) -> float:
    left, top = float(obj.get("x", 0)), float(obj.get("y", 0))
    right, bottom = left + float(obj.get("w", 0)), top + float(obj.get("h", 0))
    dx = max(left - x, 0.0, x - right)
    dy = max(top - y, 0.0, y - bottom)
    return (dx * dx + dy * dy) ** 0.5


def check_heads(act: dict) -> list[str]:
    """An arrow is a line with a head, and the head has to be a head.

    A06 is the tangent at a sample plus a direction, so the head is the thing that makes
    it an arrow rather than a stroke. It is part of the line - one object, one source, one
    hash - which is why it is a property and not two more lines that happen to meet.
    """
    problems: list[str] = []
    three_d = act_is_three_d(act)
    for obj in act.get("objects", []):
        head = obj.get("head")
        if not head:
            continue
        where = obj.get("id", "?")
        if obj.get("type") != "line":
            problems.append(f"{where}: a {obj.get('type')} has no head. A head belongs to a line.")
            continue
        length = head.get("length")
        if not isinstance(length, (int, float)) or length <= 0:
            problems.append(f"{where}.head: length {length!r} is not a length. A head needs a "
                            f"positive length in world units.")
        angle = head.get("angle", 0.45)
        if not isinstance(angle, (int, float)) or not 0 < float(angle) <= 1.5708:
            problems.append(f"{where}.head: angle {angle!r} is outside a head. The angle is the "
                            f"half-angle between the shaft and one side of the head, greater "
                            f"than 0 and at most 1.5708 radians.")
        if three_d:
            problems.append(f"{where}: this act has a camera that projects, and a line's "
                            f"endpoints are not projected in one, so a head here would be drawn "
                            f"on a shaft that is already in the wrong place. An arrow belongs in "
                            f"a flat act for now.")
    return problems


def format_number(value, fmt: dict | None = None) -> str:
    """A number as a text object shows it: the number itself, or the format's version.

    A17 shows rates from the ledger as 99.6% and 49.7%. Without a format a keyed text
    track could only round to an integer, so the scene either lied about the figure or
    typed the decimal as a string and lost the link to the ledger.
    """
    from decimal import Decimal, ROUND_HALF_UP

    fmt = fmt or {}
    scale = float(fmt.get("scale", 1))
    decimals = int(fmt.get("decimals", 0))
    suffix = str(fmt.get("suffix", ""))
    number = float(value) * scale
    if not fmt:
        return f"{number:.12g}" + suffix
    rounded = Decimal(repr(number)).quantize(Decimal(1).scaleb(-decimals),
                                             rounding=ROUND_HALF_UP)
    return f"{rounded}{suffix}"


# The page rounds the same way as format_number above: ties away from zero, from the
# decimal the number actually is. A static frame and a keyed one disagreeing on the last
# digit is the kind of defect that only shows in a render.
_FORMAT_JS = """
  function r2vFormat(value, format) {
    const fmt = format || {};
    const scale = Number(fmt.scale == null ? 1 : fmt.scale);
    const decimals = Number(fmt.decimals == null ? 0 : fmt.decimals);
    const suffix = fmt.suffix == null ? '' : String(fmt.suffix);
    const number = Number(value) * scale;
    if (!format) return String(Number(number.toPrecision(12))) + suffix;
    const p = Math.pow(10, decimals);
    const magnitude = Math.abs(number) * p;
    const rounded = Math.sign(number) * Math.round(Number(magnitude.toPrecision(12))) / p;
    return rounded.toFixed(decimals) + suffix;
  }
"""


def _with_keys(obj: dict) -> dict:
    """One mechanism for a change over time: a property is a list of keyframes.

    A from/to pair is the two-keyframe case, so the page has one code path and a spec
    may write either. Without this an object could only interpolate between two states,
    which is why a travelling object could not be declared at all.
    """
    keys = dict(obj.get("keys") or {})
    for field in ANIMATED:
        start = obj.get("from_" + field)
        end = obj.get("to_" + field)
        if start is None or end is None or field in keys:
            continue
        begin = float(obj.get("from_at", obj.get("born", 0.0)))
        finish = float(obj.get("to_at", obj.get("dies", begin)))
        keys[field] = [[begin, start], [finish, end]]
    if keys:
        obj = {**obj, "keys": keys}
    return obj


# Strings other than the drawn text are written into markup attributes and CSS.
# None of them has a reason to carry markup, so one that does is refused.
_MARKUP = ("<", ">", '"')
_FREE_TEXT_KEYS = {"text", "source"}


def check_markup(value, path: str = "act", key: str = "") -> list[str]:
    """Every attribute-bound string that could leave its attribute."""
    if isinstance(value, dict):
        return [p for k, v in value.items() for p in check_markup(v, f"{path}.{k}", k)]
    if isinstance(value, list):
        return [p for i, v in enumerate(value) for p in check_markup(v, f"{path}[{i}]", key)]
    if isinstance(value, str) and key not in _FREE_TEXT_KEYS and any(c in value for c in _MARKUP):
        return [f"{path} contains markup characters"]
    return []


def build_act_page(act: dict, identity: dict, width: int, height: int,
                   scale: float = 1.0, strict: bool = True,
                   clock: dict | None = None) -> tuple[str, dict]:
    """One self-contained page for the whole act. ``window.seek(t)`` renders any moment."""
    problems = check_markup({"objects": act.get("objects") or [],
                             "palette": act.get("palette") or {}, "identity": identity})
    if problems:
        raise ActError("the act carries markup where a value belongs:\n  " + "\n  ".join(problems))
    problems = check_provenance(act)
    if problems:
        raise ActError("the act's objects do not match their sources:\n  " + "\n  ".join(problems))
    problems = check_fields(act)
    if problems:
        raise ActError("the act names properties nothing understands:\n  " + "\n  ".join(problems))
    problems = check_measures(act)
    if problems:
        raise ActError("the act's measures are not numbers:\n  " + "\n  ".join(problems))
    problems = check_resolves(act)
    if problems:
        raise ActError("the act's resolves do not resolve:\n  " + "\n  ".join(problems))
    problems = check_heads(act)
    if problems:
        raise ActError("the act's heads do not resolve:\n  " + "\n  ".join(problems))
    # A camera keyed to a word is only as good as the word still being there: a
    # re-recorded line moves every cue on it, and a move that drifts is a defect
    # nobody sees by watching. Refuse instead.
    from .clock import ClockError, build_clock, check_cues, resolve_camera

    if any("t_word" in key for key in act.get("camera") or []):
        if clock is None and act.get("narration"):
            clock = build_clock(act["narration"], act)
        if clock is None:
            raise ActError("the act keys camera moves to words but carries no narration clock")
        problems = check_cues(act, clock)
        if problems:
            raise ActError("the act's camera is keyed to words that are not there:\n  "
                           + "\n  ".join(problems))
        act = {**act, "camera": resolve_camera(act, clock)}
    if strict:
        overlaps = screen_overlap(act, width, height)
        if overlaps:
            raise ActError("the act's screen space is not legible:\n  " + "\n  ".join(overlaps))
        faint = mark_contrast(act)
        if faint:
            raise ActError("the act's marks cannot be told from what they mark:\n  "
                           + "\n  ".join(faint))

    objects = act.get("objects") or []
    duration = float(act.get("duration_s") or 0.0)
    if duration <= 0:
        raise ActError("an act needs duration_s")
    # The declaration is the truth: a palette in the act wins over the channel identity,
    # which is only a default. A spec that sets a dark ground and gets cream is a spec
    # that does not describe the scene.
    palette = act.get("palette") or {}
    ink = palette.get("ink") or identity.get("ink", "#1B1B19")
    dim = palette.get("dim") or identity.get("ink_dim", "#6B6459")
    accent = palette.get("accent") or identity.get("accent", "#C2452D")
    ground = palette.get("ground") or identity.get("ground", "#F4F1EA")
    font = (identity.get("fonts") or {}).get("body", "DejaVu Sans")

    world_parts: list[str] = []
    screen_parts: list[str] = []
    for obj in objects:
        kind = obj.get("type")
        oid = obj["id"]
        parts = screen_parts if obj.get("space") == "screen" else world_parts
        if kind not in KINDS:
            raise ActError(f"{oid}: type {kind!r} is not one of {KINDS}")
        if kind == "circle":
            # The checker accepted a stroke and the builder dropped it, so a stroked ring
            # rendered as nothing at all. A circle with a stroke and no fill is a ring,
            # and that is a shape an act asks for.
            stroke = (f' stroke="{obj["stroke"]}" '
                      f'stroke-width="{float(obj.get("stroke-width", 2)):.1f}"'
                      if obj.get("stroke") else "")
            fill = obj.get("fill", "none" if obj.get("stroke") else ink)
            parts.append(
                f'<circle id="{oid}" cx="{_num(obj.get("x")):.1f}" '
                f'cy="{_num(obj.get("y")):.1f}" r="{_num(obj.get("r"), 6):.1f}" '
                f'fill="{fill}"{stroke} opacity="0"/>')
        elif kind == "line":
            parts.append(
                f'<line id="{oid}" x1="{_num(obj.get("x1")):.1f}" '
                f'y1="{_num(obj.get("y1")):.1f}" x2="{_num(obj.get("x2")):.1f}" '
                f'y2="{_num(obj.get("y2")):.1f}" stroke="{obj.get("stroke", accent)}" '
                f'stroke-width="{float(obj.get("width", 2)):.1f}" '
                f'stroke-opacity="{float(obj.get("opacity", 0.35)):.2f}" opacity="0"/>')
            # An arrow is one object with a head, not three strokes that happen to meet.
            # The head follows the shaft wherever its end goes - keyed, anchored or
            # sampled - because it is computed from the shaft's own endpoints each frame.
            if obj.get("head"):
                for suffix in ("a", "b"):
                    parts.append(
                        f'<line id="{oid}__head_{suffix}" x1="0" y1="0" x2="0" y2="0" '
                        f'stroke="{obj.get("stroke", accent)}" '
                        f'stroke-width="{float(obj.get("width", 2)):.1f}" '
                        f'stroke-opacity="{float(obj.get("opacity", 0.35)):.2f}" '
                        f'stroke-linecap="round" opacity="0"/>')
        elif kind == "polyline":
            points = obj.get("points") or []
            if len(points) < 2:
                raise ActError(f"{oid}: a polyline needs at least two points")
            # One object, one source, one hash, however many segments it draws.
            coords = " ".join(f"{float(point[0]):.1f},{float(point[1]):.1f}" for point in points)
            parts.append(
                f'<polyline id="{oid}" points="{coords}" fill="none" '
                f'stroke="{obj.get("stroke", ink)}" stroke-width="{float(obj.get("width", 3)):.1f}" '
                f'stroke-opacity="{float(obj.get("opacity", 1.0)):.2f}" '
                f'stroke-linecap="round" stroke-linejoin="round" opacity="0"/>')
        elif kind == "rect":
            parts.append(
                f'<rect id="{oid}" x="{float(obj.get("x", 0)):.1f}" '
                f'y="{float(obj.get("y", 0)):.1f}" width="{float(obj.get("w", 100)):.1f}" '
                f'height="{float(obj.get("h", 100)):.1f}" rx="{float(obj.get("rx", 0)):.1f}" '
                f'fill="{obj.get("fill", accent)}"'
                + (f' stroke="{obj["stroke"]}" '
                   f'stroke-width="{float(obj.get("stroke-width", 2)):.1f}"'
                   if obj.get("stroke") else "")
                + ' opacity="0"/>')
        else:
            declared = obj.get("text", "")
            if isinstance(declared, (int, float)) and not isinstance(declared, bool):
                if declared != declared or declared in (float("inf"), float("-inf")):
                    raise ActError(f"{oid}: its text is {declared!r}, which is not a number. "
                                   f"A figure that is not a number is not a figure, and a "
                                   f"frame reading NaN is a frame that lies.")
                declared = format_number(declared, obj.get("format"))
            if obj.get("space") == "screen" and obj.get("backing") is not False:
                # Legible text needs a ground of its own: the world may be moving
                # under it, and a numeral over a mesh is unreadable at 2.6x.
                box_w = float(obj.get("size", 24)) * 0.62 * max(1, len(str(declared)))
                box_h = float(obj.get("size", 24)) * 1.35
                parts.append(
                    f'<rect id="{oid}__backing" x="{float(obj.get("x", 0)) - 12:.1f}" '
                    f'y="{float(obj.get("y", 0)) - box_h * 0.82:.1f}" '
                    f'width="{box_w + 24:.1f}" height="{box_h:.1f}" fill="{ground}" opacity="0"/>')
            parts.append(
                f'<text id="{oid}" x="{float(obj.get("x", 0)):.1f}" '
                f'y="{float(obj.get("y", 0)):.1f}" font-family="{font}" '
                f'font-size="{float(obj.get("size", 24)):.0f}" fill="{obj.get("fill", ink)}" '
                f'font-weight="{obj.get("weight", "400")}" opacity="0">'
                f'{_escape(str(declared))}</text>')

    schedule = _js_json([_with_keys({key: value for key, value in obj.items() if key != "source"})
                           for obj in objects])
    camera = _js_json(act.get("camera") or [])
    scenes = _js_json(act.get("scenes") or [])
    ramps_clamped = _js_json(act.get("ramp_clamped") or [])
    page = f"""<!doctype html>
<html><head><meta charset="utf-8"><title>act</title>
<style>
  html, body {{ margin: 0; padding: 0; background: {ground}; overflow: hidden; }}
  .r2v-frame {{ width: {width}px; height: {height}px; position: relative;
                transform: scale({scale}); transform-origin: top left; }}
  svg {{ position: absolute; inset: 0; }}
</style></head>
<body><div class="r2v-frame"><svg id="r2v-svg" xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}"
 viewBox="0 0 {width} {height}"><g id="r2v-camera">{''.join(world_parts)}</g><g id="r2v-screen">{''.join(screen_parts)}</g></svg></div>
<script>
  const WIDTH = {width}, HEIGHT = {height}, DURATION = {duration};
  const OBJECTS = {schedule};
  const OBJECTS_BY_ID = {{}};
  for (const obj of OBJECTS) OBJECTS_BY_ID[obj.id] = obj;
  const CAMERA = {camera};
  const SCENES = {scenes};
  const RAMP = {FADE_S};
  const RAMPS_CLAMPED = {ramps_clamped};
  let CLIPPED = 0, CLAMPED = 0;
  // An object whose position resolved to something that is not a number is not on the
  // frame, and every other signal in the pipeline still says the render succeeded. The
  // ids are collected here so the capture can fail the run and name them.
  let UNRESOLVED = new Set();
  function badPosition(el) {{
    if (!el) return false;
    for (const name of ['cx', 'cy', 'x', 'y', 'x1', 'y1', 'x2', 'y2', 'r', 'width',
                        'height', 'points']) {{
      const raw = el.getAttribute(name);
      if (raw == null) continue;
      for (const part of String(raw).split(/[ ,]+/)) {{
        if (part === '') continue;
        if (!Number.isFinite(Number(part))) return true;
      }}
    }}
    return false;
  }}
  const MAX_DOT_R = Math.min(WIDTH, HEIGHT) / 12;
  const svg = document.getElementById('r2v-svg');
  const cameraGroup = document.getElementById('r2v-camera');

  function interp(keys, t) {{
    if (!keys.length) return {{x: 0, y: 0, zoom: 1}};
    const ordered = keys.slice().sort((a, b) => a.t - b.t);
    if (t <= ordered[0].t) return ordered[0];
    if (t >= ordered[ordered.length - 1].t) return ordered[ordered.length - 1];
    for (let i = 0; i < ordered.length - 1; i += 1) {{
      const a = ordered[i], b = ordered[i + 1];
      if (t >= a.t && t <= b.t) {{
        let f = (t - a.t) / Math.max(1e-6, b.t - a.t);
        f = f * f * (3 - 2 * f);
        // Every numeric field interpolates, not a fixed list: a camera that silently
        // dropped azimuth and elevation was a camera with two kinds of key.
        const out = {{}};
        for (const key of new Set([...Object.keys(a), ...Object.keys(b)])) {{
          if (key === 't') continue;
          const av = a[key] ?? (key === 'zoom' ? 1 : 0);
          const bv = b[key] ?? (key === 'zoom' ? 1 : 0);
          out[key] = (typeof av === 'number' && typeof bv === 'number') ? av + (bv - av) * f : bv;
        }}
        return out;
      }}
    }}
    return ordered[ordered.length - 1];
  }}

{_FORMAT_JS}
  window.sceneAt = function (t) {{
    let current = null;
    for (const scene of SCENES) {{
      if (t >= scene.start_s && t < scene.end_s) current = scene;
    }}
    return current ? current.id : null;
  }};

  // A property as a track: piecewise, eased, clamped at both ends.
  function trackAt(track, t, fallback) {{
    if (!track || !track.length) return fallback;
    // A figure that never changes is one keyframe, and it holds. A track used to need
    // two points to be read at all, so a single key was skipped and the value it held
    // was never drawn - the one answer that is wrong is silence.
    if (track.length === 1) return track[0][1];
    // A word or a colour does not interpolate: it changes at a keyframe's own time. The
    // midpoint rule put a cut between two keys - keys at 0.0 and 2.9 changed at 1.45 -
    // and two keys at one instant landed a frame late, so a cut could not land on a
    // spoken word.
    if (typeof track[0][1] !== 'number') {{
      let value = track[0][1];
      for (let i = 0; i < track.length; i += 1) if (t >= track[i][0]) value = track[i][1];
      return value;
    }}
    if (t <= track[0][0]) return track[0][1];
    for (let i = 0; i < track.length - 1; i += 1) {{
      const t0 = track[i][0], v0 = track[i][1], t1 = track[i + 1][0], v1 = track[i + 1][1];
      if (t >= t0 && t <= t1) {{
        let q = (t - t0) / Math.max(1e-6, t1 - t0);
        q = q * q * (3 - 2 * q);
        return (typeof v0 === 'number' && typeof v1 === 'number') ? v0 + (v1 - v0) * q
                                                                 : (q >= 0.5 ? v1 : v0);
      }}
    }}
    return track[track.length - 1][1];
  }}

  // A deformation maps a world point to a point in space: x and y on the sheet, z away
  // from the viewer. It is geometry, not a look: what the frame shows is the camera's
  // projection of it, so a deformation and a camera cannot disagree about the viewpoint.
  function deformed(obj, t, x, y) {{
    const d = obj.deform;
    if (!d) return [x, y, 0];
    const amount = trackAt(d.amount, t, 0);
    const radius = d.radius, centre = d.centre;
    // The span says how much of a turn the sheet covers; the radius says how big that
    // turn is. One number could not say both, which is how two renderers disagreed
    // silently about the same declaration.
    const span = d.span ?? 1.0;
    const along = x - centre;
    const theta = (2 * Math.PI * span) * along / (d.width || (2 * Math.PI * radius));
    // Blend the flat sheet and the wrapped one, so amount 0 is the sheet exactly where
    // it was and amount 1 is the full curl. Folding by angle alone collapses every point
    // onto the axis at amount 0, which is what an early version did.
    return [centre + (1 - amount) * along + amount * radius * Math.sin(theta),
            y,
            amount * radius * (1 - Math.cos(theta))];
  }}

  function project(point, cam) {{
    const az = cam.azimuth ?? 0, el = cam.elevation ?? 0;
    const perspective = cam.perspective ?? 9000;
    const zoom = cam.zoom ?? 1;
    // distance is measured from the object's own centre on the view axis, not from the
    // plane the sheet started in, so a distance smaller than the object's radius puts the
    // camera inside it - the shot the take ends on.
    const dz = (point[2] || 0) - (cam.aim_z ?? 0);
    const dx = point[0] - (cam.x ?? 0), dy = point[1] - (cam.y ?? 0);
    const rx = dx * Math.cos(az) + dz * Math.sin(az);
    const rz = -dx * Math.sin(az) + dz * Math.cos(az);
    const sy = dy * Math.cos(el) - rz * Math.sin(el);
    const depth = dy * Math.sin(el) + rz * Math.cos(el);
    // Three numbers say how big things appear, and they are not free of each other.
    // distance is where the camera sits on the view axis, perspective is its focal
    // length, and zoom is the scale at the aim point - so zoom = perspective / distance
    // and the build refuses a camera whose three disagree. distance may be smaller than
    // the object: that is the only way a camera gets inside a tube and looks along it.
    // A camera with no distance keeps the old reading, one focal length away.
    // A point at or behind the camera plane has no image. Dividing anyway draws it
    // mirrored and enormous, a plausible-looking frame of nothing, so the projection
    // refuses and the caller counts what it refused.
    const fromCamera = (cam.distance == null ? perspective : cam.distance) + depth;
    if (fromCamera < 1) return null;
    const k = perspective / fromCamera;
    return [WIDTH / 2 + rx * k, HEIGHT / 2 + sy * k, k];
  }}

  // An anchor is a property that resolves to another object's value at this instant:
  // "the point of node k". It resolves through the target's own track, so an edge follows
  // a node that moves, and a chain resolves until it reaches something that holds a value.
  function valueOf(id, key, t, seen) {{
    const obj = OBJECTS_BY_ID[id];
    if (!obj) return undefined;
    const track = (obj.keys || {{}})[key];
    let value = (track && track.length > 1) ? trackAt(track, t, track[track.length - 1][1])
                                            : obj[key];
    if (value && typeof value === 'object' && value.anchor) {{
      const token = id + '.' + key;
      if (seen.indexOf(token) >= 0) return undefined;
      seen.push(token);
      return valueOf(value.anchor, value.field, t, seen);
    }}
    return value;
  }}

  // A value at a point on a series: walk the polyline by fraction of its length, take the
  // point there, and optionally step along the tangent - which is what a tangent line and
  // an arrow head both are.
  function sampleValue(id, at, field, along, turn) {{
    const series = OBJECTS_BY_ID[id];
    if (!series || !series.points || series.points.length < 2) return undefined;
    const pts = series.points;
    const lengths = [];
    let total = 0;
    for (let i = 0; i < pts.length - 1; i += 1) {{
      const d = Math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]);
      lengths.push(d);
      total += d;
    }}
    if (!(total > 0)) return undefined;
    let want = Math.min(1, Math.max(0, at == null ? 0 : at)) * total;
    let index = 0;
    while (index < lengths.length - 1 && want > lengths[index]) {{
      want -= lengths[index];
      index += 1;
    }}
    const a = pts[index], b = pts[index + 1];
    const segment = lengths[index] || 1;
    const q = Math.min(1, Math.max(0, want / segment));
    const px = a[0] + (b[0] - a[0]) * q, py = a[1] + (b[1] - a[1]) * q;
    if (field === 'slope') return (b[0] - a[0]) === 0 ? undefined : (b[1] - a[1]) / (b[0] - a[0]);
    let ux = (b[0] - a[0]) / segment, uy = (b[1] - a[1]) / segment;
    if (turn) {{
      const c = Math.cos(turn), s2 = Math.sin(turn);
      const rx = ux * c - uy * s2;
      uy = ux * s2 + uy * c;
      ux = rx;
    }}
    const step = along || 0;
    return (field === 'x' ? px : py) + step * (field === 'x' ? ux : uy);
  }}

  // A property may be a plain value, a keyframe track, an anchor into another object, or a
  // sample of a series. One resolver, so a new source of a value is one function.
  function resolveProperty(declared, t) {{
    if (!declared || typeof declared !== 'object') return declared;
    if (declared.anchor) return valueOf(declared.anchor, declared.field, t, []);
    if (declared.sample) return sampleValue(declared.sample, declared.at, declared.field,
                                            declared.along, declared.turn);
    return declared;
  }}

  window.seek = function (t) {{
    CLIPPED = 0;
    CLAMPED = 0;
    UNRESOLVED = new Set();
    // A property that resolves through a sample or an anchor has to come out as a finite
    // number. A sample of a series with fewer than two points, a sample of a series whose
    // length is zero, a slope of a vertical segment and an anchor to something that is
    // not there all return nothing today, and the element then keeps its built position
    // or draws nothing - silently. Those are collected here by object id.
    for (const obj of OBJECTS) {{
      for (const key of ['x', 'y', 'r', 'x1', 'y1', 'x2', 'y2', 'at', 'along', 'turn']) {{
        const declared = obj[key];
        if (!declared || typeof declared !== 'object') continue;
        const resolved = resolveProperty(declared, t);
        if (typeof resolved !== 'number' || !Number.isFinite(resolved)) UNRESOLVED.add(obj.id);
      }}
    }}
    const shots = [];
    const cam = interp(CAMERA, t);
    const zoom = cam.zoom ?? 1;
    const az = cam.azimuth ?? 0, el = cam.elevation ?? 0;
    const threeD = az !== 0 || el !== 0 || OBJECTS.some(function (o) {{ return !!o.deform; }});
    if (!threeD) {{
      const tx = WIDTH / 2 - (cam.x ?? 0) * zoom;
      const ty = HEIGHT / 2 - (cam.y ?? 0) * zoom;
      cameraGroup.setAttribute('transform', `translate(${{tx.toFixed(2)}},${{ty.toFixed(2)}}) scale(${{zoom.toFixed(4)}})`);
    }} else {{
      cameraGroup.setAttribute('transform', 'translate(0,0) scale(1)');
    }}
    for (const obj of OBJECTS) {{
      const el_ = document.getElementById(obj.id);
      if (!el_) continue;
      const born = obj.born ?? 0, dies = obj.dies ?? DURATION;
      // The first rule of the grammar is that the object exists at frame one. A fade-in
      // on an object born at 0.0 made it invisible in the frame the act opens on, which
      // is a trap: the default did the opposite of the rule. A fade is still available,
      // but only by asking for one with a later birth.
      let p = born <= 0 ? 1 : Math.min(1, Math.max(0, (t - born) / RAMP));
      p = p * p * (3 - 2 * p);
      if (t >= dies) p = 0;
      el_.setAttribute('opacity', p.toFixed(3));
      const backing = document.getElementById(obj.id + '__backing');
      if (backing) backing.setAttribute('opacity', p.toFixed(3));
      const tracks = obj.keys || {{}};
      // SVG does not name every property the act does: a rect's w is width, a text's size
      // is font-size, a circle's x is cx. A keyed property written under the act's own
      // name lands on an attribute the browser ignores, which is the same silence as
      // never writing it at all.
      const ATTR = {{circle: {{x: 'cx', y: 'cy'}}, rect: {{w: 'width', h: 'height'}},
                     text: {{size: 'font-size'}}, line: {{width: 'stroke-width'}},
                     polyline: {{width: 'stroke-width'}}}}[obj.type] || {{}};
      let bx = obj.x ?? 0, by = obj.y ?? 0, br = obj.r ?? 0;
      for (const key of Object.keys(tracks)) {{
        const track = tracks[key];
        if (!track || !track.length) continue;
        const at = trackAt(track, t, track[track.length - 1][1]);
        if (key === 'x') bx = at;
        else if (key === 'y') by = at;
        else if (key === 'r') br = at;
        const attr = ATTR[key] || key;
        if (typeof at === 'number') {{
          // x, y and r are the projection's business in a 3D act and are written there;
          // in 2D they are written here, which is what a keyed position is.
          if (key === 'text') {{
            // A figure that is not a number is not a figure: the frame would read NaN and
            // every other signal would say the render worked.
            if (typeof at !== 'number' || !Number.isFinite(at)) UNRESOLVED.add(obj.id);
            const written = r2vFormat(at, obj.format);
            el_.textContent = written;
            // The plate is sized from the text, so a figure that grows a digit has to
            // grow its ground with it or the last digit sits on the picture.
            const backing = document.getElementById(obj.id + '__backing');
            if (backing) {{
              const wide = Number(obj.size || 24) * 0.62 * Math.max(1, written.length);
              backing.setAttribute('width', (wide + 24).toFixed(2));
            }}
          }}
          else if (!(threeD && (key === 'x' || key === 'y' || key === 'r')))
            el_.setAttribute(attr, at.toFixed(2));
        }} else if (key === 'text') {{
          el_.textContent = r2vFormat(at, obj.format);
        }} else {{
          el_.setAttribute(attr, at);
        }}
      }}
      // A property that resolves to something else - another object's position, or a
      // point on a series - is written here, because it is not a track: its value only
      // exists once the frame has a time.
      for (const key of Object.keys(obj)) {{
        const declared = obj[key];
        if (!(declared && typeof declared === 'object'
              && (declared.anchor || declared.sample))) continue;
        const resolved = resolveProperty(declared, t);
        if (key === 'text') {{
          // Text that resolves through a sample or an anchor reaches textContent, not an
          // attribute: writing it as an attribute was a silent no-op.
          if (typeof resolved !== 'number' || !Number.isFinite(resolved)) UNRESOLVED.add(obj.id);
          else el_.textContent = r2vFormat(resolved, obj.format);
          continue;
        }}
        if (typeof resolved !== 'number') continue;
        const attr = ATTR[key] || key;
        if (!(threeD && (key === 'x' || key === 'y' || key === 'r')))
          el_.setAttribute(attr, resolved.toFixed(2));
      }}
      if (obj.type === 'line' && obj.head) {{
        const read = function (key) {{
          const declared = obj[key];
          if (declared && typeof declared === 'object') return resolveProperty(declared, t);
          const track = (obj.keys || {{}})[key];
          if (track && track.length) return trackAt(track, t, track[track.length - 1][1]);
          return typeof declared === 'number' ? declared : undefined;
        }};
        const hx1 = read('x1'), hy1 = read('y1'), hx2 = read('x2'), hy2 = read('y2');
        if ([hx1, hy1, hx2, hy2].every(function (v) {{ return typeof v === 'number'; }})) {{
          const dx = hx2 - hx1, dy = hy2 - hy1;
          const span = Math.hypot(dx, dy) || 1;
          const ux = dx / span, uy = dy / span;
          const reach = Number(obj.head.length || 0);
          const angle = Number(obj.head.angle == null ? 0.45 : obj.head.angle);
          for (const side of [['a', 1], ['b', -1]]) {{
            const stroke = document.getElementById(obj.id + '__head_' + side[0]);
            if (!stroke) continue;
            const c = Math.cos(angle * side[1]), s2 = Math.sin(angle * side[1]);
            // the head points back down the shaft from its tip
            const backx = -(ux * c - uy * s2), backy = -(ux * s2 + uy * c);
            stroke.setAttribute('x1', hx2.toFixed(2));
            stroke.setAttribute('y1', hy2.toFixed(2));
            stroke.setAttribute('x2', (hx2 + backx * reach).toFixed(2));
            stroke.setAttribute('y2', (hy2 + backy * reach).toFixed(2));
            stroke.setAttribute('opacity', p.toFixed(3));
          }}
        }}
      }}
      if (threeD) {{
        const px = (obj.x && typeof obj.x === 'object') ? resolveProperty(obj.x, t) : bx;
        const py = (obj.y && typeof obj.y === 'object') ? resolveProperty(obj.y, t) : by;
        const pr = (obj.r && typeof obj.r === 'object') ? resolveProperty(obj.r, t) : br;
        const point = deformed(obj, t, px, py);
        const screen = project(point, cam);
        if (!screen) {{ el_.setAttribute('opacity', 0); CLIPPED += 1; continue; }}
        shots.push({{el: el_, obj: obj, br: pr, screen: screen}});
      }}
    }}
    // A dot is the same size in pitches however the surface turns. Drawing it at the world
    // radius times the depth scale lets a wall that turns away pile its dots into stripes:
    // the spacing shrinks with the turn and the dot does not. So the screen radius follows
    // the projected pitch - the gap to the nearest dot on screen over the gap it has in the
    // flat lattice - and a surface turning away shows smaller dots instead of a stripe.
    if (threeD && shots.length > 1) {{
      const wx = shots.map(function (s) {{ return s.obj.x ?? 0; }});
      const wy = shots.map(function (s) {{ return s.obj.y ?? 0; }});
      const sx = shots.map(function (s) {{ return s.screen[0]; }});
      const sy = shots.map(function (s) {{ return s.screen[1]; }});
      function gridOf(xs, ys, cell) {{
        const grid = new Map();
        for (let i = 0; i < xs.length; i += 1) {{
          const key = Math.floor(xs[i] / cell) + ':' + Math.floor(ys[i] / cell);
          let list = grid.get(key);
          if (!list) {{ list = []; grid.set(key, list); }}
          list.push(i);
        }}
        return grid;
      }}
      function nearest(grid, xs, ys, cell, x, y) {{
        let best = Infinity;
        const gx = Math.floor(x / cell), gy = Math.floor(y / cell);
        for (let dx = -1; dx <= 1; dx += 1) {{
          for (let dy = -1; dy <= 1; dy += 1) {{
            const list = grid.get((gx + dx) + ':' + (gy + dy));
            if (!list) continue;
            for (let k = 0; k < list.length; k += 1) {{
              const index = list[k];
              const d = Math.hypot(xs[index] - x, ys[index] - y);
              if (d > 1e-6 && d < best) best = d;
            }}
          }}
        }}
        return best;
      }}
      const worldGrid = gridOf(wx, wy, 40), screenGrid = gridOf(sx, sy, 64);
      for (let i = 0; i < shots.length; i += 1) {{
        const shot = shots[i];
        const flat = nearest(worldGrid, wx, wy, 40, wx[i], wy[i]);
        const shown = nearest(screenGrid, sx, sy, 64, sx[i], sy[i]);
        const turned = (isFinite(flat) && isFinite(shown) && flat > 1e-6) ? shown / flat
                                                                       : shot.screen[2];
        let radius = shot.br * turned;
        // A dot larger than a twelfth of the frame is not a dot. It is clamped and
        // counted, because a silent giant disc is a frame that lies about what is there.
        if (radius > MAX_DOT_R) {{ radius = MAX_DOT_R; CLAMPED += 1; }}
        if (shot.obj.type === 'circle') {{
          shot.el.setAttribute('cx', sx[i].toFixed(2));
          shot.el.setAttribute('cy', sy[i].toFixed(2));
          shot.el.setAttribute('r', radius.toFixed(2));
        }} else {{
          shot.el.setAttribute('x', sx[i].toFixed(2));
          shot.el.setAttribute('y', sy[i].toFixed(2));
        }}
      }}
    }} else if (threeD) {{
      for (let i = 0; i < shots.length; i += 1) {{
        const shot = shots[i];
        if (shot.obj.type === 'circle') {{
          shot.el.setAttribute('cx', shot.screen[0].toFixed(2));
          shot.el.setAttribute('cy', shot.screen[1].toFixed(2));
          shot.el.setAttribute('r', (shot.br * shot.screen[2]).toFixed(2));
        }} else {{
          shot.el.setAttribute('x', shot.screen[0].toFixed(2));
          shot.el.setAttribute('y', shot.screen[1].toFixed(2));
        }}
      }}
    }}
    for (const obj of OBJECTS) {{
      if (badPosition(document.getElementById(obj.id))) UNRESOLVED.add(obj.id);
    }}
    window.__clipped = CLIPPED;
    window.__clamped = CLAMPED;
    window.__unresolved = Array.from(UNRESOLVED);
    window.__ramps_clamped = RAMPS_CLAMPED;
  }};
  window.seek(0);
</script></body></html>
"""
    facts = {"objects": len(objects), "duration_s": duration,
             "ramp_clamped": list(act.get("ramp_clamped") or []),
             "crossings": dict(act.get("crossings") or {}),
             "scenes": [scene.get("id") for scene in (act.get("scenes") or [])],
             "camera_keys": len(act.get("camera") or [])}
    return page, facts


def _escape(text: str) -> str:
    return (text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def render_act(act: dict, identity: dict, workdir: str | Path, fps: int = 30,
               width: int = 1920, height: int = 1080, chrome: str | None = None,
               preview: bool = False, clock: dict | None = None,
               chunk: int = 0) -> dict:
    """Capture an act. Preview is a quarter-size, low-rate pass for the edit loop."""
    from .capture import capture_page

    # The preview renders the design-size page into a quarter-size window, so the
    # object coordinates stay the design coordinates and the frame is the only
    # thing that shrinks. Scaling the coordinates instead moved the type off screen.
    scale = 0.25 if preview else 1.0
    page, facts = build_act_page(act, identity, width, height, scale=scale, clock=clock)
    ground = (act.get("palette") or {}).get("ground") or identity.get("ground", "#000000")
    workdir = Path(workdir)
    workdir.mkdir(parents=True, exist_ok=True)
    page_path = workdir / "act.html"
    page_path.write_text(page, encoding="utf-8")
    frames = max(1, int(round(float(act["duration_s"]) * fps)))
    if preview:
        fps = min(fps, 12)
        frames = max(1, int(round(float(act["duration_s"]) * fps)))
    # Capture in chunks when asked: a long act is minutes of Chrome time, and one
    # run that dies at minute four should not cost the first three.
    frames_dir = workdir / "frames"
    if chunk and chunk < frames:
        report = {"frames": 0}
        for start in range(0, frames, chunk):
            part = capture_page(page_path, frames_dir, frames=min(chunk, frames - start),
                                fps=fps, width=int(width * scale), height=int(height * scale),
                                alpha=False, seek=True, start=start,
                                ground=ground, chrome=chrome)
            report["frames"] += int(part.get("frames", 0))
    else:
        report = capture_page(page_path, frames_dir, frames=frames, fps=fps,
                              width=int(width * scale), height=int(height * scale),
                              alpha=False, seek=True,
                              ground=ground, chrome=chrome)
    return {"page": str(page_path), "frames": report.get("frames", frames), "fps": fps,
            "width": int(width * scale), "height": int(height * scale),
            "clipped": report.get("clipped", 0), "clamped": report.get("clamped", 0),
            "preview": preview, **facts}
