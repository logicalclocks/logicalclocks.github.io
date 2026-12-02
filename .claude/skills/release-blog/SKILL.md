---
name: release-blog
description: Write a short blog post about a Hopsworks release, such as 5.2.6, from its release notes in docs/releases, with a graphic for each highlight. Optionally takes what to emphasize. Delivers a zip of the Markdown post and its images for marketing to review and publish. Use when asked for a release blog or a release write-up.
argument-hint: <X.Y.Z> ["<what to emphasize>"]
---

# Release blog for a release

Writes a short blog post about the release given as the first argument, from its release notes.
The second argument, if given, says what to emphasize, such as "Airflow 3 and the faster online feature store".
The post is a draft: marketing reviews and publishes it.
Nothing goes into the repo.

Read `.claude/docs/releases.md` first: the post is public, and its rules for public content apply to the post too.

The work has five stages: read the release, pick the highlights, draft, make the graphics, check.

## 1. The release

The release notes are the only source of facts about the release.
They are the `## X.Y.Z` section of `docs/releases/X.Y/index.md` on `main`.
`R` is the remote that points at `logicalclocks`:

```sh
R=origin   # or upstream, see git remote -v
git fetch $R main
git fetch $R branch-X.Y
git show $R/main:docs/releases/X.Y/index.md
```

Stop and tell the user when the release has no section: its notes come first, with `/release-notes X.Y.Z`.

Read the sections of the later releases of the same minor version too.
A later patch release can change a feature for a security fix, or tell operators to upgrade to it instead of this release.

The docs pages that the entries link explain what a feature does and how to use it.
Use them to explain a highlight, never as a source of claims about the release.
`branch-X.Y` also documents the later patch releases, so read a page as it was when the release came out.
`C` is the last commit before the day after the release's `released` date in the front matter:

```sh
C=$(git rev-list -1 --until=<released + 1 day> $R/branch-X.Y)
git show $C:docs/<path>.md
```

Work in `.release-blog/X.Y.Z/`, which is gitignored:

```sh
mkdir -p .release-blog/<X.Y.Z>/images .release-blog/<X.Y.Z>/figures
```

## 2. Pick the highlights

A reader remembers two or three things from a post, so pick two or three highlights, not every entry.

- With an emphasis, the entries it covers are the highlights.
  Stop and ask the user when no entry covers it.
- Without one, pick the changes a reader would most want to try or has waited for: new features, and changes many users notice.
  A fix is a highlight only when it ends data loss, an outage or a failed upgrade that many users hit.
- A security fix is never a highlight.
- A feature that a later release changed for a security fix is not mentioned at all, because the post would point at the vulnerable area.
- On an X.Y.0, an entry marked `(also in ...)` already shipped in a patch release, so it is not presented as new.

Two to four other changes go into one short paragraph.
Everything else stays in the release notes, which the post links.

## 3. Draft

Write `.release-blog/X.Y.Z/post.md`, 400 to 700 words:

- `# Hopsworks X.Y.Z: <the highlights in a few words>`;
- an opening of two or three sentences: what the release brings, and who it is for;
- one `##` section per highlight: what users can do now, a concrete example from its docs page, its graphic, and a link to that page;
- `## Also in X.Y.Z`: the other changes in one short paragraph, and a link to the full release notes;
- `## Upgrading`, only when the release has breaking changes or upgrade steps: one or two sentences that send operators to the release notes and to the upgrade guide sections its `### Upgrade steps` links.
  When the notes tell operators to upgrade to a later patch release instead, the post says so.

The release manager writes it, as "we" for the team that built the release.
It must read as written by a person:

- Say what a user can do now, with the names the UI and the API use, not that something "was improved".
- Use short sentences and short paragraphs, in the active voice, and vary their length.
- Leave out hype and filler, such as "excited", "thrilled", "game-changer", "seamless", "unlock", "empower", "leverage", "robust", "cutting-edge", "delve" or "elevate".
- Leave out sentences that would fit any release, such as "This release brings many improvements".
- No exclamation marks, emoji, rhetorical questions, em dashes or closing summary.

The post is public, so the rules for public content in `releases.md` apply.
A security fix is at most "addressed vulnerabilities in <component>".
No customer names, Jira keys, PR numbers or links to private repos.

The file leaves the repo and is pasted into other editors, so write plain Markdown:

- one line per paragraph, because some editors keep line breaks;
- inline links with absolute URLs to the docs of the release's minor version, `https://docs.hopsworks.ai/X.Y/...`;
- the release notes are `https://docs.hopsworks.ai/X.Y/releases/X.Y/#hopsworks-X-Y-Z`;
- no mkdocs syntax: no `{ #id }`, reference autorefs, admonitions or snippet includes;
- each image is `![<alt text>](images/<name>.png)`, under the paragraph it illustrates, with one sentence of alt text that says what it shows.

## 4. Graphics

Each highlight gets one graphic that shows what the feature does, saved as `.release-blog/X.Y.Z/images/<name>.png`.
A feature that users work with on a screen is best shown by a screenshot of that screen.
A mechanism, such as how something scales or flows, is best shown by a diagram.
Take the graphic from the first of these sources that has a fitting one:

1. A screenshot that the highlight's docs page shows, with `![...]` or `<img src>`, as of the release: `git show $C:docs/assets/images/<path>.png > images/<name>.png`.
2. A diagram that the docs page includes with `--8<-- "<path>.html"`, rendered from `diagrams/<path>.html` as of the release:

   ```sh
   git show $C:diagrams/<path>.html > figures/<name>.html
   python3 .claude/skills/release-blog/render_figure.py figures/<name>.html images/<name>.png
   ```

3. A new diagram, drawn as a static fragment in `figures/<name>.html` with the diagram kit, as the Diagrams section of `.claude/docs/design-system.md` describes.
   Show only the mechanism the post describes.
   Node titles and subtitles render in capitals, so keep code and file names out of them; `viz-meta` text keeps its case.
   Run `python3 .claude/docs/viz_overlap_check.py figures/<name>.html` until it passes, then render it with `render_figure.py` as above.
4. A new screenshot, only when the user has a cluster running the release, taken as `.claude/docs/captures.md` describes.

Never draw a mock-up of the UI, and never use an image generator: a picture of a screen that doesn't exist misleads the reader.
`render_figure.py` needs Google Chrome; set `CHROME` to its path when it isn't `google-chrome`.

Open every image before you use it.
Check that its text is readable at the width of a blog column, that nothing is cut off, and that it shows only the feature its paragraph describes.

## 5. Check

Give the post to a fresh agent at medium effort, with `factcheck.md` in this folder as its brief.
Pass it the release, the emphasis, and the paths of the post, the images and the docs repo.
Don't edit the post while it runs, then apply its fixes.

Package the post and its images, so the links to the images still work after the zip is unpacked:

```sh
cd .release-blog/<X.Y.Z>
python3 -m zipfile -c ../release-blog-<X.Y.Z>.zip post.md images
```

## Report

Tell the user:

- the path of the zip, `.release-blog/release-blog-X.Y.Z.zip`, to send to marketing;
- the highlights and why you picked them, and the source of each graphic;
- what the check changed;
- every `UNSURE` item, as a question.
