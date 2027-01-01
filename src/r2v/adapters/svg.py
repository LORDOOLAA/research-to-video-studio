"""The built-in reference engine: a seekable SVG page, captured frame by frame.

Why this exists. The five third-party engines in this project are excellent at
what they do and none of them is installed everywhere. A framework whose only
engines are optional cannot demonstrate itself, and a user cannot tell whether a
failure is theirs or the engine's. So the project ships one engine it owns:

* it renders charts, diagrams, flow steps, equations and typographic cards,
* it is a *deterministic, seekable page* (``window.seek(t)``), which is the same
  contract Teardown documents and the one the capture step understands,
* it emits alpha, so the compositor paints the ground and typography stays
  consistent with every other engine,
* it needs Node and Chrome, which the browser engines need anyway.

It is deliberately not a general animation system. It draws what an explanatory
scene needs and refuses the rest by not declaring those kinds.
"""
from __future__ import annotations

import hashlib

import html
import json
import shutil
from pathlib import Path

from ..core.resources import resource
from ..core.media import MediaError, encode_png_sequence, run
from ..core.util import read_json
from .base import (Capabilities, EnginePlan, ProbeResult, RenderContext, RenderResult,
                   scene_content, scene_duration, scene_kind)

from .capture import capture_timeout

CAPTURE = resource("tools", "capture_frames.mjs")

KINDS = ("text_card", "statistical_chart", "diagram", "algorithm_flow",
         "math_derivation", "neural_architecture")


class SvgAdapter:
    id = "svg"
    capabilities = Capabilities(
        kinds=KINDS,
        transparency=True,
        video_out=False,
        deterministic=True,
        licence="MIT",
        requires=("node", "chrome", "ffmpeg"),
        notes="Built-in reference engine. Seekable SVG page captured with alpha.",
    )

    def __init__(self, config=None):
        self.config = config
        self.chrome = (config.get("engines.roots.chrome") if config else None) or shutil.which(
            "google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")

    # -- contract -------------------------------------------------------
    def probe(self) -> ProbeResult:
        if not shutil.which("node"):
            return ProbeResult.absent("node is not on PATH (needed for the capture step)")
        if not self.chrome:
            return ProbeResult.absent("no Chrome/Chromium binary found (set R2V_CHROME)")
        if not CAPTURE.exists():
            return ProbeResult.unusable(f"capture driver missing at {CAPTURE}")
        if not shutil.which("ffmpeg"):
            return ProbeResult.absent("ffmpeg is not on PATH")
        version = run(["node", "--version"]).stdout.strip()
        return ProbeResult.usable(version=version, reason=f"capture via {self.chrome}")

    def plan(self, scene: dict, identity: dict) -> EnginePlan:
        if "act_spec" in scene_content(scene):
            return EnginePlan.refuse("the scene is an act, which only the act engine draws")
        kind = scene_kind(scene)
        if kind not in KINDS:
            return EnginePlan.refuse(f"kind {kind!r} is not one this engine draws")
        duration = scene_duration(scene)
        if duration <= 0:
            return EnginePlan.refuse("scene has no duration")
        content = scene_content(scene)
        if kind == "statistical_chart" and not content.get("series"):
            return EnginePlan.refuse("a chart needs content.series")
        if kind == "diagram" and not content.get("nodes"):
            return EnginePlan.refuse("a diagram needs content.nodes")
        if kind == "algorithm_flow" and not content.get("steps"):
            return EnginePlan.refuse("a flow needs content.steps")
        if kind == "math_derivation" and not content.get("lines"):
            return EnginePlan.refuse("a derivation needs content.lines")
        if kind == "text_card" and not (content.get("title") or content.get("lines")):
            return EnginePlan.refuse("a text card needs a title or lines")
        return EnginePlan(True, f"seekable SVG page, {kind}, captured with alpha")

    def render(self, scene: dict, ctx: RenderContext) -> RenderResult:
        duration = scene_duration(scene)
        frames = max(1, int(round(duration * ctx.fps)))
        workdir = Path(ctx.workdir) / scene["id"]
        workdir.mkdir(parents=True, exist_ok=True)
        frames_dir = workdir / "frames"
        frames_dir.mkdir(exist_ok=True)

        page, facts = build_page(scene, ctx.identity, ctx.width, ctx.height, duration)
        page_path = workdir / "scene.html"
        page_path.write_text(page, encoding="utf-8")

        # Capture is the slow step: a minute or two for a fifteen-second 1080p
        # scene. The page's hash says whether the frames on disk belong to this
        # page, so a run that was interrupted after capture does not capture again.
        digest = hashlib.sha256(page.encode("utf-8")).hexdigest()
        marker = workdir / "capture.json"
        done = read_json(marker) if marker.exists() else {}
        captured = len(list(frames_dir.glob("frame_*.png")))
        if done.get("sha256") == digest and done.get("frames") == frames and captured == frames:
            report = {"ok": True, "frames": captured, "reused": True}
        else:
            for stale in frames_dir.glob("frame_*.png"):
                stale.unlink()
            capture = run(["node", str(CAPTURE), str(page_path), str(frames_dir),
                           "--frames", str(frames), "--fps", str(ctx.fps),
                           "--width", str(ctx.width), "--height", str(ctx.height),
                           "--alpha", "1", "--seek", "1", "--scale", "1",
                           "--chrome", str(self.chrome)], timeout=capture_timeout(frames))
            report = json.loads(capture.stdout.strip().splitlines()[-1])
            if not report.get("ok") or report.get("frames", 0) != frames:
                raise MediaError(
                    f"capture produced {report.get('frames')} of {frames} frames: "
                    f"{report.get('error', '')}"
                )
            marker.write_text(json.dumps({"sha256": digest, "frames": frames,
                                          "fps": ctx.fps, "width": ctx.width,
                                          "height": ctx.height}), encoding="utf-8")

        clip = Path(ctx.media_dir) / f"{scene['id']}-svg.mov"
        clip.parent.mkdir(parents=True, exist_ok=True)
        # An interrupted encode leaves a truncated .mov behind, so the record of a
        # finished encode is a marker written after it, with the byte count: size
        # and mtime alone cannot tell a complete file from a half-written one.
        encoded = workdir / "encode.json"
        done = read_json(encoded) if encoded.exists() else {}
        if not (done.get("sha256") == digest and clip.exists()
                and clip.stat().st_size == done.get("bytes")):
            if clip.exists():
                clip.unlink()
            _encode_alpha_video(frames_dir, ctx.fps, clip)
            encoded.write_text(json.dumps({"sha256": digest, "bytes": clip.stat().st_size}),
                               encoding="utf-8")

        return RenderResult(
            scene_id=scene["id"],
            engine=self.id,
            clip=str(clip),
            alpha=True,
            duration_s=round(frames / ctx.fps, 3),
            frames=frames,
            log=(f"reused {report['frames']} captured frames" if report.get("reused")
                 else f"captured {report['frames']} frames"),
            facts=facts,
            workdir=str(workdir),
        )


def _encode_alpha_video(frames_dir: Path, fps: int, clip: Path) -> None:
    """Encode a PNG sequence with its alpha channel intact.

    H.264 cannot carry alpha, so the intermediate is ProRes 4444 when this
    ffmpeg has it, and VP9-with-alpha when it does not. Both are intermediates
    only: the compositor flattens them onto the channel ground and the final
    master is ordinary yuv420p H.264.
    """
    clip.parent.mkdir(parents=True, exist_ok=True)
    encoders = run(["ffmpeg", "-hide_banner", "-encoders"]).stdout
    pattern = str(frames_dir / "frame_%05d.png")
    if "prores_ks" in encoders:
        run(["ffmpeg", "-v", "error", "-y", "-framerate", str(fps), "-i", pattern,
             "-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le", str(clip)])
        return
    if "libvpx-vp9" in encoders:
        run(["ffmpeg", "-v", "error", "-y", "-framerate", str(fps), "-i", pattern,
             "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-b:v", "0", "-crf", "24",
             str(clip.with_suffix(".webm"))])
        raise MediaError(
            f"prores_ks is unavailable, so alpha was written to {clip.with_suffix('.webm')}; "
            "the compositor expects a .mov here"
        )
    raise MediaError("this ffmpeg can encode neither ProRes 4444 nor VP9 with alpha")


# -- page construction -----------------------------------------------------
def _esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def _font(identity: dict, role: str = "body") -> str:
    fonts = identity.get("fonts") or {}
    fallback = {"display": "Helvetica, Arial, sans-serif", "body": "Helvetica, Arial, sans-serif",
                "mono": "Menlo, Consolas, monospace"}
    return f"{fonts.get(role, '')}, {fallback.get(role, 'sans-serif')}".lstrip(", ")


def _scale(identity: dict) -> list[int]:
    return list(identity.get("type_scale") or [16, 20, 24, 32, 44, 64])


def _size(identity: dict, step: int) -> int:
    scale = _scale(identity)
    return scale[max(0, min(len(scale) - 1, step))]


class _Canvas:
    """Collects SVG markup and the reveal schedule that ``window.seek`` reads."""

    def __init__(self, width: int, height: int):
        self.width, self.height = width, height
        self.parts: list[str] = []
        self.elements: list[dict] = []

    def add(self, markup: str, label: str = "", start: float = 0.0,
            grow: bool = False, origin: str | None = None,
            at: float | None = None, until: float | None = None,
            fade: float | None = None) -> None:
        element_id = f"e{len(self.elements)}"
        style = f'opacity="0"'
        if grow and origin:
            style += f' style="transform-box:fill-box;transform-origin:{origin}"'
        self.parts.append(markup.replace("__ID__", f'id="{element_id}"').replace("__STYLE__", style))
        self.elements.append({"id": element_id, "label": label, "in": round(start, 3),
                              "grow": grow, "at": at, "until": until, "fade": fade})


def _text(x: float, y: float, body: str, size: int, fill: str, font: str,
          anchor: str = "start", weight: str = "400") -> str:
    # No opacity attribute here: __STYLE__ is the only place opacity is set, so the
    # reveal schedule and the markup cannot disagree about it.
    return (f'<text __ID__ __STYLE__ x="{x:.1f}" y="{y:.1f}" font-family="{_esc(font)}" '
            f'font-size="{size}" fill="{fill}" text-anchor="{anchor}" '
            f'font-weight="{weight}">{_esc(body)}</text>')


def _wrap(text: str, max_chars: int) -> list[str]:
    words, lines, current = str(text).split(), [], ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if len(candidate) <= max_chars or not current:
            current = candidate
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def _schedule(count: int, duration: float, start: float = 0.15) -> list[float]:
    """Spread reveal times so the last element lands before the narration ends."""
    if count <= 0:
        return []
    span = max(0.6, duration * 0.62)
    step = span / max(1, count - 1) if count > 1 else 0.0
    return [round(start + index * step, 3) for index in range(count)]


def build_page(scene: dict, identity: dict, width: int, height: int,
               duration: float) -> tuple[str, dict]:
    kind = scene_kind(scene)
    content = scene_content(scene)
    ink = identity.get("ink", "#EDEFF2")
    dim = identity.get("ink_dim", "#9AA4B2")
    accent = identity.get("accent", "#5BC8AF")
    grid = identity.get("grid", "#2A313B")
    body_font, mono_font = _font(identity, "body"), _font(identity, "mono")
    canvas = _Canvas(width, height)
    margin = int(width * 0.07)

    # A composed card draws its own eyebrow and title inside its layout; the
    # frame-level pair here is for the kinds that stack from the top margin.
    stacked = not (kind == "text_card" and content.get("figure") == "pairs")
    eyebrow = content.get("eyebrow") if stacked else None
    title = content.get("title") if stacked else None
    # Reveal times are assigned after the scene is built, because the number of
    # elements is only known then: a chart emits a hundred, a card six. Elements
    # are placed in document order across the first 78% of the scene, so a scene
    # with many parts does not dump them all at the same instant.
    def next_time() -> float:
        return 0.0

    # Type is sized from the frame: headline about 6% of its height, body 3.5%.
    headline, body, small = _type(height)
    title_baseline = round(height * 0.14)
    if eyebrow:
        canvas.add(_text(margin, title_baseline - headline, str(eyebrow).upper(), small, dim,
                         mono_font), label=str(eyebrow), start=next_time())
    if title:
        canvas.add(_text(margin, title_baseline, str(title), headline, ink, body_font,
                         weight="600"), label=str(title), start=next_time())
        rule_y = title_baseline + round(height * 0.022)
        canvas.add(f'<line __ID__ __STYLE__ x1="{margin}" y1="{rule_y}" '
                   f'x2="{margin + headline * 3.2:.0f}" y2="{rule_y}" '
                   f'stroke="{accent}" stroke-width="5"/>', label="rule", start=next_time())

    top = title_baseline + round(height * 0.045)
    facts: dict = {"kind": kind, "elements": [], "width": width, "height": height}

    if kind == "text_card" and content.get("figure") == "pairs":
        _pairs_card(canvas, content, identity, width, height, body_font, ink, dim, accent,
                    next_time)
    elif kind == "text_card":
        _text_card(canvas, content, identity, margin, top, width, height, body_font, ink, dim, accent, next_time)
    elif kind == "statistical_chart":
        _chart(canvas, content, identity, margin, top, width, height, body_font, mono_font,
               ink, dim, accent, grid, next_time)
    elif kind == "diagram" or kind == "neural_architecture":
        _diagram(canvas, content, identity, margin, top, width, height, body_font, ink, dim, accent, grid, next_time)
    elif kind == "algorithm_flow":
        _flow(canvas, content, identity, margin, top, width, height, body_font, mono_font,
              ink, dim, accent, next_time)
    elif kind == "math_derivation":
        _derivation(canvas, content, identity, margin, top, width, height, mono_font, ink, dim, accent, next_time)

    footnote = content.get("footnote") if stacked else None
    if footnote:
        canvas.add(_text(width - margin, height - round(height * 0.022), str(footnote), small, dim,
                         body_font, anchor="end"), label=str(footnote), at=0.78)

    total = len(canvas.elements)
    if total:
        # Derived from the duration this clip is rendered for, every time the page
        # is built, so a scene that changes length cannot keep a schedule computed
        # for its old one. The last element lands at 0.9 of the scene and has its
        # full fade-in time before the end, which is what the dim formula at t=78
        # of a 90 s scene was: a schedule from a shorter cut.
        span = max(0.6, duration * 0.90 - 0.9)
        step = span / max(1, total - 1)
        for index, element in enumerate(canvas.elements):
            # An element may pin itself to a fraction of the scene - the numeral
            # swap has to happen at the end, not wherever the count lands.
            if element.get("at") is not None:
                element["in"] = round(duration * float(element["at"]), 3)
            else:
                element["in"] = round(0.12 + index * step, 3)
    facts["elements"] = canvas.elements
    page = _page_shell("".join(canvas.parts), canvas.elements, width, height, duration,
                       progress_fill=accent)
    return page, facts


def _pairs_card(canvas, content, identity, width, height, font, ink, dim, accent, next_time):
    """Dots arrive one at a time; each new dot draws its line to every dot already here.

    The scene is about the pairs, not the people: twenty three is unremarkable, two
    hundred and fifty three is the argument. So the mesh is the object, the count of
    people climbs linearly while the connections climb quadratically, and the anchor
    numeral changes what it is counting when the last dot lands.
    """
    import math

    count = max(2, int(content.get("count") or 23))
    pairs = count * (count - 1) // 2
    left, right = width * 0.06, width * 0.38
    top, bottom = height * 0.18, height * 0.88
    # The mesh bleeds to the right and bottom edges rather than sitting in its own
    # margin: the ground is the frame, not a page with a diagram on it.
    grid_left, grid_right = width * 0.40, width * 1.02
    grid_top, grid_bottom = height * 0.06, height * 1.02
    headline, body, small = _type(height)

    # The type annotates the object: it sits in the left 40%, not above it. Each
    # baseline is derived from the size of the line above it, so a longer eyebrow
    # or a two-line headline cannot land on top of the next element.
    y = top + round(height * 0.05)
    eyebrow = content.get("eyebrow")
    if eyebrow:
        canvas.add(_text(left, y, str(eyebrow).upper(), small, dim, font),
                   label=str(eyebrow), start=next_time())
        # Clear the headline's ascent, not just the eyebrow's size: at 1.9x the
        # eyebrow the two baselines were close enough for the caps to touch.
        y += round(small * 1.4 + headline * 0.95)
    title = content.get("title")
    if title:
        # Break at the sentence. A two-word phrase split after its first word is the
        # one typographic error a viewer reads as carelessness, so the lines are the
        # sentences first and are only wrapped if a sentence cannot fit.
        sentences = [part.strip() for part in str(title).split(". ") if part.strip()]
        if len(sentences) > 1:
            sentences = [part if part.endswith(".") else part + "." for part in sentences[:-1]] \
                + [sentences[-1]]
        for sentence in sentences:
            for part in _wrap(sentence, max(16, int((right - left) / (headline * 0.50)))):
                canvas.add(_text(left, y, part, headline, ink, font, weight="600"),
                           label=str(part), start=next_time())
                y += round(headline * 1.18)
        y += round(height * 0.015)
    for index, line in enumerate((content.get("lines") or [])[:3]):
        for part in _wrap(line, max(20, int((right - left) / (body * 0.50)))):
            canvas.add(_text(left, y, part, body, ink if index == 0 else dim, font),
                       label=str(part), start=next_time())
            y += round(body * 1.45)
        y += round(body * 0.35)

    # The anchor numeral: its own block at the bottom left, clear of the type.
    numeral = max(40, round(height * 0.20))
    digits = len(str(pairs))
    anchor_x = left
    anchor_y = bottom - round(height * 0.015)
    label_size = max(20, round(height * 0.026))
    canvas.add(_text(anchor_x, anchor_y, str(count), numeral, accent, font, weight="700"),
               label=f"{count} people", at=0.10, until=0.90)
    canvas.add(_text(anchor_x + numeral * 0.66 * len(str(count)) + numeral * 0.18,
                     anchor_y - numeral * 0.05, "people", label_size, dim, font),
               label="people label", at=0.10, until=0.90)

    # The dots, in arrival order, each followed by its lines to the dots already
    # here: the mesh thickens quadratically while the people climb linearly.
    points = []
    for index in range(count):
        angle = index * 2.399963  # golden angle: even spread, no clumps, deterministic
        radius = 0.5 * math.sqrt((index + 0.5) / count)
        x = grid_left + (grid_right - grid_left) * (0.5 + radius * math.cos(angle) * 0.92)
        y = grid_top + (grid_bottom - grid_top) * (0.5 + radius * math.sin(angle) * 0.92)
        # The hull may run past the edge; a dot may not. The dots are the count, and
        # a person cannot be half off a frame whose argument is how many there are.
        inset = max(10.0, height * 0.02)
        x = min(width - inset, max(inset, x))
        y = min(height - inset, max(inset, y))
        points.append((x, y))
        for other in range(index):
            canvas.add(f'<line __ID__ __STYLE__ x1="{points[other][0]:.1f}" '
                       f'y1="{points[other][1]:.1f}" x2="{x:.1f}" y2="{y:.1f}" '
                       f'stroke="{accent}" stroke-width="2" stroke-opacity="0.35"/>',
                       label="", at=0.04 + 0.6 * (index * (index - 1) / 2 + other) / pairs,
                       fade=1.6)
        canvas.add(f'<circle __ID__ __STYLE__ cx="{x:.1f}" cy="{y:.1f}" r="{max(6, round(height * 0.008))}" fill="{ink}"/>',
                   label=f"person {index + 1}", at=0.04 + 0.6 * (index * (index + 1) / 2) / pairs)

    canvas.add(_text(anchor_x, anchor_y, str(pairs), numeral, accent, font, weight="700"),
               label=f"{pairs} pairs", at=0.90)
    canvas.add(_text(anchor_x + numeral * 0.66 * digits + numeral * 0.18,
                     anchor_y - numeral * 0.05, "pairs", label_size, dim, font),
               label="pairs label", at=0.90)


def _type(height: int) -> tuple[int, int, int]:
    """Headline, body and small sizes in pixels for this frame height."""
    return round(height * 0.06), round(height * 0.035), round(height * 0.028)


def _spread(index: int, count: int, first: float = 0.06, last: float = 0.72) -> float:
    """When a part of the figure appears, as a fraction of the scene.

    The figure is most of the ink, so it is well past half built by the midpoint and
    still arriving after it.
    """
    return first + (last - first) * index / max(1, count - 1)


def _by_height(values: list[float], first: float, last: float) -> list[float]:
    """Reveal times spaced by how much each bar draws.

    Spaced by count, the near-zero start of a rising curve leaves the frame still.
    """
    peak = max(map(abs, values), default=0.0) or 1.0
    weights = [abs(value) + peak * 0.05 for value in values]
    times, drawn = [], 0.0
    for weight in weights:
        times.append(first + (last - first) * drawn / sum(weights))
        drawn += weight
    return times


def _text_card(canvas, content, identity, margin, top, width, height, font, ink, dim, accent, next_time):
    _, body, _ = _type(height)
    y = top + body
    for index, line in enumerate((content.get("lines") or [])[:6]):
        for part in _wrap(line, max(20, int((width - 2 * margin) / (body * 0.52)))):
            canvas.add(_text(margin, y, part, body, ink if index == 0 else dim, font),
                       label=str(part), at=0.02 + 0.03 * index)
            y += round(body * 1.4)
    figure = content.get("figure")
    if not isinstance(figure, dict):
        return
    box = (margin, y - round(body * 0.4), width - margin, height - round(height * 0.07))
    if figure.get("type") == "people":
        _people(canvas, int(figure.get("count") or 0), box, accent)
    elif figure.get("type") == "days":
        _days(canvas, int(figure.get("count") or 0), box, dim)
    elif figure.get("type") == "dots":
        _dots(canvas, int(figure.get("count") or 0), int(figure.get("highlight") or 0), box,
              accent, ink)


def _people(canvas, count: int, box, fill: str) -> None:
    """One figure per person, filling the box."""
    left, top, right, bottom = box
    count = max(1, min(count, 120))
    rows = 1 if count <= 8 else 2 if count <= 30 else 4
    cols = -(-count // rows)
    cell_w, cell_h = (right - left) / cols, (bottom - top) / rows
    gap = min(cell_w, cell_h) * 0.12
    # Outlines: twenty three solid figures would bury the sentence above them.
    line = min(cell_w, cell_h) * 0.085
    for index in range(count):
        row, col = divmod(index, cols)
        cx = left + cell_w * (col + 0.5)
        y = top + cell_h * row
        head = min(cell_w * 0.20, cell_h * 0.13)
        body_w = min(cell_w - gap, cell_h * 0.34)
        body_top = y + head * 2 + gap * 0.5
        body_h = max(head, y + cell_h - gap - body_top)
        canvas.add(f'<g __ID__ __STYLE__><circle cx="{cx:.1f}" cy="{y + head:.1f}" r="{head:.1f}" fill="none" stroke="{fill}" stroke-width="{line:.1f}"/>'
                   f'<rect x="{cx - body_w / 2:.1f}" y="{body_top:.1f}" width="{body_w:.1f}" '
                   f'height="{body_h:.1f}" rx="{body_w * 0.42:.1f}" fill="none" stroke="{fill}" '
                   f'stroke-width="{line:.1f}"/></g>',
                   label=f"person {index + 1}", at=_spread(index, count))


def _days(canvas, count: int, box, fill: str) -> None:
    """One square per possible birthday."""
    left, top, right, bottom = box
    count = max(1, min(count, 1000))
    cols = max(1, round((count * (right - left) / (bottom - top)) ** 0.5))
    rows = -(-count // cols)
    cell = min((right - left) / cols, (bottom - top) / rows)
    left += ((right - left) - cell * cols) / 2
    side = cell * 0.64
    for col in range(cols):
        squares = "".join(
            f'<rect x="{left + cell * col:.1f}" y="{top + cell * row:.1f}" width="{side:.1f}" '
            f'height="{side:.1f}" fill="{fill}"/>'
            for row in range(rows) if row * cols + col < count)
        canvas.add(f'<g __ID__ __STYLE__>{squares}</g>', label=f"days column {col + 1}",
                   at=_spread(col, cols))


def _dots(canvas, count: int, highlight: int, box, accent: str, ink: str) -> None:
    """``count`` people as dots, the first ``highlight`` of them in the accent."""
    left, top, right, bottom = box
    count = max(1, min(count, 400))
    cols = max(1, round((count * (right - left) / (bottom - top)) ** 0.5))
    rows = -(-count // cols)
    cell_w, cell_h = (right - left) / cols, (bottom - top) / rows
    radius = min(cell_w, cell_h) * 0.38
    for index in range(count):
        row, col = divmod(index, cols)
        canvas.add(f'<circle __ID__ __STYLE__ cx="{left + cell_w * (col + 0.5):.1f}" '
                   f'cy="{top + cell_h * (row + 0.5):.1f}" r="{radius:.1f}" '
                   f'fill="{accent if index < highlight else ink}"/>',
                   label=f"dot {index + 1}", at=_spread(index, count))


def _chart(canvas, content, identity, margin, top, width, height, body_font, mono_font,
           ink, dim, accent, grid, next_time):
    series = content.get("series") or {}
    labels = [str(x) for x in series.get("labels", [])]
    values = [float(v) for v in series.get("values", [])]
    if not values:
        return
    _, body, small = _type(height)
    plot_left, plot_right = margin + small * 3, width - margin
    plot_top, plot_bottom = top + body * 2, height - round(height * 0.14)
    maximum = max(values) or 1.0
    slot = (plot_right - plot_left) / len(values)
    bar_w = min(slot * 0.6, 160)

    for tick in range(5):
        y = plot_bottom - (plot_bottom - plot_top) * tick / 4
        value = maximum * tick / 4
        canvas.add(f'<line __ID__ __STYLE__ x1="{plot_left}" y1="{y:.1f}" x2="{plot_right}" y2="{y:.1f}" '
                   f'stroke="{grid}" stroke-width="2"/>', label=f"grid {value:.2f}", at=0.01)
        canvas.add(_text(plot_left - 14, y + small * 0.35, f"{value:.2f}", small, dim, mono_font,
                         anchor="end"), label=f"axis {value:.2f}", at=0.01)

    # The sweep is paced by how much each bar draws. Paced by count, the first dozen
    # near-zero bars of a rising curve leave the frame still for a second.
    reveal = _by_height(values, 0.03, 0.72)

    highlight = content.get("highlight_index")
    # Labels are thinned to at most ten, and the highlighted bar keeps its value.
    label_every = int(content.get("label_every") or max(1, round(len(values) / 10)))
    for index, (label, value) in enumerate(zip(labels, values)):
        x = plot_left + slot * index + (slot - bar_w) / 2
        bar_h = (plot_bottom - plot_top) * (value / maximum)
        color = accent if (highlight is None or index == highlight) else dim
        when = reveal[index]
        canvas.add(f'<rect __ID__ __STYLE__ x="{x:.1f}" y="{plot_bottom - bar_h:.1f}" width="{bar_w:.1f}" '
                   f'height="{max(1.0, bar_h):.1f}" fill="{color}" '
                   f'style="transform-box:fill-box;transform-origin:bottom"/>',
                   label=f"bar {label}", at=when, grow=True, origin="bottom")
        if index == highlight or index % label_every == 0:
            value_text = f"{value:.2f}" if maximum <= 1 else f"{value:g}"
            marked = index == highlight
            # Values sit on their bars only where nothing is highlighted: sixty
            # neighbouring bars leave no room, and the axis already says the height.
            # The highlighted value hangs to the left, over the shorter bars.
            if marked or highlight is None:
                canvas.add(_text(x + bar_w if marked else x + bar_w / 2, plot_bottom - bar_h - 18,
                                 value_text, body if marked else small,
                                 accent if marked else ink, mono_font,
                                 anchor="end" if marked else "middle"),
                           label=f"{value_text} ({label})", at=when)
            if marked or highlight is None or abs(index - highlight) > 2:
                canvas.add(_text(x + bar_w / 2, plot_bottom + small * 1.4, label, small,
                                 accent if marked else dim, body_font, anchor="middle"),
                           label=f"label {label}", at=when)

    for note in content.get("annotations") or []:
        canvas.add(_text(margin, height - round(height * 0.035), str(note), body, ink, body_font),
                   label=str(note), at=0.74)
    if content.get("y_label"):
        canvas.add(_text(margin, plot_top - body, str(content["y_label"]), small, dim, body_font),
                   label=str(content["y_label"]), at=0.01)


def _diagram(canvas, content, identity, margin, top, width, height, font, ink, dim, accent, grid, next_time):
    nodes = content.get("nodes") or []
    edges = content.get("edges") or []
    area_w, area_h = width - 2 * margin, height - top - margin
    positions = {}
    for node in nodes:
        x = margin + float(node.get("x", 0.5)) * area_w
        y = top + float(node.get("y", 0.5)) * area_h
        positions[node["id"]] = (x, y)
    for edge in edges:
        a, b = positions.get(edge.get("from")), positions.get(edge.get("to"))
        if not a or not b:
            continue
        canvas.add(f'<line __ID__ __STYLE__ x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}" '
                   f'stroke="{grid}" stroke-width="2.5"/>', label=f"edge {edge.get('from')}->{edge.get('to')}",
                   start=next_time())
    for node in nodes:
        x, y = positions[node["id"]]
        label = str(node.get("label", node["id"]))
        box_w = max(140, min(320, 18 + len(label) * 11))
        color = accent if node.get("accent") else ink
        # The box is filled with the ground, not left transparent: an edge drawn
        # underneath would otherwise run straight through the label (seen in the
        # rendered diagram frame).
        canvas.add(f'<rect __ID__ __STYLE__ x="{x - box_w / 2:.1f}" y="{y - 30:.1f}" width="{box_w:.1f}" '
                   f'height="60" rx="10" fill="{identity.get("ground", "#000000")}" '
                   f'stroke="{color}" stroke-width="2"/>',
                   label=f"node {label}", start=next_time())
        canvas.add(_text(x, y + 7, label, _size(identity, 1), color, font, anchor="middle"),
                   label=f"node text {label}", start=next_time())


def _flow(canvas, content, identity, margin, top, width, height, body_font, mono_font,
          ink, dim, accent, next_time):
    steps = content.get("steps") or []
    count = max(1, len(steps))
    box_h = min(120, (height - top - margin) / count - 18)
    y = top + 10
    for index, step in enumerate(steps):
        label = str(step.get("label", f"step {index + 1}"))
        detail = step.get("detail")
        color = accent if step.get("highlight") else ink
        canvas.add(f'<rect __ID__ __STYLE__ x="{margin}" y="{y:.1f}" width="{width - 2 * margin}" '
                   f'height="{box_h:.1f}" rx="8" fill="none" stroke="{color}" stroke-width="2"/>',
                   label=f"step box {label}", start=next_time())
        canvas.add(_text(margin + 28, y + box_h * 0.42, f"{index + 1}. {label}", _size(identity, 2),
                         color, body_font), label=f"step {label}", start=next_time())
        if detail:
            canvas.add(_text(margin + 28, y + box_h * 0.78, str(detail), _size(identity, 1), dim,
                             mono_font), label=f"detail {detail}", start=next_time())
        y += box_h + 18


def _derivation(canvas, content, identity, margin, top, width, height, mono_font,
                ink, dim, accent, next_time):
    """The working across the top, and under it the quantity it computes, step by step."""
    _, body, small = _type(height)
    lines = content.get("lines") or []
    series = content.get("series") or {}
    values = [float(v) for v in series.get("values", [])]
    y = top + body
    for index, line in enumerate(lines):
        expression = str(line.get("expression", ""))
        note = line.get("note")
        color = accent if line.get("highlight") else ink
        when = 0.04 + 0.6 * index / max(1, len(lines))
        canvas.add(_text(width / 2, y, expression, body, color, mono_font, anchor="middle"),
                   label=expression, at=when)
        if note:
            y += round(small * 1.4)
            canvas.add(_text(width / 2, y, str(note), small, dim, mono_font, anchor="middle"),
                       label=str(note), at=when)
        y += round(body * 1.5)
    if not values:
        return
    left, right = margin, width - margin
    ceiling, floor = y + small, height - round(height * 0.08)
    if content.get("y_label"):
        canvas.add(_text(left, y + small, str(content["y_label"]), small, dim, mono_font),
                   label=str(content["y_label"]), at=0.04)
    maximum = max(values) or 1.0
    slot = (right - left) / len(values)
    labels = [str(x) for x in series.get("labels", [])]
    reveal = _by_height(values, 0.04, 0.6)
    for index, value in enumerate(values):
        x = left + slot * index + slot * 0.14
        bar_h = (floor - ceiling) * value / maximum
        last = index == len(values) - 1
        when = reveal[index]
        canvas.add(f'<rect __ID__ __STYLE__ x="{x:.1f}" y="{floor - bar_h:.1f}" width="{slot * 0.72:.1f}" '
                   f'height="{max(1.0, bar_h):.1f}" fill="{accent if last else dim}" '
                   f'style="transform-box:fill-box;transform-origin:bottom"/>',
                   label=f"step {index + 1}", at=when, grow=True, origin="bottom")
        if index < len(labels) and (index % 4 == 0 or last):
            canvas.add(_text(x + slot * 0.36, floor + small * 1.3, labels[index], small, dim,
                             mono_font, anchor="middle"), label=f"label {labels[index]}", at=when)


def _js_json(value) -> str:
    """JSON that cannot end the script element it is written into.

    A scene label comes from a paper or a script, and a label containing
    ``</script>`` used to close the element and run whatever followed it, inside
    a browser started with file access. Escaping the three characters that can
    start markup keeps the JSON inert whatever the label says.
    """
    return (json.dumps(value)
            .replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
            .replace("\u2028", "\\u2028").replace("\u2029", "\\u2029"))


def _page_shell(svg_body: str, elements: list[dict], width: int, height: int, duration: float,
                progress_fill: str = "#5BC8AF") -> str:
    schedule = _js_json(elements)
    return f"""<!doctype html>
<html><head><meta charset="utf-8"><title>scene</title>
<style>
  html, body {{ margin: 0; padding: 0; background: transparent; overflow: hidden; }}
  .r2v-frame {{ width: {width}px; height: {height}px; position: relative; }}
  svg {{ position: absolute; inset: 0; }}
  svg * {{ transition: none !important; animation: none !important; }}
</style></head>
<body><div class="r2v-frame"><svg id="r2v-svg" xmlns="http://www.w3.org/2000/svg" width="{width}"
 height="{height}" viewBox="0 0 {width} {height}"><g id="r2v-stage"
 style="transform-box: view-box; transform-origin: {width / 2}px {height / 2}px">{svg_body}</g>
<rect id="r2v-progress" x="0" y="{height - 3}" width="2" height="3"
 fill="{progress_fill}"/></svg></div>
<script>
  const DURATION = {duration};
  const ELEMENTS = {schedule};
  window.DURATION = DURATION;
  // An explanatory scene is not a slideshow: something has to be moving the whole
  // time it is on screen. Three layers of motion do that, all of them continuous:
  // the stage drifts in slowly, the progress hairline creeps across the bottom,
  // and each element keeps rising for a couple of seconds after it appears
  // instead of landing dead. A scene that passes the smoothness check and then
  // sits frozen for six seconds is the failure this is here to prevent.
  const FADE = 0.8;
  const RISE = 2.6;
  const DRIFT = 0.03;
  const svg = document.getElementById('r2v-svg');
  window.seek = function (t) {{
    const u = Math.min(1, Math.max(0, t / DURATION));
    // The drift moves the viewBox rather than scaling a CSS layer: a scaled layer
    // is composited through a rasterised surface whose alpha comes back one or two
    // levels off, and the ground colour measurably shifts (it failed the background
    // check at #F3F0E7 instead of #F4F1EA). Zooming the viewBox re-rasterises the
    // vectors and leaves the palette exact.
    const d = DRIFT * u * (2 - u);
    const vw = {width} / (1 + d), vh = {height} / (1 + d);
    svg.setAttribute('viewBox', `${{(({width} - vw) / 2).toFixed(3)}} ${{(({height} - vh) / 2).toFixed(3)}} ${{vw.toFixed(3)}} ${{vh.toFixed(3)}}`);
    const bar = document.getElementById('r2v-progress');
    if (bar) bar.setAttribute('width', (2 + ({width} - 2) * u).toFixed(2));
    for (const item of ELEMENTS) {{
      const el = document.getElementById(item.id);
      if (!el) continue;
      const age = t - item.in;
      if (item.until != null && t >= item.until) {{ el.style.opacity = 0; continue; }}
      let p = Math.min(1, Math.max(0, age / (item.fade || FADE)));
      p = p * p * (3 - 2 * p);
      const q = Math.min(1, Math.max(0, age / RISE));
      const rise = (1 - (1 - Math.pow(1 - q, 3))) * 22;
      el.style.opacity = p;
      el.style.transform = item.grow
        ? `scaleY(${{(0.001 + 0.999 * p).toFixed(4)}})`
        : `translateY(${{rise.toFixed(2)}}px)`;
    }}
  }};
  window.seek(0);
</script></body></html>
"""


def build(config=None) -> SvgAdapter:
    return SvgAdapter(config)
