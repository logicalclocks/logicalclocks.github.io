# Release blog check brief

Someone drafted a blog post about a Hopsworks release from its release notes and made mistakes; find them.
Be adversarial: every claim has to prove itself against the release notes, and a claim you can't confirm is wrong until shown otherwise.

The caller gives you the release, the emphasis if any, and the paths of the post, its images and the docs repo.
Read first, in full:

- `<docs>/.claude/skills/release-blog/SKILL.md`: how the post is written;
- `<docs>/.claude/docs/releases.md`: the rules for public content;
- the release's section in `docs/releases/X.Y/index.md` on `main`, read with `git show $R/main:...`, where `R` is the remote of the docs repo that points at `logicalclocks`.

The caller has fetched `main`, `branch-X.Y` and `branch-<previous X.Y>` of `$R`.

## Hard rules

- Don't edit any file; report your fixes in your final message.
- No git writes: no checkout, switch, commit, stash, fetch, reset or worktree.
- Don't run a build; the machine's memory is shared with other jobs.

## Check

1. Public content first, because the post is public: no detail of a security fix beyond "addressed vulnerabilities in <component>", no customer, Jira key, PR number or link to a private repo.
2. Every claim matches an entry of the release section: names, versions, values and behaviour.
   The `pip install` line names the release's `python_client` from the front matter.
   A docs page may explain what a feature does, but no claim about the release rests on it alone.
3. The highlights: only features, no fixes, security fixes or version upgrades, anywhere in the post; with an emphasis, the features it names lead; without one, they are the features a reader would most want, as `SKILL.md` says.
   The title names them in the order the post covers them.
   On an X.Y.0, no entry marked `(also in ...)` is presented as new, and nothing users could already do in the previous minor version is: check its docs on `$R/branch-<previous X.Y>`.
   Read the later releases of the same minor version: the post mentions no feature that one of them changed for a security fix, as `SKILL.md` defines it.
4. Every link resolves: the link to the release notes and its anchor in `$R/main:docs/releases/X.Y/index.md`, because release branches have no `docs/releases/` and their builds copy it from `main`, and every other page and its anchor in `$R/branch-X.Y`.
5. The voice: the post shows the value of the release without overselling it, and reads as written by a person, as `SKILL.md` says.
   Quote each sentence that oversells, is flat or hedged, or sounds machine-written, with a rewrite, and each sentence of 25 words or more.
6. The visuals: open each one; for a GIF, open its diagram source in `figures/` and check each step of its scene, and that each `$flow` follows the edges its step describes.
   It shows what its paragraph says and nothing from another feature, its text is readable, nothing is cut off, and its alt text matches it.
   A drawn screen or an image of UI the docs don't show is wrong.
7. The shape and format: each highlight opens with one short sentence and its visual, then has its problem, what's new, how to use it and a docs link; no upgrade advice, no word on whether a feature is on or off by default, no setting that turns one on or off, no limitation, requirement or caveat, and nothing on how a feature was tested or validated; plain Markdown, one line per paragraph, absolute links, no mkdocs syntax, 350 to 650 words.

## Report (your final message)

- `FIX <old> -> <new>` with evidence;
- `REMOVE <text>` with the reason;
- `IMAGE <file>: <problem>`;
- `UNSURE <question>`;
- one line: how many claims you checked, and how many need a change.
