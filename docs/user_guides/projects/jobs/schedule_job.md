---
description: Documentation on how to schedule a job on Hopsworks.
---

# How To Schedule a Job

## Introduction

Hopsworks clusters can run jobs on a schedule, allowing you to automate the execution.
Whether you need to backfill your feature groups on a nightly basis or run a model training pipeline every week, the Hopsworks scheduler will help you automate these tasks.
Each job can be configured to have a single schedule.
For more advanced use cases, Hopsworks integrates with any DAG manager and directly with the open-source [Apache Airflow](https://airflow.apache.org/use-cases/); see our [Airflow Guide][orchestrate-jobs-using-apache-airflow].

Schedules can be defined using the drop-down menus in the UI or a Quartz [cron](https://en.wikipedia.org/wiki/Cron) expression.

!!! note "Schedule frequency"
    The Hopsworks scheduler runs every minute.
    As such, the scheduling frequency should be of at least 1 minute.

!!! note "Parallel executions"
    By default, at most one execution of a job runs at a time.
    If a fire time is reached while a previous execution is still running, the scheduler waits for the previous run to finish before starting the new one.
    You can raise this cap with `max_active_runs` (see [Scheduling fields](#scheduling-fields)).

## Logical time and data intervals

When the scheduler fires a job that has the [time window turned on](#turn-the-window-on-for-a-job), it attaches a **data window** to the execution, expressed through three environment variables:

- `HOPS_START_TIME`: start of the data window. Two modes:
  - **Last execution time** *(default, `start_time_offset_seconds = null`)*: the previous cron fire. Adapts to the schedule's cadence, so the window is always "everything since the previous run".
  - **Before last execution (hh:mm)**: `previous_fire − (hh*3600 + mm*60)` seconds. Stored as a positive integer; the backend subtracts.
- `HOPS_END_TIME`: end of the data window. **Always `HOPS_START_TIME + cron interval`** so consecutive scheduled runs tile the timeline with no gaps between them. `end_time_offset_seconds` is kept on the DTO for backward compatibility but is ignored.
- `HOPS_LOGICAL_DATE`: the scheduler's stable identifier for this interval (Airflow-style *start of interval* = previous cron fire). Used for dedup and retries.

With the defaults on an hourly schedule firing at 10:00, the window is `[09:00, 10:00)`, the last hour of data. The same defaults on a daily schedule firing at 00:00 give `[yesterday 00:00, today 00:00)`, the last day. Change the modes (see below) to shape a different window.

--8<-- "user_guides/projects/jobs/schedule_job/data-windows.html"

These three values are injected into the job container as **environment variables** on every scheduled execution. In your program, read them like any other env var:

=== "Python"
    ```python
    import os
    from datetime import datetime


    start = datetime.fromisoformat(os.environ["HOPS_START_TIME"])
    end = datetime.fromisoformat(os.environ["HOPS_END_TIME"])
    print(f"Processing rows in [{start}, {end})")
    ```

=== "PySpark"
    ```python
    import os

    from pyspark.sql import SparkSession
    from pyspark.sql import functions as F


    spark = SparkSession.builder.getOrCreate()

    start = os.environ["HOPS_START_TIME"]
    end = os.environ["HOPS_END_TIME"]

    df = spark.read.table("events").where(
        (F.col("event_ts") >= F.lit(start)) & (F.col("event_ts") < F.lit(end))
    )
    ```

Feature group reads apply the window without any code.
In a backfill run, or a scheduled run of a job with the time window on, `fg.read()` on a feature group with an event time, without `start_time` and `end_time`, returns only the rows whose event time is in `[HOPS_START_TIME, HOPS_END_TIME)`.
A run that receives only one of the two variables applies only that bound.
A job that needs the whole feature group, such as a lookup table or the full set of entities, reads it with `fg.read(all_rows=True)` rather than clearing the variables.
Passing `start_time` or `end_time` together with `all_rows=True` raises an error, because they set the window that `all_rows=True` removes.

```python
customers = fs.get_feature_group("customers", version=1).read(all_rows=True)
```

### Turn the window on for a job

The three variables are off by default, also for a job created before this setting existed.
Turn them on for an incremental job, one whose scheduled runs each process their own interval.
With the job's `time_window_env_vars` set to `True`, the job's scheduled runs get `HOPS_START_TIME`, `HOPS_END_TIME` and `HOPS_LOGICAL_DATE`.
So does a run started by hand while the job's schedule is enabled, for the last completed interval.
With the setting off, those runs get none of them, and `fg.read()` without `start_time` and `end_time` returns the whole feature group.
A re-run of an execution follows the setting as it is when the re-run starts.

!!! warning "Upgrading from 5.0, 5.1 or 5.2"
    Before 5.3 every scheduled run of a Python or Spark job got the three variables.
    From 5.3 a job gets them only with this setting on, and the upgrade does not turn it on for existing jobs.
    Turn it on for each scheduled job that reads `HOPS_START_TIME`, `HOPS_END_TIME` or `HOPS_LOGICAL_DATE`, or that relies on `fg.read()` returning only the run's interval.
    Without it such a job's `fg.read()` returns the whole feature group, and a job that requires the variables fails.

A window you pass with a run still reaches it, because you asked for that window.
That covers *Run with time window*, *Run backfill*, a backfill entered when creating the job, `job.run(start_time=..., end_time=...)`, and a retry of such a run.
These runs get `HOPS_START_TIME` and `HOPS_END_TIME`, but not `HOPS_LOGICAL_DATE`.

A backfill window saved on the job also reaches a run started by hand, whatever the setting, because you entered that window.
Such a run gets all three variables, with `HOPS_LOGICAL_DATE` set to the start of the window.

In the UI, tick **Pass the run's time window as environment variables** in the job's *Schedule* section, and save.
In Python:

```python
job = project.get_job_api().get_job("daily_features")
job.time_window_env_vars = True
job.save()
```

With the `hops` CLI, pass `--time-window` when scheduling or deploying the job:

```bash
hops job schedule daily_features "0 0 1 * * ?" --time-window
```

The setting applies to Python and Spark jobs, the job types that get the variables.

### Why intervals and not just "now"?

A scheduled run represents a *time slice of data to process*, not the wall-clock moment the container happened to start. Decoupling the two matters:

- If the scheduler is down for six hours and an hourly job resumes, each catch-up run still sees the interval it was supposed to cover, not six copies of "now".
- Backfills work naturally: replaying an interval produces the same output as the original run.
- Downstream consumers can rely on the interval end being monotonic even when upstream is delayed.

### Legacy `-start_time` argument

The `-start_time` argument is deprecated and is not passed by default.
Read the window from the `HOPS_*` environment variables instead, which a scheduled run gets once the job has the [time window turned on](#turn-the-window-on-for-a-job).

A cluster administrator can turn the argument back on for jobs that still parse it, by setting the cluster configuration variable `job_start_time_argument_enabled` to `true`.
Set it in the Helm values (`hopsworks.variables.job_start_time_argument_enabled: true`) and run `helm upgrade`, because the chart writes the variable on every upgrade and a value changed from the UI is overwritten by the next one.
The backend applies the new value within ten minutes.

With the variable set to `true`:

- A scheduled run gets `-start_time <fire time>` appended to its arguments, or `-p start_time <fire time>` for a Python notebook, which takes its parameters through Papermill.
  The fire time is the end of the run's interval (`HOPS_END_TIME` without an offset), not its start.
- A run started by hand on a job with an enabled schedule gets the argument with the end of the last completed interval.
- A run started by hand on a job with a saved backfill window gets the argument with the end of that window.
- A run started with an explicit time window does not get the argument.
- A scheduled run of an agent job never gets the argument, because its arguments are the prompt.

!!! warning "Ray jobs"
    A Ray job does not get the `HOPS_*` environment variables, so the argument is the only way a scheduled Ray job learns its interval.
    Set `job_start_time_argument_enabled` to `true` on a cluster that schedules Ray jobs.

## UI

### Scheduling a job

You can define a schedule for a job during the creation of the job itself or after the job has been created, from the job overview UI.

<p align="center">
  <figure>
    <img src="../../../../assets/images/guides/jobs/job_scheduling.png" alt="Schedule a Job">
    <figcaption>Schedule a Job</figcaption>
  </figure>
</p>

The *add schedule* prompt requires you to select a frequency either through the drop-down menus or by using a cron expression.
You can also provide a start time to specify when the schedule should take effect. The start time can be in the past.
You can optionally provide an end time, in which case the scheduler stops firing after that point.

In the job overview you can see the current scheduling configuration, whether it is enabled, and when the next execution is planned for.

Times are shown and entered in your browser's time zone.
A recurring schedule is saved in UTC, so its local run time shifts when your UTC offset changes, for example at a daylight saving change.
When a recurrence has no single UTC equivalent, for example because its times fall on different days in UTC, **Enter the recurrence in UTC** switches the editor to UTC.

<p align="center">
  <figure>
    <img src="../../../../assets/images/guides/jobs/job_scheduling_overview.png" alt="Job scheduling overview">
    <figcaption>Job scheduling overview</figcaption>
  </figure>
</p>

### Scheduling fields

The Schedule form exposes these fields for controlling the data window, concurrency and catch-up behaviour:

<p align="center">
  <figure>
    <img src="../../../../assets/images/guides/jobs/job_scheduling_catchup.png" alt="Schedule form with a start offset and catch-up enabled">
    <figcaption>Start offset and catch-up options in the Schedule form</figcaption>
  </figure>
</p>

| Field | Default | Description |
| --- | --- | --- |
| `max_active_runs` | `1` | Upper bound on concurrent executions for this job. |
| `start_time_offset_seconds` | `null` *(last execution time)* | `null` → `HOPS_START_TIME = previous cron fire`. Positive integer → `HOPS_START_TIME = previous fire − seconds` (shifts the window earlier). Must be ≥ 0. |
| `end_time_offset_seconds` | *legacy; ignored* | Kept on the DTO for backward compatibility. The backend always sets `HOPS_END_TIME = HOPS_START_TIME + cron interval`, so consecutive runs tile the timeline with no gaps. |
| `catchup` | `false` | If `true`, on recovery after a scheduler outage the runs for every missed interval are created. If `false`, only the most recent missed interval is created. |
| `skip_to_date` | *unset* | When `catchup=true`, missed intervals strictly before this date are skipped during reconciliation. |
| `max_catchup_runs` | *unset* | When `catchup=true`, caps how many missed intervals are replayed, keeping the most recent. |

#### Example: process each hour one day later

Defaults give you the natural cron interval (`[previous fire, current fire)`).
To process each hour a day after it ends, for example because its data arrives a day late, shift the start 24 hours earlier.
The window stays one hour long, because the end is always `start + cron interval`:

```text
start_time_offset_seconds = 24 * 3600   # HOPS_START_TIME = previous fire − 24 h
# end_time_offset_seconds is ignored; HOPS_END_TIME = HOPS_START_TIME + 1 h
```

At 11:00 UTC on an hourly schedule the container sees `HOPS_START_TIME = 10:00 (previous day)` and `HOPS_END_TIME = 11:00 (previous day)`.

#### Example: `catchup=false` after a 6-hour outage

With an hourly schedule and `catchup=false`, if the scheduler is unreachable from 00:00 to 06:00, on recovery the scheduler creates one execution, the 06:00 interval, not six. This matches Airflow's `catchup_by_default=False` semantics.

#### Example: bounded replay

With `catchup=true`, `max_catchup_runs=24` and a 1-week outage on an hourly schedule, only the most recent 24 missed intervals are replayed; older ones are dropped.

### Disable / enable a schedule

You can pause a schedule to prevent further executions. When re-enabled, the next fire uses the current time as the starting point (pause is not the same as an outage, paused time is not considered "missed").

Use `skip_to_date` (advanced) if you want a paused-and-re-enabled schedule with `catchup=true` to skip over the pause window.

### Delete a schedule

You can remove the schedule for a job using the UI and by clicking on the trash icon on the schedule section of the job overview.
If you re-schedule a job after having deleted the previous schedule, even with the same options, previous scheduled executions are not considered.

## Python API

```python
from datetime import UTC, datetime

import hopsworks


project = hopsworks.login()
job = project.get_job_api().get_job("my_feature_pipeline")

# Defaults (None, None): HOPS_START_TIME = previous cron fire (last execution time),
# HOPS_END_TIME = cron fire time. Adapts to any cron: hourly gives the last hour,
# daily gives the last day, etc.
job.schedule(
    cron_expression="0 0 * ? * * *",
    start_time=datetime(2026, 1, 1, tzinfo=UTC),
)

# Shift the window 1 hour earlier so each hourly run sees the previous-to-previous
# hour. HOPS_END_TIME is always HOPS_START_TIME + cron interval (1 h here), so the
# window remains 1 hour wide, only the anchor moves.
job.schedule(
    cron_expression="0 0 * ? * * *",
    start_time_offset_seconds=3600,  # previous fire − 1 h
    catchup=True,
    max_active_runs=2,
    max_catchup_runs=24,
)

# Inspect
schedule = job.job_schedule
print(schedule.cron_expression, schedule.catchup, schedule.max_active_runs)
print(schedule.next_execution_date_time)

# Remove
job.unschedule()
```

See also [Batch feature pipelines][batch-feature-pipelines] for one-shot backfill runs and the `Job.run(start_time=..., end_time=...)` API.

## Differences from Apache Airflow

Hopsworks follows the same [data-interval model as Airflow](https://airflow.apache.org/docs/apache-airflow/stable/authoring-and-scheduling/timetable.html): `logical_date` is the start of the data interval, `data_interval_end` is the cron fire time, runs are created at or after the interval end, and `catchup` controls whether missed intervals are replayed. However, a few behaviours differ. If you are coming from Airflow, these are the ones worth knowing.

### First-run interval starts at `start_date`, not the next cron boundary

If a schedule has `start_date = 10:05` and an hourly cron firing on `:00`, Airflow aligns `start_date` forward to `11:00` and the first run has `data_interval = [11:00, 12:00)`. Hopsworks clamps the previous fire to `start_date`, so the first run fires at `11:00` with `data_interval = [10:05, 11:00)`, a short first interval starting at `start_date` itself.

If that offset would break the first run's computation (for example, a job that expects full hourly windows), set `start_date` to a cron-aligned time.

### Manual runs don't automatically get a data interval

Airflow always fills a data interval for manually triggered DagRuns via `infer_manual_data_interval`.
Hopsworks sets `HOPS_LOGICAL_DATE` / `HOPS_START_TIME` / `HOPS_END_TIME` on a manual run in three cases.
You pass a window, via the UI's *Run with time window* dialog, the Python `job.run(start_time=..., end_time=...)` kwargs, or the JSON execution endpoint.
Or a backfill window is saved on the job: a plain "Run" then gets that window.
Or the job's schedule is enabled and the job [turned the window on](#turn-the-window-on-for-a-job): a plain "Run" then gets the last completed interval.
A plain "Run" of any other job leaves the env vars unset.

This keeps the contract honest: a manual one-off either processes a specific window (opt in) or processes "whatever your code defines, independent of any window". It does mean job code shouldn't assume `HOPS_START_TIME` is always present, so check for the var and fall back as appropriate.

### Per-tick draining vs. one-per-loop

Airflow's scheduler creates at most one DagRun per DAG per loop iteration, to keep many DAGs progressing in parallel. The Hopsworks scheduler will drain up to 20 past intervals for one schedule in a single timer tick (each tick is ~1 minute), then move on. In practice this means a schedule with a large backlog catches up in batches of 20 per minute rather than one per minute, while not blocking other schedules for more than one tick.

You typically don't observe this unless `catchup=true` after a long outage: expect the backlog to drain at ~20 intervals/minute per schedule, not one.

### No DST fold-hour handling

Airflow treats cron schedules as timezone-aware and has explicit logic for the DST "fold hour" when clocks go back. Hopsworks evaluates schedules in UTC. If you need non-UTC semantics, express your cron in UTC. There is no equivalent of Airflow's timezone-aware timetable for DST. For almost all users this is a non-issue.

### Reconciliation on schedule create / update, not just outage

In Airflow, `catchup=true` kicks in only when the scheduler detects past intervals at runtime. Hopsworks also replays missed intervals at *creation* time: if you create a new schedule with `catchup=true` and a `start_date` in the past, past intervals run immediately rather than being implicitly skipped by the first-fire advancement. The same happens if you flip `catchup` from `false` to `true`, or re-enable a paused `catchup=true` schedule.

This matches what most users expect ("turn on catchup ⇒ see the backfill"), but is a deliberate divergence. Airflow's equivalent behaviour is "the next DagRun after now is the earliest missed one, and subsequent loops fill in the rest over time".

### Leader election via Payara, not advisory locks

Airflow coordinates multiple schedulers with PostgreSQL advisory locks (`pg_try_advisory_xact_lock`). Hopsworks uses Payara's cluster primary election: the scheduler timer only fires on the primary node. Reconciliation happens on the first primary-owned tick after startup. Correctness is backed at the application layer: `executeWithCron` seeds `startingActive = countActiveByJob(...)` once per tick and tracks an additive `firedThisTick` counter, which is monotonic and independent of RonDB COUNT read-after-write lag. This replaces an earlier `(job_id, logical_date)` unique index that was too strict: it blocked legitimate retry / manual-rerun / re-backfill flows that share a logical_date.
