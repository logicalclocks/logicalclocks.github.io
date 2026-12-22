---
description: How to query a Hopsworks semantic project with MetricFlow SQL, AGG and relationship paths, from Python, the hops CLI, the UI and the REST API, how to find its tables and metrics, and the limits and errors of a query.
---

# Query the Semantic Layer { #semantic-query-metrics }

A query is one statement of MetricFlow SQL: SQL over the semantic project's tables, with `AGG(<metric>)` for a metric and `<relationship>.<field>` across a relationship.
The semantic gateway compiles it against the current build to Trino SQL and runs it on Trino as the caller, or answers it from its [result cache][semantic-result-cache], see [Who a query runs as][semantic-overview-identity].
The examples query the `shop` semantic project of [Write definitions][semantic-define-metrics], with id 7, in the project `shop` with id 119.
JDBC, ADBC and ODBC clients and BI tools send the same statements over Arrow Flight SQL, see [Connect Arrow Flight SQL clients][semantic-connect-clients].

## MetricFlow SQL { #semantic-query-sql }

```sql
SELECT customer.country AS country, AGG(revenue) AS revenue
FROM orders
GROUP BY 1
ORDER BY 2 DESC
```

| country | revenue |
| --- | --- |
| SE | 78.0 |
| NO | 8.0 |

- **Tables** are the semantic project's datasets, entities, constellations and saved queries, named `<table>`, `<semantic project>.<table>` such as `shop.orders`, or `semantic_layer.<semantic project>.<table>`.
  A statement reads one semantic project.
- **Columns and scalar calculations** are selected, grouped and filtered by name: `status`, `ordered_day`, `WHERE is_large`.
- **Metrics** are read with `AGG`, aggregated at the grain of the `GROUP BY`, or over all rows without one: `AGG(revenue)`, and `AGG(revenue) FILTER (WHERE status = 'returned')` for some of the rows.
- **Relationships** are followed with a dot: `customer.country`, `customer.region.region`, and `AGG(payments.paid_total)` across a one-to-many relationship.
- **Saved queries** are tables: `SELECT country, revenue FROM revenue_by_country WHERE country = 'SE'`.
- Around these, a statement is SQL in Trino's dialect: functions such as `DATE_TRUNC`, `WHERE`, `HAVING`, `ORDER BY`, `LIMIT`, common table expressions, and window functions, also over `AGG`.

A query of a constellation groups by its roles and reads its metrics:

```sql
SELECT order_id, AGG(revenue) AS revenue, AGG(paid) AS paid, AGG(unpaid) AS unpaid
FROM sales
GROUP BY 1
ORDER BY 1
```

| order_id | revenue | paid | unpaid |
| --- | --- | --- | --- |
| 1 | 12.0 | 12.00 | 0.0 |
| 2 | 30.0 | 30.00 | 0.0 |
| 3 | 8.0 | 8.00 | 0.0 |
| 4 | 21.0 | | 21.0 |
| 5 | 15.0 | | 15.0 |

[MetricFlow's SQL extensions](https://github.com/dbt-labs/metricflow/blob/v2/docs/sql_extensions.md) are the full reference of `AGG`, `PER`, `WITH FILL`, `PARTITION BY EXCLUDING` and relationship traversal, and [Complex metrics][semantic-complex-metrics] shows them in definitions.

The gateway refuses, before anything runs:

- more than one statement, or one that is not a query: `Only one query statement is supported`;
- a table of another catalog, or of another semantic project: `delta.shop_featurestore.salaries_1 is not a table of this semantic project: a statement reads one semantic project, and may name its tables as <semantic project>.<table>`;
- an aggregate other than `AGG` around a metric: `Only AGG can aggregate an aggregate calculation: SUM("orders"."revenue")`;
- `COUNT(*)` or another plain aggregate over a constellation: `Only AGG(metric) can aggregate over a constellation: COUNT(*)`;
- `AGG` over a subquery's column: `AGG must read a metric or an aggregate calculation of the table the query selects from directly, not of a subquery`;
- a field the table does not have: `Column 'profit' could not be resolved. Line: 1, Col: 17`;
- a role that one fact of a constellation does not provide: `Fact "payments" does not provide role "sales"."customer", so its metrics can't be grouped or filtered by "customer".`
- `FOR VERSION AS OF`, `FOR TIMESTAMP AS OF` and `TABLESAMPLE`, since a semantic table is read whole at its current version: `FOR VERSION AS OF is not supported: a semantic table is read at its current version`;
- a `WINDOW` clause: `a WINDOW clause is not supported: write each window in the OVER (...) of the function that reads it`;
- a CTE named like a table that a saved query the statement reads reads: ``the statement names a CTE `orders`, which saved query `revenue_by_country` reads as a table: give the CTE another name``;
- a statement past the statement limits of [Limits][semantic-query-limits]: `the statement is too large: ...`, with the limit.

Read a metric through `AGG`: a metric named alone, as in `SELECT revenue FROM orders`, reads as NULL.
Over Arrow Flight SQL, a plain aggregate around a metric, such as `SUM(revenue)`, means `AGG(revenue)`, for tools that write their own aggregates, see [Statements over Arrow Flight SQL][semantic-connect-statements].
The compiled SQL reads only the feature groups the build is bound to.

## Find tables and metrics { #semantic-query-discover }

=== "CLI"

    ```bash
    hops semantic catalog shop                  # every table and its fields
    hops semantic catalog shop --table orders   # one table
    hops semantic metrics shop                  # every metric, as <table>.<field>
    hops semantic metrics shop --tag owner      # the metrics that carry the tag owner
    hops semantic search shop revenue           # definitions by name, label and description; --type, --limit, --offset
    hops semantic objects shop calculation:orders:revenue metric:sales:unpaid
    hops search --type metric revenue           # metrics of every semantic project of the project
    ```

=== "Python"

    ```python
    import hopsworks


    project = hopsworks.login()
    shop = project.get_semantic_layer_api().get_project("shop")
    for table in shop.catalog()["tables"]:
        print(table["name"], table["type"], [field["name"] for field in table["fields"]])
    for metric in shop.list_metrics():
        print(metric["name"], metric["datatype"], metric["expr"])
    found = shop.search("revenue", limit=3)
    print(shop.get_objects([hit["id"] for hit in found["results"]]))
    ```

```text
TABLE     METRIC                  LABEL    DATATYPE        TAGS
--------  ----------------------  -------  --------------  -----
orders    orders.revenue          Revenue  DOUBLE          owner
orders    orders.order_count      -        BIGINT          -
orders    orders.avg_order_value  -        -               -
orders    orders.running_revenue  -        -               -
payments  payments.paid_total     -        DECIMAL(10, 2)  -
sales     sales.paid              -        DECIMAL(10, 2)  -
sales     sales.revenue           -        DOUBLE          -
sales     sales.unpaid            Unpaid   DECIMAL(10, 2)  -
```

The catalog lists each table with its fields, and each field's `kind` says how a query reads it:

| `kind` | Read as |
| --- | --- |
| `column`, `calculation`, `attribute`, `key`, `role` | Its name, in `SELECT`, `WHERE` and `GROUP BY`. |
| `metric` | `AGG(<name>)`. |
| `relationship`, and a `role` with a `target` | `<name>.<field>`, a field of the `target` table. |

The catalog of `orders`, `GET catalog?table=orders` on the gateway, starts with:

```json
{
  "buildId": 12,
  "stale": false,
  "tables": [
    {
      "name": "orders",
      "type": "dataset",
      "label": "Orders",
      "fields": [
        {"name": "order_id", "kind": "column", "datatype": "BIGINT"},
        {"name": "amount", "kind": "column", "datatype": "DOUBLE"},
        {"name": "revenue", "kind": "metric", "datatype": "DOUBLE", "label": "Revenue", "description": "What customers were charged.", "expr": "SUM(amount)", "tags": {"owner": "finance"}},
        {"name": "avg_order_value", "kind": "metric", "expr": "CAST(AGG(revenue) AS DOUBLE) / NULLIF(AGG(order_count), 0)"},
        {"name": "ordered_day", "kind": "calculation", "datatype": "DATE", "expr": "CAST(ordered_at AS DATE)"},
        {"name": "customer", "kind": "relationship", "target": "customers"}
      ]
    }
  ]
}
```

`datatype` is a Trino type, and is left out where MetricFlow cannot infer it, as for `avg_order_value`.
`list_metrics` reads the `metric` fields of the catalog, each as a dict with `name`, such as `orders.revenue`, `table`, `field`, `label`, `description`, `datatype`, `expr`, `tags` and `group_by`, which is set for a [window metric][semantic-complex-windows].

Search finds definitions and [pages][semantic-define-pages] by name, label and description; `GET search?q=revenue&limit=3` answers:

```json
{
  "buildId": 12,
  "stale": false,
  "results": [
    {"id": "f:public:orders:revenue", "type": "Calculation", "label": "Revenue", "description": "What customers were charged.", "parent": "t:public:orders", "score": 2.0},
    {"id": "f:public:sales:revenue", "type": "Metric", "label": null, "description": null, "parent": "t:public:sales", "score": 1.0},
    {"id": "f:public:orders:running_revenue", "type": "Calculation", "label": null, "description": null, "parent": "t:public:orders", "score": 1.0}
  ],
  "total": 3,
  "next_offset": null
}
```

Object lookups return the definitions behind ids; `GET objects?id=metric:sales:unpaid&id=dataset:returns` answers:

```json
{
  "buildId": 12,
  "stale": false,
  "objects": {
    "metric:sales:unpaid": {
      "id": "f:public:sales:unpaid",
      "type": "Metric",
      "label": "Unpaid",
      "description": null,
      "meta": {},
      "spec": {"constellation": "\"public\".\"sales\"", "name": "\"unpaid\"", "expr": "AGG(revenue) - AGG(paid)", "datatype": null}
    },
    "dataset:returns": null
  }
}
```

An object id is a search result's `id`, or written by kind and name, such as `dataset:orders`, `calculation:orders:revenue` or `metric:sales:unpaid`; an id that names nothing maps to `null`.

## Query from the CLI { #semantic-query-cli }

```bash
hops semantic query shop "SELECT customer.country AS country, AGG(revenue) AS revenue FROM orders GROUP BY 1 ORDER BY 2 DESC"
```

```text
country  revenue
-------  -------
SE       78.0
NO       8.0
```

```bash
hops semantic query shop "SELECT DATE_TRUNC('month', ordered_at) AS month, AGG(revenue) AS revenue, AGG(avg_order_value) AS aov FROM orders GROUP BY 1 ORDER BY 1" -o csv
```

```text
month,revenue,aov
2026-01-01 00:00:00,50.0,16.666666666666668
2026-02-01 00:00:00,36.0,18.0
```

| Option | Meaning |
| --- | --- |
| `--saved-query` | A [saved query][semantic-saved-queries] to run, in place of the statement. |
| `-o`, `--output` | `table` (default), `json` or `csv`. |
| `--no-cache` | Run the query on Trino even when the [result cache][semantic-result-cache] holds it. |

`hops semantic sql shop "<statement>"` prints the compiled Trino SQL without running it:

```bash
hops semantic sql shop "SELECT customer.country AS country, AGG(revenue) AS revenue FROM orders GROUP BY 1"
```

```sql
SELECT
  "orders"."country" AS "country",
  "orders"."revenue" AS "revenue"
FROM (
  SELECT
    "customer"."country" AS "country",
    SUM("orders"."amount") AS "revenue"
  FROM "delta"."shop_featurestore"."orders_1" AS "orders"
  LEFT JOIN "delta"."shop_featurestore"."customers_2" AS "customer"
    ON "customer"."customer_id" = "orders"."customer_id"
  GROUP BY
    "customer"."country"
) AS "orders"
```

## Query from Python { #semantic-query-python }

```python
import hopsworks


project = hopsworks.login()
shop = project.get_semantic_layer_api().get_project("shop")
df = shop.query(
    "SELECT customer.country AS country, AGG(revenue) AS revenue "
    "FROM orders GROUP BY 1 ORDER BY 2 DESC"
)
print(df)
print(shop.sql("SELECT AGG(revenue) FROM orders"))
```

```text
  country  revenue
0      SE     78.0
1      NO      8.0
SELECT
  SUM("orders"."amount") AS "revenue"
FROM "delta"."shop_featurestore"."orders_1" AS "orders"
```

| Argument | Meaning |
| --- | --- |
| `sql` | One MetricFlow SQL statement. |
| `saved_query` | The name of a [saved query][semantic-saved-queries] to run in place of `sql`; give exactly one of them. |
| `cache` | `False` runs the query on Trino even when the [result cache][semantic-result-cache] holds it; `True` by default. |
| `dataframe_type` | `pandas` (default), `polars`, `pyarrow`, or `python` for a list of dicts. |
| `as_member` | A member token, to run the query as the member who sent an app's request; an app binds each request's token with `for_member` instead, see [Query from an app][semantic-apps]. |
| `max_rows` | The most rows the gateway returns, 1 or more, within its row cap; `None`, the default, for the row cap alone. A result cut at `max_rows` logs no warning. A `LIMIT` in the statement also bounds what Trino computes. |

Results come back as an Arrow stream when `pyarrow` is installed, which keeps the column types, and as JSON otherwise.
The client works from outside the cluster with an API key, through the same host as `hopsworks.login()`.
A call the gateway answers with 503 `SEMANTIC_LAYER_BUSY` is sent again, after pauses that grow, for up to 60 seconds before it raises.
The client waits for an answer for the gateway's query time, which the gateway sends in `X-Semantic-Query-Timeout-Seconds`, plus 120 seconds.

### How a query was answered { #semantic-query-execute }

`execute` takes the arguments of `query` and returns the rows together with what the gateway says about the run:

```python
import hopsworks


project = hopsworks.login()
shop = project.get_semantic_layer_api().get_project("shop")
result = shop.execute("SELECT customer.country, AGG(revenue) FROM orders GROUP BY 1")
print(result.sql)
print(result.build_id, result.stale, result.truncated, result.cache)
df = result.rows
```

| Field | Value |
| --- | --- |
| `rows` | What `query` returns, in the `dataframe_type` asked for. |
| `sql` | The compiled statement that ran on Trino. |
| `build_id`, `stale` | The build that answered, and whether the newest compile is invalid, failed or still running. A `PINNED` project that answers from an older build after a valid compile is not `stale`. |
| `truncated` | Whether the [row cap][semantic-query-limits] or `max_rows` cut the result; an Arrow result that exactly fills either counts as cut. |
| `cache` | `hit`, `miss` or `bypass`, see [Result cache][semantic-result-cache-never]. |

## Query in the UI { #semantic-query-ui }

Open **Semantic Layer** in the project sidebar, pick a semantic project, and click **Query**.

- The **Catalog** panel lists the tables and their fields, filtered with **Filter tables and fields**; clicking a field inserts it into the statement, a metric as `AGG(<name>)`.
- The editor takes one MetricFlow SQL statement.
- **Run**, or Ctrl or Cmd and Enter, shows the first 1,000 rows under **Results**, read on Trino as you unless the result cache answers, and says when the result has more.
- **Show SQL** shows the compiled statement under **Compiled SQL** without running it.

The **Metrics** card of the overview lists the metrics of the current build, the **Tables** card the tables with their fields, and the **Saved queries** card the [saved queries][semantic-saved-queries].
**Run** in a saved query's sheet opens the query page on its SQL; edits there do not change its file.

## Query over REST { #semantic-query-rest }

Other clients query the gateway at `https://<hopsworks host>/semantic-layer/v2/projects/<semantic project id>/`, with `Authorization: ApiKey <api key>`, `Bearer <api key>`, or `Bearer <jwt>`:

```bash
curl -X POST -H "Authorization: ApiKey $HOPSWORKS_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"sql": "SELECT customer.country AS country, AGG(revenue) AS revenue FROM orders GROUP BY 1 ORDER BY 2 DESC"}' \
  "https://hopsworks.example.com/semantic-layer/v2/projects/7/query"
```

```json
{
  "buildId": 12,
  "stale": false,
  "columns": [{"name": "country", "type": "varchar"}, {"name": "revenue", "type": "double"}],
  "rows": [["SE", 78.0], ["NO", 8.0]],
  "rowCount": 2,
  "truncated": false,
  "sql": "SELECT\n  \"orders\".\"country\" AS \"country\", ..."
}
```

| Method | Path | Request | Answer |
| --- | --- | --- | --- |
| GET | `catalog` | `table`, optional | The tables and their fields. |
| GET | `saved-queries` | | The [saved queries][semantic-saved-queries-list] of the current build. |
| GET | `search` | `q`, `limit` (1 to 100), `offset`, `type` (repeated) | `results`, `total` and `next_offset`. |
| GET | `objects` | `id`, repeated, 1 to 100 | Each id to its definition, or `null`. |
| POST | `sql` | `{"sql": ...}` or `{"savedQuery": ...}` | `{"sql", "columns", "featureGroupIds"}`: the compiled statement, without running it. |
| POST | `query` | `{"sql": ...}` or `{"savedQuery": ...}`, with `"cache": false` to skip the cache and `"maxRows"` for at most that many rows | The rows: JSON by default, an Arrow IPC stream with `Accept: application/vnd.apache.arrow.stream`, or CSV with `Accept: text/csv` or `?format=csv`. |
| GET | `query` | `sql` or `savedQuery`, `cache`, `format` | The same, for clients that send only a URL and headers, such as Excel's From Web, see [Excel and ODBC][semantic-excel-web]. |

`"pinVersions": true` in a `query` body reads each feature group at one version, the latest when the query starts, so a commit during the query does not mix two versions into the rows; [exports][semantic-exports-refresh] read this way.
Its answer carries `X-Semantic-Pinned`: `true`, with the version each feature group was read at in `X-Semantic-Source-Versions`, or `false` when the query ran unpinned.
A query runs unpinned when a feature group it reads is not a Delta one, when a feature group's log could not be read, or when Trino refused the pinned read.
`"maxRows"` in a `query` body, a whole number of 1 or more, returns at most that many rows, within the row cap of [Limits][semantic-query-limits], and marks the answer `truncated` when the result has more; without it the row cap alone applies.
Any other field of a `query` or `sql` body, and any other parameter of `GET query`, is refused with 400.
Every JSON answer carries the `buildId` that answered and whether it is `stale`; an Arrow or CSV answer carries them in the `X-Semantic-Build` and `X-Semantic-Stale` headers.
A CSV result is a header row of the column names and a line per row, with timestamps as `yyyy-MM-dd HH:mm:ss` and an empty field for null.
An Arrow result carries the compiled SQL in its schema metadata, under the key `hopsworks.semantic.sql`.

| Header | On | Value |
| --- | --- | --- |
| `X-Semantic-Max-Rows` | Arrow `query` | The row cap of an Arrow result, or `maxRows` when lower. |
| `X-Semantic-Truncated` | `query` | `true` when the row cap or `maxRows` cut the result. An Arrow result carries it only when the cut is known before the first rows are sent, so treat one with `X-Semantic-Max-Rows` rows as cut. |
| `X-Semantic-Feature-Groups` | `query`, `sql` | The ids of the feature groups the compiled SQL reads, comma-separated. |
| `X-Semantic-Cache` | `query` | `hit`, `miss` or `bypass`, see [Result cache][semantic-result-cache-never]. |
| `X-Semantic-Definition` | `query` | The definition fingerprint of the saved query the request names. |
| `X-Semantic-Source-Versions` | `query` | With `pinVersions`, the Delta version each feature group was read at, by its id, such as `{"11":42,"13":7}`. |
| `X-Semantic-Query-Timeout-Seconds` | Every answer | The seconds a query may run on Trino, the gateway's `queryTimeoutSeconds`, to size a client's own timeout with. |
| `X-Semantic-Session-Seconds` | Every answer | The seconds a replica keeps a caller's session, the gateway's `sessionCacheSeconds`: a newly current build answers a caller within it. |

## Limits { #semantic-query-limits }

| Limit | Default | When it is reached |
| --- | --- | --- |
| Rows of an Arrow result | 1,000,000 | The result stops there; the Python client logs a warning when a result fills the cap. |
| Rows of a JSON or CSV result | 100,000 | The result stops there and sets `truncated`. |
| Size of a JSON or CSV result | 16 MiB, counted as JSON text | 413 `SEMANTIC_LAYER_INVALID_QUERY`; ask for the result as Arrow. |
| Query time | 300 seconds | 504 `SEMANTIC_LAYER_TIMEOUT`. |
| Queries running at once, per gateway replica | 16 | A query waits up to 30 seconds for a slot, then gets 503 `SEMANTIC_LAYER_BUSY`. |
| Compiles running at once, per gateway replica | 8 compiles, and 2 builds or loads of a build, in each of 2 compiler processes | A request waits up to 5 seconds for the compiler process of its build, then gets 503 `SEMANTIC_LAYER_BUSY`. |
| Requests of one member to the compiler at once, per gateway replica | 4 | A further one waits up to 5 seconds for one of them to end, then gets 503 `SEMANTIC_LAYER_BUSY`. A statement the replica compiled before on the same build is answered from its compile cache, and does not count. |
| Request body | 1 MiB | The request is refused. |
| Statement text | 262,144 characters, brackets nested 128 deep | 400 `SEMANTIC_LAYER_INVALID_QUERY`, with the limit. |
| Statement as parsed, with the saved queries it reads | 5,000 expressions; 256 levels of nesting, each operator of a chain such as `a OR b OR c` counting as a level; 32 tables and subqueries, each table, CTE reference and subquery counting once | 400 `SEMANTIC_LAYER_INVALID_QUERY`: `the statement is too large: ...`, with the limit. Write a long chain of `OR` as `IN (...)`. |
| Compiled SQL | 1,000,000 characters, Trino's own limit | 400 `SEMANTIC_LAYER_INVALID_QUERY`: `the statement is too large: it compiles to more than 1000000 characters of SQL`. |
| Compile time | 15 seconds | 400 `SEMANTIC_LAYER_INVALID_QUERY`: `the statement is too large: it takes more than 15 seconds to compile`. |

The `semantic-gateway` Helm values `maxRows`, `maxJsonRows`, `maxJsonBytes`, `queryTimeoutSeconds`, `queryConcurrency`, `compiler.threads`, `compiler.heavyThreads`, `compiler.processes`, `compiler.maxPerCaller` and `compiler.admissionWaitSeconds` change the first seven limits, see [Semantic gateway values][semantic-admin-gateway-values]; the statement limits are fixed.
The statement limits hold for every statement the gateway compiles, over REST and Arrow Flight SQL, and for the saved queries and calculations of a build, see [Validation rules][semantic-validation-rules].
Add a `LIMIT`, a `WHERE` or fewer `GROUP BY` columns to stay under the row caps.
The limits of Arrow Flight SQL are in [Connect Arrow Flight SQL clients][semantic-connect-limits].

## Errors { #semantic-query-errors }

| Error | Status | Meaning | Fix |
| --- | --- | --- | --- |
| `SEMANTIC_LAYER_NO_VALID_BUILD` | 409 | No build has compiled valid yet, or an earlier Hopsworks made the current build and the message says to compile the semantic project again. | `hops semantic compile <name> --wait`, and fix the issues. |
| `SEMANTIC_LAYER_INVALID_QUERY` | 400 | The gateway refused the statement, with the reason, see [MetricFlow SQL][semantic-query-sql]. | `hops semantic catalog <name>` lists what a statement can name. |
| `SEMANTIC_LAYER_EXECUTION_FAILED` | 502 | Trino refused or failed the compiled SQL; its message follows. | `hops semantic sql` shows the SQL. |
| `SEMANTIC_LAYER_FORBIDDEN` | 403 | Not a member of the project, a member whose role does not allow _SQL queries: Run SQL_, such as an Observer, or an API key without the `FEATURESTORE` and `TRINO` scopes. | Add the member, give a role that runs SQL, or add the scopes. |
| `SEMANTIC_LAYER_NOT_FOUND` | 404 | No semantic project with that id, or no saved query of that name. | `hops semantic list`, `hops semantic saved-queries <name>`. |
| `SEMANTIC_LAYER_UNAUTHENTICATED` | 401 | No `Authorization` header, a malformed one, or a credential Hopsworks refuses. | Send the API key as `ApiKey <api key>` or `Bearer <api key>`. |
| `SEMANTIC_LAYER_TIMEOUT` | 504 | The query ran longer than the query time of [Limits][semantic-query-limits], or the compiler did not answer in time. | Add a `LIMIT` or a `WHERE`. |
| `SEMANTIC_LAYER_BUSY` | 503 | Every query slot of the gateway replica stayed taken for 30 seconds, its Arrow buffers are full, its compiler had no room for the request within 5 seconds, the member's own requests to the compiler stayed at 4 for 5 seconds, or every thread of the replica's HTTP server was taken. | Run the query again; the Python client does so for up to 60 seconds. |
| `SEMANTIC_LAYER_UNAVAILABLE` | 503, 502 | The compiler process that holds the build is starting or restarting, or the gateway could not reach Hopsworks, 503; Hopsworks answered with an error, 502. | Run the query again shortly. |
| `SEMANTIC_LAYER_INTERNAL` | 500, 502 | The gateway failed, 500; its compiler gave an answer the gateway could not read, 502. | The gateway's log has the cause. |

In Python, each is a `SemanticLayerException` with the code in `error_code`.
The paths of `/semantic-layer/v1/`, which answered metric and group-by requests before Hopsworks 5.3.2, answer 404.
A replica keeps a caller's session for 60 seconds by default, as `X-Semantic-Session-Seconds` says, so while Hopsworks restarts, as during an upgrade, queries keep running until the sessions they need are older than that, and then answer `SEMANTIC_LAYER_UNAVAILABLE` until Hopsworks is back.

!!! api "API reference"

    - <code class="doc-symbol doc-symbol-class"></code> [`SemanticProject`][hopsworks_common.semantic_layer.SemanticProject]
        - <code class="doc-symbol doc-symbol-method"></code> [`query`][hopsworks_common.semantic_layer.SemanticProject.query]
        - <code class="doc-symbol doc-symbol-method"></code> [`execute`][hopsworks_common.semantic_layer.SemanticProject.execute]
        - <code class="doc-symbol doc-symbol-method"></code> [`sql`][hopsworks_common.semantic_layer.SemanticProject.sql]
        - <code class="doc-symbol doc-symbol-method"></code> [`catalog`][hopsworks_common.semantic_layer.SemanticProject.catalog]
        - <code class="doc-symbol doc-symbol-method"></code> [`list_metrics`][hopsworks_common.semantic_layer.SemanticProject.list_metrics]
        - <code class="doc-symbol doc-symbol-method"></code> [`list_saved_queries`][hopsworks_common.semantic_layer.SemanticProject.list_saved_queries]
        - <code class="doc-symbol doc-symbol-method"></code> [`search`][hopsworks_common.semantic_layer.SemanticProject.search]
        - <code class="doc-symbol doc-symbol-method"></code> [`get_objects`][hopsworks_common.semantic_layer.SemanticProject.get_objects]
        - <code class="doc-symbol doc-symbol-method"></code> [`serving`][hopsworks_common.semantic_layer.SemanticProject.serving]
    - <code class="doc-symbol doc-symbol-class"></code> [`SemanticQueryResult`][hopsworks_common.semantic_layer.SemanticQueryResult]
    - <code class="doc-symbol doc-symbol-docs"></code> [MetricFlow SQL extensions](https://github.com/dbt-labs/metricflow/blob/v2/docs/sql_extensions.md)

    <a class="hops-api-cta" href="../../../../python-api/hopsworks/">Browse the full Python API :material-arrow-right:</a>
