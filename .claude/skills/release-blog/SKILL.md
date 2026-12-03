---
name: release-blog
description: Write a short blog post about the new features of a Hopsworks release, such as 5.2.0, from its release notes in docs/releases, with an informative, preferably animated visual for each highlight. Optionally takes the features to emphasize. Delivers a zip of the Markdown post and its images for marketing to review and publish. Use when asked for a release blog or a release write-up.
argument-hint: <X.Y.Z> ["<features to emphasize>"]
---

# Release blog for a release

Writes a short blog post about the new features of the release given as the first argument, from its release notes.
The second argument, if given, names the features to emphasize, such as "Airflow 3 and the faster online feature store".
The post is about features, and it shows readers what they gain from them: it leaves out bug fixes, security fixes and limitations, which the release notes and the docs cover.
The post is a draft: marketing reviews and publishes it.
Nothing goes into the repo.

Read `.claude/docs/releases.md` first: the post is public, and its rules for public content apply to the post too.

The work has five stages: read the release, pick the highlights, draft, make the visuals, check.

## 1. The release

The release notes are the only source of facts about the release.
They are the `## X.Y.Z` section of `docs/releases/X.Y/index.md` on `main`.
`R` is the remote that points at `logicalclocks`:

```sh
R=origin   # or upstream, see git remote -v
git fetch $R main
git fetch $R branch-X.Y
git fetch $R branch-<previous X.Y>
git show $R/main:docs/releases/X.Y/index.md
```

Stop and tell the user when the release has no section: its notes come first, with `/release-notes X.Y.Z`.

Read the sections of the later releases of the same minor version too.
A later patch release can change a feature for a security fix.

The docs pages that the entries link explain what a feature does and how to use it.
Use them to explain a highlight, never as a source of claims about the release.
`branch-X.Y` also documents the later patch releases, so read a page as it was when the release came out.
`C` is the last commit before the day after the release's `released` date in the front matter:

```sh
C=$(git rev-list -1 --until="<released + 1 day> 00:00" $R/branch-X.Y)
git show $C:docs/<path>.md
```

Work in `.release-blog/X.Y.Z/`, which is gitignored, and run every command of this skill from the root of the docs repo:

```sh
mkdir -p .release-blog/<X.Y.Z>/images .release-blog/<X.Y.Z>/figures
```

## 2. Pick the highlights

A reader remembers two or three things from a post, so pick two or three highlights, not every entry.
Only features count: entries that add something users can do or change how they do it, usually the ones that start with "Added" or "Changed".
Fixes, security fixes, upgraded components, configuration changes and upgrade steps stay in the release notes.

- With an emphasis, the features it names are the highlights, in that order.
  Stop and ask the user when no entry covers it.
- Without one, pick the features a reader would most want to try or has waited for, the ones that reach the most users first.
- A feature that a later release of the same minor version changed for a security fix is not mentioned at all, because the post would point at the vulnerable area.
  A later release changed it when one of its entries about the feature is a breaking change "Because of a security fix", an opt-out that keeps the behaviour "without the fix", or an "Addressed vulnerabilities in <component>" entry tagged `[API]` or `[FRONTEND]` whose component is the feature.
  An untagged "Addressed vulnerabilities in ... images" entry patches the dependencies of images and doesn't rule out a feature.
- On an X.Y.0, an entry marked `(also in ...)` already shipped in a patch release, so it is not presented as new.
- Present only what is new: when an entry adds a way to do something users could already do, such as a new mode or backend, read the docs page of the previous minor version (`git show $R/branch-<previous X.Y>:docs/<path>.md`) and write about what changed, not about the old capability.

Two to four other features go into one short paragraph.
Everything else stays in the release notes, which the post links.

## 3. Draft

Write `.release-blog/X.Y.Z/post.md`, 350 to 650 words:

- the title names the highlights in the order the post covers them: `# Hopsworks X.Y: <A>, <B> and <C>` for an X.Y.0, `# Hopsworks X.Y.Z: ...` for a patch release;
- the opening: a first sentence that says the release is out, such as "Hopsworks X.Y is here.", then one or two sentences on the biggest thing readers gain, which don't repeat the title;
- one `##` section per highlight, in this order:
  - one short sentence on what the reader gains, which puts the visual in context;
  - its visual, right under that sentence, so it is near the top and catches the eye;
  - the problem it solves, in one sentence;
  - what's new, in two or three sentences;
  - how to use it: one command, API call or click path from its docs page;
  - for a feature of the clients or the CLI, optionally a short code block from its docs page;
  - a link to its docs page;
- `## Also in X.Y.Z`: the other features in one short paragraph, and a link to the full release notes;
- the close: one sentence that invites the reader to try the release, with how to get its Python client, `pip install "hopsworks[python]==<python_client>"`, with the version from the front matter.

The release manager writes it, as "we" for the team that built the release, with confidence: the post shows the value of the release without overselling it.
It must read as written by a person:

- Lead with what the reader can do now and why it matters to them, with the names the UI and the API use, not that something "was improved".
- Show the value in concrete terms: what a feature saves the reader, removes from their work or makes possible.
- Let the features carry the post: no superlatives, slogans or sweeping claims, such as "the most powerful" or "puts your AI on your own terms", and never a number, a comparison or a capability the release notes don't support.
- Leave out how a feature is turned on or off, whether it is on by default, and the Helm values or cluster settings involved: the post is for users, and the docs cover what operators set.
- Leave out how a feature was tested or validated, such as the models, versions or setups the team verified it with, even when its docs page says so.
- Leave out limitations, requirements and caveats, such as what a feature doesn't support, what it needs or when not to use it: the post says what a feature does, and its docs page says the rest.
- Write "we" for the team and "you" for the reader, in the present tense and the active voice.
- Keep sentences under 25 words and paragraphs short, and vary their length.
- Avoid the stock phrases that make text read as machine-written, such as "game-changer", "seamless", "unlock", "empower", "leverage", "robust", "cutting-edge", "delve", "elevate", "in today's fast-paced world" or "the full power of".
- Leave out sentences that would fit any release, such as "This release brings many improvements".
- No exclamation marks, emoji or em dashes, and at most one rhetorical question.

The post is public, so the rules for public content in `releases.md` apply.
No customer names, Jira keys, PR numbers or links to private repos.

The file leaves the repo and is pasted into other editors, so write plain Markdown:

- one line per paragraph, because some editors keep line breaks;
- inline links with absolute URLs to the docs of the release's minor version, `https://docs.hopsworks.ai/X.Y/...`;
- the release notes are `https://docs.hopsworks.ai/X.Y/releases/X.Y/#hopsworks-X-Y-Z`;
- no mkdocs syntax: no `{ #id }`, reference autorefs, admonitions or snippet includes;
- each visual is `![<alt text>](images/<name>.gif)` or `.png`, right under the first sentence of its section, with one sentence of alt text that says what it shows.

## 4. Visuals

Each highlight gets one visual, saved in `.release-blog/X.Y.Z/images/`.
It has to be worth looking at and teach something: the reader should understand what the feature does from the visual alone.
Motion explains better than a still, so animate where the feature has steps or a flow, and give every post at least one animated visual.

- A mechanism, such as how something scales, flows or is built, is an animated diagram, a GIF.
- A feature users work with on a screen is a screenshot of that screen, or a GIF of the workflow when a cluster runs the release.

Take each visual from the first of these sources that has a fitting one:

1. A diagram that the highlight's docs page includes with `--8<-- "<path>.html"`, as of the release, when it shows the feature: `git show $C:diagrams/<path>.html > .release-blog/<X.Y.Z>/figures/<name>.html`.
2. A new diagram in `.release-blog/<X.Y.Z>/figures/<name>.html`, drawn with the diagram kit as the Diagrams section of `.claude/docs/design-system.md` describes, with a `data-viz-scene` timeline that plays the mechanism step by step: requests arriving, instances starting, a pipeline appearing.
   Show only what the post describes, with values that read as real, and end the scene on the state the post's paragraph describes.
   Make it flow: give each edge a request travels along an `id`, and list those edges in a step's `"$flow"`, so a dot carries the request along them before the step's change fades in; `"<<id>"` sends it back, for a response, and a list of ids in place of one, such as `[["<a>", "<b>"]]`, sends a dot along each of them at once, for work that runs in parallel.
   Give each hop its own step, so each node lights up as the request reaches it.
   Node subtitles and frame titles render in capitals, so keep code and file names out of them; node titles and `viz-meta` text keep their case.
   Run `python3 .claude/docs/viz_overlap_check.py .release-blog/<X.Y.Z>/figures/<name>.html` until it passes.
3. A screenshot that the docs page shows, with `![...]` or `<img src>`, as of the release: `git show $C:docs/assets/images/<path>.png > .release-blog/<X.Y.Z>/images/<name>.png`.
4. A new screenshot or GIF of the UI, only when the user has a cluster running the release, taken as `.claude/docs/captures.md` describes.

Render a diagram to a GIF that plays its scene, holds the final frame for a moment and plays it again, or to a PNG of the final frame when it has no scene.
The GIF runs at 25 frames a second: each change fades in eased, a node that a step lights up sends out a pulse, a number that a step changes in a text counts up to its new value, and the dots of `$flow` leave a glowing trail and splash where they land.
It needs Google Chrome, and Pillow for a GIF; set `CHROME` to Chrome's path when it isn't `google-chrome`:

```sh
uv run --no-project --with pillow python3 .claude/skills/release-blog/render_figure.py .release-blog/<X.Y.Z>/figures/<name>.html .release-blog/<X.Y.Z>/images/<name>.gif
```

Render a diagram taken from the docs with `--ref $C`, so it is drawn with the diagram kit of the release, as its docs page drew it.

Never draw a mock-up of the UI, and never use an image generator: a picture of a screen that doesn't exist misleads the reader.

Open every visual before you use it, and for a GIF look at each of its states and at a few frames of each flow.
Check that its text is readable at the width of a blog column, that nothing is cut off, and that it shows only the feature its paragraph describes.

## 5. Check

Give the post to a fresh agent at medium effort, with `factcheck.md` in this folder as its brief.
Pass it the release, the emphasis, and the paths of the post, the images and the docs repo.
Don't edit the post while it runs, then apply its fixes.

Package the post and its images, so the links to the images still work after the zip is unpacked:

```sh
(cd .release-blog/<X.Y.Z> && python3 -m zipfile -c ../release-blog-<X.Y.Z>.zip post.md images)
```

## Report

Tell the user:

- the path of the zip, `.release-blog/release-blog-X.Y.Z.zip`, to send to marketing;
- the highlights and why you picked them, and the source of each visual;
- what the check changed;
- every `UNSURE` item, as a question.
