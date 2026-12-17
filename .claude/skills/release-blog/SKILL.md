---
name: release-blog
description: Write a short blog post about the new features of a Hopsworks major or minor release, such as 5.2.0, from its release notes in docs/releases, with an informative, preferably animated visual for each highlight. Optionally takes the features to emphasize. Delivers a zip of the Markdown post and its images for marketing to review and publish. Use when asked for a release blog or a blog post about a release.
argument-hint: <X.Y.0> ["<features to emphasize>"]
---

# Release blog for a release

Writes a short blog post about the new features of the major or minor release given as the first argument, such as 5.2.0, from its release notes.
The second argument, if given, names the features to emphasize, such as "Airflow 3 and the faster online feature store".
The post is about features, and it shows readers what they gain from them.
The post is a draft: marketing reviews and publishes it.
Nothing goes into the repo.

Read the `Page shape` section of `.claude/docs/releases.md` first: it says how the release notes are laid out.

The work has five stages: read the release, pick the highlights, draft, make the visuals, check.

## 1. The release

The post is for launches, so it covers only a major or minor release, whose patch number is 0.
When the patch number isn't 0, stop before you fetch or draft anything, and tell the user that `/release-blog` writes posts for major and minor releases only, such as 5.2.0, and that the release notes of a patch release cover its changes.

The release notes are the only source of facts about the release.
They are the `## X.Y.Z` section of `docs/releases/X.Y/index.md` on `main`.
Shell variables don't carry over from one command to the next, so write names and SHAs into the commands of this skill in place of their placeholders.
`<R>` is the remote that points at `logicalclocks`, such as `origin` (see `git remote -v`):

```sh
git fetch <R> main
git fetch <R> branch-X.Y
git fetch <R> branch-<previous X.Y>
git show <R>/main:docs/releases/X.Y/index.md
git show <R>/main:docs/releases/<previous X.Y>/index.md
```

Stop and tell the user when the release has no section: its notes come first, with `/release-notes X.Y.Z`.

Read the sections of the later releases of the same minor version too.
A later patch release can change a feature for a security fix.
The front matter of the previous minor version's release notes gives the `released` date of each of its patch releases.

The docs pages that the entries link explain what a feature does and how to use it.
Use them to explain a highlight, never as a source of claims about the release.
`branch-X.Y` also documents the later patch releases, so read a page as it was when the release came out.
`<C>` is the SHA of the last commit before the day after the release's `released` date in the front matter, and `<P>` the same cutoff on the previous minor version's branch, which later patch releases of that version can backport features to.
Resolve both once and note them; never leave one empty, because `git show :<path>` prints the copy in the checkout without an error:

```sh
git rev-list -1 --until="<released + 1 day> 00:00" <R>/branch-X.Y                # <C>
git rev-list -1 --until="<released + 1 day> 00:00" <R>/branch-<previous X.Y>     # <P>
git show <C>:docs/<path>.md
```

Work in `.release-blog/X.Y.Z/`, which is gitignored, and run every command of this skill from the root of the docs repo:

```sh
mkdir -p .release-blog/<X.Y.Z>/images .release-blog/<X.Y.Z>/figures .release-blog/<X.Y.Z>/frames
```

## 2. Pick the highlights

A reader remembers a few things from a post, so pick three or four highlights, not every entry.
Only features count: entries that add something users can do or change how they do it, usually the ones that start with "Added" or "Changed".
Fixes, security fixes, upgraded components, configuration changes and upgrade steps stay in the release notes.

- With an emphasis, the features it names come first, in its order, unless a rule below leaves them out, and the features a reader would most want fill the remaining slots.
  Stop and ask the user when no entry covers the emphasis, or when it names more than four features.
- Without one, pick the features a reader would most want to try or has waited for, the ones that reach the most users first.
- A feature that a later release of the same minor version changed for a security fix is not mentioned at all, because the post would point at the vulnerable area.
  A later release changed it when one of its entries about the feature is a breaking change "Because of a security fix", an opt-out that keeps the behaviour "without the fix", or an "Addressed vulnerabilities in <component>" entry tagged `[API]` or `[FRONTEND]` whose component is the feature.
  An untagged "Addressed vulnerabilities in ... images" entry patches the dependencies of images and doesn't rule out a feature.
- An entry marked `(also in ...)` repeats an entry of a patch release of the previous minor version.
  It is not presented as new when that patch release came out before this release, by the `released` dates in the front matter of the two release pages.
  A patch release that came out later backported the feature, which is new in this release.
- Present only what is new: when an entry adds a way to do something users could already do, such as a new mode or backend, read the docs page of the previous minor version as of this release (`git show <P>:docs/<path>.md`) and write about what changed, not about the old capability.

Two to four other features go into one short paragraph.
Everything else stays in the release notes, which the post links.

## 3. Draft

Write `.release-blog/X.Y.Z/post.md`, 350 to 650 words:

- the title names the highlights in the order the post covers them, such as `# Hopsworks X.Y: <A>, <B>, <C> and <D>`;
- the opening: a first sentence that says the release is out, such as "Hopsworks X.Y is here.", then one or two sentences on the biggest thing readers gain, which don't repeat the title;
- one `##` section per highlight, in this order:
  - one short sentence on what the reader gains, which puts the visual in context;
  - its visual, right under that sentence, so it is near the top and catches the eye;
  - the problem it solves, in one sentence, from its release-note entry or its docs page as of the release;
  - what's new, in two or three sentences;
  - how to use it: one command, API call or click path from its docs page, or from its release-note entry when the entry gives it and no docs page of the release does, as for a new CLI command;
  - for a feature of the clients or the CLI, optionally a short code block from its docs page;
  - a link to its docs page, or to the release notes when its entry gave the command;
- `## Also in X.Y.Z`: the other features in one short paragraph, and a link to the full release notes;
- the close: one sentence that invites the reader to try the release, with how to get its Python client, `pip install "hopsworks[python]==<python_client>"`, with the version from the front matter.

The release manager writes it, as "we" for the team that built the release, with confidence: the post shows the value of the release without overselling it.
It must read as written by a person:

- Lead with what the reader can do now and why it matters to them, with the names the UI and the API use, not that something "was improved".
- Show the value in concrete terms: what a feature saves the reader, removes from their work or makes possible.
- Let the features carry the post: no superlatives, slogans or sweeping claims, such as "the most powerful" or "puts your AI on your own terms", and never a number, a comparison or a capability the release notes don't support.
- Back an adjective with a number from the release notes or a mechanism, or leave it out: not "significantly faster" or "greatly simplified".
- Leave out how a feature is turned on or off, whether it is on by default, and the Helm values or cluster settings involved: the post is for users, and the docs cover what operators set.
- Leave out how a feature was tested or validated, such as the models, versions or setups the team verified it with, even when its docs page says so.
- Leave out limitations, requirements and caveats, such as what a feature doesn't support, what it needs or when not to use it: the post says what a feature does, and its docs page says the rest.
- Write "we" for the team and "you" for the reader, in the present tense and the active voice.
- Keep sentences under 25 words and paragraphs short, and vary their length.
- Leave out marketing filler, such as "excited to announce" or "thrilled", and the stock phrases that make text read as machine-written, such as "game-changer", "seamless", "unlock", "empower", "leverage", "robust", "cutting-edge", "delve", "elevate", "in today's fast-paced world" or "the full power of".
- Leave out sentences that would fit any release, such as "This release brings many improvements".
- No exclamation marks, emoji or em dashes, and at most one rhetorical question.

The post is public: no customer names, Jira keys, PR numbers or links to private repos, as the `Writing entries` section of `releases.md` says, and no mention of a security fix or a vulnerability.

The file leaves the repo and is pasted into other editors, so write plain Markdown:

- one line per paragraph, because some editors keep line breaks: the one-sentence-per-line rule of `.claude/CLAUDE.md` is for the docs, not for the post;
- inline links with absolute URLs to the docs of the release's minor version, `https://docs.hopsworks.ai/X.Y/...`;
- the release notes are `https://docs.hopsworks.ai/X.Y/releases/X.Y/#hopsworks-X-Y-Z`;
- no mkdocs syntax: no `{ #id }`, reference autorefs, admonitions or snippet includes;
- each visual is `![<alt text>](images/<name>.gif)` or `.png`, with one sentence of alt text that says what it shows.

## 4. Visuals

Each highlight gets one visual, saved in `.release-blog/X.Y.Z/images/`.
It has to be worth looking at and teach something: the reader should understand what the feature does from the visual alone.
Motion explains better than a still, so animate where the feature has steps or a flow.
When a highlight has steps or a flow, the post has at least one animated visual: if the sources below give only stills, draw a new animated diagram (source 2) for the highlight whose mechanism shows best, in place of its still.

- A mechanism, such as how something scales, flows or is built, is an animated diagram, a GIF.
- A feature users work with on a screen is a screenshot of that screen, or a GIF of its workflow.

Take each visual from the first of these sources that has a fitting one:

1. A diagram that the highlight's docs page includes with `--8<-- "<path>.html"`, as of the release, when it shows the feature: `git show <C>:diagrams/<path>.html > .release-blog/<X.Y.Z>/figures/<name>.html`.
2. A new diagram in `.release-blog/<X.Y.Z>/figures/<name>.html`, drawn with the diagram kit as the Diagrams section of `.claude/docs/design-system.md` describes, with a `data-viz-scene` timeline that plays the mechanism step by step: requests arriving, instances starting, a pipeline appearing.
   Show only what the post describes, and end the scene on the state the post's paragraph describes.
   A number in it comes from the release notes or the docs page as of the release, or counts objects the diagram draws, such as replicas or queued requests; no latency, throughput, cost or size figures, because a number in a visual reads as a measured result.
   Make it flow: give each edge a request travels along an `id`, and list those edges in a step's `"$flow"`, such as `["to-gateway", "to-model"]`, so a dot carries the request along them before the step's change fades in; a leading `<`, as in `"<to-gateway"`, sends it back, for a response, and a list of ids in place of one, such as `[["to-a", "to-b"]]`, sends a dot along each of them at once, for work that runs in parallel.
   With `$flow`, give each hop its own step, so each node lights up as the request reaches it.
   When several users or clients send requests, use `"$traffic"` in place of `"$flow"`, in one step for the whole exchange, because real requests don't leave or land in step: each sender starts at its own time, sends at its own pace and waits a random time for its answer, from a `seed`, so the GIF is the same on every render.
   The `$traffic` section at the top of `render_figure.py` gives its format: a pause after a hop is work of the node it reached, drawn with a spinner and a glow, a request glides across a node it passes through, and timed ops change the figure where a request is, such as a usage bar that grows or a request refused at a limit.
   Draw each request on the path it takes in reality, checked against the feature's docs page: through each component it passes, such as the gateway, to the model and back the same way, and with each change where it happens, such as usage counted at the gateway as the answer passes it.
   A setting is not a hop: show it on the node that applies it, such as the gateway's route for `default`.
   Keep it readable: a few senders with a few requests each, starting apart, so the reader can follow one request from start to end.
   Node subtitles and frame titles render in capitals, so keep code and file names out of them; node titles and `viz-meta` text keep their case.
   Run `python3 .claude/docs/viz_overlap_check.py .release-blog/<X.Y.Z>/figures/<name>.html` until it passes.
3. A screenshot that the docs page shows, with `![...]` or `<img src>`, as of the release: `git show <C>:docs/assets/images/<path>.png > .release-blog/<X.Y.Z>/images/<name>.png`.
4. A new screenshot or GIF of the UI, only when the user has a cluster running the release: ask whether one does.
   Take it as `.claude/docs/captures.md` describes, but save it in `.release-blog/<X.Y.Z>/images/`, and leave `docs/` and `parity-review.md` alone.
   Note the cluster and the Hopsworks version it runs, for the check.

Render a diagram to a GIF that plays its scene, holds the final frame for a moment and plays it again, or to a PNG of the final frame when it has no scene.
The GIF runs at 25 frames a second: each change fades in eased, a node that a step lights up sends out a pulse, a number that a step changes in a text counts up to its new value, and the dots of `$flow` and `$traffic` leave a glowing trail and splash where they land, except a request of `$traffic` that ends waiting on a node, which fades out there.
It needs Google Chrome, and Pillow for a GIF; set `CHROME` to Chrome's path when it isn't `google-chrome`:

```sh
uv run --no-project --with pillow python3 .claude/skills/release-blog/render_figure.py .release-blog/<X.Y.Z>/figures/<name>.html .release-blog/<X.Y.Z>/images/<name>.gif --frames .release-blog/<X.Y.Z>/frames/<name>
```

Render a diagram taken from the docs with `--ref <C>`, so it is drawn with the diagram kit of the release, as its docs page drew it.

Never draw a mock-up of the UI, and never use an image generator: a picture of a screen that doesn't exist misleads the reader.

Open every visual before you use it, and for a GIF rendered from a diagram look at the frames `--frames` wrote: `00.png` before the first step, `NN.png` after step NN, and `NN-flow-K.png` in the middle of the K-th hop of the dots of step NN, or, for `$traffic`, K quarters of the way through it.
Check that its text is readable at the width of a blog column, that nothing is cut off, and that it shows only the feature its paragraph describes.

## 5. Check

Give the post to a fresh agent at medium effort, with `factcheck.md` in this folder as its brief.
Pass it the release, the emphasis, the paths of the docs repo and of the work directory, `.release-blog/<X.Y.Z>/`, the remote `<R>` and the SHAs `<C>` and `<P>`, and for each new capture of the UI, the cluster it came from and the Hopsworks version that cluster runs.
Don't edit the post while it runs, then apply its fixes.

Package the post and the images it links, so the links still work after the zip is unpacked, and an image that an earlier draft used stays out:

```sh
python3 - .release-blog/<X.Y.Z> <<'EOF'
import re, sys, zipfile
from pathlib import Path

folder = Path(sys.argv[1])
images = sorted(set(re.findall(r"\]\((images/[^)]+)\)", (folder / "post.md").read_text())))
with zipfile.ZipFile(folder.parent / f"release-blog-{folder.name}.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for name in ["post.md", *images]:
        z.write(folder / name, name)
EOF
```

## Report

Tell the user:

- the path of the zip, `.release-blog/release-blog-X.Y.Z.zip`, to send to marketing;
- the highlights and why you picked them, each feature of the emphasis you left out and why, and the source of each visual;
- what the check changed;
- every `UNSURE` item, as a question.
