# Release blog check brief

Someone drafted a blog post about a Hopsworks release from its release notes and made mistakes; find them.
Be adversarial: every claim has to prove itself against the release notes, and a claim you can't confirm is wrong until shown otherwise.

The caller gives you:

- the release and the emphasis, if any;
- the paths of the docs repo and of the work directory, which holds `post.md`, `images/`, `figures/` and `frames/`;
- `<R>`, the remote of the docs repo that points at `logicalclocks`, and the SHAs `<C>` and `<P>`, the last commits of `branch-X.Y` and `branch-<previous X.Y>` before the day after the release's `released` date;
- for each new capture of the UI, the cluster it came from and the Hopsworks version that cluster runs.

Read first, in full:

- `<docs>/.claude/skills/release-blog/SKILL.md`: how the post is written;
- the `Page shape` section of `<docs>/.claude/docs/releases.md`: how the release notes are laid out;
- the release's section in `docs/releases/X.Y/index.md` on `main`, read with `git show <R>/main:...`;
- the front matter of `docs/releases/<previous X.Y>/index.md` on `main`, with the `released` date of each patch release of the previous minor version.

The caller has fetched `main`, `branch-X.Y` and `branch-<previous X.Y>` of `<R>`.

## Hard rules

- Don't edit any file; report your fixes in your final message.
- No git writes: no checkout, switch, commit, stash, fetch, reset or worktree.
- Don't run a build; the machine's memory is shared with other jobs.

## Check

1. Public content first, because the post is public: no mention of a security fix or a vulnerability, and no customer, Jira key, PR number or link to a private repo, which the `Writing entries` section of `releases.md` lists.
2. Every claim matches an entry of the release section: names, versions, values and behaviour.
   The `pip install` line names the release's `python_client` from the front matter.
   A docs page may explain what a feature does, but no claim about the release rests on it alone.
   The how-to and code block of a highlight match its docs page as of the release (`git show <C>:docs/<path>.md`), or its release-note entry when the entry gives the how-to and no docs page of the release does; the highlight then links the release notes.
3. The highlights: three or four, only features, no fixes, security fixes or version upgrades, anywhere in the post; with an emphasis, the features it names lead, in its order, except those `SKILL.md` leaves out, and the features a reader would most want fill the rest, as `SKILL.md` says.
   The title names them in the order the post covers them.
   No entry marked `(also in ...)` whose patch release came out before the release, by the `released` dates of the two release pages, is presented as new, and nothing users could already do in the previous minor version is: check its docs as of the release, at `<P>`.
   Read the later releases of the same minor version: the post mentions no feature that one of them changed for a security fix, as `SKILL.md` defines it.
4. Every link resolves: the link to the release notes and its anchor in `<R>/main:docs/releases/X.Y/index.md`, because release branches have no `docs/releases/` and their builds copy it from `main`, and every other page and its anchor in `<R>/branch-X.Y`.
5. The voice: the post shows the value of the release without overselling it, and reads as written by a person, as `SKILL.md` says.
   Quote each sentence that oversells, carries filler or an adjective without a number or mechanism, is flat or hedged, or sounds machine-written, with a rewrite, and each sentence of 25 words or more.
6. The visuals: open each one; for a GIF rendered from a diagram, open its frames in `frames/<name>/` (`00.png` before the first step, `NN.png` after step NN, `NN-flow-K.png` in the middle of the K-th hop of the dots of step NN) and its diagram source in `figures/`, and check each step of its scene, and that each `$flow` follows the edges its step describes.
   It shows what its paragraph says and nothing from another feature, its text is readable, nothing is cut off, and its alt text matches it.
   Every number in a visual comes from the release notes or the docs page as of the release, or counts objects the visual draws; a latency, throughput, cost or size figure is wrong.
   A drawn screen is wrong.
   A screenshot or GIF of the UI is right when the docs page shows it as of the release, or when it is a new capture that the caller says came from a cluster running the release and it shows the feature as its release-note entry describes it; any other is wrong.
7. The shape and format: each highlight opens with one short sentence and its visual, then has its problem, what's new, how to use it and a docs link, or the release notes link when its entry gave the how-to; no upgrade advice, no word on whether a feature is on or off by default, no setting that turns one on or off, no limitation, requirement or caveat, and nothing on how a feature was tested or validated; plain Markdown, one line per paragraph, absolute links, no mkdocs syntax, 350 to 650 words.

## Report (your final message)

- `FIX <old> -> <new>` with evidence;
- `REMOVE <text>` with the reason;
- `IMAGE <file>: <problem>`;
- `UNSURE <question>`;
- one line: how many claims you checked, and how many need a change.
