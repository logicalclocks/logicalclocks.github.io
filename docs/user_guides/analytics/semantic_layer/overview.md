---
description: The Hopsworks Semantic Layer service, its control plane and semantic gateway, and its concepts, datasets over feature groups, calculations and metrics, relationships, constellations, entities, pages, saved queries, exports and tags, queried with MetricFlow SQL.
---

# Semantic Layer Overview { #semantic-layer-overview }

The Hopsworks Semantic Layer reads definitions written in YAML over feature groups, and answers queries written in MetricFlow SQL, which it compiles to Trino SQL.
A definition names the joins and the aggregations its owners agreed on once; a query selects from it with `AGG(<metric>)` and reads across a relationship with `customer.country`, and the semantic layer writes the joins and the aggregations.
The semantic layer runs [MetricFlow v2](https://github.com/dbt-labs/metricflow/tree/v2), the open source compiler of dbt Labs, over Hopsworks feature groups.

## The service { #semantic-overview-service }

The semantic layer is a Hopsworks service with two parts:

- the control plane, in Hopsworks: semantic projects, their builds, the definitions editor, tags, exports and the query history;
- the semantic gateway, a Deployment of its own, which runs the MetricFlow compiler as a child process, compiles the definitions and every query, and runs the queries on Trino as the caller.

--8<-- "user_guides/analytics/semantic_layer/overview/semantic-gateway.html"

| The gateway serves | To | Guide |
| --- | --- | --- |
| REST: JSON, Arrow and CSV | The Python client, the `hops` CLI, the query page in the UI, apps, the agent tools, Excel's From Web | [Query the semantic layer][semantic-query-metrics] |
| Arrow Flight SQL | JDBC, ADBC and ODBC clients, Superset, BI tools | [Connect Arrow Flight SQL clients][semantic-connect-clients], [Dashboards in Superset][semantic-superset-dashboards] |

Around the queries:

| Feature | Guide |
| --- | --- |
| A repeated query answered from the gateway's memory | [Result cache][semantic-result-cache] |
| A saved query written into a feature group by a scheduled job | [Exports][semantic-exports] |
| Every query recorded, for its members and Data owners | [Query history][semantic-query-history] |
| The definitions edited in the UI, validated as you type | [Edit definitions in the UI][semantic-editor] |
| An app that queries as the member who uses it | [Query from an app][semantic-apps] |
| The semantic layer tools of the Hopsworks MCP server | [Agent tools][semantic-agent-tools] |
| Turning it on and configuring it | [Semantic Layer administration][semantic-admin] |

## Semantic projects { #semantic-overview-projects }

A semantic project is a folder of definitions in the project's file system, registered under a name.
The folder is often a git repository, and can be a dbt project: the semantic layer reads only its definitions, see [Project layout][semantic-define-layout].
The name is unique in the Hopsworks project, and is made of lowercase letters, digits and underscores, starting with a letter, at most 63 characters.

| Setting | Values |
| --- | --- |
| Root path | The folder of the definitions |
| Deployment mode | `FOLLOW` (default) or `PINNED`, see [Serving modes][semantic-overview-serving-modes] |
| Git repository | The Hopsworks git repository that holds the root path, filled in from the path |
| Owner | The Data owner its export jobs run as: the member who registers it, until a Data owner transfers it, see [The owner of a semantic project][semantic-builds-owner] |

Deleting a semantic project deletes its builds and leaves the definition files in place.

## Concepts { #semantic-overview-concepts }

A semantic project defines tables, which queries select from, and the fields of each table.
The concepts are MetricFlow's; [MetricFlow's walkthrough](https://github.com/dbt-labs/metricflow/blob/v2/docs/concepts.md) covers each one in depth.

| Concept | What it is | Queried as |
| --- | --- | --- |
| Dataset | One feature group, with its features as columns | A table: `SELECT ... FROM orders` |
| Calculation | A named SQL expression on a dataset: scalar, such as `amount > 20`, or aggregate, such as `SUM(amount)` | A column, or `AGG(revenue)` for an aggregate one |
| Metric | An aggregate calculation of a dataset, or a metric of a constellation | `AGG(revenue)` |
| Relationship | A named reference from a dataset to another dataset, entity or constellation, by a key | `customer.country` |
| Constellation | Metrics across several datasets, joined on the roles they share | A table: `SELECT ... FROM sales` |
| Entity | A business object, such as a customer, composed of several datasets | A table, and the target of relationships |
| Page | A markdown document of context for the definitions | Search and object lookups |
| Saved query | A MetricFlow SQL query in a `.sql` file, under a name | A table: `SELECT * FROM revenue_by_country` |
| Export | A saved query that a job writes into a feature group | The feature group |

### Datasets over feature groups { #semantic-overview-datasets }

A dataset reads one feature group, named with `source: ref('<feature group>')`.
Its columns are the feature group's features, with their Trino types, so a dataset declares only what the feature group does not say: its primary key, its calculations and its relationships.
A dataset reads the latest version of the feature group unless `meta.hopsworks` pins one, and reads a feature group of another feature store that is shared with the project when `meta.hopsworks` names that store.
A build binds each dataset to one feature group, and the compiled SQL of every query reads only the feature groups the build is bound to.

### Calculations and metrics { #semantic-overview-metrics }

A calculation is a SQL expression in Trino's dialect over the dataset's columns, its other calculations and its relationships.
A scalar calculation, such as `CAST(ordered_at AS DATE)`, is a column of the dataset.
An aggregate calculation, such as `SUM(amount)`, or a ratio of two others, is a metric, read with `AGG(revenue)` and aggregated at the grain of the query's `GROUP BY`.
A metric is named `<table>.<field>` in listings, such as `orders.revenue`, since two tables can each have a metric called `revenue`.

### Relationships { #semantic-overview-relationships }

A relationship names how a row of a dataset finds rows of another table, by a key, such as `customer` from `orders` to `customers` by `customer_id`.
A query reads a field of the related table as `customer.country`, and chains relationships as `customer.region.region`.
A relationship whose key covers the target's primary key is many-to-one; any other is one-to-many, and a field across it is read only inside `AGG`, which MetricFlow computes without counting a row twice.

### Constellations { #semantic-overview-constellations }

A constellation holds metrics over several datasets, the facts, that share roles, such as the customer or the time of an order and of a payment.
Each fact's metrics are aggregated on their own and then joined on the roles, so a metric of payments and a metric of orders answer one query side by side.

### Entities { #semantic-overview-entities }

An entity is a business object, such as a customer, whose attributes come from several datasets.
It is queried as a table, and relationships and roles can point at it, so its attributes are read from any dataset or constellation that references it.

### Pages { #semantic-overview-pages }

A page is a markdown file of context that fits no single definition, such as which metric answers which question.
Pages are part of the build: search finds them, and an agent reads them through the [agent tools][semantic-agent-tools].

### Saved queries and exports { #semantic-overview-saved-queries }

A [saved query][semantic-saved-queries] is a MetricFlow SQL query its owners agreed on, kept as a `.sql` file and compiled with the build.
Every client runs it by name, and reads it as a table in a query of its own.
An [export][semantic-exports] is a saved query whose rows a scheduled job writes into a feature group, which feature views, training data and models then read.

### Tags { #semantic-overview-tags }

Semantic projects carry schematised tags, and metrics and saved queries carry tags in their definitions, checked against the tag schemas when they compile, see [Tags][semantic-tags].

## Builds { #semantic-overview-builds }

A compile reads the definitions under the root path, checks them against the feature groups, and records the result as a build.
A build does not change once its compile ends, and has one of four statuses:

| Status | Meaning |
| --- | --- |
| `COMPILING` | The compile is running. |
| `VALID` | The definitions compiled without errors, so the build can answer queries. |
| `INVALID` | The definitions have errors, each reported at its file and line. |
| `FAILED` | The compile could not run. |

A build records the git commit it was read at, when the root path is inside a Hopsworks git repository.
Compiling files and feature groups that have not changed returns their existing build; a new feature of a bound feature group, or a new compiler version, compiles again.
A semantic project keeps its 20 newest builds and the build that answers queries; an administrator changes the number with `hopsworks.variables.semantic_layer_builds_retained` in the Helm values, see [Cluster variables][semantic-admin-variables].

## Serving modes { #semantic-overview-serving-modes }

The build that answers queries is the semantic project's current build.
An `INVALID` or `FAILED` build never becomes current: queries keep the last valid build and report that it is stale.

| Mode | Current build | Suits |
| --- | --- | --- |
| `FOLLOW` | Each new valid build, as soon as it compiles. | Your own clone, on a feature branch. |
| `PINNED` | The last build promoted; a new valid build waits for a promote. | A production repository that only CI or an owner pulls. |

A promote works in both modes.
In `FOLLOW` mode a promote of an older valid build rolls back until the next valid compile.
[Compile and builds][semantic-compile-builds] has the commands.

## How a query runs { #semantic-overview-query-path }

1. A client sends one MetricFlow SQL statement to the semantic gateway, with the caller's own credential: an API key, the session of the UI, or the member token an app received.
2. The gateway compiles the statement against the current build into Trino SQL, which reads only the feature groups the build is bound to.
3. The SQL runs on Trino as the caller's own Trino user, `<project>__<user>`, so a query reads only the data that member can read.
4. The rows come back as JSON, CSV or an Arrow stream.

The Python client, the `hops` CLI, the UI, apps and the agent tools query over REST, from inside and outside the cluster.
JDBC, ADBC and ODBC clients, BI tools and Superset query over Arrow Flight SQL, where each table of the semantic project is a table of a schema, see [Connect Arrow Flight SQL clients][semantic-connect-clients].
The gateway records every query it runs in the [query history][semantic-query-history].
The semantic layer reads the offline feature store.

### Who a query runs as { #semantic-overview-identity }

A query a member sends over REST or Arrow Flight SQL runs on Trino as that member's own Trino user, `<project>__<user>`, under the access and the Trino rules that apply to that member.
That covers the Python client, the `hops` CLI, the query page in the UI, JDBC, ADBC, ODBC, BI tools and the charts you build on your own Superset connection.
An app created with `semantic_access` queries as the member who sent the request it answers, see [Query from an app][semantic-apps].
An agent tool queries as the user the MCP server is logged in as.

These answers are not computed for the member who asks:

| Answer | Computed |
| --- | --- |
| A chart on a dataset of another member's Superset connection, such as a chart of a dashboard shared with you | As the member whose connection the dataset is on, usually the dashboard's author, see [Who can see what][semantic-superset-access]. |
| A run of an export | As the semantic project's [owner][semantic-builds-owner]. |
| A query answered from the result cache | Earlier, by the same member's own query over the same feature group commits and Trino rules; nothing runs, see [Result cache][semantic-result-cache]. |

The names, labels, descriptions and expressions of the definitions come from the build, without Trino, for every member who may query through the gateway.

## Prerequisites { #semantic-overview-prerequisites }

- The semantic layer is installed: the Helm value `global._hopsworks.semanticLayer.enabled` installs the semantic gateway and adds **Semantic Layer** to the project sidebar, by default on a full platform with Trino and the nginx ingress class, see [Semantic Layer administration][semantic-admin].
  While an administrator has it off, the semantic layer endpoints answer 404 `SEMANTIC_LAYER_DISABLED`.
- Data owners and Data scientists of a project create, compile, promote and delete semantic projects, edit their definitions and tags, and query them.
  Observers view semantic projects and validate their definitions, and cannot use the semantic gateway, since the gateway runs queries on Trino as the member, which is compute.
  Feature store restricted members are refused every semantic layer request with 403 `SEMANTIC_LAYER_FORBIDDEN`, since a semantic project reads every feature of a feature group.
- Only Data owners run [exports][semantic-exports] by hand, and an export's job runs as the semantic project's [owner][semantic-builds-owner], who must be a Data owner.
- [Roles and Permissions][semantic-roles] lists each action with the roles that may take it and the custom role permission it needs.
- An API key needs the `FEATURESTORE` scope for semantic projects and builds.
  Everything the gateway answers, from the catalog to a query, also needs the `TRINO` scope, since the gateway connects to Trino as the key's user.
