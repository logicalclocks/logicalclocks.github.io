---
description: How to run a job, send an alert or react in your own program when files in a dataset are added, changed, moved or deleted.
---

# React to file changes { #file-events }

## Introduction

Hopsworks can publish the changes of files in your project's datasets to Kafka, a fraction of a second after they happen.
You choose which with a _watch_, which names a directory and, if you like, the types of change and a file name suffix.
Then let Hopsworks [run a job](#run-a-job-when-files-arrive) or [send an alert][file-event-alerts] on the events of the watch, or [read them](#read-the-events-in-your-own-program) in a program of your own.

## Prerequisites

- An administrator has turned on [file events][file-events-admin] for the cluster.
- The `hopsworks` Python client is version 5.4 or later, in your program and in the environment of the job, with `confluent-kafka` installed.
- The directory to watch exists, and so does the job that is to run.
- To create, change or delete a watch, you have the [Data owner][data-owner] role.
  All members can read the events, which name the files of the directory.
- To create a callback, your role allows you to run jobs.
  For one that sends an alert, it also allows you to create alerts.

## Run a job when files arrive

### Step 1: Create a watch

```python
import hopsworks


project = hopsworks.login()
dataset_api = project.get_dataset_api()

dataset_api.create_event_watch(
    "new-invoices",
    "Resources/invoices",
    events=["created", "moved_to"],
    suffix=".pdf",
)
```

The watch covers `Resources/invoices` with everything below it, and every change made after the call returns.
Ask for both `created` and `moved_to` to hear of every file that is added, since a file can also be moved into the directory.

A watch can cover any dataset that the project owns except `Users`, where members keep private files.
A project can have up to 100 watches, unless your administrator has [set another limit][file-events-limit].

### Step 2: Write the job

The job asks for the events it was started for:

```python
import os

import hopsworks


def add_to_index(path):
    print("indexing", path)


project = hopsworks.login()
dataset_api = project.get_dataset_api()


def mounted(path):
    # Where the files of the project are for a Python job, unless your administrator has changed it.
    return path.replace(f"/Projects/{project.name}/", "/hopsfs/", 1)


def fail(error):
    # os.walk would leave out a directory that it cannot read.
    raise error


for event in dataset_api.get_callback_events():
    if event.type == "overflow":
        # Events are missing, so look at the files themselves.
        for directory, _, names in os.walk(mounted(event.path), onerror=fail):
            for name in names:
                if name.endswith(".pdf"):
                    add_to_index(os.path.join(directory, name))
    else:
        add_to_index(mounted(event.path))
```

Python, PySpark, Spark, Ray and agent jobs get their events.
An ingestion job is started too, but cannot ask for them.
Docker jobs, Python apps and agent evaluations cannot have a callback.
A program in another language finds what to read in the environment variable `HOPS_FILE_EVENTS`, as JSON: the watch as `rule`, the `topic`, and the `ranges` of it, each with the partition, the first offset and the offset after the last.

!!! warning "Write to a directory outside the watch"
    A job that writes files into the directory of its own watch causes new events, and so starts itself again and again.

### Step 3: Create the callback

```python
import hopsworks


project = hopsworks.login()
dataset_api = project.get_dataset_api()

dataset_api.create_event_callback(
    "index-invoices", watch="new-invoices", job="index_invoices"
)
```

From then on Hopsworks starts the job within a few seconds of an event, as the member who created the callback.
By default one run is active at a time: events that come meanwhile wait, and the next run gets all of them together.

- `max_events` is the most events for one run, 1000 by default and up to 10000.
  With 1, every file has a run of its own.
  A directory that is moved is one event here, with all its files.
- `max_active_runs` is the number of unfinished executions of the job at which events wait, 1 by default and up to 100.
  Executions that a member or a schedule starts count as well, but do not wait themselves.
  With more than 1, two runs can handle events of the same file at the same time.

### When something goes wrong

- **A run fails.**
  Hopsworks does not start it again by itself, and later events start later runs.
  Run the failed execution again, in the UI or with [`Execution.rerun`][hopsworks_common.execution.Execution.rerun]: it gets the same events.
- **The job cannot be started**, for example because the member who created the callback has left the project.
  The events wait, and Hopsworks tries again at least every 5 minutes.
  `dataset_api.get_event_callback("index-invoices").error` says why.
  Any member who may run jobs can take the callback over with `update_event_callback`.
- **An event is given to two runs.**
  This can happen after an interruption of Hopsworks, so handling an event twice must do no harm.
- **Events wait longer than Kafka keeps them**, 7 days unless your administrator changed it.
  The next run gets an `overflow` event.

## Send an alert when files change { #file-event-alerts }

A callback can send an [alert](../alerts/index.md) instead of running a job.
It needs a [watch](#step-1-create-a-watch) and one of the project's [alert receivers](../alerts/index.md#alert-receivers), for example a Slack channel or an email address:

```python
import hopsworks


project = hopsworks.login()
dataset_api = project.get_dataset_api()

dataset_api.create_event_watch("contracts", "Resources/contracts")
dataset_api.create_event_callback(
    "tell-legal", watch="contracts", receiver="legal-email", severity="warning"
)
```

The alert says how many events there were of each type, names the files of the first ten, and links to the directory.
A directory that is moved with its files counts as one event.
To hear of some changes only, name them in the watch, such as `events=["created", "moved_to", "deleted"]`.

The first alert is sent within seconds of an event, or a few minutes after the first callback for the receiver was created.
After it, the receiver waits before it gets the next one, which covers everything that came in the meantime:

- **An hour** when the receiver has an email address, also when it has a Slack channel or something else as well.
  An administrator can [set another time][file-events-email].
- **A minute** when it has none.

The callbacks that use the same receiver share this limit, and their alerts come in one message.
To hear of changes sooner than by email, use a receiver of its own for Slack or a webhook.

An email configuration with `send_resolved` turned on sends a second message about 5 minutes after each alert, to say that the alert is over.
Leave it off, as it is by default.

When an alert cannot be sent, the events wait, and Hopsworks tries again at least every 5 minutes.
After an interruption of Hopsworks or of Alertmanager an alert can come twice.

The receiver can also be one that an administrator has set up for all projects, such as `global-receiver__slack`.
Such a receiver gets the alerts of all projects in one message.

A callback that is given another watch tells of the events of the new watch only, also of those that were waiting.
A callback that is deleted no longer tells of the events that were waiting.
A callback is deleted together with its receiver.

To run a job and send an alert on the same events, create two callbacks for the watch.

## Read the events in your own program

A program that runs all the time, such as an app or a deployment, reads the events as they happen:

```python
import hopsworks


project = hopsworks.login()
dataset_api = project.get_dataset_api()

for event in dataset_api.read_events("new-invoices"):
    if event.size == 0:
        # The start of an upload, or an empty file.
        continue
    print(event.type, event.path, event.user)
```

`read_events` goes on where the last program of the project stopped, and programs that read the same watch at the same time share its events.
Give each application a `group` of its own, such as `read_events("new-invoices", group="audit")`, to let each have all events.
With `timeout=60`, the loop ends after 60 seconds without an event, which suits a scheduled job.

An event counts as read when the loop asks for the next one.
A program that stops in the middle of an event gets it again when it runs the next time.

`read_events` goes on after Kafka or Hopsworks was away for a while, and logs a warning when it happens.
It ends with an error when Kafka refuses the program, when the topic does not exist for two minutes, or some minutes after the watch was deleted.

Any other Kafka client can read the topic too: `dataset_api.get_event_watch("new-invoices").topic` is its name, and each record is one event as JSON.
A topic holds the events of all watches of the project, and the field `rules` of a record names the watches it matched.

## Types of events

| Type | What happened |
| ---- | ------------- |
| `created` | A new file was closed, or a directory was made. |
| `modified` | A file was appended to, truncated or concatenated. |
| `deleted` | A file or directory was deleted. |
| `moved_from` | A file or directory left its path. |
| `moved_to` | A file or directory got its path. |
| `attributes` | The owner, group or permissions changed. |
| `tagged` | A tag or another extended attribute was attached, changed or removed. |
| `overflow` | Events are missing. List the directory in `path`, with all below it. |

Events are missing when Kafka deleted them before they were read, when more changes waited than HopsFS keeps, when Kafka refused one, for example because the topic was deleted, or when all data nodes of RonDB failed at the same time.

- **Uploads**: an upload through Hopsworks first makes an empty file with the final name, and replaces it when all the data has arrived.
  `read_events` shows this as a `created` event of size 0, a `deleted` event, and a `created` event with the size of the file.
  A callback starts no run for an empty file that has a `<name>.temp` beside it, as during an upload.
  When its watch has the event `moved_to`, it starts none for an empty file that another file has replaced since either.
  The `deleted` event of an empty file starts none when another file has its name by then.
  An alert leaves out the same events.
- **Names that uploads use**: an upload keeps its parts in a directory named after the file, `<name>.temp`, in files whose names are numbers.
  Creating, changing or deleting a directory whose name ends in `.temp`, or a file in it whose name is a number, causes no event, whoever does it.
- **Overwritten files**: a file that is overwritten is a new file with the same path, so it comes as `created`.
- **Directories**: a directory that is moved out of the watch is one event, and one that is deleted has an event for each file below it as well.
  When a directory is moved to where the watch sees it, each file it holds comes as a `moved_to` of its own.
- **Order**: the events of one file come in the order of the changes, those of different files not always.
  The order is kept for as long as the topic has the same number of partitions.
  When a data node of RonDB fails, an event can come a minute or two late, after newer events of the same file.
  Its `sequence` is lower than theirs then, so compare the `sequence` when only the latest state of a file matters.

!!! api "API reference"

    - <code class="doc-symbol doc-symbol-method"></code> [`Project.get_dataset_api`][hopsworks.project.Project.get_dataset_api]
    - <code class="doc-symbol doc-symbol-class"></code> [`DatasetApi`][hopsworks.core.dataset_api.DatasetApi]
        - <code class="doc-symbol doc-symbol-method"></code> [`create_event_watch`][hopsworks.core.dataset_api.DatasetApi.create_event_watch]
        - <code class="doc-symbol doc-symbol-method"></code> [`create_event_callback`][hopsworks.core.dataset_api.DatasetApi.create_event_callback]
        - <code class="doc-symbol doc-symbol-method"></code> [`get_callback_events`][hopsworks.core.dataset_api.DatasetApi.get_callback_events]
        - <code class="doc-symbol doc-symbol-method"></code> [`read_events`][hopsworks.core.dataset_api.DatasetApi.read_events]
    - <code class="doc-symbol doc-symbol-class"></code> [`FileEvent`][hopsworks.file_event.FileEvent]

    <a class="hops-api-cta" href="../../../../python-api/hopsworks/">Browse the full Python API :material-arrow-right:</a>
