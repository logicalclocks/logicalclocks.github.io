"""Render a diagram fragment to a PNG or an animated GIF, drawn as the docs draw it.

Usage:
    render_figure.py <fragment.html> <out.png | out.gif> [--width PX]

The fragment is a `<figure class="hops-diagram ...">` file, as `diagrams/` holds
them. Headless Chrome draws it with the site's stylesheet and scripts, in the
light theme and at device scale 2, without the docs frame, dot grid and scene
controls, so the drawing fills the image.

A PNG shows the final frame. A GIF plays the fragment's scene, its
`data-viz-scene` timeline, once and then holds the final frame. Chrome draws each
state of the scene from a copy of the fragment whose scene stops after that
step, with reduced motion, so `hops-viz.js` applies the steps at once and every
state is exact. This script animates between the states, at 25 frames a second:

- each change fades in, eased;
- a node that a step lights up (`"state": "active"`) sends out a pulse in its tone;
- a number that a step changes in a text, such as "0 tokens" to "1,200 tokens",
  counts up to its new value;
- a step can send a request along edges before its change fades in:
  `"$flow": ["<path id>", ...]` moves a glowing dot along each listed edge path
  in turn, `"<<path id>"` moves it backwards, for a response, and the dot
  splashes where it lands; a list of path ids in place of one, such as
  `[["<a>", "<b>"]]`, moves a dot along each of them at once.

A step that moves an element fades it from one place to the other instead of
sliding it. Only this script draws the pulses, counts and dots; the docs player
ignores keys that start with `$`.

A GIF needs Pillow: run `uv run --no-project --with pillow python3 <this file> ...`.

--width is the width of the drawing in css pixels; the default is the width of
its viewBox, so its text renders at the docs type size.
Set CHROME when the browser isn't `google-chrome`.
"""

import argparse
import html
import json
import math
import os
import re
import subprocess
import tempfile
from functools import cache
from pathlib import Path


REPO = Path(__file__).resolve().parents[3]

SCALE = 2  # device pixels per css pixel
MARGIN = 16  # white margin around the drawing, in css pixels
FRAME_MS = 40  # one frame of an effect: 25 frames a second
FIRST_MS = 800  # how long the GIF shows the figure before the first step
FADE_MS = 480  # how long the change of a step takes
HOLD_MS = 2500  # how long the GIF holds its final frame before it replays

FLOW_SPEED = 0.3  # how fast a request dot travels, in css pixels per ms
FLOW_MIN_MS = 320  # the shortest time a dot takes for one edge
DOT_RADIUS = 5  # radius of a request dot, in css pixels
TRAIL = 8  # fading copies of the dot that trail behind it
TRAIL_GAP = 3.5  # css pixels between them
SPLASH_GROW = 16  # how far the ring around a landing dot grows, in css pixels

PULSE_MS = 720  # how long the pulse of a node that lights up lasts
PULSE_GROW = 12  # how far it grows beyond the node, in css pixels

COUNT_STEPS = 8  # values a number passes through when it counts up
COUNT_MS = 80  # how long each of them shows

DEFAULT_COLOR = (34, 104, 255)  # the kit's data tone

SCENE = re.compile(r"(<script[^>]*data-viz-scene[^>]*>)(.*?)(</script>)", re.S)
NUMBER = re.compile(r"\d[\d,]*")

HARNESS = """<!doctype html>
<html><head><meta charset="utf-8">
<link rel="stylesheet" href="{css}">
<style>
  :root {{
    --md-default-bg-color: #ffffff;
    --md-default-fg-color: rgba(0, 0, 0, 0.87);
    --md-default-fg-color--light: rgba(0, 0, 0, 0.54);
    --md-default-fg-color--lighter: rgba(0, 0, 0, 0.32);
  }}
  html, body {{ margin: 0; background: #ffffff; }}
  .md-typeset {{ padding: {margin}px; }}
  .md-typeset .hops-diagram {{
    width: {width}px; margin: 0; padding: 0; border: none; background: none;
  }}
  .md-typeset .hops-diagram svg {{ max-width: none; }}
  .hops-viz .hops-viz-toggle,
  .hops-viz ol.hops-viz-steps {{ display: none !important; }}
  * {{ transition: none !important; }}
</style></head>
<body data-md-color-scheme="hopsworks"><div class="md-typeset">
{fragment}
</div>
<script src="{edges}"></script>
<script src="{viz}"></script>
</body></html>
"""

# Writes into the page, for --dump-dom to print: the flow paths, sampled every
# user unit, and the boxes and tone colours of the nodes that light up, in css
# pixels of the page, and the colour of the request dot.
GEOMETRY = """<script>
window.addEventListener("load", function () {
  setTimeout(function () {
    var figure = document.querySelector(".hops-diagram");
    function tone(el, variable) {
      var probe = document.createElementNS("http://www.w3.org/2000/svg", "rect");
      probe.style.fill = "var(" + variable + ")";
      el.appendChild(probe);
      var colour = getComputedStyle(probe).fill;
      el.removeChild(probe);
      return colour;
    }
    var out = {
      dot: tone(figure.querySelector("svg"), "--viz-tone-data"),
      paths: {},
      boxes: {},
    };
    IDS.forEach(function (id) {
      var path = document.getElementById(id);
      if (!path || !path.getTotalLength) return;
      var length = path.getTotalLength();
      var m = path.getScreenCTM();
      var points = [];
      for (var i = 0; i <= Math.ceil(length); i++) {
        var p = path.getPointAtLength(Math.min(i, length));
        points.push([p.x * m.a + p.y * m.c + m.e, p.x * m.b + p.y * m.d + m.f]);
      }
      out.paths[id] = points;
    });
    SELECTORS.forEach(function (selector) {
      var el = figure.querySelector(selector);
      if (!el) return;
      var r = (el.querySelector("rect") || el).getBoundingClientRect();
      out.boxes[selector] = [r.x, r.y, r.width, r.height, tone(el, "--viz-tone")];
    });
    var pre = document.createElement("pre");
    pre.id = "flow-geometry";
    pre.textContent = JSON.stringify(out);
    document.body.appendChild(pre);
  }, 50);
});
</script>
"""


def viewbox_size(fragment: str) -> tuple[float, float]:
    match = re.search(r'viewBox="([^"]+)"', fragment)
    if not match:
        raise SystemExit("the fragment has no viewBox")
    _, _, width, height = (float(v) for v in match.group(1).split())
    return width, height


def read_scene(fragment: str) -> dict:
    match = SCENE.search(fragment)
    if not match:
        raise SystemExit("a GIF needs a fragment with a data-viz-scene timeline")
    return json.loads(match.group(2))


def with_steps(fragment: str, scene: dict, count: int, texts=None) -> str:
    """The fragment, with a scene that stops after its first `count` steps.

    `texts` replaces the text of some elements in the last of those steps.
    """
    steps = [dict(step) for step in scene["steps"][:count]]
    for selector, text in (texts or {}).items():
        steps[-1][selector] = dict(steps[-1][selector], text=text)
    cut = dict(scene, steps=steps)
    return SCENE.sub(lambda m: m.group(1) + json.dumps(cut) + m.group(3), fragment)


def state_holds(scene: dict) -> list[int]:
    """How long the GIF holds the figure before the first step and after each."""
    interval = scene.get("interval", 1000)
    waits = [step.get("$ms", interval) for step in scene["steps"]]
    holds = [FIRST_MS]
    for wait in waits[:-1]:
        holds.append(max(wait - FADE_MS, 100))
    holds.append(HOLD_MS)
    return holds


def lit(step: dict) -> list[str]:
    """The selectors of the nodes that a step lights up."""
    return [
        selector
        for selector, ops in step.items()
        if not selector.startswith("$") and ops.get("state") == "active"
    ]


def counts(fragment: str, scene: dict) -> dict[int, list[dict[str, str]]]:
    """The texts that each step passes through while its numbers count up."""
    texts = {
        f"#{m.group(1)}": m.group(2)
        for m in re.finditer(r'id="([^"]+)"[^>]*>([^<]*)</text>', fragment)
    }
    result = {}
    for index, step in enumerate(scene["steps"]):
        changes = {}
        for selector, ops in step.items():
            if selector.startswith("$") or "text" not in ops:
                continue
            old, new = texts.get(selector), ops["text"]
            texts[selector] = new
            if old is None or NUMBER.sub("#", old, 1) != NUMBER.sub("#", new, 1):
                continue
            a, b = (int(NUMBER.search(t).group().replace(",", "")) for t in (old, new))
            if abs(b - a) >= 3:
                changes[selector] = (a, b, new)
        if not changes:
            continue
        frames = []
        for k in range(1, COUNT_STEPS):
            frame = {}
            for selector, (a, b, new) in changes.items():
                value = a + (b - a) * ease(k / COUNT_STEPS)
                value = round(value, -1 if abs(b - a) >= 200 else 0)
                shown = f"{int(value):,}" if "," in new else str(int(value))
                frame[selector] = NUMBER.sub(shown, new, 1)
            frames.append(frame)
        result[index] = frames
    return result


def harness_page(fragment: str, width: int, extra: str = "") -> str:
    page = HARNESS.format(
        css=(REPO / "docs/css/custom.css").as_uri(),
        edges=(REPO / "docs/js/diagram-edges.js").as_uri(),
        viz=(REPO / "docs/js/hops-viz.js").as_uri(),
        margin=MARGIN,
        width=width,
        fragment=fragment,
    )
    return page.replace("</body>", extra + "</body>")


def chrome(page: str, out: Path, window: str, output: list[str]) -> str:
    """Load the page in Chrome with reduced motion, so every step applies at once."""
    harness = out.with_suffix(".html")
    harness.write_text(page)
    args = [
        os.environ.get("CHROME", "google-chrome"),
        "--headless=new",
        "--disable-gpu",
        "--hide-scrollbars",
        "--force-prefers-reduced-motion",
        f"--force-device-scale-factor={SCALE}",
        f"--user-data-dir={out.with_suffix('.profile')}",
        "--virtual-time-budget=2000",
        f"--window-size={window}",
        *output,
        harness.as_uri(),
    ]
    result = subprocess.run(
        args, check=True, capture_output=True, timeout=120, text=True
    )
    return result.stdout


def screenshot(page: str, out: Path, window: str) -> None:
    chrome(page, out, window, [f"--screenshot={out.resolve()}"])


def rgb(colour: str) -> tuple[int, int, int]:
    values = re.findall(r"\d+", colour)
    return tuple(int(v) for v in values[:3]) if len(values) >= 3 else DEFAULT_COLOR


def geometry(page: str, tmp: Path, window: str, ids: list, selectors: list) -> dict:
    """The flow paths and the boxes of the lit nodes, in device pixels."""
    script = GEOMETRY.replace("IDS", json.dumps(ids))
    script = script.replace("SELECTORS", json.dumps(selectors))
    dom = chrome(
        page.replace("</body>", script + "</body>"), tmp, window, ["--dump-dom"]
    )
    match = re.search(r'<pre id="flow-geometry">(.*?)</pre>', dom, re.S)
    if not match:
        raise SystemExit("Chrome did not report the geometry of the figure")
    found = json.loads(html.unescape(match.group(1)))
    missing = [i for i in ids if i not in found["paths"]]
    if missing:
        raise SystemExit(f"no path with the id {', '.join(missing)} for $flow")
    return {
        "dot": rgb(found["dot"]),
        "paths": {
            i: [(x * SCALE, y * SCALE) for x, y in points]
            for i, points in found["paths"].items()
        },
        "boxes": {
            s: ([v * SCALE for v in box[:4]], rgb(box[4]))
            for s, box in found["boxes"].items()
        },
    }


def ease(t: float) -> float:
    return t * t * (3 - 2 * t)


def paste(frame, layer, x: float, y: float) -> None:
    frame.paste(layer, (round(x), round(y)), layer)


@cache
def disc(radius: float, colour: tuple[int, int, int], alpha: int):
    """A disc, drawn four times larger and scaled down so its edge is smooth."""
    from PIL import Image, ImageDraw

    size = math.ceil(2 * radius) + 2
    big = Image.new("RGBA", (size * 4, size * 4), (*colour, 0))
    c, r = size * 2, radius * 4
    ImageDraw.Draw(big).ellipse([c - r, c - r, c + r, c + r], fill=(*colour, alpha))
    return big.resize((size, size), Image.Resampling.LANCZOS)


def ring(frame, box, radius: float, colour, alpha: int, width: float) -> None:
    """A rounded outline `radius` around a box (x, y, w, h), or a circle."""
    from PIL import Image, ImageDraw

    x, y, w, h = box
    pad = math.ceil(width) + 2
    size = (round(w + 2 * pad), round(h + 2 * pad))
    big = Image.new("RGBA", (size[0] * 3, size[1] * 3), (*colour, 0))
    ImageDraw.Draw(big).rounded_rectangle(
        [pad * 3, pad * 3, (pad + w) * 3, (pad + h) * 3],
        radius=radius * 3,
        outline=(*colour, alpha),
        width=round(width * 3),
    )
    paste(frame, big.resize(size, Image.Resampling.LANCZOS), x - pad, y - pad)


def pulse(frame, box, colour, progress: float) -> None:
    """The pulse of a node that lights up, `progress` of the way through."""
    x, y, w, h = box
    grow = PULSE_GROW * SCALE * ease(progress)
    alpha = round(170 * (1 - progress) ** 1.5)
    if alpha > 0:
        grown = (x - grow, y - grow, w + 2 * grow, h + 2 * grow)
        ring(frame, grown, 4 * SCALE + grow, colour, alpha, 2.5 * SCALE)


def splash(frame, point, colour, progress: float) -> None:
    """The ring around a request dot that lands, `progress` of the way through."""
    r = DOT_RADIUS * SCALE + SPLASH_GROW * SCALE * ease(progress)
    alpha = round(200 * (1 - progress) ** 1.5)
    if alpha > 0:
        ring(
            frame,
            (point[0] - r, point[1] - r, 2 * r, 2 * r),
            r,
            colour,
            alpha,
            SCALE * 2,
        )


def draw_dot(
    frame, trail: list[tuple[float, float]], colour, fade: float = 1.0
) -> None:
    """Draw a request dot at trail[0], with fading copies along the rest."""
    radius = DOT_RADIUS * SCALE
    layers = [(trail[0], radius * 2.6, colour, 56)]
    for i, point in enumerate(trail[1:], start=1):
        share = 1 - i / (TRAIL + 1)
        layers.append(
            (point, radius * (0.35 + 0.6 * share), colour, round(170 * share))
        )
    layers += [
        (trail[0], radius + SCALE, (255, 255, 255), 255),
        (trail[0], radius, colour, 255),
    ]
    for (x, y), r, shade, alpha in layers:
        layer = disc(round(r, 1), shade, round(alpha * fade))
        paste(frame, layer, x - layer.width / 2, y - layer.height / 2)


def flow_ids(step: dict) -> list[str]:
    """The path ids of a step's flow, each group of parallel dots flattened."""
    return [
        name
        for item in step.get("$flow", [])
        for name in ([item] if isinstance(item, str) else item)
    ]


def walk(found: dict, name: str):
    """A function from a distance travelled to a point, and the path's length."""
    points = found["paths"][name.lstrip("<")]
    if name.startswith("<"):
        points = points[::-1]
    distance = [0.0]
    for (x0, y0), (x1, y1) in zip(points[:-1], points[1:], strict=True):
        distance.append(distance[-1] + math.hypot(x1 - x0, y1 - y0))

    def at(d: float) -> tuple[float, float]:
        d = min(max(d, 0.0), distance[-1])
        i = next(k for k, v in enumerate(distance) if v >= d)
        if i == 0:
            return points[0]
        t = (d - distance[i - 1]) / ((distance[i] - distance[i - 1]) or 1.0)
        (x0, y0), (x1, y1) = points[i - 1], points[i]
        return x0 + (x1 - x0) * t, y0 + (y1 - y0) * t

    return at, distance[-1]


def flow_frames(base, flows: list, found: dict) -> tuple[list, list]:
    """The frames of the dots travelling along the flow's paths, over `base`.

    Each item of the flow is a path id, or a list of path ids whose dots travel
    at once and land together. Returns the frames and where the last dots land.
    """
    frames, heads = [], []
    for item in flows:
        walks = [
            walk(found, name) for name in ([item] if isinstance(item, str) else item)
        ]
        longest = max(length for _, length in walks)
        duration = max(FLOW_MIN_MS, longest / SCALE / FLOW_SPEED)
        steps = max(2, round(duration / FRAME_MS))
        for k in range(1, steps + 1):
            frame, heads = base.copy(), []
            for at, length in walks:
                travelled = ease(k / steps) * length
                behind = min(TRAIL, int(travelled / (TRAIL_GAP * SCALE)))
                trail = [
                    at(travelled - g * TRAIL_GAP * SCALE) for g in range(behind + 1)
                ]
                draw_dot(frame, trail, found["dot"])
                heads.append(trail[0])
            frames.append(frame)
    return frames, heads


def write_gif(states: list, counted: dict, scene: dict, found: dict, out: Path) -> None:
    from PIL import Image

    holds = state_holds(scene)
    images = [Image.open(path).convert("RGB") for path in states]
    frames, durations, samples = [images[0]], [holds[0]], []
    steps = zip(images[:-1], images[1:], holds[1:], scene["steps"], strict=True)
    for index, (before, after, hold, step) in enumerate(steps):
        moving, landed = flow_frames(before, step.get("$flow", []), found)
        frames += moving
        durations += [FRAME_MS] * len(moving)
        rolls = [Image.open(p).convert("RGB") for p in counted.get(index, [])]
        pulses = [found["boxes"][s] for s in lit(step) if s in found["boxes"]]
        first = rolls[0] if rolls else after
        if first.tobytes() == before.tobytes() and not (landed or pulses or rolls):
            durations[-1] += hold
            continue

        # The change: a fade into the first value, the count, then the rest of
        # the pulse; the effects are drawn over it by time.
        fades = FADE_MS // FRAME_MS
        change = [
            (Image.blend(before, first, ease(k / fades)), FRAME_MS)
            for k in range(1, fades + 1)
        ]
        change += [(roll, COUNT_MS) for roll in rolls[1:]]
        change += [(after, COUNT_MS)] if rolls else []
        elapsed = sum(d for _, d in change)
        tail = 0
        while pulses and elapsed + tail < PULSE_MS:
            change.append((after, FRAME_MS))
            tail += FRAME_MS
        t = 0
        for image, duration in change:
            frame = image.copy()
            for point in landed if t < FADE_MS else []:
                draw_dot(frame, [point], found["dot"], fade=1 - t / FADE_MS)
                splash(frame, point, found["dot"], t / FADE_MS)
            for box, colour in pulses:
                if t < PULSE_MS:
                    pulse(frame, box, colour, t / PULSE_MS)
            frames.append(frame)
            durations.append(duration)
            t += duration
        samples.append(frames[len(frames) - len(change) // 2 - 1])  # mid-effect
        durations[-1] += max(hold - tail, 100)

    # One palette for every frame, taken from the states and some effects side by side.
    width, height = images[0].size
    tiles = images + samples[:10]
    sheet = Image.new("RGB", (width * len(tiles), height))
    for i, image in enumerate(tiles):
        sheet.paste(image, (i * width, 0))
    palette = sheet.quantize(colors=255, method=Image.Quantize.MEDIANCUT)
    quantized = [
        frame.quantize(palette=palette, dither=Image.Dither.NONE) for frame in frames
    ]
    quantized[0].save(
        out,
        save_all=True,
        append_images=quantized[1:],
        duration=durations,
        loop=0,
        optimize=True,
    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("fragment")
    ap.add_argument("out")
    ap.add_argument("--width", type=int, default=None)
    a = ap.parse_args()

    fragment = Path(a.fragment).read_text()
    vb_width, vb_height = viewbox_size(fragment)
    width = a.width or math.ceil(vb_width)
    height = math.ceil(width * vb_height / vb_width)
    window = f"{width + 2 * MARGIN},{height + 2 * MARGIN}"
    out = Path(a.out)

    with tempfile.TemporaryDirectory() as tmp:
        if out.suffix != ".gif":
            state = Path(tmp) / "final.png"
            screenshot(harness_page(fragment, width), state, window)
            out.write_bytes(state.read_bytes())
            print(out)
            return

        scene = read_scene(fragment)
        steps = scene["steps"]
        ids = sorted({name.lstrip("<") for step in steps for name in flow_ids(step)})
        selectors = sorted({s for step in steps for s in lit(step)})
        page = harness_page(fragment, width)
        found = geometry(page, Path(tmp) / "geometry.png", window, ids, selectors)

        states = []
        for count in range(len(steps) + 1):
            state = Path(tmp) / f"state_{count:02d}.png"
            screenshot(
                harness_page(with_steps(fragment, scene, count), width), state, window
            )
            states.append(state)
        counted = {}
        for index, texts in counts(fragment, scene).items():
            counted[index] = []
            for k, frame in enumerate(texts):
                state = Path(tmp) / f"count_{index:02d}_{k}.png"
                page = harness_page(
                    with_steps(fragment, scene, index + 1, frame), width
                )
                screenshot(page, state, window)
                counted[index].append(state)
        write_gif(states, counted, scene, found, out)
    print(out, f"{len(states)} states", f"{out.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
