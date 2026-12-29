---
description: The query history of a semantic project, what each record holds, who reads which records, how to read them from the CLI, Python, the UI and REST, and how long they are kept.
---

# Query History { #semantic-query-history }

The semantic gateway records each query it runs, over every API, and Hopsworks keeps the records with the semantic project.
The history is best effort: it is for seeing what ran, how long it took and why it failed, and is not an audit log.
The examples use the `shop` semantic project of [Write definitions][semantic-define-metrics], with id 7, in the project with id 119.

## What is recorded { #semantic-query-history-recorded }

One record per execution attempt of a query that runs, or would run, on Trino:

| Surface | Recorded |
| --- | --- |
| `REST` | `query`: the Python client, the `hops` CLI, the query page in the UI, apps, the agent tools and [export][semantic-exports] runs. |
| `FLIGHT` | Statements that run over [Arrow Flight SQL][semantic-connect-clients]: JDBC, ADBC and ODBC clients, BI tools and Superset charts. |

- Queries that fail to compile, fail on Trino, or are cancelled are recorded too, with their error.
- The catalog, saved query listings, search, object lookups, requests for the compiled SQL, and statements prepared without running are not recorded.
- A query answered from the [result cache][semantic-result-cache] is recorded, with the cache outcome `hit`.
- A record holds no credential and no header.

| Field | Value |
| --- | --- |
| `executionId` | The gateway's id of the execution, a UUID. |
| `user` | The user name of the caller. |
| `surface` | `REST` or `FLIGHT`. |
| `buildId` | The build that compiled the query. |
| `status` | `SUCCEEDED`, `FAILED` or `CANCELLED`. |
| `error` | The error of a failed or cancelled query. |
| `rows` | The rows returned. |
| `startedAt`, `finishedAt`, `durationMs` | When the query started and ended, in UTC, and how long it took. |
| `cache` | `hit`, `miss` or `bypass`, as the `X-Semantic-Cache` header of [Result cache][semantic-result-cache-never]. |
| `trinoQueryId` | The id of the query on Trino. |
| `request` | What was asked, as JSON: `{"sql": "<statement>"}`, or `{"savedQuery": "<name>"}`. |
| `sql` | The compiled SQL that ran. |

The gateway sends its records to Hopsworks in batches, every 5 seconds or every 200 records.
A query a member runs through an [app with semantic access][semantic-apps] is recorded for that member also when it ends after the member's five-minute token expired: the gateway records it up to 20 minutes after the token expired by default, the cluster variable `semantic_layer_history_grace_seconds`.
A record can be lost: when the gateway's queue is full, when a batch keeps failing after retries, when the caller's credential expires before the batch is sent, past that time for an app's member token, or when a gateway replica stops abruptly.
The gateway's metrics port counts sent records in `semantic_query_records_sent_total`, and lost ones in `semantic_query_records_dropped_total` by reason: `full`, `oversized`, `credential`, `failed` and `rejected`.

## Who reads which records { #semantic-query-history-access }

| Role in the project | Reads |
| --- | --- |
| Data Owner | Every member's records, and one member's with the `user` filter. |
| Data Scientist, Observer | Their own records; the `user` filter is ignored. |

## Read the history { #semantic-query-history-read }

=== "CLI"

    ```bash
    hops semantic history shop --limit 3
    ```

    ```text
    STARTED                           USER      SURFACE  STATUS     MS   ROWS  CACHE   QUERY                                                         ERROR
    --------------------------------  --------  -------  ---------  ---  ----  ------  ------------------------------------------------------------  -------------------------------------------------------
    2026-11-08T10:02:11.404000+00:00  meb10000  FLIGHT   SUCCEEDED  412  2     miss    SELECT customer.country, SUM(revenue) FROM orders GROUP BY 1  -
    2026-11-08T10:01:57.120000+00:00  meb10000  REST     SUCCEEDED  9    2     hit     saved query revenue_by_country                                -
    2026-11-08T10:01:30.018000+00:00  meb10000  REST     FAILED     35   -     bypass  SELECT AGG(profit) FROM orders                                Column 'profit' could not be resolved. Line: 1, Col: 17
    ```

=== "Python"

    ```python
    import hopsworks


    project = hopsworks.login()
    shop = project.get_semantic_layer_api().get_project("shop")
    df = shop.query_history(limit=100, status="FAILED")
    print(df[["started_at", "user", "surface", "duration_ms", "error"]])
    ```

| CLI option | Python argument | Meaning |
| --- | --- | --- |
| `--limit` | `limit` | The most records, newest first: 50 in the CLI, 100 in Python. |
| `--status` | `status` | `SUCCEEDED`, `FAILED` or `CANCELLED`; repeat the option, or pass a list, for several. |
| `--user` | `user` | A member's user name; Data Owners only. |

`hops semantic history shop --json` prints every field, and the [`list_query_history`][semantic-agent-tools-list] tool of the MCP server lists the records for an agent, as CSV, 20 by default.
`query_history` returns a pandas DataFrame with one row per record, the fields in snake case, `started_at` and `finished_at` as UTC timestamps.

In the UI, the **Query history** card of the semantic project's overview lists the records, newest first, with **Started**, **User** for Data Owners, **Query**, **Surface**, **Status**, **Duration**, **Rows** and **Cache**.
**Succeeded**, **Failed** and **Cancelled** filter it, and **Newer** and **Older** page through it.

### Over REST { #semantic-query-history-rest }

```bash
curl -H "Authorization: ApiKey $HOPSWORKS_API_KEY" \
  "https://hopsworks.example.com/hopsworks-api/api/project/119/semantic/projects/7/queries?limit=1&status=FAILED,CANCELLED"
```

```json
{
  "items": [
    {
      "executionId": "3f8c2a52-6a1e-4c2f-9d7b-0c5e2b1d9a41",
      "user": "meb10000",
      "surface": "REST",
      "buildId": 34,
      "status": "FAILED",
      "error": "Column 'profit' could not be resolved. Line: 1, Col: 17",
      "rows": null,
      "startedAt": "2026-11-08T10:01:30.018Z",
      "finishedAt": "2026-11-08T10:01:30.053Z",
      "durationMs": 35,
      "cache": "bypass",
      "trinoQueryId": null,
      "request": {"sql": "SELECT AGG(profit) FROM orders"},
      "sql": null
    }
  ],
  "nextCursor": "MTc5NDEyNjQ5MDAxODoxMjM0"
}
```

| Parameter | Meaning |
| --- | --- |
| `limit` | 1 to 1000 records, 50 by default. |
| `cursor` | The `nextCursor` of the previous page; `nextCursor` is null on the last page. |
| `status` | `SUCCEEDED`, `FAILED` or `CANCELLED`, comma-separated. |
| `surface` | `REST` or `FLIGHT`. |
| `user` | A member's user name; Data Owners only. |
| `from`, `to` | ISO-8601 instants on the start time; `from` is inclusive. |

Records come newest first.
Data Owners, Data Scientists and Observers read the endpoint; an API key needs the `FEATURESTORE` scope.
An invalid filter or cursor answers 400 `SEMANTIC_LAYER_ILLEGAL_ARGUMENT`.

## Retention { #semantic-query-history-retention }

Hopsworks keeps each record for 30 days after its query started.
The 30 days are a time to live in the definition of the table, `hopsworks.semantic_query`: RonDB stops returning a record when its time is up, and purges it.
An administrator changes the time to live in RonDB, see [Query history storage][semantic-admin-history-storage].

An hourly job on Hopsworks removes the details of older records, under two cluster settings that an administrator sets in the Helm values, see [Cluster variables][semantic-admin-variables]:

| Variable | Default | Effect |
| --- | --- | --- |
| `semantic_query_strip_details_after_days` | `7` | Records that started earlier lose `request`, `sql` and `error`; who ran the query, its status, rows and duration stay until the record expires. |
| `semantic_query_cleaner_batch_size` | `1000` | Records the job strips per statement. |

Deleting a semantic project, its project, or a user deletes their records.
Hopsworks keeps the records in RonDB's disk tablespace, see [Query history storage][semantic-admin-history-storage].

!!! api "API reference"

    - <code class="doc-symbol doc-symbol-class"></code> [`SemanticProject`][hopsworks_common.semantic_layer.SemanticProject]
        - <code class="doc-symbol doc-symbol-method"></code> [`query_history`][hopsworks_common.semantic_layer.SemanticProject.query_history]

    <a class="hops-api-cta" href="../../../../python-api/hopsworks/">Browse the full Python API :material-arrow-right:</a>
