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

Every object carries its source and that source's hash. The page refuses to build if
a hash does not match, which is the same rule as a stale artifact, enforced where it
can actually be enforced: at the object.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from ..core.util import read_json

KINDS = ("circle", "line", "rect", "text")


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


def build_act_page(act: dict, identity: dict, width: int, height: int,
                   scale: float = 1.0) -> tuple[str, dict]:
    """One self-contained page for the whole act. ``window.seek(t)`` renders any moment."""
    problems = check_provenance(act)
    if problems:
        raise ActError("the act's objects do not match their sources:\n  " + "\n  ".join(problems))

    objects = act.get("objects") or []
    duration = float(act.get("duration_s") or 0.0)
    if duration <= 0:
        raise ActError("an act needs duration_s")
    ink = identity.get("ink", "#1B1B19")
    dim = identity.get("ink_dim", "#6B6459")
    accent = identity.get("accent", "#C2452D")
    ground = identity.get("ground", "#F4F1EA")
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
            parts.append(
                f'<circle id="{oid}" cx="{float(obj.get("x", 0)):.1f}" '
                f'cy="{float(obj.get("y", 0)):.1f}" r="{float(obj.get("r", 6)):.1f}" '
                f'fill="{obj.get("fill", ink)}" opacity="0"/>')
        elif kind == "line":
            parts.append(
                f'<line id="{oid}" x1="{float(obj.get("x1", 0)):.1f}" '
                f'y1="{float(obj.get("y1", 0)):.1f}" x2="{float(obj.get("x2", 0)):.1f}" '
                f'y2="{float(obj.get("y2", 0)):.1f}" stroke="{obj.get("stroke", accent)}" '
                f'stroke-width="{float(obj.get("width", 2)):.1f}" '
                f'stroke-opacity="{float(obj.get("opacity", 0.35)):.2f}" opacity="0"/>')
        elif kind == "rect":
            parts.append(
                f'<rect id="{oid}" x="{float(obj.get("x", 0)):.1f}" '
                f'y="{float(obj.get("y", 0)):.1f}" width="{float(obj.get("w", 100)):.1f}" '
                f'height="{float(obj.get("h", 100)):.1f}" rx="{float(obj.get("rx", 0)):.1f}" '
                f'fill="{obj.get("fill", accent)}" opacity="0"/>')
        else:
            parts.append(
                f'<text id="{oid}" x="{float(obj.get("x", 0)):.1f}" '
                f'y="{float(obj.get("y", 0)):.1f}" font-family="{font}" '
                f'font-size="{float(obj.get("size", 24)):.0f}" fill="{obj.get("fill", ink)}" '
                f'font-weight="{obj.get("weight", "400")}" opacity="0">'
                f'{_escape(str(obj.get("text", "")))}</text>')

    schedule = json.dumps([{key: value for key, value in obj.items() if key != "source"}
                           for obj in objects])
    camera = json.dumps(act.get("camera") or [])
    scenes = json.dumps(act.get("scenes") or [])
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
  const CAMERA = {camera};
  const SCENES = {scenes};
  const RAMP = 0.6;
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
        return {{x: a.x + (b.x - a.x) * f, y: a.y + (b.y - a.y) * f,
                 zoom: (a.zoom ?? 1) + ((b.zoom ?? 1) - (a.zoom ?? 1)) * f}};
      }}
    }}
    return ordered[ordered.length - 1];
  }}

  window.sceneAt = function (t) {{
    let current = null;
    for (const scene of SCENES) {{
      if (t >= scene.start_s && t < scene.end_s) current = scene;
    }}
    return current ? current.id : null;
  }};

  window.seek = function (t) {{
    const cam = interp(CAMERA, t);
    const zoom = cam.zoom ?? 1;
    // The camera is the frame's choice: the world is bigger than the window.
    const tx = WIDTH / 2 - (cam.x ?? 0) * zoom;
    const ty = HEIGHT / 2 - (cam.y ?? 0) * zoom;
    cameraGroup.setAttribute('transform', `translate(${{tx.toFixed(2)}},${{ty.toFixed(2)}}) scale(${{zoom.toFixed(4)}})`);
    for (const obj of OBJECTS) {{
      const el = document.getElementById(obj.id);
      if (!el) continue;
      const born = obj.born ?? 0, dies = obj.dies ?? DURATION;
      let p = Math.min(1, Math.max(0, (t - born) / RAMP));
      p = p * p * (3 - 2 * p);
      if (t >= dies) p = 0;
      el.setAttribute('opacity', p.toFixed(3));
      // A property that changes over the act is a transition, not a new object.
      for (const key of ['x', 'y', 'r', 'text', 'fill']) {{
        const from = obj['from_' + key], to = obj['to_' + key];
        if (from === undefined || to === undefined) continue;
        const span = Math.max(1e-6, (obj.to_at ?? DURATION) - (obj.from_at ?? born));
        let q = Math.min(1, Math.max(0, (t - (obj.from_at ?? born)) / span));
        q = q * q * (3 - 2 * q);
        if (typeof from === 'number') {{
          const value = from + (to - from) * q;
          if (key === 'text') el.textContent = String(Math.round(value));
          else el.setAttribute(key, value.toFixed(2));
        }} else if (q >= 0.5) {{
          if (key === 'text') el.textContent = String(to);
          else el.setAttribute(key, to);
        }}
      }}
    }}
  }};
  window.seek(0);
</script></body></html>
"""
    facts = {"objects": len(objects), "duration_s": duration,
             "scenes": [scene.get("id") for scene in (act.get("scenes") or [])],
             "camera_keys": len(act.get("camera") or [])}
    return page, facts


def _escape(text: str) -> str:
    return (text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def render_act(act: dict, identity: dict, workdir: str | Path, fps: int = 30,
               width: int = 1920, height: int = 1080, chrome: str | None = None,
               preview: bool = False) -> dict:
    """Capture an act. Preview is a quarter-size, low-rate pass for the edit loop."""
    from .capture import capture_page

    # The preview renders the design-size page into a quarter-size window, so the
    # object coordinates stay the design coordinates and the frame is the only
    # thing that shrinks. Scaling the coordinates instead moved the type off screen.
    scale = 0.25 if preview else 1.0
    page, facts = build_act_page(act, identity, width, height, scale=scale)
    workdir = Path(workdir)
    workdir.mkdir(parents=True, exist_ok=True)
    page_path = workdir / "act.html"
    page_path.write_text(page, encoding="utf-8")
    frames = max(1, int(round(float(act["duration_s"]) * fps)))
    if preview:
        fps = min(fps, 12)
        frames = max(1, int(round(float(act["duration_s"]) * fps)))
    report = capture_page(page_path, workdir / "frames", frames=frames, fps=fps,
                          width=int(width * scale), height=int(height * scale),
                          alpha=False, seek=True,
                          ground=identity.get("ground", "#000000"), chrome=chrome)
    return {"page": str(page_path), "frames": report.get("frames", frames), "fps": fps,
            "width": int(width * scale), "height": int(height * scale),
            "preview": preview, **facts}
