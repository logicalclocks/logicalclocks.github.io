---
description: How to build Superset dashboards from the metrics of a semantic project's tables, open a metric in Explore, chart the tables of your semantic connection, and who can see what.
---

# Dashboards in Superset { #semantic-superset-dashboards }

Superset reads semantic projects over Arrow Flight SQL, through one database connection of your own per Hopsworks project: the connection shows each semantic project of the project as a schema, whose tables are its datasets, entities, constellations and saved queries, see [The tables][semantic-connect-tables].
A chart on a dataset of those tables reads metrics through an aggregate, which the semantic layer answers as a query.
Hopsworks keeps the connections in step with the project, builds a dashboard from a table's metrics, and opens a metric in Superset's Explore view.
The examples use the `shop` semantic project from [Write definitions][semantic-define-metrics].

## Prerequisites { #semantic-superset-prerequisites }

- The Hopsworks Superset image, which ships the driver of the connections.
- The semantic layer and Superset enabled on the cluster, and the `superset_semantic_enabled` cluster setting on, which it is by default, see [For administrators][semantic-superset-admin].
- The Superset service in the project.
- A semantic project with a valid build, see [Compile and builds][semantic-compile-builds].
- The Data owner or Data scientist role in the project.
  An API key needs the `FEATURESTORE` scope to create a dashboard or an Explore link.

## What a dashboard holds { #semantic-superset-layout }

A dashboard reads a dataset of one table, a dataset or a constellation, in the semantic project's schema on your connection, and holds:

- over a time column, a big number with a trendline of the first metric, and a line chart of each metric, at the column's grain; without one, a big number of each metric's total;
- a table of every metric broken down by the group-by columns, sorted by the first metric, descending;
- a multi-select filter on each group-by column, at most three, applied to every chart.

| Choice | Value |
| --- | --- |
| Table | A dataset or constellation of the semantic project's current build. |
| Metrics | One to eight metrics of the table, by their field names, such as `revenue`. A [window metric][semantic-complex-windows] that orders by a column, such as `running_revenue`, is refused: select it in a saved query, and build the dashboard of that. |
| Group by | Columns and scalar calculations of the table, such as `status`, and fields across its relationships, such as `customer.country` or `customer.region.region`. Without them, the table breaks down by its first text column, and the filters cover its first three. |
| Time column | A date or timestamp column of the table; its first one when none is given. |
| Title | The one given, or `<semantic project>: <metric labels>`, such as `shop: Revenue, order_count`. |

A field across a relationship is no column of the table in Superset, so Hopsworks adds it to the dataset as a calculated column, named after its path, such as `customer country`.
The time column is the table's own.

Creating a dashboard with the title of one you created before rebuilds that dashboard in place: it keeps its id and URL, and its charts are replaced.
Every chart that was on it is taken off, and deleted when it is on no other dashboard, so a chart you added to a generated dashboard by hand goes with the rebuild unless another dashboard holds it too.
The same title from another member creates that member's own dashboard.
A dashboard of a saved query is a table of its rows, see [Dashboards from a saved query][semantic-saved-queries-dashboards].

## Create a dashboard { #semantic-superset-create }

### In the UI { #semantic-superset-create-ui }

Open **Semantic Layer** in the project sidebar and pick a semantic project.
On the **Metrics** card of its overview, tick the metrics of one table and click **Create dashboard**, or click a metric and then **Create dashboard** in its sheet.
The **Create a Superset dashboard** dialog takes:

- **Table**, a dataset or constellation;
- **Metrics**, at most 8, of that table;
- **Break down by**, one column of the table, optional; Python, the CLI, REST and the agent tools take several, and fields across relationships;
- **Time column**, a date or timestamp column of the table, optional;
- **Title**, optional.

**Create** builds the dashboard and opens it in a new tab, and the notification that follows links it.
The buttons show when the semantic layer, Trino and Superset are enabled, `superset_semantic_enabled` is on, and the project has the Superset service.

### From the CLI { #semantic-superset-create-cli }

```bash
hops semantic dashboard shop --table orders --metric revenue,order_count \
  --group-by customer.country,status --time-column ordered_at --title "Shop overview"
```

```text
Created dashboard 12 "Shop overview": https://<hopsworks host>/hopsworks-api/superset/superset/dashboard/12/?projectId=119
```

| Option | Meaning |
| --- | --- |
| `--table` | The dataset or constellation; required unless `--saved-query` is given. |
| `--metric` | Metrics of the table, one to eight, comma-separated or repeated. |
| `--group-by` | Columns of the table, and fields across its relationships, for the breakdown and the filters, comma-separated or repeated. |
| `--time-column` | The date or timestamp column the line charts run over. |
| `--saved-query` | A [saved query][semantic-saved-queries-dashboards] to chart, in place of the table and its metrics. |
| `--title` | The dashboard title. |
| `--json` | Print the id, title and URL as JSON. |

A refused request prints one line with the HTTP status, the error code and the reason, and exits 1, see [Errors][semantic-superset-errors].

### From Python { #semantic-superset-create-python }

```python
import hopsworks


project = hopsworks.login()
shop = project.get_semantic_layer_api().get_project("shop")
dashboard = shop.create_dashboard(
    "orders",
    ["revenue", "order_count"],
    group_by=["customer.country", "status"],
    time_column="ordered_at",
    title="Shop overview",
)
print(dashboard["id"], dashboard["url"])
```

```text
12 https://<hopsworks host>/hopsworks-api/superset/superset/dashboard/12/?projectId=119
```

`create_dashboard` returns a dict with the dashboard's Superset `id`, its `title`, and the `url` that opens it through Hopsworks.
A refusal raises `SemanticLayerException`.
The client works from outside the cluster with an API key, since Hopsworks builds the dashboard.
Over REST, the request body is `{"table", "metrics", "groupBy", "timeColumn", "title"}`, or `{"savedQuery", "title"}`.

### From an agent { #semantic-superset-create-agent }

The Hopsworks MCP server has the tool `create_dashboard_from_metrics`, tagged WRITE, among its [semantic layer tools][semantic-agent-tools-list]:

```json
{"semantic_project": "shop", "table": "orders", "metrics": ["revenue", "order_count"], "group_by": ["customer.country", "status"], "time_column": "ordered_at", "title": "Shop overview"}
```

```json
{"id": 12, "title": "Shop overview", "url": "https://<hopsworks host>/hopsworks-api/superset/superset/dashboard/12/?projectId=119"}
```

The dashboard belongs to the user the server is logged in as.
Coding agents that run the `hops` CLI build dashboards with `hops semantic dashboard`, as the `hops-semantic` and `hops-superset` skills describe.

## Open a metric in Explore { #semantic-superset-explore }

In a metric's sheet, **Open in Superset** opens Superset's Explore view in a new tab, on the dataset of the metric's table on your connection.
Nothing is saved in Superset until you save the chart there.

```python
import hopsworks


project = hopsworks.login()
shop = project.get_semantic_layer_api().get_project("shop")
print(shop.explore_url("orders.revenue"))
```

The URL has the form `https://<hopsworks host>/hopsworks-api/superset/explore/?form_data=<chart>&projectId=<project id>`, where `<chart>` is the URL-encoded chart definition.
An Explore link fails for the same reasons as a dashboard, see [Errors][semantic-superset-errors].

## Your semantic connection { #semantic-superset-connections }

Each Data owner and Data scientist of a project with at least one semantic project has one Superset database connection to the semantic layer for the project:

| Property | Value |
| --- | --- |
| Name | `Semantic__<superset user>`, where the Superset user is `<project>__<username>_superset`, such as `Semantic__shop__meb10000_superset`. |
| Schemas | One per semantic project of the project, named as the semantic project, such as `shop`. |
| Tables | In each schema, the semantic project's datasets, entities, constellations and saved queries, see [The tables][semantic-connect-tables]. |
| SQL Lab | The connection is listed in SQL Lab. |

**Settings** > **Database connections** lists your connection, next to your Trino connection.
Creating or deleting a semantic project changes the schemas of the connection, not the connection.

## Build charts on the tables { #semantic-superset-charts }

Create a dataset on your connection, with the semantic project's name as the schema and a table such as `orders` or `revenue_by_country`, see [Creating Datasets][creating-datasets].
A dashboard creates the dataset of the table it charts and reuses it afterwards.
When your connection already has a dataset of that table that Hopsworks did not create, the dashboard is refused with `SEMANTIC_LAYER_DATASET_CONFLICT`: delete yours first.
Create a chart on the dataset as on any other, see [Creating Charts][creating-charts].

A chart on the dataset:

- reads a metric through an aggregate, such as `AGG("revenue")`, computed by its definition at the chart's group-bys; `SUM(revenue)` means the same, see [Statements over Arrow Flight SQL][semantic-connect-statements];
- groups and filters by the table's columns and scalar calculations, such as `status`, and by a field across a relationship through a calculated column of the dataset, with an expression such as `"customer"."country"`;
- puts time on a date or timestamp column, such as `ordered_at`, at the grain of the chart's time grain control.

On a dataset that Hopsworks created, each metric of the table is a saved metric of the dataset, named after it, with the expression `AGG("<metric>")`, and the date and timestamp columns are marked as temporal.
On a dataset you create yourself, add each metric as a metric with the SQL expression `AGG("<metric>")`.

Superset sends each chart as one statement over the table, which the semantic layer runs as a query at the chart's own group-bys and grain.
A ratio or a count of distinct customers is right at every grain, since the semantic layer computes the metric for the grain asked for and never adds up the rows of a finer one.

A [saved query's table][semantic-saved-queries-superset-table] has the saved query's columns, and its rows are the saved query's.

SQL Lab runs MetricFlow SQL on the connection, with each table named with its schema, such as `SELECT customer.country, AGG(revenue) FROM shop.orders GROUP BY 1`.

Superset parses a SQL Lab statement, and the custom SQL of a chart's columns and metrics, in Trino's SQL dialect before it sends it.
`AGG(...)`, relationship paths such as `customer.country`, and Trino's functions pass.
Superset's parser refuses `PER`, `WITH FILL` and `PARTITION BY EXCLUDING`, which Trino's dialect does not have: put them in a calculation of the definitions, see [Complex metrics][semantic-complex-metrics], or in a [saved query][semantic-saved-queries-define], and chart or select that.

## Who can see what { #semantic-superset-access }

Hopsworks keeps these per member and project:

| Object | Name | What it does |
| --- | --- | --- |
| Database connection | `Semantic__<superset user>` | One per Data owner and Data scientist of a project with a semantic project. The member's own Superset role, `HW_role_<superset user>`, has access to it, as to the member's Trino connection. |
| API key | `superset-semantic-<project>` | An API key of the member, with the `FEATURESTORE` and `TRINO` scopes, kept as the member's secret `superset_semantic_<project>`. The member's semantic connection sends its queries with it, and Superset stores it encrypted. |

Feature store restricted members keep their Superset account and Trino connection, and have no semantic connection.
Observers have a Superset account with no connections, so no semantic connection either.

Hopsworks brings the connections in line with the project when a member is added, removed or changes role, when the project's first semantic project is created or its last one deleted, and every ten minutes.
Creating a dashboard or an Explore link creates the caller's connection first when it is missing.

| Event | Effect |
| --- | --- |
| The project's first semantic project is created | A connection for each Data owner and Data scientist. |
| Another semantic project is created or deleted | Its schema appears or goes; the connections stay as they are. |
| The project's last semantic project is deleted | The connections, and each member's key and secret, are deleted. |
| A member is removed, or gets a role other than Data owner or Data scientist | The member's key and secret are deleted, and so is their connection, except one that holds datasets, which Superset keeps with the revoked key. The Superset account of a removed member is deleted, or deactivated when it created datasets, charts or dashboards, which Superset keeps. |
| A member's key is deleted, or loses a scope | Hopsworks creates a new key and writes it into the member's connection. |
| The project is deleted | The connections, keys and secrets are deleted. |

A chart runs with the access of the member whose connection its dataset is on, not of the member who views it.
Charts you build on your connection run on Trino as you, as queries from Python, the CLI, the query page and the agent tools do, see [Who a query runs as][semantic-overview-identity].

A dashboard belongs to the member who created it: Hopsworks builds it through that member's own Superset account, on datasets of that member's connection, so Superset makes them the editor of the dashboard and of its charts.
A dashboard shared in the project, with another project or made public shows its author's view of the data to every viewer, as a shared dashboard on a Trino connection does, see [Sharing Dashboards][sharing-dashboards].

## Limits { #semantic-superset-limits }

| Limit | Why |
| --- | --- |
| A chart reads one table: no joins and no subqueries. | The connection's driver offers neither; read a field of a related table across its relationship, through a calculated column. |
| A metric is read through an aggregate. | A metric column without one is NULL, see [Statements over Arrow Flight SQL][semantic-connect-statements]. |
| A chart of a window metric, such as a running total, groups by the column the window orders by. | The window is computed at that grain, see [Windows over a metric][semantic-complex-windows]. |
| A dashboard holds at most 8 metrics. | A request with more is refused; build a second dashboard for the others. |
| The rows and the query time of a chart follow the [query limits][semantic-query-limits]. | Each chart is a query on the gateway. |

## Errors { #semantic-superset-errors }

| Error | Code | Status | Meaning |
| --- | --- | --- | --- |
| `SEMANTIC_LAYER_ILLEGAL_ARGUMENT` | 600004 | 400 | No metric or more than eight, a blank name, a title longer than 500 characters, or a table, metrics, group-by fields or a time column given with a saved query. |
| `SEMANTIC_LAYER_INVALID_QUERY` | 600012 | 400 | A metric the table does not have, a group-by that is no column of the table or of one it has a relationship to, or a time column that is not a date or timestamp of the table. |
| `SEMANTIC_LAYER_NOT_FOUND` | 600001 | 404 | No semantic project with that id, or no table or saved query of that name. |
| `SEMANTIC_LAYER_FORBIDDEN` | 600003 | 403 | The caller's role has no semantic connection: only Data owners and Data scientists have one. |
| `SEMANTIC_LAYER_NO_VALID_BUILD` | 600013 | 409 | The semantic project has no valid build; compile it and fix its errors. |
| `SEMANTIC_LAYER_DASHBOARDS_DISABLED` | 600014 | 503 | `superset_semantic_enabled` is off, Superset is not enabled, or the project has no Superset service. |
| `SEMANTIC_LAYER_DATASET_CONFLICT` | 600017 | 409 | Your connection has a dataset of the table that Hopsworks did not create for it; delete it in Superset, then create the dashboard again. |
| `SEMANTIC_LAYER_GATEWAY_ERROR` | 600010 | 502 | The semantic gateway could not be reached, or failed to answer the catalog. |
| `SEMANTIC_LAYER_SUPERSET_ERROR` | 600015 | 503 | Superset refused a request or did not answer. |

In Python, each is a `SemanticLayerException` with the numeric code in `error_code`.

## For administrators { #semantic-superset-admin }

The `superset_semantic_enabled` cluster setting, `true` by default, turns on the members' semantic connections in Superset, the dashboard and Explore requests, and the buttons in the UI.
It takes effect only while the semantic layer and Superset are enabled.
Set to `false`, or with the semantic layer or Superset turned off, Hopsworks refuses dashboard and Explore requests with 503, and within ten minutes deletes every member's semantic key and secret and the semantic connections.
A connection that holds datasets stays, with its key revoked, so its charts fail; the datasets, charts and dashboards stay in Superset.
Superset pods reach the gateway's Arrow Flight SQL port inside the cluster, see [What runs where][semantic-admin-components].
An administrator changes it as `hopsworks.variables.superset_semantic_enabled` in the Helm values, see [Cluster variables][semantic-admin-variables].

!!! api "API reference"

    - <code class="doc-symbol doc-symbol-class"></code> [`SemanticProject`][hopsworks_common.semantic_layer.SemanticProject]
        - <code class="doc-symbol doc-symbol-method"></code> [`create_dashboard`][hopsworks_common.semantic_layer.SemanticProject.create_dashboard]
        - <code class="doc-symbol doc-symbol-method"></code> [`explore_url`][hopsworks_common.semantic_layer.SemanticProject.explore_url]

    <a class="hops-api-cta" href="../../../../python-api/hopsworks/">Browse the full Python API :material-arrow-right:</a>
