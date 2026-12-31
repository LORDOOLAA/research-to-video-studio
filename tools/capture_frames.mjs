#!/usr/bin/env node
/**
 * capture_frames.mjs — turn a page into frames, deterministically.
 *
 * This is the compositor's capture step. Every browser-based engine in this
 * project ends up here, because none of them can be trusted to hand back alpha
 * and none of them knows the channel's frame size.
 *
 *   node tools/capture_frames.mjs <file.html|url> <out-dir> [options]
 *
 *   --seek 1         step the page through window.seek(seconds) and screenshot
 *                    each step. Deterministic: the same page yields the same
 *                    frames. This is the contract an engine must meet to be
 *                    captured rather than trusted.
 *   --seek 0         wall-clock capture instead: screenshot every --dt ms. Only
 *                    for pages driven by CSS or rAF that own no clock.
 *   --frames N       number of frames (required with --seek 1; default 1)
 *   --fps N          frames per second, used to compute the time for each step
 *   --width/--height CSS pixels of the viewport
 *   --scale N        device pixel ratio for the screenshot
 *   --alpha 1        capture with a transparent background
 *   --ground "#RRGGBB"  otherwise: force this colour into the page's ground
 *                    variables, so a page cannot choose the channel's background
 *   --select "css"   clip to this element instead of the whole page
 *   --trim 0.08      shave this fraction off the bottom of the clip (a progress
 *                    bar drawn inside the plate, not a guess at its class name)
 *   --clean 1        remove the tool's own interface: buttons, toolbars,
 *                    watermarks and "SPACE: PAUSE" style interaction hints
 *
 * Prints one JSON line. Exit code 2 on a usage error, 1 on a capture failure.
 */
import { spawn } from "node:child_process";
import { mkdirSync, writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import path from "node:path";

const [src, outDir, ...rest] = process.argv.slice(2);
const opt = {
  seek: 1, frames: 1, fps: 30, dt: 100, width: 1920, height: 1080, scale: 1, start: 0,
  alpha: 0, ground: "#000000", select: "", trim: 0, clean: 0, settle: 1200,
  chrome: process.env.R2V_CHROME || "google-chrome",
};
for (let i = 0; i < rest.length; i += 2) {
  const key = String(rest[i]).replace(/^--/, "");
  if (!(key in opt)) { console.error(`unknown option --${key}`); process.exit(2); }
  opt[key] = ["ground", "select", "chrome"].includes(key) ? rest[i + 1] : Number(rest[i + 1]);
}
if (!src || !outDir) {
  console.error("usage: capture_frames.mjs <html|url> <out-dir> [--frames N] [--fps N] [--alpha 1]");
  process.exit(2);
}
mkdirSync(outDir, { recursive: true });

const url = /^https?:/.test(src) ? src : pathToFileURL(path.resolve(src)).href;
const port = 9300 + Math.floor(Math.random() * 400);
// The browser is a rendering surface for text that may come from a paper, so it
// gets the least privilege that still works. --allow-file-access-from-files is
// gone: the page is one self-contained document and never needs to read a sibling
// file. The sandbox stays on unless a caller says the machine cannot run it
// (a root container is the usual reason), because a page that does escape its
// element then reaches a sandboxed renderer instead of the user's home.
const chromeArgs = [
  "--headless=new", `--remote-debugging-port=${port}`, "--disable-gpu", "--hide-scrollbars",
  "--font-render-hinting=none", "--disable-extensions", "--disable-background-networking",
  `--window-size=${opt.width},${opt.height}`, "about:blank",
];
if (process.env.R2V_NO_SANDBOX === "1") chromeArgs.splice(4, 0, "--no-sandbox");
const chrome = spawn(opt.chrome, chromeArgs, { stdio: ["ignore", "ignore", "pipe"] });
let chromeErr = "";
chrome.stderr.on("data", (chunk) => { chromeErr += chunk.toString(); });

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

async function debuggingUrl() {
  for (let attempt = 0; attempt < 80; attempt++) {
    try {
      const response = await fetch(`http://127.0.0.1:${port}/json/version`);
      const body = await response.json();
      if (body.webSocketDebuggerUrl) return body.webSocketDebuggerUrl;
    } catch { /* not listening yet */ }
    await sleep(150);
  }
  throw new Error(`chrome did not expose a debugging endpoint. stderr: ${chromeErr.slice(-400)}`);
}

let messageId = 0;
const pending = new Map();
function send(ws, method, params = {}, sessionId) {
  const id = ++messageId;
  ws.send(JSON.stringify({ id, method, params, ...(sessionId ? { sessionId } : {}) }));
  return new Promise((resolve, reject) => pending.set(id, { resolve, reject }));
}

const fail = (message) => {
  try { chrome.kill("SIGKILL"); } catch { /* already gone */ }
  console.error(JSON.stringify({ ok: false, error: message }));
  process.exit(1);
};

const ws = new WebSocket(await debuggingUrl());
await new Promise((resolve) => (ws.onopen = resolve));
ws.onmessage = (event) => {
  const message = JSON.parse(event.data);
  if (message.id && pending.has(message.id)) {
    const { resolve, reject } = pending.get(message.id);
    pending.delete(message.id);
    message.error ? reject(new Error(JSON.stringify(message.error))) : resolve(message.result);
  }
};

try {
  const { targetId } = await send(ws, "Target.createTarget", { url: "about:blank" });
  const { sessionId } = await send(ws, "Target.attachToTarget", { targetId, flatten: true });
  const S = (method, params) => send(ws, method, params, sessionId);

  await S("Page.enable");
  await S("Runtime.enable");
  await S("Emulation.setDeviceMetricsOverride", {
    width: opt.width, height: opt.height, deviceScaleFactor: 1, mobile: false,
  });
  // omitBackground alone does not clear headless Chrome's default backdrop;
  // the default background colour has to be overridden as well.
  if (opt.alpha) {
    await S("Emulation.setDefaultBackgroundColorOverride", { color: { r: 0, g: 0, b: 0, a: 0 } });
  }
  await S("Page.navigate", { url });
  await sleep(opt.settle);

  const ground = opt.alpha ? "transparent" : opt.ground;
  await S("Runtime.evaluate", {
    expression: `(() => {
      const g = ${JSON.stringify(ground)};
      const css = \`
        html, body { background: \${g} !important; background-color: \${g} !important; }
        :root, [data-theme] {
          --sc-paper: \${g} !important; --sc-paper-2: \${g} !important;
          --anatomy-card: \${g} !important; --anatomy-paper: \${g} !important;
          --card: \${g} !important; --page: \${g} !important; --bg: \${g} !important;
        }\`;
      const style = document.createElement("style");
      style.textContent = css;
      document.head.appendChild(style);
      document.querySelectorAll("rect").forEach((rect) => {
        const fill = (rect.getAttribute("style") || "") + (rect.getAttribute("fill") || "");
        // With alpha requested, a white or near-white card is a background too:
        // several engines paint their plate as an opaque rect rather than a CSS
        // background, so removing the CSS alone leaves a white box in the frame.
        const cardish = /anatomy-card|sc-paper|#fbfbfa|#fefefe|#fff\b|#ffffff|\bwhite\b|#131313/i;
        if (cardish.test(fill)) rect.style.fill = g;
      });
      return g;
    })()`, returnByValue: true,
  });

  if (opt.clean) {
    await S("Runtime.evaluate", {
      expression: `(() => {
        const selectors = ['.sc-j-controls', '.sc-hud', 'button', '[role="toolbar"]', 'nav', 'footer',
          '.sc-toolbar', '.sc-controls', '[data-controls]', '.sc-watermark', '[data-sc-watermark]',
          '.sc-progress', '[class*="progress"]', '[class*="watermark"]', '[class*="replay"]',
          '.iso-hint', '[class*="hint"]', '.iso-caption', '[class*="caption"]'];
        let removed = 0;
        selectors.forEach((q) => document.querySelectorAll(q).forEach((el) => { el.remove(); removed++; }));
        const hint = /^(SPACE|CLICK|DRAG|HOVER|FOCUS|TAB|PRESS|SCROLL)\\b|PAUSE OR RESUME|FOCUS TERMINAL/i;
        document.querySelectorAll("text, span, div, p, small").forEach((el) => {
          const t = (el.textContent || "").trim();
          if (t && t.length < 90 && hint.test(t)) { el.remove(); removed++; }
        });
        return removed;
      })()`, returnByValue: true,
    });
  }

  const box = await S("Runtime.evaluate", {
    expression: `(() => {
      const list = ${JSON.stringify(opt.select || "")}
        ? [${JSON.stringify(opt.select || "")}]
        : ['.r2v-frame', '.sc-figure', '.iso-plate', 'figure', 'main', 'body'];
      let element = null;
      for (const q of list) { element = document.querySelector(q); if (element) break; }
      if (!element) return null;
      const rect = element.getBoundingClientRect();
      const trim = Math.round(rect.height * ${opt.trim});
      return { x: Math.round(rect.x), y: Math.round(rect.y),
               width: Math.round(rect.width), height: Math.round(rect.height - trim) };
    })()`, returnByValue: true,
  });
  const content = box.result.value;

  const hasSeek = await S("Runtime.evaluate", {
    expression: "typeof window.seek === 'function'", returnByValue: true,
  });
  if (opt.seek && !hasSeek.result.value) {
    fail("page has no window.seek(seconds); pass --seek 0 for wall-clock capture");
  }

  const frames = opt.seek ? opt.frames : opt.frames;
  // A long act is captured in chunks: --start offsets both the seek time and the
  // file numbering, so chunk two continues where chunk one stopped rather than
  // re-rendering the whole act because the process died at minute four.
  const first = opt.start;
  const written = [];
  // What the projection refused and what it had to clamp, per frame. A dot behind the
  // lens has no image and a dot the size of the frame is not a dot; both are counted
  // here so a frame can say what it left out instead of dropping it quietly.
  let clipped = 0, clamped = 0;
  // Objects whose position resolved to something that is not a number. They are not on
  // the frame, and a render that says ok while a line is missing is the worst shape of
  // failure: every signal says success. The ids travel back so the caller can fail the
  // run and name them.
  const unresolved = new Set();
  // Cells whose datum fell outside a ramp's domain and were painted with the end colour
  // because the spec said "outside": "clamp". The count travels back so a render says
  // what it did rather than quietly painting the edge.
  const rampsClamped = new Set();
  for (let step = 0; step < frames; step++) {
    const index = first + step;
    if (opt.seek) {
      const t = index / opt.fps;
      await S("Runtime.evaluate", {
        expression: `window.seek(${t}); new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))`,
        awaitPromise: true, returnByValue: true,
      });
    }
    if (opt.seek) {
      const counts = await S("Runtime.evaluate", {
        expression: "JSON.stringify({clipped: window.__clipped ?? 0, clamped: window.__clamped ?? 0, unresolved: window.__unresolved ?? [], ramps: window.__ramps_clamped ?? []})",
        returnByValue: true,
      });
      const value = JSON.parse(counts.result.value || "{}");
      clipped = Math.max(clipped, Number(value.clipped) || 0);
      clamped = Math.max(clamped, Number(value.clamped) || 0);
      for (const id of (value.unresolved || [])) unresolved.add(String(id));
      for (const id of (value.ramps || [])) rampsClamped.add(String(id));
    }
    const shot = await S("Page.captureScreenshot", {
      format: "png",
      omitBackground: Boolean(opt.alpha),
      captureBeyondViewport: true,
      clip: content
        ? { x: content.x, y: content.y, width: content.width, height: content.height, scale: opt.scale }
        : { x: 0, y: 0, width: opt.width, height: opt.height, scale: opt.scale },
    });
    const file = path.join(outDir, `frame_${String(index).padStart(5, "0")}.png`);
    writeFileSync(file, Buffer.from(shot.data, "base64"));
    written.push(file);
    if (!opt.seek) await sleep(opt.dt);
  }

  ws.close();
  chrome.kill("SIGKILL");
  console.log(JSON.stringify({
    ok: true, frames: written.length, dir: outDir, content_box: content,
    first: written[0], last: written[written.length - 1],
    clipped, clamped,
    unresolved: unresolved.size, unresolved_ids: Array.from(unresolved),
    ramp_clamped: rampsClamped.size, ramp_clamped_ids: Array.from(rampsClamped),
  }));
} catch (error) {
  fail(String(error && error.message ? error.message : error));
}
