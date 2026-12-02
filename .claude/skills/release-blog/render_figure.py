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
state is exact. The fades between states are drawn here, and each state is held
for its step's time. A step that moves an element fades it from one place to
the other instead of sliding it.
A GIF needs Pillow: run `uv run --no-project --with pillow python3 <this file> ...`.

--width is the width of the drawing in css pixels; the default is the width of
its viewBox, so its text renders at the docs type size.
Set CHROME when the browser isn't `google-chrome`.
"""

import argparse
import json
import math
import os
import re
import subprocess
import tempfile
from pathlib import Path


REPO = Path(__file__).resolve().parents[3]

MARGIN = 16  # white margin around the drawing, in css pixels
FIRST_MS = 800  # how long the GIF shows the figure before the first step
FADE_MS = 450  # the kit's --viz-duration: how long the change of a step takes
FADE_FRAMES = 5  # frames that draw that change
HOLD_MS = 2500  # how long the GIF holds its final frame before it replays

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


def harness_page(fragment: str, width: int) -> str:
    return HARNESS.format(
        css=(REPO / "docs/css/custom.css").as_uri(),
        edges=(REPO / "docs/js/diagram-edges.js").as_uri(),
        viz=(REPO / "docs/js/hops-viz.js").as_uri(),
        margin=MARGIN,
        width=width,
        fragment=fragment,
    )


def screenshot(page: str, out: Path, window: str) -> None:
    """Draw the page in Chrome with reduced motion, so every step applies at once."""
    harness = out.with_suffix(".html")
    harness.write_text(page)
    chrome = os.environ.get("CHROME", "google-chrome")
    args = [
        chrome,
        "--headless=new",
        "--disable-gpu",
        "--hide-scrollbars",
        "--force-prefers-reduced-motion",
        "--force-device-scale-factor=2",
        f"--user-data-dir={out.with_suffix('.profile')}",
        "--virtual-time-budget=2000",
        f"--window-size={window}",
        f"--screenshot={out.resolve()}",
        harness.as_uri(),
    ]
    subprocess.run(args, check=True, capture_output=True, timeout=120)


def write_gif(states: list[Path], holds: list[int], out: Path) -> None:
    from PIL import Image

    images = [Image.open(path).convert("RGB") for path in states]
    frames = [images[0]]
    durations = [holds[0]]
    for before, after, hold in zip(images[:-1], images[1:], holds[1:], strict=True):
        if after.tobytes() == before.tobytes():
            durations[-1] += hold
            continue
        for k in range(1, FADE_FRAMES + 1):
            frames.append(Image.blend(before, after, k / FADE_FRAMES))
            durations.append(FADE_MS // FADE_FRAMES)
        durations[-1] += hold

    # One palette for every frame, taken from all the states side by side.
    width, height = images[0].size
    sheet = Image.new("RGB", (width * len(images), height))
    for i, image in enumerate(images):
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
        states = []
        for count in range(len(scene["steps"]) + 1):
            state = Path(tmp) / f"state_{count:02d}.png"
            page = harness_page(with_steps(fragment, scene, count), width)
            screenshot(page, state, window)
            states.append(state)
        write_gif(states, state_holds(scene), out)
    print(out, f"{len(states)} states", f"{out.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
