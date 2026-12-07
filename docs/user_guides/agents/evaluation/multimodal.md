---
description: Evaluating an agent on more than text - tasks that attach pictures, recordings and files, the parts a reply carries back, the checks that grade them, and a judge that is shown images.
---

# Pictures, Recordings And Files

## Introduction

A task can attach a picture, a recording or a file, and a reply can carry them back.
A suite run sends a task's attachments to the agent the way the chat panel would, keeps what the reply carried beyond its text, and grades it with checks written for that.

This guide assumes you have read [Evaluating An Agent][evaluating-an-agent].

## Attaching files to a task

```python
import hopsworks
from hopsworks_agents.eval.sdk import check


project = hopsworks.login()
evals = project.get_agent_serving()

suite = evals.suites.create(
    "chart-questions",
    checks=[check("response_part", "returns a chart", part_type="image")],
)
task = evals.tasks.create("total revenue by region")
task.attach("sample_sales.csv")
evals.tasks.add_to_suite(task, suite)
```

`task.attach` takes a path, or bytes with a `name`.
The media type is guessed from the file name unless you pass `mime_type`, and it decides how a run sends the file.
A task can be attached to while its suite is a draft; publishing freezes the attachments with the rest of the task.

In the UI, open a task in a draft suite and use **Attach a file**.
Each attachment is listed with its modality, and a picture or a recording is previewed.

To load many tasks at once from Python, give each row an `attachments` list of local paths.
The paths are relative to the working directory, or to `base_dir` when you pass one, and may not leave it:

```python
evals.suites.import_tasks(
    suite,
    [
        {
            "question": "total revenue by region",
            "attachments": ["sample_sales.csv"],
        },
        {
            "question": "what is in this picture?",
            "attachments": ["photo.png"],
        },
    ],
)
```

A file is attached under its own name, so a row cannot attach two files of the same name from different folders: rename one.
A call that fails part-way tries to delete the tasks it created, and logs any it could not; a repeated call skips the rows the suite already holds, so an import can be retried.
The **Import** dialog in the UI reads a file in the browser and cannot read the paths it names, so it refuses a row with `attachments`: import those with the SDK, or attach the files on the task's page.

Two tasks that ask the same question about different files are different cases: they are kept apart when a suite is copied to a new version and when two runs are compared.
The order of the files and the media type of each are part of the case too, because a run sends the files in that order and by that type.

## How an attachment reaches the agent

A suite measures the agent people talk to, so a run sends an attachment exactly as the chat panel does.
What the agent declares in `input_modalities` decides the form.

| The attachment | The agent accepts | It is sent as |
| --- | --- | --- |
| A picture (`image/*`) | `image` | An image part |
| A recording (`audio/*`) | `audio` | An audio part |
| A text file (`.csv`, `.json`, `.md`, `text/*`, ...) | anything | Text written into the message, between `--- Attached file: <name> ---` and `--- End of <name> ---` |
| Any other file | `file` | A file part, with its name |

A picture or a recording sent to an agent that does not accept its modality is treated as a file.
An agent that declares no `input_modalities` accepts text only, in a run as in the chat panel.
The attachments go with the first turn of a task, also when the task has several turns.

An agent declares what it accepts, and how much, when it is created:

```python
from hopsworks_agents.protocol import AgentApp


app = AgentApp(
    name="Image inspector",
    input_modalities=["text", "image"],
    output_modalities=["text", "image"],
    attachment_limits={"max_files": 20},
)
```

### How much a message may carry

The limits belong to the agent.
It publishes them in its manifest, and the chat panel and a suite run both read them from there, so a run never sends what the panel would refuse.

| Limit | Default | What it bounds |
| --- | --- | --- |
| `max_files` | 10 | The files attached to one message |
| `max_text_bytes` | 256 KB | A text file, which is written into the message |
| `max_file_bytes` | 5 MB | A picture, a recording or any other file |
| `max_total_bytes` | 20 MB | The files of one message together |
| `max_request_bytes` | 32 MB | The request as sent |

Set only the ones you want to change in `attachment_limits`.
The agent refuses a request over `max_request_bytes` itself, with status 413, whoever sends it.
Limits that contradict one another, such as a file allowed to be larger than all the files together, are refused when the agent starts.

A task may attach up to 50 files of up to 64 MB each.
Those are ceilings on what a project stores, well above what an agent takes by default, so a task that fits them can still be over the limits of the agent it is run against.
The task's page says so when a file is over the defaults, and still attaches it, since the agent it will run against may declare more.

### When an attachment cannot be sent

A trial whose attachment cannot be delivered ends before the agent is called.

| Trial status | Error type | Meaning |
| --- | --- | --- |
| `FAILED` | `MODALITY_NOT_ACCEPTED` | The agent does not accept that kind of file |
| `FAILED` | `ATTACHMENT_TOO_LARGE` | A file is over the agent's limit for its kind, or the files together are |
| `FAILED` | `TOO_MANY_ATTACHMENTS` | The task attaches more files than the agent takes in one message |
| `INFRA_ERROR` | `ATTACHMENT_UNREADABLE` | The run could not read the file from the project |

A message that is within these limits and cannot fit `max_request_bytes` once encoded is refused the same way.
One that is close to it is sent, and if the agent refuses it for its size the trial is an `AGENT_ERROR`, which also counts against the agent.
The first three count against the agent: the task asks for something the agent says it cannot take.
The last is the harness failing, and is left out of the pass rate like any other infrastructure error.

## What a reply carries back

Everything the last reply of a trial carried beyond its text is kept on the trial: images, audio, files, and the parts of any artifacts the agent returned.

```python
agent = evals.get_agent("data_analyst")
published = evals.suites.publish(suite)
run = evals.runs.wait(evals.runs.start(published, agent.id))

trials = evals.runs.trials(run)
for trial in trials:
    for part in trial.output_parts:
        print(part["type"], part["mediaType"], part["name"], part["size"])

chart = evals.runs.output_part(trials[0], "image-1.png")
```

`output_part` takes the part's position, its name, or the part itself, and returns its bytes.
A part the agent did not name is named after its kind and position, such as `image-1.png`.

The bytes are stored in the project, under `Resources/agent_evals/runs/<run id>/outputs`, up to 10 MB a part.
A larger part, or one the run could not write, is still listed with its type and size and still graded, but has no `path` and cannot be read back.

On the run's page, each trial shows what it returned under its answer: a picture is previewed, a recording can be played, and anything else can be downloaded.

## Checks for what a reply carries

| Check | Passes when |
| --- | --- |
| `response_part` | The reply carried the number of matching parts you asked for |
| `file_part_contains` | A text file the reply carried contains the expected text, ignoring case |
| `file_part_regex` | A text file the reply carried matches a pattern, or none does |

All three select parts the same way, and every setting is optional:

- `media_type` keeps the parts whose media type starts with it, such as `image/` or `text/csv`.
- `name_pattern` is a regular expression the part's name must match.

A part whose data cannot be decoded, or a picture or recording with no data at all, is listed on the trial and counted by no check, so a picture that is not a picture does not pass as one.
An empty file is still a file.
A reply is held up to 64 parts and 64 MB; what is past that is listed with its size and neither graded on its content nor stored.

`response_part` also takes `part_type` (`any`, `image`, `audio` or `file`), and `min_count` and `max_count`, which default to at least one.

```python
checks = [
    # exactly one PNG
    check(
        "response_part",
        "returns the chart",
        part_type="image",
        media_type="image/png",
        min_count=1,
        max_count=1,
    ),
    # the CSV holds the figure each task expects
    check("file_part_contains", "returns the numbers", media_type="text/csv"),
    # the CSV starts with the right header
    check("file_part_regex", "has the header", pattern=r"^region,revenue$"),
]
```

For an agent that should answer in words alone, a suite of its own asserts that the reply carried nothing:

```python
text_only = [check("response_part", "answers in text only", min_count=0, max_count=0)]
```

`file_part_contains` reads what to look for from each task's expectation, unless the check carries its own `expected`.

```python
evals.tasks.add_to_suite(task, suite, expectations={"returns the numbers": "East,2775"})
```

In `file_part_regex`, `^` and `$` match at each line of the file.
The pattern is run by Python's regular expressions, so syntax only Java reads, such as `\p{L}`, `(?<name>...)` or a look-behind that varies in width, is refused when the check is saved; write a named group as `(?P<name>...)`.
A pattern that is saved and still cannot be compiled by the run fails its own check, with the reason on each trial, and the rest of the run goes on.
With `should_match=False` the check passes when no returned file matches, and so also when the reply carried no file.

The two file checks read text files only: a file is text when its media type says so or its bytes decode as text.
A reply with no text file fails `file_part_contains`, and `file_part_regex` when the pattern must match, rather than being left ungraded: the agent was asked for a file and returned none.

For anything these do not cover, a [check you write yourself][writing-your-own-checks] reads the attachments and the returned parts as `ctx.attachments` and `ctx.output_parts`.
Each has `type`, `media_type`, `name`, `data` and, for a text file, `text`.

## Showing a judge the pictures

An `llm_judge` is shown text unless `images` is among its inputs.
With it, the judge receives the pictures the task attached and the ones the reply returned, in that order, with a list saying which is which.

```python
check(
    "llm_judge",
    "chart matches the question",
    provider="anthropic",
    inputs=["user_request", "agent_response", "images"],
    criteria={"shows what was asked": {"weight": 1}},
)
```

A reply of only a picture, with no text, is judged too: to a judge that reads pictures, the picture is the answer.

A judge is shown up to eight pictures, of type PNG, JPEG, GIF or WebP.
Room is kept for the pictures the reply returned, since they are what is graded: a task that attaches eight pictures gives up places to them.
Any other picture is named in the list as not shown, so the judge does not grade it as missing.
A reply that is only pictures, none of which the judge can be shown, is not graded at all: the trial is an `EVALUATOR_ERROR` with the reason.

The judge's model has to read images, and the judge needs an API key: a judge that runs on the Claude Code login cannot be shown pictures.

Audio is not transcribed for a judge.
Grade a recording by what the agent says about it, or with a check of your own.

## Monitoring

Monitors grade traces, and a trace keeps the text of a conversation but not its pictures, recordings or files.
The three part checks, and a judge with `images` in its inputs, are therefore refused when added to a monitor.
They grade suite runs only.

!!! api "API reference"

    - <code class="doc-symbol doc-symbol-method"></code> [`Project.get_agent_serving`][hopsworks_common.project.Project.get_agent_serving]

    <a class="hops-api-cta" href="../../../../../python-api/hopsworks/">Browse the full Python API :material-arrow-right:</a>
