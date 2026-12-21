---
description: Documentation on how to ingest data from a data source into a new feature group using dltHub in Hopsworks.
---

# How to ingest data into a Feature Group with dltHub { #ingest-data-with-dlthub }

## Introduction

Hopsworks can copy data from an existing data source into a new managed feature group using dltHub.
This workflow creates:

- A new feature group in Hopsworks.
- An ingestion job that copies data from the selected source into that feature group.

This is different from creating an external feature group.
An external feature group keeps the data in the source system, while the dltHub ingestion flow copies the data into Hopsworks.

!!! note
    You can configure this workflow both in the Hopsworks UI and with the Hopsworks Python APIs.

## When to use this workflow

Use `Ingest Data to New Feature Group` when you want to:

- Copy data from source into Hopsworks.
- Schedule recurring ingestion jobs.
- Use incremental loading for supported source types.

## Supported source types

This ingestion flow supports multiple data sources:

- SQL-like sources can either create an external feature group or ingest data into a new feature group.
- A SQL-like source is ingested from a table or from a SQL query, see [Ingest from a SQL query][ingest-from-a-sql-query].
- The SQL family currently includes Snowflake, BigQuery, Redshift, generic JDBC (MySQL, PostgreSQL, Oracle, SQL Server), and SAP HANA.
- A [Hopsworks][data-source-hopsworks] source copies a feature group from another Hopsworks cluster, with full or incremental loads.
- CRM, [Google Sheets][data-source-google-sheets] and REST API sources use the ingestion path only.
- Incremental loading is available for SQL and REST API sources.
- CRM and Google Sheets sources currently use full-load ingestion.
- S3, GCS and ADLS object stores are not table sources of this flow; the same job copies their files into a dataset instead, see [Copy files from S3, GCS or ADLS into a dataset][files-ingestion].

## Step 1: Open the Data Source and start Feature Group creation

Navigate to the data source you want to use and start the feature-group creation flow from the UI.

For SQL-based sources, open the data source, click `Next: Select Tables`, select a database and a table, then choose `Ingest Data to New Feature Group`.
To ingest the result of a query instead of a whole table, use the `Query` tab, see [Ingest from a SQL query][ingest-from-a-sql-query].
Once the ingest option is selected, the column table gains a `Partition key` column and an `Add a feature` button for features that do not exist in the source; the transformation script computes their values.

<figure markdown>
  ![dltHub SQL Feature Group Selection](../../../assets/images/guides/fs/feature_group/dlthub_select_sql_table.png)
  <figcaption>Select a source table, set the keys and choose Ingest Data to New Feature Group</figcaption>
</figure>

### Ingest from a SQL query { #ingest-from-a-sql-query }

A SQL-like source can also be ingested from a SQL query, for example to keep only some rows, join two tables or rename columns, without creating a view in the source database.
This is useful for databases where Hopsworks lists tables only, such as Oracle and SAP HANA.

1. Open the data source, click `Next: Select Tables` and switch to the `Query` tab.
2. Write the query in the `SQL Query` box and click `Fetch Schema`.
   Hopsworks runs the query to read its columns and a preview of its rows.
3. Choose `Ingest Data to New Feature Group` and configure the feature group schema as in [Step 2](#step-2-configure-the-feature-group-schema).

The ingestion job runs the query against the database configured in the data source, the same one `Fetch Schema` used, so qualify tables of other schemas or databases in the query itself.
A feature group is ingested from either a table or a query, never both.
The query must be a single `SELECT` or `WITH` statement.
This check catches mistakes; it does not stop every statement that writes, so give a data source that other members use a database user with read-only privileges.
Give each result column a unique name, for example with `AS` for the `id` of both sides of a join, since the job refuses a query that returns two columns with the same name rather than guess which is which.

A full load runs the query as written.
An incremental load, or a full load with a source cursor field, wraps the query in a derived table and filters the cursor field over its result, so:

- The query must return the source cursor field as one of its columns.
- SQL Server and Teradata reject an `ORDER BY` inside a derived table, and SQL Server rejects a `WITH` clause there; leave them out of a query loaded incrementally or with a source cursor field, since the ingested rows are not ordered anyway.

Each feature group ingested from a query keeps its own progress, so two feature groups can load different queries over the same table independently.

For CRM sources, choose the source resource, click `Fetch Schema` and then configure the feature schema for the new feature group the same way.

For Google Sheets sources, enter the spreadsheet ID if the data source has none, click `Discover sheets`, and select the tabs to ingest; each tab becomes a resource whose schema you fetch like a CRM resource.

For REST API sources, first configure the endpoint before fetching the schema.

### REST endpoint pagination

REST sources require endpoint configuration up front so Hopsworks can fetch the schema correctly.
In this step, define:

- **Resource**: Any unique identifier for the endpoint.
- **Relative URL**: The endpoint path relative to the configured REST data source base URL.
- **Request Parameters**: Optional query parameters sent with the request.
- **Pagination Configuration**: The pagination mode and its parameters, if the API returns paged results.

The REST pagination form supports these modes:

- `NONE`
- `HEADER_CURSOR`
- `HEADER_LINK`
- `JSON_CURSOR`
- `JSON_LINK`
- `OFFSET`
- `PAGE_NUMBER`
- `SINGLE_PAGE`

For example, `PAGE_NUMBER` pagination exposes:

- **Page Parameter Name**: Name of the request parameter that contains the page number.
- **Base Page**: Starting page number used by the API, for example `0` or `1`.
- **Total Pages Path**: Response path containing the total number of pages.

<figure markdown>
  ![dltHub REST Page Number Pagination](../../../assets/images/guides/fs/feature_group/dlthub_rest_page_number_pagination.png)
  <figcaption>REST API pagination configuration using PAGE_NUMBER</figcaption>
</figure>

Other pagination modes expose their own source-specific fields in the form:

- `OFFSET`: offset parameter name, limit parameter name, limit value, total-items path, and has-more path.
- `JSON_CURSOR`: cursor parameter name and cursor path.
- `HEADER_CURSOR`: cursor header key and cursor path.
- `HEADER_LINK`: next-link header key.
- `JSON_LINK`: next URL path.

For more details on how these pagination strategies work in dltHub, see the [dltHub REST API pagination documentation](https://dlthub.com/docs/dlt-ecosystem/verified-sources/rest_api/basic#pagination).

## Step 2: Configure the feature group schema

After fetching metadata from the source, Hopsworks shows the feature selection table.
At this stage you can:

- Set the **Feature Group Name**.
- Include or exclude columns.
- Edit feature names and data types.
- Mark one or more features as **Primary key**.
- Optionally select a **Partition key**.
- Optionally select an **Event time** column.
- Choose the **Storage** the rows are written to and, for online storage, the **TTL**, see [Storage][dlthub-ingestion-storage].
- Preview metadata and preview data before continuing.

When you are ready, click `Next: Configure Ingestion Job`.

!!! note
    `Create External Feature Group` is not supported for CRM, Google Sheets and REST connectors.

!!! note
    For CRM, Google Sheets and REST sources, schema fetching reads only a small sample of records from the source.
    Hopsworks uses this sample to infer the feature-group schema before you create the ingestion job.

## Step 3: Configure the dltHub ingestion job

The next page configures the ingestion job that will populate the feature group.

<figure markdown>
  ![dltHub SQL Job Configuration](../../../assets/images/guides/fs/feature_group/dlthub_configure_job_sql.png)
  <figcaption>Configure the dltHub ingestion job: job settings, transformation, resources and loading strategy</figcaption>
</figure>

### Common job settings

The following fields are available in the job configuration:

- **Job Name**: Name of the ingestion job created in Hopsworks.
- **Source Read Parallelism**: Number of parallel readers that pull data from the source database or API. Increase it to speed up ingestion if the source can handle the extra load.
- **Data processing parallelism**: Number of parallel processes that prepare and transform data before loading it into the feature group. Increase it if processing is slow and CPU is available.
- **Destination Write Batch Size**: Number of records written to the feature group in each batch during ingestion.
- **Max Write Batch Size (MB)**: Maximum file size, in megabytes, when writing data to the feature group.
- **Write Mode**: Controls whether incoming data is appended as-is or merged with existing rows using the primary key.
- **Environment**: Python environment the job runs in, `dlthub-ingestion-pipeline` by default.
- **Start the job after creation**: Starts the ingestion job immediately after the resources are created.
- **Data Transformation**: Optional Python script, picked from the project or uploaded, that transforms rows before they are written and computes any extra features added to the schema.
- **Memory (in MB)** and **CPU Cores**: Resources allocated to the ingestion job; `Estimate resources` proposes values from the source size.
- **Schedule**: Optional recurring schedule for future ingestion runs.
- **Alerts**: Optional alerting configuration for the ingestion job.

### SQL-only settings

For SQL sources, the job configuration also includes:

- **Source Read Batch Size**: Number of records fetched per read from the SQL source.
- **Source Table Partitions**: Number of partitions used when reading from SQL sources. For very large tables, increase this value to split the read into smaller chunks that fit the allocated memory.

These options control how data is read from the source table during ingestion.

### Write modes

Two write modes are available:

- **APPEND**: Appends new data without merging with existing rows. This greatly speeds up writes and uses less memory, but can result in duplicate rows. If you are ingesting a large amount of data, this is the recommended mode and duplicates can be handled later in a separate pipeline step.
- **MERGE**: Merges incoming data with existing rows using the feature-group primary key. This avoids duplicate rows, but slows down ingestion and requires more memory, especially for large ingestions. Use it when ingesting smaller amounts of data.

### Storage { #dlthub-ingestion-storage }

Each table of an ingestion job writes its rows to one of three storages:

| Storage | UI option | Feature group | Rows are written to |
| --- | --- | --- | --- |
| `OFFLINE` | `Offline` | Offline | The offline Delta table. |
| `ONLINE_AND_OFFLINE` | `Online and offline` | Online-enabled | The online store and the offline Delta table. |
| `ONLINE` | `Online only` | Online-enabled | The online store only; the offline table is left as it is, empty for a new feature group. |

In the UI, an online option creates the feature group online-enabled.
In the Python API, a table with no storage set writes where its feature group stores rows: offline for an offline feature group, online and offline for an online-enabled one.
Saving a job whose storage does not match its feature group fails with error code 130109, for example `ONLINE` for a feature group that is not online-enabled.

Changing a table's storage on an existing feature group keeps the rows already written.
After a change from `ONLINE_AND_OFFLINE` to `ONLINE`, the offline table keeps the rows of the earlier runs, and readers of the offline table still see them.
After a change from `ONLINE` to `ONLINE_AND_OFFLINE`, an incremental run continues from its checkpoint and writes only newer rows offline; run a full load to fill the offline table with the rows the source already had.

Online rows expire with the feature group's [TTL][feature-group-ttl-usage-guide], which needs an event time: a row is removed from the online store once its event time is older than the TTL.
In the UI, `TTL` is checked when you choose an online storage for a table that has a `timestamp` column, with `Expire after` set to 30 days, since the online store expires rows by a timestamp event time only.
`Add descriptions` also picks the `Event time` feature and estimates `Expire after` from the table name and the description it writes.
Change the TTL, or uncheck it, before you create the feature group.
Without a TTL, online rows stay until they are deleted, and the online table grows up to the project's online storage quota, if one is set.
A full load empties the online table before it writes, see [Full load](#full-load).

!!! note "Jobs in a customized environment"
    Writing to the online store needs the ingestion image of Hopsworks 5.3 or later.
    If a table writes online storage and the job runs in an environment that was customized on an earlier version, the execution fails before writing anything, with error code 130108.
    Recreate the environment from the current base image.

### Several tables in one job

When two or more tables are set to ingest into new feature groups, the wizard creates one ingestion job for all of them.
The job name, environment, schedule and `Start the job after creation` are set once, above the tables.
Each table is a row of the `Tables` card and is copied by its own worker pod.
Click `Configure` on a row to set the table's loading strategy, transformation, write mode, tuning and resources.
In the `Execution` card, choose `Sequential` to copy the tables one after another, or `Parallel` to copy `Tables at a time` of them together.
The card also shows the peak resources the job can use at once.

## Step 4: Choose a loading strategy

The `Loading Strategy` section controls whether the pipeline reads the entire source or only new data.

The following strategies are available in the UI:

- `FULL_LOAD`
- `INCREMENTAL_ID`
- `INCREMENTAL_TIMESTAMP`
- `INCREMENTAL_DATE`

--8<-- "user_guides/fs/feature_group/ingest_with_dlthub/loading-strategies.html"

### Full load

`FULL_LOAD` is available for all sources in this workflow.
With a full load, the ingestion job reads the complete dataset from the source and writes it again to the destination feature group.

In practice, this means the rows of the target feature group's offline table are replaced by the rows the source has at the time of the run.
Rows that were deleted from the source are gone from the offline table after the run, and a source that returns no rows leaves it empty.

A full load into online storage also deletes every row of the feature group's online table, in batches, before it writes the first new row, and a source that returns no rows leaves the online table empty too.
A row that the source no longer has is gone from the online store after the run, and the online table itself is kept.
A table with `ONLINE` storage writes its online rows only and leaves the offline table as it is: empty for a new feature group, with the rows of earlier runs for one that was written offline before.
Deleting the online rows needs the Data owner role of the project: a full load into online storage started by another member fails with error code 130110 before anything changes.

The feature group itself is kept: it has the same ID, commit history and statistics after the run, and feature views built on it keep working.
Feature groups created for ingestion are stored as Delta tables, which is what makes replacing the rows in place possible.
A feature group that is not a Delta table, for example one created with another format before Hopsworks 5.3, is still deleted and created again by a full load, which fails if a feature view uses it.

!!! warning "A full load is not atomic"
    The job writes the source in batches.
    The first batch replaces all rows of the feature group, and each later batch is added to it.
    While the job is running, readers see only the batches written so far.
    If the job fails after the first batch, the feature group is left with the batches written before the failure, not with the rows of the previous run.
    Run the job again to complete the load; the next run starts by replacing all rows again.
    Avoid creating training data from the feature group while a full load into it is running or after one has failed.

A full load cannot run at the same time as another ingestion into the same feature group, and the other way round.
The second execution fails with a message naming the one that is already running.

!!! note "Jobs in a customized environment"
    Replacing rows in place needs the ingestion image of Hopsworks 5.3 or later.
    If the job runs in an environment that was customized on an earlier version, the execution fails before writing anything and asks you to recreate the environment from the current base image.

Use `FULL_LOAD` when you want the feature group to be a complete copy of the source at the time of ingestion, rather than an incremental continuation of previous runs.
This is useful when:

- The source does not provide a reliable incremental cursor.
- You want the offline table to match the source exactly, including deletions.
- The source data can change retroactively and you want to re-sync the full table or endpoint.

Because a full load rewrites the destination dataset, it is typically more expensive than incremental ingestion for large sources.
For recurring pipelines, prefer an incremental strategy when the source supports it and when you only need newly added or updated records.

For SQL sources, you can also optionally define:

- **Source Cursor Field**: A field used to efficiently synchronize only new or changed data from the source into the destination feature group.
- **Initial Value**: Starting value for the selected source cursor field.

This can be used to split or optimize the load when the source table has a monotonic column, even though the ingestion mode remains a full refresh of the feature group.

### Incremental loading

Incremental loading is available for SQL and REST API sources.
With incremental loading, the ingestion job does not re-copy the full source on every run.
Instead, it keeps track of a cursor value and only fetches records that are newer than, or come after, the last processed value.

This makes incremental loading the preferred option for recurring ingestion jobs when the source exposes a stable field that can be used to identify new or updated data.
Typical cursor fields are:

- Increasing numeric identifiers.
- Update timestamps.
- Event dates.

Compared to `FULL_LOAD`, incremental loading typically:

- Reduces the amount of data read from the source.
- Shortens ingestion time.
- Lowers resource usage.
- Avoids rebuilding the destination feature group from scratch on every run.

To work reliably, the selected cursor field should be monotonic or consistently ordered for the records you want to ingest.
For a feature group ingested from a SQL query, the cursor field is a column of the query's result.
If the source does not provide such a field, `FULL_LOAD` is usually the safer option.

The common incremental field is:

- **Source Cursor Field**: A field used to efficiently synchronize only new or changed data from the source into the destination feature group.

Depending on the strategy, you must also define:

- **INCREMENTAL_ID**: **Initial Value**, the numeric starting value for incremental reads.
- **INCREMENTAL_TIMESTAMP**: **Initial Value**, the starting Unix timestamp for incremental reads.
- **INCREMENTAL_DATE**: **Initial Date**, the starting date and time for incremental reads.

The initial value defines where the first run starts.
After that, subsequent runs continue from the last successfully processed cursor value.

For REST API sources, incremental loading also requires:

- **REST Filter Param**: The actual API parameter used to request only new data since the last run, for example `start_date`, `updated_at`, or `since`.

Choose the incremental strategy that matches the source cursor type:

- `INCREMENTAL_ID` for sources with increasing numeric identifiers.
- `INCREMENTAL_TIMESTAMP` for sources that expose Unix timestamps.
- `INCREMENTAL_DATE` for sources that filter by date or datetime values.

<figure markdown>
  ![dltHub incremental loading](../../../assets/images/guides/fs/feature_group/dlthub_configure_job_incremental.png)
  <figcaption>Incremental loading by id, with tid as the source cursor field</figcaption>
</figure>

## Step 5: Review and create

After configuring the ingestion job, click `Next: Review Configuration`.
The review dialog shows:

- The source schema, table, connector, or resource.
- The final feature group name.
- Whether sink ingestion is enabled.
- The ingestion job name.
- The number of selected features.

You can still edit the feature-group name and ingestion-job name in this step before creating the resources.

<figure markdown>
  ![dltHub Review Configuration](../../../assets/images/guides/fs/feature_group/dlthub_review_modal.png)
  <figcaption>Review the feature group and ingestion job before creation</figcaption>
</figure>

Click `Create` to create the feature group and the dltHub ingestion job.

## Result

After creation:

- The feature group is registered in Hopsworks.
- The ingestion job is available under project jobs.
- If `Start the job after creation` is enabled, the initial ingestion starts immediately.
- If a schedule is configured, future synchronizations will run automatically.

## Next Steps

- Use the [Feature Group creation guide][create-feature-group] to understand managed feature groups in more detail.
- Use the [External Feature Group guide][create-external-feature-group] if you want to query the source in place without copying data into Hopsworks.
- Use the [Online Ingestion Observability guide][online-ingestion-observability] to monitor ingestion behavior for online-enabled feature groups.

## API support

You can also configure data source ingestion programmatically with the Hopsworks Python APIs.
This is done by creating a sink-enabled feature group and passing a sink job configuration, including loading strategy and, for REST sources, endpoint and pagination settings.
For a SQL source, the data source names either a database and a table, such as one returned by `get_tables()`, or a SQL `query`, never both.
A data source with both a table and a query is rejected with error code 270136, because it is ambiguous which of them to ingest.

### Example: create a sink-enabled feature group

```python
from hopsworks_common.core import sink_job_configuration

fs = project.get_feature_store()
data_source = fs.get_data_source("my_sql_source").get_tables()[0]
data = data_source.get_data(use_cached=False)

sink_job_conf = sink_job_configuration.SinkJobConfiguration(
    name="sql_to_fg_ingestion",
    write_mode=sink_job_configuration.WriteMode.APPEND,
)

fg = fs.get_or_create_feature_group(
    name="transactions_fg",
    version=1,
    description="Managed feature group populated from a data source.",
    primary_key=[data.features[0]["name"]],
    features=data.features,
    data_source=data_source,
    time_travel_format="DELTA",
    sink_enabled=True,
    sink_job_conf=sink_job_conf,
)
fg.save()

# Run the ingestion job
fg.sink_job.run(await_termination=True)
```

### Example: ingest the result of a SQL query

```python
from hopsworks_common.core import sink_job_configuration
from hsfs.core import data_source as ds

fs = project.get_feature_store()
parent_data_source = fs.get_data_source("my_sql_source")

query_data_source = ds.DataSource(
    query="SELECT id, amount, created_at FROM sales.orders WHERE status = 'PAID'",
    storage_connector=parent_data_source.storage_connector,
)
data = query_data_source.get_data(use_cached=False)

loading_config = sink_job_configuration.LoadingConfig(
    loading_strategy=sink_job_configuration.LoadingStrategy.INCREMENTAL_ID,
    source_cursor_field="id",
    initial_value=0,
)

fg = fs.get_or_create_feature_group(
    name="paid_orders_fg",
    version=1,
    description="Managed feature group populated from a SQL query.",
    primary_key=["id"],
    features=data.features,
    data_source=query_data_source,
    time_travel_format="DELTA",
    sink_enabled=True,
    sink_job_conf=sink_job_configuration.SinkJobConfiguration(
        name="paid_orders_ingestion",
        loading_config=loading_config,
    ),
)
fg.save()

fg.sink_job.run(await_termination=True)
```

### Example: ingest into the online store

An online-enabled feature group with no storage set gets its rows in the online store and the offline Delta table.
`ttl` takes seconds or a `timedelta`, counted from the `event_time` of each row.

```python
fs = project.get_feature_store()
data_source = fs.get_data_source("my_sql_source").get_tables()[0]
data = data_source.get_data(use_cached=False)

fg = fs.get_or_create_feature_group(
    name="customers_fg",
    version=1,
    primary_key=["customer_id"],
    event_time="updated_at",
    features=data.features,
    data_source=data_source,
    time_travel_format="DELTA",
    online_enabled=True,
    ttl=7 * 24 * 3600,
    sink_enabled=True,
)
fg.save()

fg.sink_job.run(await_termination=True)
```

To write the online store only, set `storage` in the sink job configuration:

```python
from hopsworks_common.core import sink_job_configuration

fg = fs.get_or_create_feature_group(
    name="customers_online_fg",
    version=1,
    primary_key=["customer_id"],
    event_time="updated_at",
    features=data.features,
    data_source=data_source,
    time_travel_format="DELTA",
    online_enabled=True,
    ttl=3600,
    sink_enabled=True,
    sink_job_conf=sink_job_configuration.SinkJobConfiguration(
        name="customers_online_ingestion",
        storage=sink_job_configuration.IngestionStorage.ONLINE,
    ),
)
fg.save()
```

`storage` also takes the strings `"OFFLINE"`, `"ONLINE_AND_OFFLINE"` and `"ONLINE"`.
In a job with several tables, each table has its own storage: pass `storage` in the `sink_job_conf` of each feature group created with `sink_job=`, or to [`MultiTableIngestionJob.add_target`][hsfs.core.multi_table_ingestion.MultiTableIngestionJob.add_target].

### Example: REST ingestion with incremental loading

```python
from hopsworks_common.core import rest_endpoint, sink_job_configuration
from hsfs.core import data_source as ds

fs = project.get_feature_store()
parent_data_source = fs.get_data_source("my_rest_source")

endpoint_config = rest_endpoint.RestEndpointConfig(
    relative_url="/transactions",
    query_params={"page_size": 100},
    pagination_config=rest_endpoint.PageNumberPaginationConfig(
        base_page=1,
        page_param="page",
        total_path="total",
        stop_after_empty_page=True,
    ),
)

rest_data_source = ds.DataSource(
    table="transactions_rest",
    rest_endpoint=endpoint_config,
    storage_connector=parent_data_source.storage_connector,
)

rest_data = rest_data_source.get_data(use_cached=False)

loading_config = sink_job_configuration.LoadingConfig(
    loading_strategy=sink_job_configuration.LoadingStrategy.INCREMENTAL_DATE,
    source_cursor_field="timestamp",
    initial_value="2024-01-01T00:00:00Z",
    rest_filter_param="start_time",
)

sink_job_conf = sink_job_configuration.SinkJobConfiguration(
    name="rest_to_fg_ingestion",
    loading_config=loading_config,
)

fg = fs.get_or_create_feature_group(
    name="transactions_rest_fg",
    version=1,
    description="Managed feature group populated from a REST source.",
    primary_key=["id"],
    features=rest_data.features,
    data_source=rest_data_source,
    time_travel_format="DELTA",
    sink_enabled=True,
    sink_job_conf=sink_job_conf,
)
fg.save()
```
