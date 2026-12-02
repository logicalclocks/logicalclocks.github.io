"""Render a diagram fragment to a PNG, drawn as the docs draw it.

Usage:
    render_figure.py <fragment.html> <out.png> [--width PX]

The fragment is a `<figure class="hops-diagram ...">` file, as `diagrams/` holds
them. Headless Chrome draws it with the site's stylesheet and scripts, in the
light theme and at device scale 2. An animated figure shows its final frame.
--width is the width of the drawing in css pixels; the default is the 52rem the
docs draw a figure at most. Set CHROME when the browser isn't `google-chrome`.
"""

import argparse
import math
import os
import re
import subprocess
import tempfile
from pathlib import Path


REPO = Path(__file__).resolve().parents[3]

# The figure's padding and border in docs/css/custom.css, and a white margin.
PAD_X, PAD_Y, BORDER, MARGIN = 20, 16, 1, 16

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
  .md-typeset .hops-diagram {{ box-sizing: border-box; width: {figure}px; margin: 0; }}
  .md-typeset .hops-diagram svg {{ max-width: none; }}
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


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("fragment")
    ap.add_argument("out")
    ap.add_argument("--width", type=int, default=832)
    a = ap.parse_args()

    fragment = Path(a.fragment).read_text()
    vb_width, vb_height = viewbox_size(fragment)
    figure_width = a.width + 2 * (PAD_X + BORDER)
    figure_height = a.width * vb_height / vb_width + 2 * (PAD_Y + BORDER)
    window_width = figure_width + 2 * MARGIN
    window_height = math.ceil(figure_height) + 2 * MARGIN

    page = HARNESS.format(
        css=(REPO / "docs/css/custom.css").as_uri(),
        edges=(REPO / "docs/js/diagram-edges.js").as_uri(),
        viz=(REPO / "docs/js/hops-viz.js").as_uri(),
        margin=MARGIN,
        figure=figure_width,
        fragment=fragment,
    )
    with tempfile.TemporaryDirectory() as tmp:
        harness = Path(tmp) / "figure.html"
        harness.write_text(page)
        chrome = os.environ.get("CHROME", "google-chrome")
        subprocess.run(
            [
                chrome,
                "--headless=new",
                "--disable-gpu",
                "--hide-scrollbars",
                "--force-prefers-reduced-motion",
                "--force-device-scale-factor=2",
                "--virtual-time-budget=2000",
                f"--window-size={window_width},{window_height}",
                f"--screenshot={Path(a.out).resolve()}",
                harness.as_uri(),
            ],
            check=True,
            capture_output=True,
            timeout=120,
        )
    print(a.out)


if __name__ == "__main__":
    main()
