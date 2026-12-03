---
description: How to write dbt semantic models and metrics over feature groups for the Hopsworks Semantic Layer.
---

# Define Metrics over Feature Groups { #semantic-define-metrics }

Metrics are defined in dbt semantic YAML: semantic models that read feature groups, and metrics over the measures of those models.
The examples on this page use two feature groups:

| Feature group | Primary key | Event time | Other features |
| --- | --- | --- | --- |
| `orders` | `order_id` | `order_ts` | `customer_id`, `status` (string), `amount` (double) |
| `customers` | `customer_id` | | `country` (string) |

## Project layout { #semantic-define-layout }

A dbt project has a `dbt_project.yml` at its root, and the semantic layer reads semantic models and metrics from the YAML files under its `model-paths`, `models` when none is given.
Register the folder that holds `dbt_project.yml` as the semantic project's root path.

```text
Resources/semantic/sales/
├── dbt_project.yml
└── models/
    └── semantic.yml
```

`dbt_project.yml`:

```yaml
name: sales
version: "1.0.0"
config-version: 2
profile: hopsworks
model-paths: ["models"]
```

A compile reads every `.yml`, `.yaml` and `.json` file under the root path, except in hidden folders and in the root's `target`, `dbt_packages` and `logs` folders, where dbt writes its output and packages.
It reads at most 1000 such files, each of at most 1 MiB and 32 MiB in all; past that, the build is `INVALID` with a `TOO_MANY_FILES`, `FILE_TOO_LARGE` or `FILES_TOO_LARGE` error.

## Semantic models { #semantic-define-models }

`models/semantic.yml` starts with one semantic model per feature group:

```yaml
version: 2

semantic_models:
  - name: orders
    description: One row per order.
    model: ref('orders')
    defaults:
      agg_time_dimension: order_ts
    entities:
      - name: order
        type: primary
        expr: order_id
      - name: customer
        type: foreign
        expr: customer_id
    dimensions:
      - name: order_ts
        type: time
        type_params:
          time_granularity: day
      - name: status
        type: categorical
    measures:
      - name: revenue
        agg: sum
        expr: amount
      - name: order_count
        agg: count
        expr: order_id

  - name: customers
    description: One row per customer.
    model: ref('customers')
    entities:
      - name: customer
        type: primary
        expr: customer_id
    dimensions:
      - name: country
        type: categorical
```

- **Entities** are the keys of a semantic model.
  Semantic models join on an entity they share: `orders` reaches `customers` through `customer`, the primary entity of `customers`.
  A query joins at most two hops away, and never along a join that would repeat the rows of a measure.
  An entity is `primary`, `unique`, `foreign`, or `natural`, the key of an [SCD Type II][semantic-metric-types-scd] semantic model.
- **Dimensions** are `categorical` or `time`.
  A time dimension needs `type_params.time_granularity`, and its column must be a date or a timestamp.
- **Measures** aggregate an `expr`, a feature or a SQL expression over the features of the feature group.
  A measure aggregates over a time dimension, from its own `agg_time_dimension`, from `defaults.agg_time_dimension`, or else from the [event time][semantic-define-event-time] of its feature group; it becomes the measure's `metric_time`.
  It can be the time dimension of a parent, and a measure of a semantic model without a time dimension or event time has none, see [Measures without a time of their own][semantic-define-own-time].
  `create_metric: true` on a measure also defines a simple metric with the measure's name, and `non_additive_dimension` makes it [semi-additive][semantic-metric-types-semi-additive].

Each `expr` is checked against the feature group's features at compile time, so a typo in a feature name is an error at its line instead of a failed query.
Names are lower-cased when compiled.

| `agg` | Result type | Notes |
| --- | --- | --- |
| `sum` | `BIGINT` for an integer `expr`, `DECIMAL(38, s)` for a `DECIMAL(p, s)`, else the type of `expr` | |
| `min`, `max` | The type of `expr` | |
| `average` | `DOUBLE` for an integer `expr`, else the type of `expr` | |
| `count` | `BIGINT` | Counts the rows where `expr` is not null. |
| `count_distinct` | `BIGINT` | |
| `sum_boolean` | `BIGINT` | Counts the rows where `expr` is true. |
| `percentile` | `DOUBLE` | Needs `agg_params.percentile`, strictly between 0 and 1, and `agg_params.use_approximate_percentile: true`. |

A decimal keeps up to 38 digits.
The result type is the type of the metric's column in every answer: in Arrow, in JSON and in the [BI tables][semantic-bi-columns].

Trino computes only approximate continuous percentiles, so a metric over a `median` measure, or over an exact `percentile`, is a `METRIC` error at compile, and one over a percentile with both `use_approximate_percentile` and `use_discrete_percentile` compiles with an `UNSUPPORTED` warning and its queries are refused.
Write a median as a `percentile` measure with `percentile: 0.5` and `use_approximate_percentile: true`.

## Bind a semantic model to a feature group { #semantic-define-binding }

`model: ref('orders')` reads the feature group named `orders`, at its latest version.
A new version of the feature group then changes what the metrics read at the next compile.

`config.meta.hopsworks` names the feature group explicitly, and takes precedence over `ref`:

```yaml
semantic_models:
  - name: customers
    model: ref('customers')
    config:
      meta:
        hopsworks:
          feature_group: customer_profile
          version: 2
```

| Key | Value |
| --- | --- |
| `feature_group` | The feature group to read, when its name differs from the dbt model's. |
| `version` | The version of `feature_group` to read; without it, the latest version. |
| `feature_store` | The feature store that holds the feature group, such as `marketing_featurestore`, for a feature store or feature group shared with the project. Without it, the project's own feature store. |

In the `NATIVE` format, a semantic model names its feature group table with `node_relation`, as `schema_name` and `alias`, such as `sales_featurestore` and `orders_1`.

A semantic model reads a feature group of the project, or one shared with it:

- a cached or stream feature group, through its offline table;
- an external feature group over a table of a data source, a mounted table, through a Trino catalog of the project created from that data source, see [Mounted tables][semantic-define-mounted].

Any other relation is a `RELATION` error.

### Mounted tables { #semantic-define-mounted }

An external feature group reads a table of a data source, such as a PostgreSQL, Snowflake or MySQL database, where it is.
A semantic model reads it when the project has a Trino catalog created from that data source:

1. A Data owner creates the catalog from the data source: **Add Trino Catalog** when creating the external feature group, or `create_trino_catalog()` on the data source, see [Trino catalogs][trino-catalogs].
2. The catalog serves queries once the query engine has loaded it, at its next restart.
3. The next compile resolves `ref()` to the external feature group, with its features, primary key and event time, as for any other feature group.

The compile reads the table as `<catalog>.<schema>.<table>`, with the data source's schema as `<schema>`.
On a catalog that names each database a schema, such as MySQL, MariaDB, ClickHouse, Oracle or Teradata, a data source that names no schema uses its database instead.
On a catalog bound to one database, such as PostgreSQL, SQL Server, Redshift, Snowflake or BigQuery, the data source must name a schema and be in the catalog's database, or the feature group does not resolve.
Queries run on Trino as the member who asks, like any other query on the catalog.

A catalog counts when it is a project catalog of the project, or one another project [shares][sharing-a-catalog] with it:

- not a private catalog, since a semantic project serves every member of the project and only the owner reads a private catalog, so a data source whose credentials each member provides has no catalog that counts;
- not a catalog waiting for its first restart, being deleted, or one the query engine refused; a catalog being edited counts, since the query engine keeps the definition it loaded until the restart;
- a shared catalog only while its share is active, once the query engine's rules grant it.

The project's own catalogs come first, and among several of a kind, the oldest is read.
Through a share of a whole catalog, schema or table, a semantic model reads every column of the table.
Through a share narrowed to columns, it reads the shared columns without a mask: a masked column, and a column the table gained after the share was saved, are unknown to the model, so no metric aggregates masked values unnoticed.
The share grants a feature by the column it reads, which for a renamed feature is its `column_name`.
A table the share does not grant, or one whose shared columns are all masked, does not resolve.
A catalog created from a data source before Hopsworks 5.3 counts when it takes its credentials from the data source.
An external feature group over a SQL query or a path names no table, and does not resolve.

A feature whose `column_name` names another column of the table, such as `Feature("order_amount", type="double", column_name="amount")`, is read from that column: an `expr` names the feature, `order_amount`, and the query reads `amount`.
Trino names columns in lower case, so a `column_name` of `AMOUNT` reads the column `amount`.

Two external feature groups can mount one table, each with some of its columns or under other names, and each semantic model reads the features of its own feature group.
A column that the definitions over both read, through an `expr` or a time spine's columns, must have one type in both feature groups, as the table has one: two types are a `RELATION` error on both semantic models.

A mounted table has no commits, so no result that reads it is cached, see [What is never cached][semantic-result-cache-never], and no saved query that reads it is answered from its export.
In the `NATIVE` format, `node_relation` names a mounted table by its feature store as `schema_name` and its table as `alias`.
When more than one feature group mounts the table, a `node_relation` alone is a `RELATION` error that lists them, since it does not say whose features the model reads: name the feature group with `config.meta.hopsworks.feature_group`, or with `ref`.

## Event time { #semantic-define-event-time }

The compiler links the `event_time` of each feature group to a time dimension of every semantic model that reads it.
The linked dimension is the model's time dimension whose `expr`, or name when it has no `expr`, is the event time feature, ignoring case.
A model without one gets a time dimension named after the feature, at `day` granularity, so `orders` can be grouped by `order__order_ts` without declaring it.
Declare the time dimension yourself for a finer granularity, such as `hour`; the compiler never changes a declared dimension.

The linked dimension is the default agg time dimension: a measure without its own `agg_time_dimension`, in a semantic model without `defaults.agg_time_dimension`, aggregates over it, and it becomes the measure's `metric_time`.
With the `orders` feature group, this semantic model compiles, and `revenue` by `metric_time__month` groups by the month of `order_ts`:

```yaml
semantic_models:
  - name: orders
    model: ref('orders')
    entities:
      - name: order
        type: primary
        expr: order_id
    measures:
      - name: revenue
        agg: sum
        expr: amount
```

To aggregate over another time, set `defaults.agg_time_dimension` on the semantic model or `agg_time_dimension` on the measure; the event time stays linked and queryable as a dimension.
A [time spine][semantic-time-spine-model] declared without a column reads the event time of its feature group.
The dimension listing of the REST API marks the linked dimension with `"eventTime": true`.

A feature group without an event time links nothing.
A semantic model over it that declares time dimensions of its own still has to say which one its measures aggregate over: a measure without an agg time dimension is an `AGG_TIME_DIMENSION` error that says the feature group has no `event_time`.
A semantic model without any time dimension is the subject of the next section.

When the event time is not a date or a timestamp, or the name of the dimension to add is already an element of the semantic model, a non-time element of another one, or a dimension of a semantic model with the same primary entity, the compiler adds nothing and reports an `EVENT_TIME` warning that names the problem.
The table has a time all the same, so its measures must name one: a measure without an agg time dimension is an `AGG_TIME_DIMENSION` error that says why the event time was not linked.
For a name clash, declare a time dimension on the event time feature under another name, which links it.
For an event time of another type, such as epoch seconds in a `bigint` or a date in a `string`, declare a time dimension whose `expr` converts the feature to a date or a timestamp, and name it in `defaults.agg_time_dimension`.

## Measures without a time of their own { #semantic-define-own-time }

Normalised sources have tables without a date: the lines of an order, whose date is the order's, and tables such as products, which have none.
Both define measures.

### The time of a parent { #semantic-define-parent-time }

Name the parent's time dimension through the entity that joins the two tables, as a group-by names it: `<entity>__<time dimension>`.

```yaml
semantic_models:
  - name: orders
    model: ref('orders')
    entities:
      - name: order
        type: primary
        expr: order_id
    dimensions:
      - name: order_date
        type: time
        type_params:
          time_granularity: day
  - name: order_lines
    model: ref('order_lines')
    defaults:
      agg_time_dimension: order__order_date
    entities:
      - name: order_line
        type: primary
        expr: line_id
      - name: order
        type: foreign
        expr: order_id
    measures:
      - name: revenue
        agg: sum
        expr: quantity * unit_price
        create_metric: true
```

`revenue` by `metric_time__month` now groups the lines by the month of their order, and a time range, a filter on `metric_time`, a cumulative window, an offset and `join_to_timespine` read the order's date too.
The name goes on a measure, in `defaults.agg_time_dimension`, or in the `metric_aggregation_params` of a simple metric without a measure.
The orders are joined only when a query asks for time, so a total, or `revenue` by `product__category`, reads the order lines alone.
A line whose order is missing has no time: it is grouped under a NULL `metric_time`, and a time range leaves it out.

The compiler accepts one join that cannot repeat the rows of the measure, and refuses the rest as `AGG_TIME_DIMENSION` errors:

| Refused | Why |
| --- | --- |
| An entity the semantic model does not have, or one that is `primary` or `unique` in no other semantic model with that dimension | There is no parent row to take the time from; the lines of an order cannot give the order a date. |
| A name with two entities, such as `order__customer__signup_date` | One join only. |
| A dimension that two semantic models define under the same entity | The compiler does not choose between them. |
| A dimension that is not a time dimension | As for a time dimension of the semantic model itself. |
| A time dimension of a semantic model with a [validity window][semantic-metric-types-scd] | The row in force is picked by the measure's time, so it cannot give that time. |
| A measure with a `non_additive_dimension` | A [semi-additive][semantic-metric-types-semi-additive] measure chooses rows by a time dimension of its own semantic model. |
| The semantic model's own dimension written with its entity, such as `order__order_date` on `orders` | Write it without the entity. |
| A name that ends in a grain, such as `order__order_date__day` | An agg time dimension takes no grain: `metric_time` is queried at its grain and every coarser one. |

Each measure names one parent, and two measures of a semantic model may name different ones, such as the order's date and the shipment's.
A join trusts the entity to be unique in the parent, as every group-by through an entity does.
dbt and MetricFlow accept only a time dimension of the semantic model itself, so a project that names a parent's validates only in Hopsworks.

### No time { #semantic-define-no-time }

A measure of a semantic model without a time dimension, and whose feature group has no event time, needs no `agg_time_dimension`:

```yaml
semantic_models:
  - name: products
    model: ref('products')
    entities:
      - name: product
        type: primary
        expr: product_id
    dimensions:
      - name: category
        type: categorical
    measures:
      - name: product_count
        agg: count
        expr: product_id
        create_metric: true
```

A metric over such a measure has no `metric_time`.
It answers totals, group-bys and filters, also on a date reached through an entity, and combines with other metrics in a ratio, a derived metric or one query.
It lists no `queryable_granularities` and no `metric_time` among its group-bys, and a ratio or derived metric that reads one such measure has no `metric_time` either.
A query that asks for time is refused, also when another metric of the query has one, since a time range that applies to one metric and not to the other would answer a wrong number:

```text
Error: Semantic layer request on 'sales' failed (HTTP 400, SEMANTIC_LAYER_INVALID_QUERY): metric product_count cannot be grouped by metric_time__month: it has no time, since measure product_count has no agg time dimension
```

| Refused at compile, as `AGG_TIME_DIMENSION` | Refused at query time |
| --- | --- |
| A cumulative metric and a conversion metric over the measure | `metric_time` as a group-by |
| `join_to_timespine` on the measure | A filter on `metric_time` |
| A ratio or derived metric that reads it together with an input at an offset | A time range |
| A `time_granularity` on a metric that reads it | A group-by or filter through a semantic model with a validity window |

A `non_additive_dimension` on such a measure is a `NON_ADDITIVE_DIMENSION` error, since it must be a time dimension of the semantic model.
The generated [dashboards][semantic-superset-dashboards] chart metrics over `metric_time`, so they refuse a metric without one.

## Metrics { #semantic-define-metrics-types }

Metrics follow the semantic models in the same file, or in any other YAML file under `model-paths`:

```yaml
metrics:
  - name: revenue
    label: Revenue
    type: simple
    type_params:
      measure: revenue
  - name: orders
    label: Orders
    type: simple
    type_params:
      measure: order_count
  - name: revenue_per_order
    label: Average order value
    description: Revenue divided by orders, the basket size.
    type: ratio
    type_params:
      numerator: revenue
      denominator: orders
  - name: completed_revenue_per_order
    label: Completed revenue per order
    type: derived
    type_params:
      expr: completed_revenue / orders
      metrics:
        - name: revenue
          alias: completed_revenue
          filter: "{{ Dimension('order__status') }} = 'completed'"
        - name: orders
  - name: cancelled_orders
    label: Cancelled orders
    type: simple
    type_params:
      measure: order_count
    filter: "{{ Dimension('order__status') }} = 'cancelled'"
```

| Type | Definition |
| --- | --- |
| `simple` | One measure, `type_params.measure`, or an `expr` aggregated over a semantic model. |
| `ratio` | One metric divided by another, `type_params.numerator` and `type_params.denominator`. |
| `derived` | An `expr` over other metrics, listed in `type_params.metrics`, each with an optional `alias`, `filter` and offset. |
| `cumulative` | A measure aggregated over a window, or since the start of a period, that ends at each period of `metric_time`. |
| `conversion` | The rate or count of the events of one measure that follow an event of another, for the same entity. |

[Metric types][semantic-metric-types] has the YAML of each, and of offsets, `join_to_timespine`, semi-additive measures, SCD Type II dimensions and metric filters.

A `filter` applies to every query of a metric, or to one input of a derived metric.
Filters use the call syntax of queries: `{{ Dimension('order__status') }}`, `{{ TimeDimension('metric_time', 'month') }}`, `{{ Entity('customer') }}`, and `{{ Metric('revenue', group_by=['customer']) }}` for the value of a metric per entity.
The `label` and `description` show in the metric catalog of the UI and in search.

A semantic project also defines [saved queries][semantic-saved-queries], named metric queries, under `saved_queries:`.
The next steps are the [time spine][semantic-time-spine], which cumulative metrics and offsets need, and [compiling the definitions][semantic-compile-builds].
