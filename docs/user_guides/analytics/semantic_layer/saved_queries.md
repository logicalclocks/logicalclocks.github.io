---
description: How to define saved queries as MetricFlow SQL files with a config header, list and run them from the CLI, Python, the UI and an agent, read them as tables, show their SQL, and chart them in Superset.
---

# Saved Queries { #semantic-saved-queries }

A saved query is a MetricFlow SQL query its owners agreed on, kept as a `.sql` file in the semantic project and compiled with the build.
Every client runs it by name, and reads it as a table in a statement of its own.
The examples use the `shop` semantic project of [Write definitions][semantic-define-metrics].

## Define a saved query { #semantic-saved-queries-define }

`models/revenue_by_country.sql` is the saved query `revenue_by_country`:

```sql
{{ config(
    metricflow=true,
    label='Revenue by country',
    description='Revenue of each country.',
    meta={'hopsworks': {
        'tags': {'owner': 'finance'},
        'export': {'feature_group': 'revenue_by_country', 'version': 1, 'schedule': '0 0 3 * * ?',
                   'primary_key': ['country']},
    }},
) }}
SELECT customer.country AS country, AGG(revenue) AS revenue
FROM orders
GROUP BY 1
```

- The file's name without `.sql` is the saved query's name, under the [naming rule][semantic-define-names], and unique among the tables of the semantic project.
- The file starts with the `config(...)` header, then holds one MetricFlow SQL query.
- Only a file whose header sets `metricflow=true` is a saved query; other `.sql` files, such as dbt models, are not read.
  A compile sends a `.sql` file only when its first 64 KiB start with a `{{ config(...) }}` header that names `metricflow`, and only those count against the file limits of [Project layout][semantic-define-layout].

| Header argument | Value |
| --- | --- |
| `metricflow` | `true`, which marks the file as a saved query. |
| `label`, `description` | Shown in the UI, the listings and search. |
| `meta.hopsworks.tags` | Tags, tag schema name to value, checked against their schemas as the [tags of a metric][semantic-tags-metrics] are. |
| `meta.hopsworks.export` | The saved query's [export][semantic-exports-define] into a feature group. |

The header is read as literals and never evaluated: keyword arguments whose values are strings, numbers, `true`, `false`, `none`, lists and dicts.
Other arguments, such as dbt's `materialized='table'`, are allowed and not read.
A header that calls a function or names a variable, such as `label=env_var('LABEL')`, is a `SAVED_QUERY` error: ``the `config(...)` header cannot be read: a value is not a constant``.

A compile checks each saved query, under the `SAVED_QUERY` [rule][semantic-validation-rules], at its file:

- the query does not compile: the compiler's message, as for a [query][semantic-query-sql];
- the query is past the statement limits of a query: `the statement is too large: ...`, see [Limits][semantic-query-limits];
- the query reads another saved query: `a saved query cannot read another saved query: revenue_by_country`;
- two output columns have one name: `the query has more than one column named total`;
- the file holds no query after its header;
- a dataset, entity or constellation has the name, under `UNIQUE_NAMES`: `` `orders` is declared as a saved query and as a dataset ``.

Give every output column a name with `AS`, since a column is named after its expression otherwise, and an export and a Superset chart read the columns by name.

## List the saved queries { #semantic-saved-queries-list }

=== "CLI"

    ```bash
    hops semantic saved-queries shop
    ```

    ```text
    NAME                LABEL               COLUMNS          EXPORT
    ------------------  ------------------  ---------------  ---------------------
    revenue_by_country  Revenue by country  country,revenue  revenue_by_country v1
    ```

=== "Python"

    ```python
    import hopsworks


    project = hopsworks.login()
    shop = project.get_semantic_layer_api().get_project("shop")
    for saved in shop.list_saved_queries():
        print(saved["name"], saved["columns"], saved.get("export"))
    ```

    ```text
    revenue_by_country ['country', 'revenue'] {'name': 'revenue_by_country', 'exportAs': 'TABLE', 'featureGroup': 'revenue_by_country', 'version': 1, 'enabled': True, 'primaryKey': ['country'], 'schedule': '0 0 3 * * ?'}
    ```

The gateway lists them at `GET saved-queries`:

```json
{
  "buildId": 12,
  "stale": false,
  "savedQueries": [
    {
      "name": "revenue_by_country",
      "label": "Revenue by country",
      "description": "Revenue of each country.",
      "sql": "SELECT customer.country AS country, AGG(revenue) AS revenue\nFROM orders\nGROUP BY 1",
      "file": "models/revenue_by_country.sql",
      "columns": ["country", "revenue"],
      "definition": "6a6acc3a2614975b3ed6bc19e4e295d06276e2254b1b572c51b4ef9782eb421a",
      "tags": {"owner": "finance"},
      "export": {
        "name": "revenue_by_country",
        "exportAs": "TABLE",
        "featureGroup": "revenue_by_country",
        "version": 1,
        "enabled": true,
        "primaryKey": ["country"],
        "schedule": "0 0 3 * * ?"
      }
    }
  ]
}
```

`definition` is a fingerprint of the compiled SQL and the export's settings: it changes when the saved query, a metric it reads or its export changes, and not with its label or formatting.
In the UI, the **Saved queries** card of the semantic project's overview lists them; clicking one shows its SQL, its columns, its tags and the status of its export.

## Run a saved query { #semantic-saved-queries-run }

=== "CLI"

    ```bash
    hops semantic query shop --saved-query revenue_by_country -o csv
    ```

    ```text
    country,revenue
    SE,78.0
    NO,8.0
    ```

=== "Python"

    ```python
    import hopsworks


    project = hopsworks.login()
    shop = project.get_semantic_layer_api().get_project("shop")
    df = shop.query(saved_query="revenue_by_country")
    ```

Over REST, the `query` body is `{"savedQuery": "revenue_by_country"}`, see [Query over REST][semantic-query-rest].
An unknown saved query is 404 `SEMANTIC_LAYER_NOT_FOUND`.
In the UI, **Run** in the saved query's sheet opens the [query page][semantic-query-ui] on its SQL, where edits do not change its file.

## Read a saved query as a table { #semantic-saved-queries-refine }

A statement reads a saved query as a table, with its output columns:

```sql
SELECT country, revenue
FROM revenue_by_country
WHERE country = 'SE'
```

| country | revenue |
| --- | --- |
| SE | 78.0 |

The saved query's SQL runs as a subquery, so `WHERE` filters its rows after its metrics are computed, and a plain aggregate adds up its rows: `SELECT SUM(revenue) AS total FROM revenue_by_country` returns 86.0.
Its columns are plain columns, so `AGG` does not read them, and a ratio summed over its rows is not the ratio of the sums: read such a metric from its dataset with `AGG` instead.

## Show the SQL { #semantic-saved-queries-sql }

=== "CLI"

    ```bash
    hops semantic sql shop --saved-query revenue_by_country
    ```

=== "Python"

    ```python
    import hopsworks


    project = hopsworks.login()
    shop = project.get_semantic_layer_api().get_project("shop")
    print(shop.sql(saved_query="revenue_by_country"))
    ```

Both print the compiled Trino SQL without running it.
In the UI, **Show SQL** on the query page shows it under **Compiled SQL**.

## Export to a feature group { #semantic-saved-queries-exports }

`meta.hopsworks.export` in the header makes a job write the saved query's rows into a feature group, on a schedule or when a Data owner runs it: `revenue_by_country` above writes the feature group `revenue_by_country`, version 1, keyed by `country`, every day at 03:00.
[Exports][semantic-exports] covers the settings, the runs, who the job runs as, and the statuses.

## From an agent { #semantic-saved-queries-agent }

The Hopsworks MCP server has two READ tools for saved queries, among its [semantic layer tools][semantic-agent-tools-list]:

| Tool | Arguments | Returns |
| --- | --- | --- |
| `list_saved_queries` | `semantic_project` | CSV with the columns name, label, description, columns and sql. |
| `run_saved_query` | `semantic_project`, `name`, then `limit` (optional, 100) | CSV of the rows. |

```json
{"semantic_project": "shop", "name": "revenue_by_country"}
```

```text
country,revenue
SE,78.0
NO,8.0
```

## Dashboards from a saved query { #semantic-saved-queries-dashboards }

A Superset dashboard can show a saved query's rows instead of a table's metrics, see [Dashboards in Superset][semantic-superset-dashboards] for the prerequisites:

=== "CLI"

    ```bash
    hops semantic dashboard shop --saved-query revenue_by_country
    ```

    ```text
    Created dashboard 14 "shop: Revenue by country": https://<hopsworks host>/hopsworks-api/superset/superset/dashboard/14/?projectId=119
    ```

=== "Python"

    ```python
    import hopsworks


    project = hopsworks.login()
    shop = project.get_semantic_layer_api().get_project("shop")
    dashboard = shop.create_dashboard(saved_query="revenue_by_country")
    print(dashboard["url"])
    ```

The dashboard is a table of the saved query's rows, on a dataset of its table on your connection.
The title is `<semantic project>: <saved query label>` unless `--title` or `title=` gives one.
In the UI, **Create dashboard** in the saved query's sheet opens the **Create a Superset dashboard** dialog on the saved query.
Over REST, the dashboard request takes `{"savedQuery": "<name>", "title": "<title>"}`.

| Error | Status | Meaning |
| --- | --- | --- |
| `SEMANTIC_LAYER_NOT_FOUND` | 404 | No saved query of that name in the build that answers queries. |
| `SEMANTIC_LAYER_ILLEGAL_ARGUMENT` | 400 | A table, metrics, group-by columns or a time column given with the saved query. |

The other errors are those of [a dashboard of a table][semantic-superset-errors].

## The Superset table of a saved query { #semantic-saved-queries-superset-table }

Each saved query of a semantic project is a table on your [semantic connection][semantic-superset-connections] in Superset, in the semantic project's schema, named as the saved query, such as `revenue_by_country`, next to its datasets, entities and constellations.
A chart on a dataset of it reads the saved query's columns, and the chart's filters, grouping, order and limit apply to the saved query's rows.
The connection lists the tables of the build that answers queries, so a saved query added or removed by a new build appears or disappears with it.

!!! api "API reference"

    - <code class="doc-symbol doc-symbol-class"></code> [`SemanticProject`][hopsworks_common.semantic_layer.SemanticProject]
        - <code class="doc-symbol doc-symbol-method"></code> [`list_saved_queries`][hopsworks_common.semantic_layer.SemanticProject.list_saved_queries]
        - <code class="doc-symbol doc-symbol-method"></code> [`query`][hopsworks_common.semantic_layer.SemanticProject.query]
        - <code class="doc-symbol doc-symbol-method"></code> [`sql`][hopsworks_common.semantic_layer.SemanticProject.sql]
        - <code class="doc-symbol doc-symbol-method"></code> [`create_dashboard`][hopsworks_common.semantic_layer.SemanticProject.create_dashboard]

    <a class="hops-api-cta" href="../../../../python-api/hopsworks/">Browse the full Python API :material-arrow-right:</a>
