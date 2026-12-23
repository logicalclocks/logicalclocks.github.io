"""Render a diagram fragment to a PNG or an animated GIF, drawn as the docs draw it.

Usage:
    render_figure.py <fragment.html> <out.png | out.gif> [--width PX] [--ref REF]
                     [--frames DIR]

The fragment is a `<figure class="hops-diagram ...">` file, as `diagrams/` holds
them. Headless Chrome draws it with the site's stylesheet and scripts, in the
light theme and at device scale 2, without the docs frame, dot grid and scene
controls, so the drawing fills the image.

A PNG shows the final frame. A GIF plays the fragment's scene, its
`data-viz-scene` timeline, holds the final frame for a moment, and plays it
again. Chrome draws each state of the scene from a copy of the fragment whose
scene stops after that step, with reduced motion, so `hops-viz.js` applies the
steps at once and every state is exact. This script animates between the
states, at 25 frames a second:

- each change fades in, eased;
- a node that a step lights up (`"state": "active"`) sends out a pulse in its
  tone, where it is and in the tone it has once the step applies;
- a number that a step changes in a text, such as "0 tokens" to "1,200 tokens",
  counts up to its new value;
- a step can send a request along edges before its change fades in:
  `"$flow": ["to-gateway", "to-model"]` moves a glowing dot along each listed
  edge path in turn, a leading `<`, as in `"<to-gateway"`, moves it backwards,
  for a response, and the dot splashes where it lands; a list of path ids in
  place of one, such as `[["to-a", "to-b"]]`, moves a dot along each of them
  at once;
- a step can instead run traffic, requests that senders send at their own
  times and paces, which overlap and land when they each arrive:

      "$traffic": {"seed": 3, "senders": [
        {"start": [0, 600], "pace": [200, 900], "requests": 3,
         "route": ["to-gateway", "to-model", [300, 900], "<to-model", "<to-gateway"]}
      ]}

  A sender sends its first request at `start` ms into the step, and each next
  one `pace` ms after the answer to the one before. A route lists path ids,
  one hop at a time (a parallel group of `$flow` is refused), pauses in ms,
  such as the time the model takes to answer, and `{"ops": {...}}`, scene ops
  applied at that moment. A pair `[low, high]` in
  place of a number is drawn at random between the two, from `seed`, so the
  same scene always draws the same GIF. `requests` is a count, or a list with
  an object per request, which may give it its own `route` and `after`, ops
  applied when its answer lands, such as growing a usage bar or marking a
  refused request. Put an op where it happens in reality, such as usage that
  the gateway counts as the answer passes it. A pause right after a hop holds
  the dot where it docked, and one of at least PROCESS_MIN_MS is work of that
  node, such as a model that answers or an agent that runs a tool on the
  answer: a spinner turns around the dot and the node's outline glows while it
  has work. When the next hop leaves the node from elsewhere, the dot glides
  across it, as a request passes through a gateway. A route that ends on a hop
  splashes where the dot lands, and one that ends on a pause fades the dot out
  where it waited. Traffic moves at less than half the speed of a flow, so the
  reader can follow one request among the others. A step has `$flow` or
  `$traffic`, not both. The figure cross-fades into the state
  each timed op makes. The step's own ops are the state it settles on, so they
  repeat the final values of its timed ops.

A step that moves an element fades it from one place to the other instead of
sliding it. Only this script draws the pulses, counts and dots; the docs player
ignores keys that start with `$`.

A GIF needs Pillow: run `uv run --no-project --with pillow python3 <this file> ...`.

--width is the width of the drawing in css pixels; the default is the width of
its viewBox, so its text renders at the docs type size.
--frames DIR writes the frames to check a GIF by into DIR, as PNGs in the
GIF's colours: `00.png` is the figure before the first step, `NN.png` the
state after step NN, and `NN-flow-K.png` the middle of the K-th hop of the
dots of step NN, or, for traffic, the traffic K quarters of the way through.
--ref draws it with the diagram kit (`custom.css`, `diagram-edges.js` and
`hops-viz.js`) as it was at a git ref, such as the release commit a docs diagram
was taken from; the default is the kit of the working tree.
Set CHROME when the browser isn't `google-chrome`.
"""

import argparse
import html
import itertools
import json
import math
import os
import random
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
HOLD_MS = 2500  # how long the GIF holds its final frame before it plays again

FLOW_SPEED = 0.3  # how fast a request dot travels, in css pixels per ms
FLOW_MIN_MS = 320  # the shortest time a dot takes for one edge
DOT_RADIUS = 5  # radius of a request dot, in css pixels
TRAIL = 8  # fading copies of the dot that trail behind it
TRAIL_GAP = 3.5  # css pixels between them
SPLASH_GROW = 16  # how far the ring around a landing dot grows, in css pixels

TIMED_FADE_MS = 240  # how long the change of a timed op of traffic takes
TRAFFIC_SPEED = 0.14  # how fast the requests of traffic travel, slower than
# a flow's so the reader can follow each one among the others, in css px per ms
TRAFFIC_MIN_MS = 560  # the shortest time a request of traffic takes for one edge
GLIDE_SPEED = 0.28  # how fast a request crosses a node it passes through
PROCESS_MIN_MS = 240  # the shortest pause a node shows it works on a request in
SPIN_MS = 900  # one turn of the spinner around a request a node works on
SPIN_RADIUS = 15  # its radius, in css pixels, clear of the halo of the dot
SPIN_ARC = 110  # the arc it draws, in degrees
BUSY_GAP = 3  # how far outside a working node its outline glows, in css pixels
BUSY_FADE_MS = 160  # how long that glow and the spinner take to fade in or out
DOCK_REACH = 8  # how far from a node's border a hop may end and still dock on it

PULSE_MS = 720  # how long the pulse of a node that lights up lasts
PULSE_GROW = 12  # how far it grows beyond the node, in css pixels

COUNT_STEPS = 8  # values a number passes through when it counts up
COUNT_MS = 80  # how long each of them shows

DEFAULT_COLOR = (34, 104, 255)  # the kit's data tone

PALETTE_SAMPLES = 16  # frames of effects that the GIF's palette is taken from
DOT_SHADES = 12  # palette entries kept for the request dot, faded into white

# The diagram kit, as paths in the docs repo.
KIT = {
    "css": "docs/css/custom.css",
    "edges": "docs/js/diagram-edges.js",
    "viz": "docs/js/hops-viz.js",
}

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

# Finds an element of the drawing by its address, the indices of the children
# from the svg down to it. An element keeps its address from state to state: a
# step changes attributes and texts, and a text it writes replaces only the
# children of the element it writes into.
ADDRESS = """
    var svg = document.querySelector(".hops-diagram svg");
    function address(el) {
      var indices = [];
      for (; el !== svg; el = el.parentElement) {
        indices.unshift(Array.prototype.indexOf.call(el.parentElement.children, el));
      }
      return indices.join("/");
    }
    function at(where) {
      return where.split("/").reduce(function (el, i) {
        return el && el.children[Number(i)];
      }, svg);
    }
"""

# Writes into the page, for --dump-dom to print: the flow paths, sampled every
# user unit, and the boxes and tone colours of every node that a selector of
# the nodes that light up matches, in css pixels of the page; the addresses of
# the elements that each selector of the texts matches; the texts of those and
# of the addresses asked for; the box of every node, for a step with traffic;
# and the colour of the request dot.
PROBE = (
    """<script>
window.addEventListener("load", function () {
  setTimeout(function () {"""
    + ADDRESS
    + """
    var wanted = WANTED;
    function tone(el, variable) {
      var probe = document.createElementNS("http://www.w3.org/2000/svg", "rect");
      probe.style.fill = "var(" + variable + ")";
      el.appendChild(probe);
      var colour = getComputedStyle(probe).fill;
      el.removeChild(probe);
      return colour;
    }
    var out = {
      dot: tone(svg, "--viz-tone-data"),
      paths: {},
      boxes: {},
      matches: {},
      texts: {},
    };
    wanted.ids.forEach(function (id) {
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
    wanted.lit.forEach(function (selector) {
      out.boxes[selector] = Array.prototype.map.call(
        svg.querySelectorAll(selector),
        function (el) {
          var r = (el.querySelector("rect") || el).getBoundingClientRect();
          return [r.x, r.y, r.width, r.height, tone(el, "--viz-tone")];
        }
      );
    });
    if (wanted.nodes) {
      out.nodes = Array.prototype.map.call(
        svg.querySelectorAll("rect.viz-node, rect.viz-kv-frame"),
        function (el) {
          var r = el.getBoundingClientRect();
          return [r.x, r.y, r.width, r.height];
        }
      );
    }
    wanted.texts.forEach(function (selector) {
      out.matches[selector] = Array.prototype.map.call(
        svg.querySelectorAll(selector),
        function (el) {
          var where = address(el);
          out.texts[where] = el.textContent;
          return where;
        }
      );
    });
    wanted.addresses.forEach(function (where) {
      var el = at(where);
      if (el) out.texts[where] = el.textContent;
    });
    var pre = document.createElement("pre");
    pre.id = "probe";
    pre.textContent = JSON.stringify(out);
    document.body.appendChild(pre);
  }, 50);
});
</script>
"""
)

# Replaces the texts of elements, by their address, once the scene has applied.
RETEXT = (
    """<script>
window.addEventListener("load", function () {"""
    + ADDRESS
    + """
  var texts = TEXTS;
  Object.keys(texts).forEach(function (where) {
    at(where).textContent = texts[where];
  });
});
</script>
"""
)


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


def with_script(page: str, script: str) -> str:
    return page.replace("</body>", script + "</body>")


def state_holds(scene: dict) -> list[int]:
    """How long the GIF holds the figure before the first step and after each.

    The pauses are the docs player's: a missing, null or zero value means the
    default.
    """
    interval = scene.get("interval") or 1000
    waits = [step.get("$ms") or interval for step in scene["steps"]]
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


def number(text: str) -> int:
    """The first number in a text, such as 1200 in "1,200 tokens"."""
    return int(NUMBER.search(text).group().replace(",", ""))


def counts_up(old: str, new: str) -> bool:
    """Whether a change of text is a number that counts up or down.

    It is when both texts hold a number, are the same around it, and the
    numbers are at least 3 apart.
    """
    if old == new or not NUMBER.search(old):
        return False
    if NUMBER.sub("#", old, 1) != NUMBER.sub("#", new, 1):
        return False
    return abs(number(new) - number(old)) >= 3


def written(step: dict, found: dict) -> dict[str, str]:
    """The elements a step writes a text into, by address, with their text before it.

    An element that the step also types into shows the typing instead, so it
    doesn't count.
    """
    ops = {s: o for s, o in step.items() if not s.startswith("$")}
    typed = {a for s, o in ops.items() if "type" in o for a in found["matches"][s]}
    return {
        where: found["texts"][where]
        for s, o in ops.items()
        if "text" in o
        for where in found["matches"][s]
        if where not in typed
    }


def counts(changes: dict[str, tuple[str, str]]) -> list[dict[str, str]]:
    """The texts that the numbers of a step pass through while they count up.

    `changes` maps the address of each element whose number counts to its text
    before and after the step.
    """
    frames = []
    for k in range(1, COUNT_STEPS):
        frame = {}
        for where, (old, new) in changes.items():
            a, b = number(old), number(new)
            value = a + (b - a) * ease(k / COUNT_STEPS)
            value = round(value, -1 if abs(b - a) >= 200 else 0)
            shown = f"{int(value):,}" if "," in new else str(int(value))
            frame[where] = NUMBER.sub(shown, new, 1)
        frames.append(frame)
    return frames


def kit_uris(ref: str | None, tmp: Path) -> dict[str, str]:
    """The URIs of the diagram kit: the working tree's, or its files at `ref`."""
    if ref is None:
        return {key: (REPO / path).as_uri() for key, path in KIT.items()}
    uris = {}
    for key, path in KIT.items():
        copy = tmp / "kit" / Path(path).name
        copy.parent.mkdir(exist_ok=True)
        shown = subprocess.run(
            ["git", "-C", str(REPO), "show", f"{ref}:{path}"],
            check=True,
            capture_output=True,
        )
        copy.write_bytes(shown.stdout)
        uris[key] = copy.as_uri()
    return uris


def harness_page(fragment: str, width: int, kit: dict[str, str]) -> str:
    return HARNESS.format(
        **kit,
        margin=MARGIN,
        width=width,
        fragment=fragment,
    )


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
    """A computed CSS colour, `rgb(...)` or `rgba(...)`, blended over white paper."""
    values = [float(v) for v in re.findall(r"[\d.]+", colour)]
    if len(values) < 3:
        return DEFAULT_COLOR
    alpha = values[3] if len(values) > 3 else 1.0
    return tuple(round(255 + (v - 255) * alpha) for v in values[:3])


def probe(page: str, tmp: Path, window: str, wanted: dict) -> dict:
    """What Chrome draws in a state of the figure.

    `wanted` holds the ids of the flow paths, the selectors of the nodes that
    light up, the selectors of the texts and the addresses of more texts.
    Returns the paths and the boxes of the nodes in device pixels, the
    addresses of the elements each selector of the texts matches, and the
    texts as Chrome shows them, by address.
    """
    script = PROBE.replace("WANTED", json.dumps(wanted))
    dom = chrome(with_script(page, script), tmp, window, ["--dump-dom"])
    match = re.search(r'<pre id="probe">(.*?)</pre>', dom, re.S)
    if not match:
        raise SystemExit("Chrome did not report the geometry of the figure")
    found = json.loads(html.unescape(match.group(1)))
    missing = [i for i in wanted["ids"] if i not in found["paths"]]
    if missing:
        raise SystemExit(
            f"no path with the id {', '.join(missing)} for $flow or $traffic"
        )
    return {
        "dot": rgb(found["dot"]),
        "paths": {
            i: [(x * SCALE, y * SCALE) for x, y in points]
            for i, points in found["paths"].items()
        },
        "boxes": {
            s: [([v * SCALE for v in box[:4]], rgb(box[4])) for box in boxes]
            for s, boxes in found["boxes"].items()
        },
        "matches": found["matches"],
        "texts": found["texts"],
        "nodes": [[v * SCALE for v in box] for box in found.get("nodes", [])],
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


def traffic_routes(step: dict) -> list[list]:
    """The routes of a step's traffic, each request's `after` ops at its end."""
    routes = []
    for sender in step.get("$traffic", {}).get("senders", []):
        plan = sender.get("requests", 1)
        for request in [{}] * plan if isinstance(plan, int) else plan:
            route = list(request.get("route", sender.get("route", [])))
            route += [{"ops": request["after"]}] if "after" in request else []
            routes.append(route)
    return routes


def timed_ops(step: dict) -> list[dict]:
    """The ops of the timed ops of a step's traffic."""
    return [
        i["ops"] for route in traffic_routes(step) for i in route if isinstance(i, dict)
    ]


def check_step(step: dict) -> None:
    """Stop on a step the renderer would draw wrong."""
    if "$traffic" not in step:
        return
    if "$flow" in step:
        raise SystemExit("a step has $flow or $traffic, not both")
    for route in traffic_routes(step):
        for item in route:
            pair = isinstance(item, list) and len(item) == 2
            if isinstance(item, list) and not (
                pair and all(isinstance(v, int | float) for v in item)
            ):
                raise SystemExit(
                    "a $traffic route takes one path id at a time and pauses as"
                    f" a number or a [low, high] pair, not {item}"
                )


def flow_ids(step: dict) -> list[str]:
    """The path ids of a step's flow, parallel dots flattened, or of its traffic."""
    names = [
        name
        for item in step.get("$flow", [])
        for name in ([item] if isinstance(item, str) else item)
    ]
    names += [i for route in traffic_routes(step) for i in route if isinstance(i, str)]
    return names


def walk(paths: dict, name: str):
    """A function from a distance travelled to a point, and the path's length."""
    points = paths[name.lstrip("<")]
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


def flow_frames(base, flows: list, paths: dict, dot) -> tuple[list, list, list]:
    """The frames of the dots travelling along the flow's paths, over `base`.

    Each item of the flow is a path id, or a list of path ids whose dots travel
    at once and land together. Returns the frames, where the last dots land,
    and the frame in the middle of each item.
    """
    frames, heads, middles = [], [], []
    for item in flows:
        walks = [
            walk(paths, name) for name in ([item] if isinstance(item, str) else item)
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
                draw_dot(frame, trail, dot)
                heads.append(trail[0])
            frames.append(frame)
        middles.append(frames[-1 - steps // 2])
    return frames, heads, middles


class Lazy:
    """Frames that are drawn when read, so a long step never holds them all."""

    def __init__(self, count: int, frame_at):
        self.count, self.frame_at = count, frame_at
        self.samples = []  # images the GIF's palette must cover

    def __len__(self) -> int:
        return self.count

    def __getitem__(self, i: int):
        return self.frame_at(i)

    def __iter__(self):
        return (self.frame_at(i) for i in range(self.count))


def pick(rng: random.Random, value) -> float:
    """A number, or one drawn at random from a pair `[low, high]`."""
    if isinstance(value, list):
        return rng.uniform(*value)
    return value or 0


def node_at(nodes: list, point) -> tuple | None:
    """The box of the node whose border `point` docks on, if it docks on one."""
    x, y = point
    best, reach = None, DOCK_REACH * SCALE
    for box in nodes:
        bx, by, bw, bh = box
        outside = math.hypot(max(bx - x, 0, x - bx - bw), max(by - y, 0, y - by - bh))
        inside = min(x - bx, bx + bw - x, y - by, by + bh - y)
        distance = outside if outside > 0 else inside
        if distance <= reach:
            best, reach = tuple(box), distance
    return best


def spinner(frame, point, colour, turn: float, alpha: float) -> None:
    """The spinner around a request that a node works on, `turn` turns in."""
    from PIL import Image, ImageDraw

    r, width, k = SPIN_RADIUS * SCALE, 2 * SCALE, 4
    size = math.ceil(2 * (r + width)) + 2
    big = Image.new("RGBA", (size * k, size * k), (*colour, 0))
    draw = ImageDraw.Draw(big)
    c = size * k / 2
    box = [c - r * k, c - r * k, c + r * k, c + r * k]
    draw.ellipse(box, outline=(*colour, round(48 * alpha)), width=round(width * k))
    start = turn * 360 - 90
    draw.arc(
        box,
        start,
        start + SPIN_ARC,
        fill=(*colour, round(255 * alpha)),
        width=round(width * k),
    )
    layer = big.resize((size, size), Image.Resampling.LANCZOS)
    paste(frame, layer, point[0] - size / 2, point[1] - size / 2)


def straight(a, b):
    """A straight path from a to b, as `walk` gives a path: a point at a length."""
    length = math.dist(a, b)

    def at(d: float):
        share = min(max(d / length, 0.0), 1.0) if length else 0.0
        return (a[0] + (b[0] - a[0]) * share, a[1] + (b[1] - a[1]) * share)

    return at, length


def envelope(now: float, start: float, end: float, fade: float) -> float:
    """How far an effect from `start` to `end` is faded in, fading `fade` ms."""
    if now < start or now >= end + fade:
        return 0.0
    if now >= end:
        return ease(1 - (now - end) / fade)
    return ease(min(1.0, (now - start) / fade))


def traffic_frames(before, traffic: dict, shapes: dict, dot, draw):
    """The frames of a step's traffic, each request on its own clock, over `before`.

    `draw` returns the figure with ops applied over the state before the step.
    Returns the frames, the state the timed ops end on, and the traffic a
    quarter, half and three quarters of the way through.
    """
    from PIL import Image

    paths = shapes["paths"]
    rng = random.Random(traffic.get("seed", 0))
    segments, splashes, timed, work, holds, leaving = [], [], [], [], [], []

    def move(t: float, at, length: float, speed: float, least: float) -> float:
        duration = max(least, length / SCALE / speed)
        segments.append((t, t + duration, at, length))
        return t + duration

    for sender in traffic["senders"]:
        plan = sender.get("requests", 1)
        plan = [{}] * plan if isinstance(plan, int) else plan
        t = pick(rng, sender.get("start", 0))
        for request in plan:
            route = list(request.get("route", sender.get("route", [])))
            route += [{"ops": request["after"]}] if "after" in request else []
            route = [
                item if isinstance(item, str | dict) else pick(rng, item)
                for item in route
            ]
            dock = None  # where the dot waits between two hops
            for k, item in enumerate(route):
                rest = [i for i in route[k + 1 :] if not isinstance(i, dict)]
                if isinstance(item, dict):
                    timed.append((t, item["ops"]))
                elif isinstance(item, str):
                    at, length = walk(paths, item)
                    if dock and math.dist(dock, at(0)) > 2 * SCALE:
                        # Through the node, from where it docked to where it leaves
                        t = move(t, *straight(dock, at(0)), GLIDE_SPEED, 0)
                    t = move(t, at, length, TRAFFIC_SPEED, TRAFFIC_MIN_MS)
                    dock = at(length)
                    if not rest:
                        splashes.append((t, dock))
                elif dock:
                    holds.append((t, t + item, dock))
                    if item >= PROCESS_MIN_MS:
                        work.append((t, t + item, dock))
                    t += item
                    if not any(isinstance(i, str) for i in rest):
                        leaving.append((t, dock))
                        dock = None
                else:
                    t += item
            t += pick(rng, sender.get("pace", 0))
    timed.sort(key=lambda event: event[0])

    busy = {}
    for start, end, dock in work:
        box = node_at(shapes.get("nodes", []), dock)
        if box:
            busy.setdefault(box, []).append((start, end))

    states, ops = [(0.0, before)], {}
    for when, change in timed:
        ops = {s: dict(o) for s, o in ops.items()}
        for selector, values in change.items():
            ops.setdefault(selector, {}).update(values)
        states.append((when, draw(ops)))

    # What shows as each state starts to fade in: the state before, or, when it
    # was still fading in, the blend on screen at that moment.
    starts = [before]
    for k in range(1, len(states)):
        (was, image), when = states[k - 1], states[k][0]
        if k == 1 or when - was >= TIMED_FADE_MS:
            starts.append(image)
        else:
            share = ease((when - was) / TIMED_FADE_MS)
            starts.append(Image.blend(starts[k - 1], image, share))

    def backdrop(now: float):
        current = max(k for k, (when, _) in enumerate(states) if when <= now)
        when, image = states[current]
        if current == 0 or now - when >= TIMED_FADE_MS:
            return image.copy()
        share = ease((now - when) / TIMED_FADE_MS)
        return Image.blend(starts[current], image, share)

    ends = [end for _, end, _, _ in segments]
    ends += [when + FADE_MS for when, _ in splashes]
    ends += [when + TIMED_FADE_MS for when, _ in timed]
    ends += [end + BUSY_FADE_MS for _, end, _ in work]
    ends += [end for _, end, _ in holds]
    ends += [when + BUSY_FADE_MS for when, _ in leaving]
    gap = TRAIL_GAP * SCALE

    def frame_at(i: int):
        now = (i + 1) * FRAME_MS
        frame = backdrop(now)
        for (x, y, w, h), spans in busy.items():
            level = max(envelope(now, s, e, BUSY_FADE_MS) for s, e in spans)
            if level > 0:
                g = BUSY_GAP * SCALE
                box = (x - g, y - g, w + 2 * g, h + 2 * g)
                ring(frame, box, 4 * SCALE + g, dot, round(150 * level), 2 * SCALE)
        for when, point in splashes:
            if when <= now < when + FADE_MS:
                progress = (now - when) / FADE_MS
                splash(frame, point, dot, progress)
                draw_dot(frame, [point], dot, fade=1 - progress)
        for when, point in leaving:
            if when <= now < when + BUSY_FADE_MS:
                draw_dot(frame, [point], dot, fade=1 - (now - when) / BUSY_FADE_MS)
        for start, end, point in work:
            level = envelope(now, start, end, BUSY_FADE_MS)
            if level > 0:
                spinner(frame, point, dot, (now - start) / SPIN_MS, level)
        for start, end, point in holds:
            if start <= now < end:
                draw_dot(frame, [point], dot)
        for start, end, at, length in segments:
            if start <= now < end:
                travelled = ease((now - start) / (end - start)) * length
                behind = min(TRAIL, int(travelled / gap))
                draw_dot(
                    frame, [at(travelled - g * gap) for g in range(behind + 1)], dot
                )
        return frame, FRAME_MS

    frames = Lazy(math.ceil(max(ends, default=0) / FRAME_MS), frame_at)
    frames.samples = [image for _, image in states[1:]]
    quarters = [frames[len(frames) * k // 4][0] for k in (1, 2, 3)] if frames else []
    return frames, states[-1][1], quarters


def step_frames(
    before, after, rolls: list, hold: int, step: dict, shapes: dict, dot, draw=None
):
    """The frames of a step, each with how long it shows.

    Returns the frames of its request dots, travelling over `before`, the
    frames of its change, drawn over by its effects and ending on `after`, which
    holds until the next step, and the frame in the middle of each hop of its
    dots, or a quarter, half and three quarters through its traffic.
    """
    from PIL import Image

    if "$traffic" in step:
        frames, last, quarters = traffic_frames(
            before, step["$traffic"], shapes, dot, draw
        )
        # The timed ops already lit their nodes: only the others pulse.
        shown = {s for ops in timed_ops(step) for s, o in ops.items() if "state" in o}
        rest = {k: v for k, v in step.items() if k != "$traffic" and k not in shown}
        _, change, _ = step_frames(last, after, rolls, hold, rest, shapes, dot)
        return frames, change, quarters

    flow = step.get("$flow", [])
    moving, landed, hops = flow_frames(before, flow, shapes["paths"], dot)
    moving = [(frame, FRAME_MS) for frame in moving]
    pulses = [box for s in lit(step) for box in shapes["boxes"].get(s, [])]
    first = rolls[0] if rolls else after
    if first.tobytes() == before.tobytes() and not (landed or pulses or rolls):
        # Nothing to show: the GIF adds the time of a frame that repeats the
        # one before it to that frame.
        return moving, [(after, hold)], hops

    # The change: a fade into the first value, the count, then the rest of
    # the effects; they are drawn over it by time.
    fades = FADE_MS // FRAME_MS
    change = [
        (Image.blend(before, first, ease(k / fades)), FRAME_MS)
        for k in range(1, fades + 1)
    ]
    change += [(roll, COUNT_MS) for roll in rolls[1:]]
    change += [(after, COUNT_MS)] if rolls else []
    elapsed = sum(d for _, d in change)
    effects = max(PULSE_MS if pulses else 0, FADE_MS if landed else 0)
    tail = 0
    while elapsed + tail < effects:
        change.append((after, FRAME_MS))
        tail += FRAME_MS
    frames, t = [], 0
    for image, duration in change:
        frame = image.copy()
        for point in landed if t < FADE_MS else []:
            draw_dot(frame, [point], dot, fade=1 - t / FADE_MS)
            splash(frame, point, dot, t / FADE_MS)
        for box, colour in pulses if t < PULSE_MS else []:
            pulse(frame, box, colour, t / PULSE_MS)
        frames.append((frame, duration))
        t += duration
    # The effects end on the clean state, which holds until the next step.
    frames.append((after, max(hold - tail, 100)))
    return moving, frames, hops


def palette_of(tiles: list, dot):
    """One palette for every frame: the colours of `tiles`, and shades of the dot.

    The dot gets its own entries, because the tiles hold few of its pixels, and
    the shared palette would otherwise draw it in the nearest colour of the figure.
    """
    from PIL import Image

    width, height = tiles[0].size
    sheet = Image.new("RGB", (width * len(tiles), height))
    for i, image in enumerate(tiles):
        sheet.paste(image, (i * width, 0))
    size = 255 - DOT_SHADES
    colours = sheet.quantize(colors=size, method=Image.Quantize.MEDIANCUT).getpalette()
    shades = [
        round(255 + (c - 255) * k / DOT_SHADES)
        for k in range(DOT_SHADES, 0, -1)
        for c in dot
    ]
    palette = Image.new("P", (1, 1))
    palette.putpalette(colours[: 3 * size] + shades)
    return palette


def write_gif(
    states: list,
    counted: dict,
    scene: dict,
    shapes: list,
    dot,
    out: Path,
    keep: Path | None,
    draw=None,
) -> None:
    """Write the GIF, and the frames to check it by into `keep`, if given.

    `draw(index, ops)` returns the figure after the steps before `index`, with
    `ops` applied on top, for the timed ops of traffic.
    """
    from PIL import Image

    holds = state_holds(scene)
    images = [Image.open(path).convert("RGB") for path in states]

    def each_step():
        """The frames of each step, made one step at a time to save memory."""
        for index, step in enumerate(scene["steps"]):
            rolls = [Image.open(p).convert("RGB") for p in counted.get(index, [])]
            before, after = images[index], images[index + 1]
            hold = holds[index + 1]
            at = (lambda ops, index=index: draw(index, ops)) if draw else None
            yield step_frames(before, after, rolls, hold, step, shapes[index], dot, at)

    # The palette comes from the states and from the middle of each step's dots
    # and of its change, so the frames are made twice and kept only quantized.
    samples, timed = [], []
    for moving, change, _ in each_step():
        timed += getattr(moving, "samples", [])
        for frames in (moving, change):
            if frames and len(samples) < PALETTE_SAMPLES:
                samples.append(frames[len(frames) // 2][0])
    palette = palette_of(images + samples + timed, dot)

    def quantize(frame):
        return frame.quantize(palette=palette, dither=Image.Dither.NONE)

    if keep:
        keep.mkdir(parents=True, exist_ok=True)
        for old in keep.glob("*.png"):
            old.unlink()
        for count, image in enumerate(images):
            quantize(image).save(keep / f"{count:02d}.png")

    quantized, durations = [quantize(images[0])], [holds[0]]
    for index, (moving, change, hops) in enumerate(each_step()):
        for frame, duration in itertools.chain(moving, change):
            quantized.append(quantize(frame))
            durations.append(duration)
        for k, hop in enumerate(hops if keep else [], start=1):
            quantize(hop).save(keep / f"{index + 1:02d}-flow-{k}.png")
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
    ap.add_argument("--ref", default=None)
    ap.add_argument("--frames", type=Path, default=None)
    a = ap.parse_args()

    fragment = Path(a.fragment).read_text()
    vb_width, vb_height = viewbox_size(fragment)
    width = a.width or math.ceil(vb_width)
    height = math.ceil(width * vb_height / vb_width)
    window = f"{width + 2 * MARGIN},{height + 2 * MARGIN}"
    out = Path(a.out)

    with tempfile.TemporaryDirectory() as tmp:
        kit = kit_uris(a.ref, Path(tmp))
        if out.suffix != ".gif":
            state = Path(tmp) / "final.png"
            screenshot(harness_page(fragment, width, kit), state, window)
            out.write_bytes(state.read_bytes())
            print(out)
            return

        scene = read_scene(fragment)
        steps = scene["steps"]
        for step in steps:
            check_step(step)
        states, dot = [], DEFAULT_COLOR
        shapes = [{"paths": {}, "boxes": {}, "nodes": []} for _ in steps]
        numbers = [{} for _ in steps]
        before = {}
        for count in range(len(steps) + 1):
            page = harness_page(with_steps(fragment, scene, count), width, kit)
            state = Path(tmp) / f"state_{count:02d}.png"
            screenshot(page, state, window)
            states.append(state)
            # The next step's dots leave from this state, the nodes the step
            # before lit pulse where they are in it, in the tone they have, and
            # its texts are the ones the next step's numbers count up from and
            # the step before's count up to.
            following = steps[count] if count < len(steps) else {}
            wanted = {
                "ids": sorted({name.lstrip("<") for name in flow_ids(following)}),
                "lit": lit(steps[count - 1]) if count else [],
                "texts": [
                    s
                    for s, ops in following.items()
                    if not s.startswith("$") and ("text" in ops or "type" in ops)
                ],
                "addresses": sorted(before),
                "nodes": "$traffic" in following,
            }
            if not any(wanted.values()):
                continue
            scratch = Path(tmp) / f"probe_{count:02d}.png"
            found = probe(page, scratch, window, wanted)
            dot = found["dot"]
            if wanted["ids"]:
                shapes[count]["paths"] = found["paths"]
            if wanted["nodes"]:
                shapes[count]["nodes"] = found["nodes"]
            if wanted["lit"]:
                shapes[count - 1]["boxes"] = found["boxes"]
            for where, old in before.items():
                new = found["texts"].get(where)
                if new is not None and counts_up(old, new):
                    numbers[count - 1][where] = (old, new)
            # A number a timed op writes is shown by the traffic, not counted.
            typed = {
                s
                for ops in timed_ops(following)
                for s, o in ops.items()
                if "text" in o or "type" in o
            }
            before = written(
                {s: o for s, o in following.items() if s not in typed}, found
            )
        counted = {}
        for index, changes in enumerate(numbers):
            if not changes:
                continue
            page = harness_page(with_steps(fragment, scene, index + 1), width, kit)
            counted[index] = []
            for k, texts in enumerate(counts(changes)):
                state = Path(tmp) / f"count_{index:02d}_{k}.png"
                retext = RETEXT.replace("TEXTS", json.dumps(texts))
                screenshot(with_script(page, retext), state, window)
                counted[index].append(state)
        drawn = {}

        def draw(index: int, ops: dict):
            """The figure after the steps before `index`, with `ops` on top."""
            from PIL import Image

            key = (index, json.dumps(ops, sort_keys=True))
            if key not in drawn:
                cut = dict(scene, steps=steps[:index] + [ops])
                page = harness_page(with_steps(fragment, cut, index + 1), width, kit)
                state = Path(tmp) / f"timed_{len(drawn):03d}.png"
                screenshot(page, state, window)
                drawn[key] = Image.open(state).convert("RGB")
            return drawn[key]

        write_gif(states, counted, scene, shapes, dot, out, a.frames, draw)
    print(out, f"{len(states)} states", f"{out.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
