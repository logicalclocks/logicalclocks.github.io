---
description: Reference of the checks a semantic project's build runs on its knowledge YAML and saved queries, with the rule each issue carries, what it reports, and the limits of a semantic project.
---

# Validation Rules { #semantic-validation-rules }

A build reads the definition files, binds each dataset to a feature group, loads the definitions into MetricFlow, and then compiles every definition once, in a query that reads it, so that a mistake MetricFlow would find only when a query reads it is an error at its file and line.
Each problem is an issue with a level, a rule, the file and line, and the element, as [Compile and builds][semantic-builds-compile] shows.
An `ERROR` makes the build `INVALID`, so the last valid build keeps answering queries; a `WARNING` does not.

## Rules { #semantic-validation-hopsworks }

Every issue is an `ERROR` unless the table says `WARNING`.

| `RULE` | Reports |
| --- | --- |
| `TOO_MANY_FILES`, `FILE_TOO_LARGE`, `FILES_TOO_LARGE` | More than 1,000 YAML files, saved queries and markdown pages under the root path, a file over 1 MiB, or files over 32 MiB in all, see [Project layout][semantic-define-layout]. |
| `YAML_SYNTAX` | A YAML file with a `knowledge:` key or a MetricFlow v1 key that does not parse as YAML, YAML anchors and aliases, or nesting deeper than 32 levels. |
| `NO_DEFINITIONS` | No file under the root path declares anything under a top-level `knowledge:` key. |
| `UNSUPPORTED_FORMAT` | A MetricFlow v1 definition: a `semantic_manifest.json`, or YAML with a top-level `semantic_models:`, `metrics:` or `saved_queries:` key. |
| `KNOWLEDGE` | A `knowledge:` that is not a mapping of collections, a collection that is not a list, or an entry without a `name`. |
| `UNKNOWN_KEY` | A collection under `knowledge:` other than `datasets`, `entities`, `constellations` and `pages`, such as ``` `knowledge.cubes` is not a collection ```. |
| `UNSUPPORTED` | `permissions` or `policy` on an object or field, a `policies` or `indexes` collection, or dataset `parameters`, see [What is refused][semantic-define-refused]. |
| `UNSUPPORTED_SOURCE` | A dataset `source` that is not `ref('<feature group>')`. |
| `NAMING` | A name that does not start with a lowercase letter, holds anything but lowercase letters, digits and `_`, or is longer than 100 characters, see [Names][semantic-define-names]. |
| `UNIQUE_NAMES` | A table name declared as two kinds, such as a constellation and a dataset, or a saved query named as a table; a dataset with a source in more than one file. |
| `LIMIT` | More tables, fields or saved queries than a semantic project may define, see [Limits][semantic-validation-limits]. |
| `RELATION` | A dataset whose feature group does not exist, at the version `meta.hopsworks` pins, or is in a feature store neither the project's nor shared with it; a dataset no file gives a source, see [Bind a dataset to a feature group][semantic-define-binding]; a feature group whose features are named unlike its columns, and whose table, feature or column names hold `{{`, `{%` or `{#`, see [Mounted tables][semantic-define-mounted]. |
| `DEFINITIONS` | What MetricFlow refuses when it loads the definitions, with its message: an unknown key, such as ``unknown field `grain` ``, or SQL that does not parse, such as `Failed to parse 'COUNT(*'`. |
| `REFERENCE` | A relationship whose target is not declared; a fact or an entity source that is not a declared dataset. |
| `EXPR` | A definition that does not compile in a query that reads it, or reads a column its feature group does not have, such as `SUM(amont)`; an expression that reads a table itself; an expression past the statement limits of [Limits][semantic-query-limits], more than 5,000 expressions, 256 levels of nesting or 32 tables and subqueries, as `the expression is too large: ...`, or a check of it that takes more than 15 seconds to compile. |
| `INTEGER_DIVISION` | A `WARNING`: a calculation or metric that divides whole numbers, such as two counts, whose fraction Trino drops, see [Ratios][semantic-complex-ratios]. |
| `CHECK_BUDGET` | A `WARNING`: checking stopped after 60 seconds, or sooner to keep time for the saved queries, and names how many definitions it did not check; a mistake in one of them shows when a query reads it. |
| `SAVED_QUERY` | A saved query whose header cannot be read, which holds no query, does not compile, is past the statement limits of [Limits][semantic-query-limits], reads another saved query, reads a table of no dataset, or returns two columns of one name, see [Define a saved query][semantic-saved-queries-define]. |
| `BUILD_TOO_LARGE` | The build ran out of time, 10 seconds before the semantic gateway's build timeout, 100 seconds by default, and stopped: the only issue, naming the step it reached, such as ``the build stopped while compiling saved query `revenue_by_country` after 100 seconds``. Also, beside the other issues, when a check or a saved query stopped part way, as one that takes more than 15 seconds to compile does. Split the semantic project, or remove definitions or saved queries. |
| `TOO_MANY_METRICS` | More metrics, saved queries and exports together than the cluster allows a build, 6,000 by default: the only error, naming each count and the limit. Split the definitions over several semantic projects, or ask an administrator to raise the limit, see [Metrics per build][semantic-admin-max-metrics]. |
| `EXPORT`, `EXPORT_TARGET`, `EXPORT_SCHEDULE`, `EXPORT_LOOKBACK`, `EXPORT_KEYS` | A saved query's export, see [Validation of exports][semantic-exports-validation]. |
| `METRIC_TAGS_NOT_A_MAP`, `METRIC_TAG_UNKNOWN_SCHEMA`, `METRIC_TAG_INVALID_VALUE`, `METRIC_TAG_MANDATORY_MISSING` | A metric's tags, see [Tag a metric][semantic-tags-metrics]. |
| `SAVED_QUERY_TAGS_NOT_A_MAP`, `SAVED_QUERY_TAG_UNKNOWN_SCHEMA`, `SAVED_QUERY_TAG_INVALID_VALUE` | A saved query's tags, checked as a metric's are. |
| `TOO_MANY_ISSUES` | More than 1,000 errors or 1,000 warnings: the first 1,000 of each are listed, then one issue says how many more were found. An `ERROR` also when the issues take more room than a build stores, 4 MiB; the leading issues are kept and the build is `INVALID`. |
| `ANSWER_TOO_LARGE` | The build's answer, which holds the definitions and every issue found in them, is larger than 64 MiB, or 8 MiB for the editor's validation. Split the definitions over more than one semantic project. |
| `COMPILE_FAILED` | The compile stopped without recording why, for example because its Hopsworks instance restarted, or the semantic gateway did not answer; compile again. |

An issue's element names the definition at fault: `dataset:orders`, `calculation:orders.revenue`, `relationship:customers.region`, `attribute:customer.country`, `role:sales.order_id`, `metric:sales.paid`, `constellation:sales`, `entity:customer` or `saved_query:revenue_by_country`.

## Limits { #semantic-validation-limits }

A semantic project defines at most, over all its files:

| Element | Most |
| --- | --- |
| Datasets, entities and constellations | 2,000 |
| Fields: calculations, relationships, attributes, metrics and roles | 50,000 |
| Saved queries | 1,000 |
| Metrics, saved queries and exports together | 6,000, the cluster variable `max_metrics_per_build` |

The first element over one of the first three limits is a `LIMIT` error, and the build reads no more of its kind; a build past the last is `INVALID` with a `TOO_MANY_METRICS` error.
A build lists at most 1,000 errors and 1,000 warnings; a build's error and warning counts count every issue found, and can be larger than the list.
The files under the root path are limited too, see [Project layout][semantic-define-layout].

`hops semantic build <name> <id>`, `SemanticProject.get_build(id).issues` and **View issues** on the **Builds** card list a build's issues.
