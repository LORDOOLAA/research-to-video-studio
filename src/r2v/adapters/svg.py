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

import html
import json
import shutil
from pathlib import Path

from ..core.media import MediaError, encode_png_sequence, run
from .base import (Capabilities, EnginePlan, ProbeResult, RenderContext, RenderResult,
                   scene_content, scene_duration, scene_kind)

CAPTURE = Path(__file__).resolve().parents[3] / "tools" / "capture_frames.mjs"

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

        capture = run(["node", str(CAPTURE), str(page_path), str(frames_dir),
                       "--frames", str(frames), "--fps", str(ctx.fps),
                       "--width", str(ctx.width), "--height", str(ctx.height),
                       "--alpha", "1", "--seek", "1", "--scale", "1",
                       "--chrome", str(self.chrome)], timeout=1800)
        report = json.loads(capture.stdout.strip().splitlines()[-1])
        if not report.get("ok") or report.get("frames", 0) != frames:
            raise MediaError(
                f"capture produced {report.get('frames')} of {frames} frames: "
                f"{report.get('error', '')}"
            )

        clip = Path(ctx.media_dir) / f"{scene['id']}-svg.mov"
        clip.parent.mkdir(parents=True, exist_ok=True)
        _encode_alpha_video(frames_dir, ctx.fps, clip)

        return RenderResult(
            scene_id=scene["id"],
            engine=self.id,
            clip=str(clip),
            alpha=True,
            duration_s=round(frames / ctx.fps, 3),
            frames=frames,
            log=f"captured {report['frames']} frames",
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
            grow: bool = False, origin: str | None = None) -> None:
        element_id = f"e{len(self.elements)}"
        style = f'opacity="0"'
        if grow and origin:
            style += f' style="transform-box:fill-box;transform-origin:{origin}"'
        self.parts.append(markup.replace("__ID__", f'id="{element_id}"').replace("__STYLE__", style))
        self.elements.append({"id": element_id, "label": label, "in": round(start, 3),
                              "grow": grow})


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

    eyebrow = content.get("eyebrow")
    title = content.get("title")
    # Reveal times are assigned after the scene is built, because the number of
    # elements is only known then: a chart emits a hundred, a card six. Elements
    # are placed in document order across the first 78% of the scene, so a scene
    # with many parts does not dump them all at the same instant.
    def next_time() -> float:
        return 0.0

    # Layout is anchored to the frame, not stacked from the margin: a title that
    # drifts with the eyebrow's presence is how two lines end up on top of each
    # other (seen in the first rendered frame).
    title_size = _size(identity, 3)
    title_baseline = height * 0.28
    if eyebrow:
        canvas.add(_text(margin, title_baseline - title_size * 1.35, str(eyebrow).upper(),
                         _size(identity, 0), dim, mono_font), label=str(eyebrow),
                   start=next_time())
    if title:
        canvas.add(_text(margin, title_baseline, str(title), title_size, ink, body_font,
                         weight="500"), label=str(title), start=next_time())
        rule_y = title_baseline + 22
        canvas.add(f'<line __ID__ __STYLE__ x1="{margin}" y1="{rule_y}" '
                   f'x2="{margin + title_size * 3.2:.0f}" y2="{rule_y}" '
                   f'stroke="{accent}" stroke-width="3"/>', label="rule", start=next_time())

    top = title_baseline + 90
    facts: dict = {"kind": kind, "elements": [], "width": width, "height": height}

    if kind == "text_card":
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

    footnote = content.get("footnote")
    if footnote:
        canvas.add(_text(margin, height - margin * 0.6, str(footnote), _size(identity, 0), dim,
                         body_font), label=str(footnote), start=next_time())

    total = len(canvas.elements)
    if total:
        span = max(0.6, duration * 0.78)
        step = span / max(1, total - 1)
        for index, element in enumerate(canvas.elements):
            element["in"] = round(0.12 + index * step, 3)
    facts["elements"] = canvas.elements
    page = _page_shell("".join(canvas.parts), canvas.elements, width, height, duration)
    return page, facts


def _text_card(canvas, content, identity, margin, top, width, height, font, ink, dim, accent, next_time):
    lines = content.get("lines") or []
    y = top + _size(identity, 2) * 1.4
    for index, line in enumerate(lines[:6]):
        size = _size(identity, 3) if index == 0 else _size(identity, 2)
        color = ink if index == 0 else dim
        for part in _wrap(line, max(20, int((width - 2 * margin) / (size * 0.52)))):
            canvas.add(_text(margin, y, part, size, color, font), label=str(part), start=next_time())
            y += size * 1.5
        y += size * 0.4


def _chart(canvas, content, identity, margin, top, width, height, body_font, mono_font,
           ink, dim, accent, grid, next_time):
    series = content.get("series") or {}
    labels = [str(x) for x in series.get("labels", [])]
    values = [float(v) for v in series.get("values", [])]
    if not values:
        return
    plot_left, plot_right = margin + _size(identity, 1) * 3, width - margin
    plot_top, plot_bottom = top + _size(identity, 2), height - margin * 1.5
    maximum = max(values) or 1.0
    span = plot_right - plot_left
    slot = span / max(1, len(values))
    bar_w = min(slot * 0.62, 120)
    baseline = plot_bottom

    for tick in range(5):
        y = plot_bottom - (plot_bottom - plot_top) * tick / 4
        value = maximum * tick / 4
        canvas.add(f'<line __ID__ __STYLE__ x1="{plot_left}" y1="{y:.1f}" x2="{plot_right}" y2="{y:.1f}" '
                   f'stroke="{grid}" stroke-width="1" opacity="0.7"/>',
                   label=f"grid {value:.2f}", start=0.05)
        canvas.add(_text(plot_left - 14, y + 5, f"{value:.2f}", _size(identity, 0), dim, mono_font,
                         anchor="end"), label=f"axis {value:.2f}", start=0.05)

    highlight = content.get("highlight_index")
    # A chart with sixty bars cannot carry sixty axis labels. Labels are thinned
    # to at most ten, and the highlighted bar always keeps its own value.
    label_every = int(content.get("label_every") or max(1, round(len(values) / 10)))
    for index, (label, value) in enumerate(zip(labels, values)):
        x = plot_left + slot * index + (slot - bar_w) / 2
        bar_h = (baseline - plot_top) * (value / maximum)
        color = accent if (highlight is None or index == highlight) else grid
        canvas.add(f'<rect __ID__ __STYLE__ x="{x:.1f}" y="{baseline - bar_h:.1f}" width="{bar_w:.1f}" '
                   f'height="{max(1.0, bar_h):.1f}" fill="{color}" opacity="0.95" '
                   f'style="transform-box:fill-box;transform-origin:bottom"/>',
                   label=f"bar {label}", start=next_time(), grow=True, origin="bottom")
        if index == highlight or index % label_every == 0:
            value_text = f"{value:.2f}" if maximum <= 1 else f"{value:g}"
            # The label recorded for QA is the text actually drawn: a check that
            # looks for "0.51" on screen cannot match a label that says "value 23".
            canvas.add(_text(x + bar_w / 2, baseline - bar_h - 14, value_text,
                             _size(identity, 1), ink, mono_font, anchor="middle"),
                       label=f"{value_text} ({label})", start=next_time())
            canvas.add(_text(x + bar_w / 2, baseline + _size(identity, 1) * 1.4, label,
                             _size(identity, 1), dim, body_font, anchor="middle"),
                       label=f"label {label}", start=next_time())

    for note in content.get("annotations") or []:
        canvas.add(_text(margin, height - margin * 0.45, str(note), _size(identity, 1), dim, body_font),
                   label=str(note), start=next_time())
    if content.get("y_label"):
        canvas.add(_text(plot_left - _size(identity, 1) * 2.4, plot_top - _size(identity, 1),
                         str(content["y_label"]), _size(identity, 1), dim, body_font),
                   label=str(content["y_label"]), start=next_time())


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
    lines = content.get("lines") or []
    y = top + _size(identity, 3)
    for line in lines:
        expression = str(line.get("expression", ""))
        note = line.get("note")
        color = accent if line.get("highlight") else ink
        canvas.add(_text(width / 2, y, expression, _size(identity, 3), color, mono_font,
                         anchor="middle"), label=expression, start=next_time())
        if note:
            canvas.add(_text(width / 2, y + _size(identity, 1) * 1.3, str(note), _size(identity, 1),
                             dim, mono_font, anchor="middle"), label=str(note), start=next_time())
        y += _size(identity, 3) * 1.7 + (_size(identity, 1) * 1.2 if note else 0)


def _page_shell(svg_body: str, elements: list[dict], width: int, height: int, duration: float) -> str:
    schedule = json.dumps(elements)
    return f"""<!doctype html>
<html><head><meta charset="utf-8"><title>scene</title>
<style>
  html, body {{ margin: 0; padding: 0; background: transparent; overflow: hidden; }}
  .r2v-frame {{ width: {width}px; height: {height}px; position: relative; }}
  svg {{ position: absolute; inset: 0; }}
  svg * {{ transition: none !important; animation: none !important; }}
</style></head>
<body><div class="r2v-frame"><svg xmlns="http://www.w3.org/2000/svg" width="{width}"
 height="{height}" viewBox="0 0 {width} {height}">{svg_body}</svg></div>
<script>
  const DURATION = {duration};
  const ELEMENTS = {schedule};
  window.DURATION = DURATION;
  window.seek = function (t) {{
    for (const item of ELEMENTS) {{
      const el = document.getElementById(item.id);
      if (!el) continue;
      const ramp = 0.45;
      let p = Math.min(1, Math.max(0, (t - item.in) / ramp));
      p = p < 1 ? p * p * (3 - 2 * p) : 1;
      el.style.opacity = p;
      el.style.transform = item.grow
        ? `scaleY(${{0.001 + 0.999 * p}})`
        : `translateY(${{(1 - p) * 14}}px)`;
    }}
  }};
  window.seek(0);
</script></body></html>
"""


def build(config=None) -> SvgAdapter:
    return SvgAdapter(config)
