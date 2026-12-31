"""Rules about the picture, checked on the picture.

Every rule in `docs/RULES.md` marked "artifact" is checked against the JSON an act is
built from. That is not the same surface as the frame, and the difference is not
theoretical: a counter read 30 while 37 cells were lit, every artifact check passed,
and the rendered frame was the only thing that noticed.

These three checks close that gap. They read rendered pixels, so they can fail for the
reason a viewer would fail the frame:

* ``cells_in_frame`` - how many bodies of a given fill the frame actually shows;
* ``trace_contrast`` - whether the mark that summarises those bodies can be told from
  them in tone, measured from the pixels rather than from the colours the act declares;
* ``motion_onset`` - the frame where the thing the scene is about starts moving.

Frames arrive as raw RGB bytes, the same shape ``media_checks.frame_composition``
takes, so the caller decodes with ffmpeg and nothing here depends on an image library.
"""
from __future__ import annotations

from collections import deque


def _close(pixel: tuple[int, int, int], target: tuple[int, int, int], delta: int) -> bool:
    return (abs(pixel[0] - target[0]) <= delta and abs(pixel[1] - target[1]) <= delta
            and abs(pixel[2] - target[2]) <= delta)


def _rgb(colour: str) -> tuple[int, int, int]:
    text = str(colour).strip().lstrip("#")
    if len(text) == 3:
        text = "".join(char * 2 for char in text)
    return int(text[0:2], 16), int(text[2:4], 16), int(text[4:6], 16)


def _mask(raw: bytes, width: int, height: int, colour: str, delta: int,
          box: tuple[int, int, int, int] | None = None) -> list[bool]:
    target = _rgb(colour)
    x0, y0, x1, y1 = box or (0, 0, width, height)
    mask = [False] * (width * height)
    for y in range(max(0, y0), min(height, y1)):
        row = y * width
        for x in range(max(0, x0), min(width, x1)):
            index = (row + x) * 3
            if index + 2 >= len(raw):
                continue
            if _close((raw[index], raw[index + 1], raw[index + 2]), target, delta):
                mask[row + x] = True
    return mask


def cells_in_frame(raw: bytes, width: int, height: int, fill: str, delta: int = 18,
                   min_area: int = 200) -> int:
    """Connected bodies of one fill: the count a viewer could make by pointing."""
    mask = _mask(raw, width, height, fill, delta)
    seen = bytearray(width * height)
    areas: list[int] = []
    for start in range(width * height):
        if not mask[start] or seen[start]:
            continue
        queue = deque([start])
        seen[start] = 1
        area = 0
        while queue:
            index = queue.popleft()
            area += 1
            y, x = divmod(index, width)
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ny, nx = y + dy, x + dx
                if 0 <= ny < height and 0 <= nx < width:
                    neighbour = ny * width + nx
                    if mask[neighbour] and not seen[neighbour]:
                        seen[neighbour] = 1
                        queue.append(neighbour)
        if area >= min_area:
            areas.append(area)
    if not areas:
        return 0
    areas.sort()
    median = areas[len(areas) // 2]
    # A mark crossing a body splits it into fragments; a body is anything at least
    # half the median size, so the count is bodies rather than fragments.
    return sum(1 for area in areas if area >= median * 0.5)


def _luminance(pixel: tuple[int, int, int]) -> float:
    channels = []
    for value in pixel:
        unit = value / 255.0
        channels.append(unit / 12.92 if unit <= 0.03928 else ((unit + 0.055) / 1.055) ** 2.4)
    return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]


def _mean_colour(raw: bytes, width: int, height: int, colour: str, delta: int,
                 box: tuple[int, int, int, int] | None = None) -> tuple[float, int]:
    mask = _mask(raw, width, height, colour, delta, box)
    total = [0, 0, 0]
    count = 0
    for index, hit in enumerate(mask):
        if not hit:
            continue
        offset = index * 3
        if offset + 2 >= len(raw):
            continue
        total[0] += raw[offset]
        total[1] += raw[offset + 1]
        total[2] += raw[offset + 2]
        count += 1
    if not count:
        return (0.0, 0.0, 0.0), 0
    return tuple(value / count for value in total), count


def trace_contrast(raw: bytes, width: int, height: int, body_fill: str, mark_fill: str,
                   body_delta: int = 18, mark_delta: int = 40,
                   box: tuple[int, int, int, int] | None = None) -> dict:
    """Contrast between the mark and the bodies it sits on, from the pixels themselves."""
    body, body_n = _mean_colour(raw, width, height, body_fill, body_delta, box)
    mark, mark_n = _mean_colour(raw, width, height, mark_fill, mark_delta, box)
    if not body_n or not mark_n:
        return {"ratio": 0.0, "body_pixels": body_n, "mark_pixels": mark_n,
                "measured": False}
    first, second = _luminance(tuple(round(v) for v in body)), _luminance(tuple(round(v) for v in mark))
    lighter, darker = max(first, second), min(first, second)
    return {"ratio": round((lighter + 0.05) / (darker + 0.05), 3),
            "body_pixels": body_n, "mark_pixels": mark_n, "measured": True}


def motion_onset(frames: list[bytes], width: int, height: int, fill: str,
                 delta: int = 18, step: int = 4, threshold: int = 8,
                 box: tuple[int, int, int, int] | None = None,
                 fps: float = 30.0, search_from_s: float = 0.0) -> int | None:
    """The first frame where the top of the filled region steps up, or None.

    Sampled every ``step`` pixels: a body is tens of pixels across, so a step of four
    cannot miss one and the check stays cheap enough to run over a whole act.
    """
    tops: list[int] = []
    for raw in frames:
        target = _rgb(fill)
        x0, y0, x1, y1 = box or (0, 0, width, height)
        top = None
        for y in range(y0, y1, step):
            row = y * width
            for x in range(x0, x1, step):
                index = (row + x) * 3
                if index + 2 >= len(raw):
                    continue
                if _close((raw[index], raw[index + 1], raw[index + 2]), target, delta):
                    top = y
                    break
            if top is not None:
                break
        tops.append(top if top is not None else 10 ** 6)
    if not tops:
        return None
    # An empty frame has no top at all, and it must not set the baseline: the first
    # seconds of an act are the table being built, not the thing moving. The baseline
    # is the lowest top of the opening frames that actually show something, and a step
    # up is a smaller y, so the comparison is against the maximum.
    start = max(0, int(round(search_from_s * fps)))
    opening = [top for top in tops[start: start + max(1, len(tops) // 4)] if top < 10 ** 6]
    if not opening:
        return None
    baseline = max(opening)
    for index in range(start, len(tops)):
        if tops[index] < baseline - threshold:
            return index
    return None


def check_act_frames(act: dict, frames: list[bytes], width: int, height: int, fps: float,
                     cue_times: dict[str, float] | None = None,
                     body_fill: str | None = None, mark_fill: str | None = None,
                     min_contrast: float = 3.0, tolerance_s: float = 0.34,
                     count_bodies: bool = True) -> list[str]:
    """Run the frame-level rules for one act and return the failures, named."""
    problems: list[str] = []
    bodies = [obj for obj in act.get("objects", []) if obj.get("type") == "rect"]
    marks = [obj for obj in act.get("objects", []) if obj.get("type") == "line"]
    body_fill = body_fill or (bodies[0].get("fill") if bodies else None)
    mark_fill = mark_fill or (marks[0].get("stroke") if marks else None)

    if body_fill and mark_fill and frames:
        result = trace_contrast(frames[-1], width, height, body_fill, mark_fill)
        if result["measured"] and result["ratio"] < min_contrast:
            problems.append(
                f"the mark and the bodies it marks are {result['ratio']:.2f}:1 apart in the "
                f"final frame - a viewer cannot separate them (needs {min_contrast:.1f}:1)")

    # Body counting needs frames at design size: at a quarter scale the gaps between
    # cells close up and 122 cells become 26 blobs. A preview pass sets this False.
    if body_fill and frames and count_bodies:
        expected = 0
        for obj in bodies:
            if obj.get("born", 0.0) <= (len(frames) - 1) / fps:
                expected += 1
        seen = cells_in_frame(frames[-1], width, height, body_fill)
        # Two percent of a large collection may be antialiasing at a frame edge; a
        # small collection gets no allowance at all.
        if expected and seen < expected - int(round(expected * 0.02)):
            problems.append(
                f"the final frame shows {seen} bodies where the act declares {expected} - "
                f"something is drawn off-frame, hidden or never revealed")

    if cue_times and body_fill and frames:
        # Search from a second before the earliest cue: everything before that is the
        # scene being built, and a check that calls the build-up "the motion" is wrong
        # in the direction that never fails.
        onset = motion_onset(frames, width, height, body_fill, fps=fps,
                             search_from_s=max(0.0, min(cue_times.values()) - 1.0))
        for name, when in cue_times.items():
            if onset is None:
                problems.append(f"{name}: nothing in the frame ever moves")
                continue
            measured = onset / fps
            if abs(measured - when) > tolerance_s:
                direction = "late" if measured > when else "early"
                problems.append(
                    f"{name}: the motion starts at {measured:.2f}s, {abs(measured - when):.2f}s "
                    f"{direction} of the word at {when:.2f}s")
    return problems
