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
state is exact. The changes between states are drawn here as eased fades at 25
frames a second, and each state is held for its step's time. A step that moves
an element fades it from one place to the other instead of sliding it.

A step can also send a request along edges before its change fades in:
`"$flow": ["<path id>", ...]` moves a dot along each listed edge path in turn,
and `"<<path id>"` moves it backwards, for a response. Only this script draws
the dots; the docs player ignores keys that start with `$`.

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
FRAME_MS = 40  # one frame of a fade or a flow: 25 frames a second
FIRST_MS = 800  # how long the GIF shows the figure before the first step
FADE_MS = 480  # how long the change of a step takes
HOLD_MS = 2500  # how long the GIF holds its final frame before it replays

FLOW_SPEED = 0.3  # how fast a request dot travels, in css pixels per ms
FLOW_MIN_MS = 320  # the shortest time a dot takes for one edge
DOT_RADIUS = 4.5  # radius of a request dot, in css pixels
TRAIL = 5  # fading copies of the dot that trail behind it
TRAIL_GAP = 4  # css pixels between them
DEFAULT_DOT_COLOR = "#2268ff"  # the kit's data tone

SCENE = re.compile(r"(<script[^>]*data-viz-scene[^>]*>)(.*?)(</script>)", re.S)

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

# Writes the flow paths, sampled every user unit, in css pixels of the page, and
# the kit's data tone into the page, for --dump-dom to print.
GEOMETRY = """<script>
window.addEventListener("load", function () {
  setTimeout(function () {
    var figure = document.querySelector(".hops-diagram");
    var out = {
      color: getComputedStyle(figure).getPropertyValue("--viz-tone-data").trim(),
      paths: {},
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


def with_steps(fragment: str, scene: dict, count: int) -> str:
    """The fragment, with a scene that stops after its first `count` steps."""
    cut = dict(scene, steps=scene["steps"][:count])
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


def flow_geometry(page: str, tmp: Path, window: str, ids: list[str]) -> dict:
    """The flow paths in device pixels, and the colour of the request dot."""
    script = GEOMETRY.replace("IDS", json.dumps(ids))
    dom = chrome(
        page.replace("</body>", script + "</body>"), tmp, window, ["--dump-dom"]
    )
    match = re.search(r'<pre id="flow-geometry">(.*?)</pre>', dom, re.S)
    if not match:
        raise SystemExit("Chrome did not report the flow paths")
    geometry = json.loads(html.unescape(match.group(1)))
    missing = [i for i in ids if i not in geometry["paths"]]
    if missing:
        raise SystemExit(f"no path with the id {', '.join(missing)} for $flow")
    paths = {
        i: [(x * SCALE, y * SCALE) for x, y in points]
        for i, points in geometry["paths"].items()
    }
    return {"paths": paths, "color": geometry["color"] or DEFAULT_DOT_COLOR}


def ease(t: float) -> float:
    return t * t * (3 - 2 * t)


@cache
def sprite(radius: float, color: tuple[int, int, int], alpha: int):
    """A disc, drawn four times larger and scaled down so its edge is smooth."""
    from PIL import Image, ImageDraw

    size = math.ceil(2 * radius) + 2
    big = Image.new("RGBA", (size * 4, size * 4), (*color, 0))
    centre = size * 2
    ImageDraw.Draw(big).ellipse(
        [
            centre - radius * 4,
            centre - radius * 4,
            centre + radius * 4,
            centre + radius * 4,
        ],
        fill=(*color, alpha),
    )
    return big.resize((size, size), Image.Resampling.LANCZOS)


def draw_dot(frame, trail: list[tuple[float, float]], color, fade: float = 1.0) -> None:
    """Draw a request dot at trail[0], with fading copies along the rest."""
    radius = DOT_RADIUS * SCALE
    layers = [(trail[0], radius * 2.2, color, 46)]
    for i, point in enumerate(trail[1:], start=1):
        layers.append(
            (point, radius * (1 - 0.12 * i), color, int(150 * (1 - i / (TRAIL + 1))))
        )
    layers += [
        (trail[0], radius + SCALE, (255, 255, 255), 255),
        (trail[0], radius, color, 255),
    ]
    for (x, y), r, rgb, alpha in layers:
        disc = sprite(round(r, 1), rgb, round(alpha * fade))
        frame.paste(disc, (round(x - disc.width / 2), round(y - disc.height / 2)), disc)


def flow_frames(base, flows: list[str], geometry: dict) -> tuple[list, list]:
    """The frames of a dot travelling along the flow's paths, over `base`."""
    color = tuple(int(geometry["color"].lstrip("#")[i : i + 2], 16) for i in (0, 2, 4))
    frames, trail = [], []
    for name in flows:
        points = geometry["paths"][name.lstrip("<")]
        if name.startswith("<"):
            points = points[::-1]
        distance = [0.0]
        for (x0, y0), (x1, y1) in zip(points[:-1], points[1:], strict=True):
            distance.append(distance[-1] + math.hypot(x1 - x0, y1 - y0))
        total = distance[-1]

        def at(d: float, points=points, distance=distance) -> tuple[float, float]:
            d = min(max(d, 0.0), distance[-1])
            i = next(k for k, v in enumerate(distance) if v >= d)
            if i == 0:
                return points[0]
            span = distance[i] - distance[i - 1] or 1.0
            t = (d - distance[i - 1]) / span
            (x0, y0), (x1, y1) = points[i - 1], points[i]
            return x0 + (x1 - x0) * t, y0 + (y1 - y0) * t

        duration = max(FLOW_MIN_MS, total / SCALE / FLOW_SPEED)
        steps = max(2, round(duration / FRAME_MS))
        for k in range(1, steps + 1):
            head = ease(k / steps) * total
            gaps = range(min(TRAIL, int(head / (TRAIL_GAP * SCALE))) + 1)
            trail = [at(head - g * TRAIL_GAP * SCALE) for g in gaps]
            frame = base.copy()
            draw_dot(frame, trail, color)
            frames.append(frame)
    return frames, trail and [trail[0]]


def write_gif(states: list[Path], scene: dict, geometry: dict, out: Path) -> None:
    from PIL import Image

    holds = state_holds(scene)
    images = [Image.open(path).convert("RGB") for path in states]
    color = tuple(int(geometry["color"].lstrip("#")[i : i + 2], 16) for i in (0, 2, 4))
    frames = [images[0]]
    durations = [holds[0]]
    samples = []
    steps = zip(images[:-1], images[1:], holds[1:], scene["steps"], strict=True)
    for before, after, hold, step in steps:
        moving, stop = flow_frames(before, step.get("$flow", []), geometry)
        frames += moving
        durations += [FRAME_MS] * len(moving)
        samples += moving[len(moving) // 2 : len(moving) // 2 + 1]
        if after.tobytes() != before.tobytes() or stop:
            fades = FADE_MS // FRAME_MS
            for k in range(1, fades + 1):
                frame = Image.blend(before, after, ease(k / fades))
                if stop:
                    draw_dot(frame, stop, color, fade=1 - k / fades)
                frames.append(frame)
                durations.append(FRAME_MS)
        durations[-1] += hold

    # One palette for every frame, taken from the states and some dots side by side.
    width, height = images[0].size
    tiles = images + samples[:8]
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
        ids = sorted(
            {
                name.lstrip("<")
                for step in scene["steps"]
                for name in step.get("$flow", [])
            }
        )
        geometry = {"paths": {}, "color": DEFAULT_DOT_COLOR}
        if ids:
            page = harness_page(fragment, width)
            geometry = flow_geometry(page, Path(tmp) / "geometry.png", window, ids)
        states = []
        for count in range(len(scene["steps"]) + 1):
            state = Path(tmp) / f"state_{count:02d}.png"
            page = harness_page(with_steps(fragment, scene, count), width)
            screenshot(page, state, window)
            states.append(state)
        write_gif(states, scene, geometry, out)
    print(out, f"{len(states)} states", f"{out.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
