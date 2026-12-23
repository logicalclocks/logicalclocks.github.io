# Analytics Guides

Analytics is the SQL, metrics and dashboard layer over the feature store: Trino queries the offline data, the semantic layer defines metrics over it, Superset charts it.
Start with a query, then define metrics or turn it into a dashboard.

<!-- markdownlint-disable MD030 -->
<div class="grid cards hops-start" markdown>

-   :material-chart-box-outline:{ .lg .middle } **Start here**

    ---

    Open the Query Engine from the project sidebar and run SQL against a feature group.
    One catalog per table format, so pick `delta`, `iceberg` or `hudi` first.

    ```sql
    SELECT customer_id, avg(amount) AS avg_amount
    FROM delta.fraud_featurestore.transactions_1
    GROUP BY customer_id
    ORDER BY avg_amount DESC
    LIMIT 10
    ```

    [Query engine](../projects/trino/query_engine.md) · [Superset](../projects/superset/superset.md)

</div>
<!-- markdownlint-enable MD030 -->

<div class="hops-task-index" markdown>

<div class="hops-task-group" markdown>
:material-database-search-outline:{ .hops-role-ico } Query
{ .hops-role-cap }

- [Query engine](../projects/trino/query_engine.md)
  Run interactive SQL over feature groups, with query history and cluster status.
- [Trino catalogs](../projects/trino/catalogs.md)
  Expose a data source as a catalog so external tables join feature data.
- [External BI tools](../../concepts/mlops/bi_tools.md)
  How a BI tool connects to the offline store through Trino.
- [Auto Ontology for Text2SQL/Search][build-an-ontology-and-text-to-sql-app]
  Ask questions about feature groups and SQL data source tables in plain language, answered by the semantic project the factory generates.

</div>

<div class="hops-task-group" markdown>
:material-sigma:{ .hops-role-ico } Metrics
{ .hops-role-cap }

- [Semantic layer][semantic-layer-overview]
  Metrics defined once in MetricFlow YAML over feature groups, queried with MetricFlow SQL.
- [Write definitions][semantic-define-metrics]
  Datasets, calculations, relationships, constellations and entities.
- [Query the semantic layer][semantic-query-metrics]
  `AGG(revenue)` and `customer.country`, from Python, the CLI, the UI, an app or an agent.
- [Connect Arrow Flight SQL clients][semantic-connect-clients]
  JDBC, ADBC and ODBC clients and BI tools over the semantic project's tables.
- [Exports][semantic-exports]
  Saved queries kept in feature groups by scheduled jobs.

</div>

<div class="hops-task-group" markdown>
:material-view-dashboard-outline:{ .hops-role-ico } Visualize
{ .hops-role-cap }

- [Superset](../projects/superset/superset.md)
  SQL Lab, datasets, charts and dashboards inside the project.
- [Dashboards of metrics][semantic-superset-dashboards]
  Superset dashboards built from a semantic project's metrics.
- [Share a dashboard](../projects/superset/superset.md#sharing-and-collaboration)
  Give project members access to a dashboard.
- [Enable Superset](../../setup_installation/admin/superset.md)
  Administrator setup, users and roles.

</div>

</div>
