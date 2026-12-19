---
description: Guides for the Hopsworks Semantic Layer, MetricFlow v2 definitions over feature groups queried with MetricFlow SQL.
---

# Semantic Layer Guides { #semantic-layer-guides }

The semantic layer compiles definitions written in MetricFlow's `knowledge:` YAML over feature groups, and answers MetricFlow SQL with SQL it compiles for Trino.
Write the definitions, compile them into a build, then query them from Python, the CLI, the UI, an app, an agent or an Arrow Flight SQL client, chart them in Superset, or export them into feature groups.
Administrators turn the service on as in [Semantic Layer administration][semantic-admin].

<!-- markdownlint-disable MD030 -->
<div class="grid cards hops-start" markdown>

-   :material-sigma:{ .lg .middle } **Start here**

    ---

    Scaffold a semantic project from two feature groups, compile it, and query a metric.

    ```bash
    hops semantic init shop --from-fg orders --from-fg customers
    hops semantic query shop "SELECT status, AGG(row_count) AS orders FROM orders GROUP BY 1"
    ```

    [Overview][semantic-layer-overview] · [Write definitions][semantic-define-metrics] · [Query][semantic-query-metrics]

</div>
<!-- markdownlint-enable MD030 -->

<div class="hops-task-index" markdown>

<div class="hops-task-group" markdown>
:material-file-code-outline:{ .hops-role-ico } Define
{ .hops-role-cap }

- [Overview][semantic-layer-overview]
  The service, semantic projects, datasets, metrics, relationships, constellations, builds and serving modes.
- [Get started][semantic-init]
  Scaffold a semantic project from feature groups, optionally in a new GitHub repository.
- [Write definitions][semantic-define-metrics]
  Datasets over feature groups, calculations, relationships, constellations, entities and pages.
- [Complex metrics][semantic-complex-metrics]
  Filtered metrics, ratios, running totals, period over period and semi-additive metrics.

</div>

<div class="hops-task-group" markdown>
:material-check-decagram-outline:{ .hops-role-ico } Check
{ .hops-role-cap }

- [Edit definitions in the UI][semantic-editor]
  The definitions in the browser, validated as you type, saved without overwriting another edit.
- [Compile and builds][semantic-compile-builds]
  When builds happen, FOLLOW and PINNED, promote, and errors at file and line.
- [Validation rules][semantic-validation-rules]
  Every check of a build, and what it reports.
- [Tags][semantic-tags]
  Schematised tags on semantic projects, metrics and saved queries, and mandatory tags.

</div>

<div class="hops-task-group" markdown>
:material-play-circle-outline:{ .hops-role-ico } Query
{ .hops-role-cap }

- [Query the semantic layer][semantic-query-metrics]
  MetricFlow SQL from Python, the CLI, the UI and REST, and the limits.
- [Saved queries][semantic-saved-queries]
  Named queries in `.sql` files, run by name and read as tables.
- [Query from an app][semantic-apps]
  An app that queries as the member behind each request.
- [Result cache][semantic-result-cache] and [query history][semantic-query-history]
  Repeated queries answered from memory, and every query recorded.

</div>

<div class="hops-task-group" markdown>
:material-connection:{ .hops-role-ico } Connect
{ .hops-role-cap }

- [Connect Arrow Flight SQL clients][semantic-connect-clients]
  JDBC, ADBC and ODBC clients and BI tools, over the semantic project's tables.
- [Excel and ODBC][semantic-excel-odbc]
  The Arrow Flight SQL ODBC driver, and CSV for Excel's From Web.
- [Exports][semantic-exports]
  Saved queries written into feature groups by scheduled jobs.
- [Dashboards in Superset][semantic-superset-dashboards]
  Superset dashboards and charts of metrics, and Explore links.
- [Agent tools][semantic-agent-tools]
  The semantic layer tools of the Hopsworks MCP server and of agent deployments.

</div>

</div>
