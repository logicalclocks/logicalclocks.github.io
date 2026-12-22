---
description: How to export a saved query into a feature group that a scheduled job keeps fresh, with full or lookback refreshes, explicit primary key and event time, who the job runs as, and what each export status means.
---

# Exports { #semantic-exports }

An export writes the rows of a [saved query][semantic-saved-queries] into a feature group, and a job refreshes them on a schedule or on demand.
Feature views, training data, models and pipelines then read the metrics as any other feature group.
The examples use the `shop` semantic project of [Write definitions][semantic-define-metrics].

## Define an export { #semantic-exports-define }

An export is `meta.hopsworks.export` in the saved query's header, and is named after its saved query.
`models/revenue_by_country_daily.sql`:

```sql
{{ config(
    metricflow=true,
    label='Daily revenue by country',
    meta={'hopsworks': {'export': {
        'schedule': '0 0 2 * * ?',
        'primary_key': ['country'],
        'event_time': 'day',
        'lookback': '7 days',
    }}},
) }}
SELECT ordered_day AS day, customer.country AS country, AGG(revenue) AS revenue, AGG(order_count) AS orders
FROM orders
GROUP BY 1, 2
```

| Key | Value |
| --- | --- |
| `feature_group` | The feature group's name, lowercase letters, digits and `_`; the saved query's name by default. |
| `version` | The feature group's version, a whole number from 1; 1 by default. |
| `primary_key` | The output columns that are the feature group's primary key. Required. |
| `event_time` | The output column that is the feature group's event time, a date or timestamp; none by default. |
| `schedule` | A Quartz cron expression of 6 or 7 fields, such as `0 0 2 * * ?` for 02:00 every day. Without it, the export runs only when a Data owner runs it. |
| `lookback` | A count of `hours`, `days`, `weeks` or `months`, such as `7 days`: each run replaces only the rows of that window, see [Refreshes][semantic-exports-refresh]. Needs `event_time`. Without it, each run replaces every row. |
| `enabled` | `False`, without quotes, takes the schedule off the export's job and refuses runs; `True` by default. |

Exports compile with the build, and take effect when that build answers queries: at once in `FOLLOW` mode, on a promote in `PINNED` mode, see [Serving modes][semantic-overview-serving-modes].
An export only writes: a query of its saved query always computes the rows from the sources.

## Validation { #semantic-exports-validation }

A compile checks every export, and each problem is an error at the saved query's file, as for any [validation rule][semantic-validation-hopsworks]:

| `RULE` | Reports |
| --- | --- |
| `EXPORT` | An `export` that is not a mapping. |
| `EXPORT_TARGET` | A `feature_group` that is not a lowercase name of letters, digits and `_`, or a `version` that is not a whole number from 1. |
| `EXPORT_SCHEDULE` | A `schedule` that is not a Quartz cron expression of 6 or 7 fields. |
| `EXPORT_LOOKBACK` | A `lookback` that is not a count of hours, days, weeks or months, such as `7 days`, or one without `event_time`. |
| `EXPORT_KEYS` | A `primary_key` that is missing, empty or not a list of column names, an `event_time` that is not one, or a column the query does not return; the message lists the query's columns. |

## The feature group { #semantic-exports-feature-group }

The export's first run creates the feature group, as the semantic project's owner, and records its id.
For `revenue_by_country_daily`:

| Feature | Type | Role |
| --- | --- | --- |
| `day` | date | Event time |
| `country` | string | Primary key |
| `revenue` | double | |
| `orders` | bigint | |

- The features are the saved query's output columns, with the types the query returns.
- The primary key and the event time are the columns `primary_key` and `event_time` name.
- It is a Delta feature group in the offline feature store only, without statistics.
- Its description is the saved query's description, when it has one.
- Each successful run links it to the feature groups the saved query reads as its provenance parents.

Later runs write the feature group the first run created, and no other.
A change of `feature_group` or `version` points the export at another feature group, which its next run creates; the old one stays.
A feature group an export created stays its semantic project's when the export goes, as when its saved query is renamed or its export is removed and added back: an export of the semantic project that names the same `feature_group` and `version` writes it as its own, unless another export of the build names them too.
It stays the semantic project's until the feature group or the semantic project is deleted.
A change of the saved query's output columns changes the features, which the existing feature group refuses: raise `version` with it.
Raise it with a change of `primary_key` or `event_time` too: the feature group keeps those it was created with, and a run refuses to write it.
A deleted export feature group is created again by the next run.

```python
import hopsworks


project = hopsworks.login()
fs = project.get_feature_store()
fg = fs.get_feature_group("revenue_by_country_daily", version=1)
print(fg.read().head())
```

## Refreshes { #semantic-exports-refresh }

Every run computes the whole saved query, past the [result cache][semantic-result-cache], with each feature group it reads at one version when all of them are Delta feature groups, so a commit during the run does not mix two versions of a source into the rows.
When a source cannot be read at one version, because it is not a Delta feature group, its log could not be read, or Trino refused the pinned read, the run reads it as it is and its message says so.
It replaces rows of the feature group in one commit that keeps the feature group and its id.

| Export | A run replaces |
| --- | --- |
| Without `lookback` | Every row. |
| With `lookback` | The rows whose `event_time` is at or after the window start; the rows before it stay. |

- The window starts at the run's logical time minus the lookback, truncated to the lookback's unit: with `7 days`, to the start of a day.
- A scheduled run's logical time is the start of its schedule interval, the schedule's previous fire time.
  The run of `0 0 2 * * ?` at 02:00 on 2026-11-07 has the logical time 2026-11-06 02:00, so with `lookback: 7 days` it replaces the rows from 2026-10-30 00:00 on.
- A run started by hand takes the start of the schedule's latest complete interval, the logical time of the last scheduled run, or the time it starts when the export has no schedule.
- Groups that vanished from the window are removed, and an empty result empties the window.
- A window over a metric in the saved query sees its full history, since the whole saved query runs.
- The first run, into a feature group without rows, writes every row.
- Rows before the window keep what earlier runs wrote, also after the export's definition changes: to rewrite them, run the export once without `lookback`, or give it a new `version`.

A run writes nothing when the result reaches the gateway's row cap, `TRUNCATED`, since the rows may be incomplete, or when the target feature group exists and no export of the semantic project created it, `TARGET_EXISTS`.

## Who runs an export { #semantic-exports-owner }

Each export has a Python job, `semantic-export-<semantic project id>-<export>`, that Hopsworks creates in the `python-feature-pipeline` environment and keeps in step with the export:

- The job runs as the semantic project's [owner][semantic-builds-owner], who must be a Data owner of the project, as creating feature groups needs, and whose project role must allow _Semantic layer: Run exports_.
  The owner is the member who registered the semantic project, until a Data owner transfers it to another Data owner.
  While the owner is not a Data owner, has left the project, or has a custom project role that removes that permission, the export has no job and its status is `OWNER_NOT_DATA_OWNER`.
- Its script is `SemanticExports/semantic_export.py`, in a dataset that only Data owners can edit.
- Its schedule is the export's: runs that the schedule missed are not made up, and runs of one export never overlap.
- Hopsworks updates the job right after a build with changed exports starts answering queries, and checks every job every two minutes.
- A run started under an earlier definition of the export, one whose saved query, metrics or settings have changed since, stops at its next status report, before it writes, and fails with `SUPERSEDED`.
- A definition change while a run writes its rows does not stop that write: the run's last report is refused, the run fails with `SUPERSEDED`, and the export lists `FAILED` with a message that its feature group holds rows of the earlier definition until the export runs again.
- A changed definition does not start a run: the export's status goes back to `NEVER_RUN`, and an export without a schedule runs again only when a Data owner runs it.
- An export the served build no longer defines loses its job, its running run fails at its next report, and its feature group stays; so does a deleted semantic project.
- A transfer of the semantic project replaces the jobs with jobs of the new owner at once, with the same names and schedules.
  Removing the owner from the project hands the semantic project over in the same request, see [When the owner leaves the project][semantic-builds-owner-removal].

The job needs the Hopsworks library of the cluster's release in the `python-feature-pipeline` environment; with an older one, the run fails before it writes.

## List exports and their status { #semantic-exports-list }

=== "CLI"

    ```bash
    hops semantic export list shop
    ```

    ```text
    NAME                      SAVED QUERY               FEATURE GROUP                SCHEDULE     LOOKBACK  STATUS     LAST RUN              ROWS  MESSAGE
    ------------------------  ------------------------  ---------------------------  -----------  --------  ---------  --------------------  ----  -----------------------------------------------
    revenue_by_country        revenue_by_country        revenue_by_country v1        0 0 3 * * ?  -         SUCCEEDED  2026-11-06T03:00:00Z  2     Replaced every row.
    revenue_by_country_daily  revenue_by_country_daily  revenue_by_country_daily v1  0 0 2 * * ?  7 days    SUCCEEDED  2026-11-06T02:00:00Z  4     Replaced the rows from 2026-10-30T00:00:00Z on.
    ```

=== "Python"

    ```python
    import hopsworks


    project = hopsworks.login()
    shop = project.get_semantic_layer_api().get_project("shop")
    for export in shop.exports():
        print(export.name, export.feature_group_id, export.last_status, export.last_rows)
    ```

    ```text
    revenue_by_country 503 SUCCEEDED 2
    revenue_by_country_daily 501 SUCCEEDED 4
    ```

`LAST RUN` is the last run's logical time, and `ROWS` the rows it wrote: with a lookback, those of the window.
In the UI, the **Exports** card of the semantic project's overview lists each export with its feature group, which links to the feature group once a run has created it, its schedule and lookback, its status, its last run and rows, its message, and a link to its job.
A saved query's sheet shows its export with its feature group and status.
`hops semantic export list shop --json` prints every field of `SemanticExport`, and the [`list_exports`][semantic-agent-tools-list] tool of the MCP server lists them for an agent.

| Status | Meaning | Fix |
| --- | --- | --- |
| `NEVER_RUN` | No run has reported since the export was defined or its definition last changed. | |
| `RUNNING` | A run is going on. A run whose job ended without reporting reads `FAILED`. | |
| `SUCCEEDED` | The last run wrote the rows; the message says which. | |
| `FAILED` | The saved query or the write failed, and the message holds the error; or a run of an earlier definition wrote the feature group, and the message says so. | Fix the cause and run again. |
| `TRUNCATED` | The saved query returned as many rows as the gateway's row cap, so the run wrote nothing. | Narrow the saved query with a `WHERE` or a coarser grain, or raise the `semantic-gateway` value `maxRows`. |
| `TARGET_EXISTS` | A feature group of the target's name and version exists that no export of the semantic project created, so the run wrote nothing. | See [Target exists][semantic-exports-target-exists]. |
| `OWNER_NOT_DATA_OWNER` | The semantic project has no owner, or its owner is not a Data owner of the project or has a custom project role that removes _Semantic layer: Run exports_, so the export has no job. | [Transfer the semantic project][semantic-builds-owner-transfer] to a Data owner whose role allows _Run exports_, or give the owner such a role. |
| `JOB_ERROR` | Hopsworks could not create or update the job; the message says why, and it tries again every two minutes. | Fix the cause, such as a job of the export's name that the export did not create. |
| `DISABLED` | The definition sets `enabled: false`: the job has no schedule and runs are refused. | |

## Run an export now { #semantic-exports-run }

=== "CLI"

    ```bash
    hops semantic export run shop revenue_by_country_daily --wait
    ```

    ```text
    Export revenue_by_country_daily SUCCEEDED: 4 rows. Replaced the rows from 2026-10-30T00:00:00Z on.
    ```

=== "Python"

    ```python
    import hopsworks


    project = hopsworks.login()
    shop = project.get_semantic_layer_api().get_project("shop")
    execution = shop.run_export("revenue_by_country_daily", wait=True)
    print(execution.state)
    ```

Starting a run with an API key needs the `JOB` scope, unlike the other export calls, which need `FEATURESTORE`.
Without `--wait`, the CLI prints `Started export revenue_by_country_daily (execution #42).` and returns.
In the UI, **Run now** on the **Exports** card starts the run; it shows to Data owners, and is disabled with the reason for an export that cannot run.
Starting a run while another run of the export goes on is refused with `SEMANTIC_LAYER_EXPORT_NOT_RUNNABLE`, naming the execution in progress.

| Error | Code | Status | Meaning |
| --- | --- | --- | --- |
| `SEMANTIC_LAYER_FORBIDDEN` | 600003 | 403 | The caller is not a Data owner of the project. |
| `SEMANTIC_LAYER_EXPORT_NOT_FOUND` | 600020 | 404 | The build that answers queries defines no export of that name. |
| `SEMANTIC_LAYER_EXPORT_NOT_RUNNABLE` | 600021 | 409 | The export is disabled, its owner is not a Data owner, Hopsworks has not created its job yet, or a run is in progress; the message says which. |

A run that wrote nothing fails its job execution: with `--wait`, the CLI exits with `The run of export <export> failed: ...` and points to `hops semantic export list`, and `run_export(..., wait=True)` raises `JobExecutionException`.

## Target exists { #semantic-exports-target-exists }

An export writes only a feature group that an export of its semantic project created, so a feature group of the same name and version that a user, a job or another semantic project created stops it, and its message names the feature group, see [The feature group][semantic-exports-feature-group].

- Delete that feature group when nothing needs it, then run the export again.
- Or change the export's `feature_group` or `version` and compile; the next run creates the new feature group.

## Over REST { #semantic-exports-rest }

The exports are under `/hopsworks-api/api/project/<project id>/semantic/projects/<semantic project id>/`:

| Method | Path | Does |
| --- | --- | --- |
| GET | `exports` | Lists the exports of the build that answers queries, with their state. Data owners and Data scientists; an API key needs the `FEATURESTORE` scope. |
| POST | `exports/<export>/run` | Starts the export's job and answers `{"jobName", "executionId"}`. Data owners; an API key needs the `JOB` scope. |
| PUT | `exports/<export>/status` | The job's report of a run. Accepted only from a running execution of the export's job. |

```json
{
  "items": [
    {
      "name": "revenue_by_country_daily",
      "savedQuery": "revenue_by_country_daily",
      "featureGroup": "revenue_by_country_daily",
      "featureGroupId": 501,
      "version": 1,
      "primaryKey": ["country"],
      "eventTime": "day",
      "schedule": "0 0 2 * * ?",
      "lookback": "7 days",
      "enabled": true,
      "jobName": "semantic-export-7-revenue_by_country_daily",
      "lastStatus": "SUCCEEDED",
      "lastRun": "2026-11-06T02:00:00Z",
      "lastRows": 4,
      "lastMessage": "Replaced the rows from 2026-10-30T00:00:00Z on."
    }
  ],
  "count": 1
}
```

The gateway's `saved-queries` listing carries each saved query's export too, see [List the saved queries][semantic-saved-queries-list].

!!! api "API reference"

    - <code class="doc-symbol doc-symbol-class"></code> [`SemanticProject`][hopsworks_common.semantic_layer.SemanticProject]
        - <code class="doc-symbol doc-symbol-method"></code> [`exports`][hopsworks_common.semantic_layer.SemanticProject.exports]
        - <code class="doc-symbol doc-symbol-method"></code> [`run_export`][hopsworks_common.semantic_layer.SemanticProject.run_export]
    - <code class="doc-symbol doc-symbol-class"></code> [`SemanticExport`][hopsworks_common.semantic_layer.SemanticExport]

    <a class="hops-api-cta" href="../../../../python-api/hopsworks/">Browse the full Python API :material-arrow-right:</a>
