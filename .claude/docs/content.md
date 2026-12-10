# Content Guide

## Writing Style

One sentence per line throughout all prose.
Use dashes for unordered lists.
Use proper sentences: capital letter, ending punctuation.
Write for a human reader of a technical product: precise technical terms are welcome, and every sentence serves what the reader needs to understand or do.
Keep it succinct: cut internals, notes meant for agents or maintainers, anything said twice, and how things used to work, except where the reader moves away from it, as in breaking changes and migration guides.
Never write a warning or restriction without explaining why, except one a security fix needs, which says only that, as the security rule in `.claude/CLAUDE.md` says.

## Upgrade guide

The reader of `docs/setup_installation/admin/upgrade.md` is an operator in the middle of an upgrade.

- A section says what to do, what the operator will see, and what can fail.
  Stricter than the Writing Style rule: leave out everything the reader doesn't act on.
- Leave out how the chart implements a change (annotations, ConfigMaps, helpers), chart versions the release pins, values nobody needs to set, and how things behaved before.
- The "why" behind a warning is one clause, not the mechanism.
- A behaviour change that needs no action goes in the release notes, not here.
- Don't document a pitfall of a setting the docs don't describe.
- Recovery from one release's bug is the symptom plus a fix or a pointer to support.
  A manual procedure, such as hand-written SQL or edits of `flyway_schema_history`, stays out unless every case was tested.
- When a section passes about 15 lines, cut before adding.
- The table at the top follows the introduction's route, one row per step: a patch upgrade to the latest patch release, then one minor release at a time.
  A change to a step, or to the releases a step applies to, updates every row it affects.
  A minor step's row opens with "The whole section", since all of it applies, then names only the steps whose timing or order matters and the sections outside it that apply.

## Markdown Lint Rules

Markdownlint config is in `.markdownlint.yaml`.
Disabled rules: MD013 (line length), MD033 (inline HTML), MD041 (first heading), MD045 (alt text), MD046 (code block style), MD052 (link refs).

## Python Code Blocks

Python code blocks (`python`, `py`, `python3`) are validated by snakeoil using ruff.
They must be syntactically valid and pass ruff at line length 88 with the rule set: `E,F,B,C4,ISC,PIE,PYI,Q,RSE,RET,SIM,TC,I,W,D2,D3,D4,INP,UP,FA`.
Snakeoil may append a trailing newline inside code blocks — CI checks for and removes these with a one-liner after running snakeoil.

## Linking

Link to other docs pages using the heading ID: `[text][heading-id]`.
Link to Python API entities using mkdocstrings syntax: `` [`ClassName`][full.module.path.ClassName] ``.
Use standard Markdown for external links: `[text](https://...)`.
Avoid relative file paths as links (e.g. `../other.md`) — they break after mike versioning.

## Assets

Images go in `docs/assets/images/<section>/` matching the section of the content that uses them.

## API reference box

A guide ends its code walkthrough (or each walkthrough section, when a page has several) with an `api` admonition, never a bare `### API Reference` heading with loose links.
Rows are the mkdocstrings symbol badge plus the autoref, exactly what the reader lands on in the API section: entry-point methods first, then each class with the methods the guide called nested under it, then any external doc with a muted `docs` badge.
No prose per row.
The last line is the single CTA into the Python API, with the `../` depth matching the page URL.

```markdown
!!! api "API reference"

    - <code class="doc-symbol doc-symbol-method"></code> [`Project.get_kafka_api`][hopsworks_common.project.Project.get_kafka_api]
    - <code class="doc-symbol doc-symbol-class"></code> [`KafkaApi`][hopsworks_common.core.kafka_api.KafkaApi]
        - <code class="doc-symbol doc-symbol-method"></code> [`create_topic`][hopsworks_common.core.kafka_api.KafkaApi.create_topic]
    - <code class="doc-symbol doc-symbol-docs"></code> [Kafka docs](https://kafka.apache.org/documentation/)

    <a class="hops-api-cta" href="../../../../python-api/hopsworks/">Browse the full Python API :material-arrow-right:</a>
```

Badges: `class`, `method`, `function`, `attribute`, `docs`.
The `python-api/` root is not a page; link to `python-api/hopsworks/`.
