---
description: How to write the definitions of a Hopsworks semantic project, knowledge YAML of datasets over feature groups, calculations, relationships, constellations, entities and pages, with ref() sources, meta.hopsworks pins, naming rules and what a build refuses.
---

# Write Definitions { #semantic-define-metrics }

A semantic project's definitions are YAML files with a top-level `knowledge:` key, as MetricFlow v2 documents them for a dbt project, and saved queries in `.sql` files.
This page covers the YAML; [Saved queries][semantic-saved-queries] covers the `.sql` files, and [MetricFlow's YAML schema](https://github.com/dbt-labs/metricflow/blob/v2/docs/yaml_schema.md) lists every key.

The examples on this page are the semantic project `shop`, in the Hopsworks project `shop`, whose feature store is `shop_featurestore`:

| Feature group | Version | Primary key | Event time | Features |
| --- | --- | --- | --- | --- |
| `orders` | 1 | `order_id` | `ordered_at` | `order_id` (bigint), `customer_id` (bigint), `ordered_at` (timestamp), `amount` (double), `status` (string) |
| `customers` | 2 | `customer_id` | | `customer_id` (bigint), `country` (string) |
| `payments` | 1 | `payment_id` | | `payment_id` (bigint), `order_id` (bigint), `paid` (decimal(10,2)); an external feature group over a PostgreSQL table, whose `paid` feature reads the column `Paid Amount` |
| `regions` | 1 | `country` | | `country` (string), `region` (string); in the feature store `geo_featurestore`, shared with the project |

## Project layout { #semantic-define-layout }

```text
Resources/semantic/shop/
├── README.md
└── models/
    ├── shop.yml
    ├── sales.yml
    └── revenue_by_country.sql
```

A compile reads, under the root path:

- each `.yml` and `.yaml` file with a top-level `knowledge:` key, whose collections are `datasets`, `entities`, `constellations` and `pages`;
- each `.sql` file whose first statement is a `{{ config(metricflow=true, ...) }}` header, a [saved query][semantic-saved-queries-define];
- each `.md` file a `pages:` entry names.

Nothing else enters the build: a `.sql` file without the header, such as a dbt model, and markdown no page names are not read, so the definitions can live in a dbt project or any other repository.
A YAML file that holds neither a `knowledge:` key nor a MetricFlow v1 key, `semantic_models:`, `metrics:` or `saved_queries:`, at any level, is not parsed.
The semantic layer needs no `dbt_project.yml` and runs no Jinja or dbt: the files are data.
Hidden folders are skipped, and so are the `target`, `dbt_packages` and `logs` folders, where dbt writes its output and packages, at the root and in every folder that holds a `dbt_project.yml`.

A compile sends at most 1,000 files, each of at most 1 MiB and 32 MiB in all; past that, the build is `INVALID` with a `TOO_MANY_FILES`, `FILE_TOO_LARGE` or `FILES_TOO_LARGE` error.
These limits count every `.yml` and `.yaml` file, the saved queries, found by the header in the first 64 KiB of each `.sql` file, and the `.md` files at or under the paths the `pages:` entries name; other SQL and markdown is neither sent nor counted.

Files that name the same dataset, entity or constellation are merged: a dataset declared without a `source` adds calculations and relationships to the dataset whose `source` another file declares.

## Datasets { #semantic-define-datasets }

`models/shop.yml` declares a dataset per feature group:

```yaml
knowledge:
  datasets:
    - name: orders
      label: Orders
      source: ref('orders')
      primary_key: [order_id]
      relationships:
        - name: customer
          target: customers
          key: [{name: customer_id, expr: customer_id}]
        - name: payments
          target: payments
          key: [{name: order_id, expr: order_id}]
      calculations:
        - name: revenue
          label: Revenue
          description: What customers were charged.
          expr: SUM(amount)
          meta: {hopsworks: {tags: {owner: finance}}}
        - name: order_count
          expr: COUNT(*)
        - name: avg_order_value
          expr: CAST(AGG(revenue) AS DOUBLE) / NULLIF(AGG(order_count), 0)
        - name: running_revenue
          expr: >-
            SUM(AGG(revenue)) OVER (
              PARTITION BY EXCLUDING ordered_day
              ORDER BY ordered_day
              ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
        - name: ordered_day
          expr: CAST(ordered_at AS DATE)
        - name: is_large
          expr: amount > 20
    - name: customers
      source: ref('customers')
      primary_key: [customer_id]
      relationships:
        - name: region
          target: regions
          key: [{name: country, expr: country}]
    - name: payments
      source: ref('payments')
      primary_key: [payment_id]
      calculations:
        - name: paid_total
          expr: SUM(paid)
    - name: regions
      source: ref('regions')
      meta: {hopsworks: {feature_store: geo_featurestore}}
      primary_key: [country]
```

| Key | Value |
| --- | --- |
| `name` | The table's name in queries, see [Names][semantic-define-names]. |
| `label`, `description` | Shown in the catalog, the UI and search. |
| `source` | `ref('<feature group>')`, see [Bind a dataset to a feature group][semantic-define-binding]. |
| `primary_key` | The fields whose values identify a row. A relationship that binds all of it is many-to-one. |
| `calculations` | Named expressions, see [Calculations][semantic-define-calculations]. |
| `relationships` | References to other tables, see [Relationships][semantic-define-relationships]. |
| `meta` | `hopsworks` holds the binding and the tags; anything else is kept and not read. |

The columns are the feature group's features, with their types in Trino's dialect, so a dataset lists no columns.
A feature the project cannot read, such as one left out of a share of some features, is not a column.

### Bind a dataset to a feature group { #semantic-define-binding }

`source: ref('orders')` reads the feature group named `orders` in the project's own feature store, at its latest version.
A new version of the feature group then changes what the dataset reads at the next compile.
`meta.hopsworks` on the dataset pins the binding:

```yaml
knowledge:
  datasets:
    - name: customers
      source: ref('customers')
      primary_key: [customer_id]
      meta: {hopsworks: {version: 1}}
```

| `meta.hopsworks` key | Value |
| --- | --- |
| `feature_group` | The feature group to read, when its name differs from the one `ref()` gives. |
| `version` | The version to read, a whole number; without it, the latest version. |
| `feature_store` | The feature store that holds the feature group, such as `geo_featurestore`, for a feature store or feature group shared with the project. Without it, the project's own feature store. |

A dataset binds to a feature group of the project, or one shared with it:

- a cached or stream feature group, through its offline table;
- an external feature group over a table of a data source, a mounted table, through a Trino catalog of the project created from that data source, see [Mounted tables][semantic-define-mounted].

A source the build cannot bind is a `RELATION` error at the `source` line, with the element `dataset:<name>`:

- no feature group of the name: `no feature group in shop_featurestore matches refunds`;
- no such version: `no feature group in shop_featurestore matches payments version 7`;
- a feature store neither the project's nor shared with it: `feature group regions is in hr_featurestore, which is neither this project's feature store nor one shared with it`;
- a dataset no file gives a source: ``dataset `payments` has no source: declare `source: ref('<feature group>')` ``.

A feature group of another feature store needs its `feature_store`: without it, `ref('regions')` looks in `shop_featurestore` and finds nothing.

### Mounted tables { #semantic-define-mounted }

An external feature group reads a table of a data source, such as a PostgreSQL, Snowflake or MySQL database, where it is.
A dataset reads it when the project has a Trino catalog created from that data source:

1. A Data owner creates the catalog from the data source: **Add Trino Catalog** when creating the external feature group, or `create_trino_catalog()` on the data source, see [Trino catalogs][trino-catalogs].
2. The catalog serves queries once the query engine has loaded it, at its next restart.
3. The next compile binds `ref()` to the external feature group, with its features, as for any other feature group.

The compiled SQL reads the table as `<catalog>.<schema>.<table>`, with the data source's schema as `<schema>`, such as `pg_sales.public.payments`.
On a catalog that names each database a schema, such as MySQL, MariaDB, ClickHouse, Oracle or Teradata, a data source that names no schema uses its database instead.
On a catalog bound to one database, such as PostgreSQL, SQL Server, Redshift, Snowflake or BigQuery, the data source must name a schema and be in the catalog's database, or the feature group does not bind.

A catalog counts when it is a project catalog of the project, or one another project [shares][sharing-a-catalog] with it:

- not a private catalog, since a semantic project serves every member of the project and only the owner reads a private catalog;
- not a catalog waiting for its first restart, being deleted, or one the query engine refused;
- a shared catalog only while its share is active.

Through a share narrowed to columns, a dataset reads the shared columns without a mask: a masked column is not a column of the dataset.
A feature whose `column_name` names another column of the table, such as `paid` over `Paid Amount`, is read from that column, and expressions name the feature.
Such a feature group is read through a query that MetricFlow renders as a template, so none of its table, feature and column names may hold `{{`, `{%` or `{#`: the build is `INVALID` with a `RELATION` error that names them, and they are renamed in the data source.
A mounted table has no commits, so no result that reads it is cached, see [What is never cached][semantic-result-cache-never].

## Calculations { #semantic-define-calculations }

A calculation is a SQL expression in Trino's dialect, over the dataset's columns, its other calculations, and fields across its relationships.

| Kind | Example | Read in a query as |
| --- | --- | --- |
| Scalar | `ordered_day: CAST(ordered_at AS DATE)`, `is_large: amount > 20` | A column: `SELECT ordered_day, ...`, `WHERE is_large` |
| Aggregate, a metric | `revenue: SUM(amount)`, `order_count: COUNT(*)` | `AGG(revenue)` |
| Over other metrics | `avg_order_value`, above, see [Ratios][semantic-complex-ratios] | `AGG(avg_order_value)` |
| A window over a metric | `running_revenue`, above | `AGG(running_revenue)`, grouped by `ordered_day` |

A calculation takes `name`, `expr`, `label`, `description`, `datatype` and `meta`.
Every aggregate calculation is a metric, listed as `<dataset>.<calculation>`, such as `orders.revenue`, and `meta.hopsworks.tags` on it carries its [tags][semantic-tags-metrics].
A ratio, a filtered count, a window and a two-step aggregation are each one expression, see [Complex metrics][semantic-complex-metrics].

MetricFlow infers each field's type from the feature group's, except for some ratios and windows.
The [catalog][semantic-query-discover] leaves out the type it cannot infer, and `datatype`, such as `datatype: DOUBLE`, declares it.

## Relationships { #semantic-define-relationships }

A relationship is a named reference to a dataset, an entity or a constellation, its `target`, by a key:

```yaml
relationships:
  - name: customer
    target: customers
    key: [{name: customer_id, expr: customer_id}]
```

`key` binds each field of the target, `name`, to an expression of this dataset, `expr`.
A key that binds the target's whole primary key is many-to-one, such as `customer` from `orders`; any other is one-to-many, such as `payments` from `orders`, since an order has several payments.
`cardinality: many_to_one` or `one_to_many` states it, and must then agree with the key.
`always_matches: true` says that every non-NULL key has a matching row, like a foreign key, which lets MetricFlow leave out a join.

A query reads:

- a field of a many-to-one target: `SELECT customer.country, AGG(revenue) FROM orders GROUP BY 1`;
- a field two relationships away: `SELECT customer.region.region, AGG(revenue) FROM orders GROUP BY 1`;
- a metric of a one-to-many target: `SELECT customer.country, AGG(payments.paid_total) FROM orders GROUP BY 1`.

Through a one-to-many relationship a field is read only inside `AGG`, and MetricFlow counts each row once, whatever the joins fan out to.

## Constellations { #semantic-define-constellations }

`models/sales.yml` declares a constellation over orders and payments:

```yaml
knowledge:
  constellations:
    - name: sales
      description: Orders and payments by customer.
      roles:
        - {name: customer, datatype: REF(customers)}
        - {name: order_id, datatype: BIGINT}
      facts:
        - dataset: orders
          roles:
            - {name: customer, expr: customer}
            - {name: order_id, expr: order_id}
        - dataset: payments
          roles:
            - {name: order_id, expr: order_id}
      metrics:
        - name: revenue
          expr: SUM(orders.amount)
        - name: paid
          expr: SUM(payments.paid)
        - name: unpaid
          label: Unpaid
          expr: AGG(revenue) - AGG(paid)
```

- **Roles** are what the facts share, such as the customer or the time; a role of type `REF(<table>)` is a reference, read across like a relationship, as `customer.country`.
- **Facts** are the datasets, each with the expression of every role it provides; `expr: customer` assigns the `customer` relationship of `orders` to the role.
- **Metrics** read a fact's fields as `<fact>.<field>`, and other metrics with `AGG`.

A query of a constellation aggregates each fact on its own, then joins the results on the roles the query groups by:

```sql
SELECT order_id, AGG(revenue), AGG(paid), AGG(unpaid)
FROM sales
GROUP BY order_id
```

`imports` takes fields of another constellation, see [Constellation imports](https://github.com/dbt-labs/metricflow/blob/v2/docs/concepts.md#8-constellation-imports).

## Entities { #semantic-define-entities }

An entity is a virtual wide table: a key, the datasets that source it, and attributes read from them.

```yaml
knowledge:
  entities:
    - name: customer
      description: A customer of the shop.
      key:
        - {name: id, datatype: BIGINT}
      sources:
        - {dataset: customers, 'on': 'customer_id = :id'}
      attributes:
        - {name: country, expr: customers.country}
        - {name: region, expr: customers.region.region}
```

`SELECT country, region FROM customer` reads the entity, and a relationship or a role whose target is `customer` reads its attributes from any dataset or constellation.
Another team can add a source and attributes to `customer` in a file of its own, and everything that points at `customer` gets them.
[Entities](https://github.com/dbt-labs/metricflow/blob/v2/docs/concepts.md#9-entities) in MetricFlow's walkthrough has the details.

## Pages { #semantic-define-pages }

A page is markdown: context for the definitions that fits on no one object, such as which metric answers which question and what to watch out for.

```yaml
knowledge:
  pages:
    - name: glossary
      path: ../docs/glossary.md
```

`path` is relative to the file that declares the page, and can be a glob, such as `docs/*.md`, for a page per file.
`content` holds a page's markdown inline instead.
A link whose URL is a reference, such as `[revenue](calculation:orders:revenue)`, points at an object; [Pages](https://github.com/dbt-labs/metricflow/blob/v2/docs/concepts.md#10-pages) lists the references.
The build holds each page's markdown, and [search][semantic-query-discover] and the [agent tools][semantic-agent-tools] read it.

## Names { #semantic-define-names }

The names of datasets, entities, constellations, fields and saved queries start with a lowercase letter, hold lowercase letters, digits and `_`, and are at most 100 characters.
A name that breaks the rule is a `NAMING` error:

```text
the name of a dataset starts with a lowercase letter and holds lowercase letters, digits and `_`, at most 100 characters: `order-items`
```

Names are valid unquoted in Trino and in every client, so a query never quotes one.
A table name is unique across datasets, entities, constellations and saved queries, or the build reports `UNIQUE_NAMES`, such as ``` `orders` is declared as a constellation and as a dataset ```.
Fields are named within their table, so `orders.revenue` and `sales.revenue` are two metrics.
Every name is in MetricFlow's default namespace: Hopsworks reads no namespace.

## What is refused { #semantic-define-refused }

A build refuses what Hopsworks would not enforce, rather than ignore it, so a definition never reads more, or shows more, than it says:

| Refused | Rule | Why |
| --- | --- | --- |
| `permissions` and `policy` on any object or field, and a `policies` collection | `UNSUPPORTED` | Hopsworks does not apply MetricFlow permissions: a query runs on Trino as its caller, under the caller's own access. A permission would be read by nobody, and the definition readable by everyone who can query the project. |
| A `source` that is not `ref('<feature group>')`: a table `location`, a `sql` source, dbt's `source(...)` | `UNSUPPORTED_SOURCE` | A dataset reads a feature group the project can read, which binds it to the project's access. |
| Dataset `parameters` | `UNSUPPORTED` | Not supported. |
| An `indexes` collection | `UNSUPPORTED` | Document indexes are not supported. |
| Another collection under `knowledge:` | `UNKNOWN_KEY` | Only `datasets`, `entities`, `constellations` and `pages`. |
| YAML anchors and aliases, and nesting deeper than 32 levels | `YAML_SYNTAX` | They bound the work one file can cause. |
| MetricFlow v1 definitions: a `semantic_manifest.json`, or YAML with a top-level `semantic_models:`, `metrics:` or `saved_queries:` key | `UNSUPPORTED_FORMAT` | Hopsworks reads MetricFlow v2 only. The message says to declare datasets, calculations and constellations under `knowledge:`. |

[Validation rules][semantic-validation-rules] lists every check of a build.
The next step is [compiling the definitions][semantic-compile-builds].
