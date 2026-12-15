---
description: Documentation on how to create an external feature group in Hopsworks and the different APIs available to interact with them.
---

# How to create an External Feature Group { #create-external-feature-group }

## Introduction

In this guide you will learn how to create and register an external feature group with Hopsworks.
This guide covers creating an external feature group using the Hopsworks APIs as well as the user interface.

## Prerequisites

Before you begin this guide we suggest you read the [External Feature Group](../../../concepts/fs/feature_group/external_fg.md) concept page to understand what a feature group is and how it fits in the ML pipeline.

## Create using the Hopsworks APIs

### Retrieve the Data Source

To create an external feature group using the Hopsworks APIs you need to provide an existing [data source](../data_source/index.md).

=== "Python"

    ```python
    ds = feature_store.get_data_source("data_source_name")
    ```

### Create an External Feature Group

The first step is to instantiate the metadata through the `create_external_feature_group` method.
Once you have defined the metadata, you can
[persist the metadata and create the feature group](#register-the-metadata) in Hopsworks by calling `fg.save()`.

#### SQL based external feature group

=== "Python"

    ```python
    query = """
        SELECT TO_NUMERIC(ss_store_sk) AS ss_store_sk
            , AVG(ss_net_profit) AS avg_ss_net_profit
            , SUM(ss_net_profit) AS total_ss_net_profit
            , AVG(ss_list_price) AS avg_ss_list_price
            , AVG(ss_coupon_amt) AS avg_ss_coupon_amt
            , sale_date
            , ss_store_sk
        FROM STORE_SALES
        GROUP BY ss_store_sk, sales_date
    """

    fg = feature_store.create_external_feature_group(
        name="sales",
        version=1,
        description="Physical shop sales features",
        query=query,
        data_source=ds,
        primary_key=["ss_store_sk"],
        event_time="sale_date",
    )

    fg.save()
    ```

#### Data Lake based external feature group

=== "Python"

    ```python
    fg = feature_store.create_external_feature_group(
        name="sales",
        version=1,
        description="Physical shop sales features",
        data_format="parquet",
        data_source=ds,
        primary_key=["ss_store_sk"],
        event_time="sale_date",
    )

    fg.save()
    ```

You can read the full [`FeatureStore.create_external_feature_group`][hsfs.feature_store.FeatureStore.create_external_feature_group] documentation for more details.
`name` is a mandatory parameter of the `create_external_feature_group` and represents the name of the feature group.

The version number is optional, if you don't specify the version number the APIs will create a new version by default with a version number equals to the highest existing version number plus one.

If the data source is defined for a data warehouse (e.g., JDBC, Snowflake, Redshift) you need to provide a SQL statement that will be executed to compute the features.
If the data source is defined for a data lake, the location of the data as well as the format need to be provided.

Additionally we specify which columns of the DataFrame will be used as primary key, and event time.
Composite primary keys are also supported.

### Register the metadata

In the snippet above it's important that the created metadata object gets registered in Hopsworks.
To do so, you should invoke the `save` method:

=== "Python"

    ```python
    fg.save()
    ```

### Enable online storage

You can enable online storage for external feature groups, however, the sync from the external storage to Hopsworks online storage is not automatic and needs to be setup manually.
For an external feature group to be available online, during the creation of the feature group, the `online_enabled` option needs to be set to `True`.

=== "Python"

    ```python
    external_fg = fs.create_external_feature_group(
        name="sales",
        version=1,
        description="Physical shop sales features",
        query=query,
        data_source=ds,
        primary_key=["ss_store_sk"],
        event_time="sale_date",
        online_enabled=True,
    )
    external_fg.save()

    # read from external storage and filter data to sync to online
    df = external_fg.read().filter(external_fg.customer_status == "active")

    # insert to online storage
    external_fg.insert(df)
    ```

The `insert()` method takes a DataFrame as parameter and writes it _only_ to the online feature store.
Users can select which subset of the feature group data they want to make available on the online feature store by using the [query APIs][hsfs.constructor.query.Query].
In a backfill run, or a scheduled run of a job with the [time window turned on][turn-the-window-on-for-a-job], `read()` on an external feature group with an event time returns only the rows whose event time falls in the run's window, from `HOPS_START_TIME` to `HOPS_END_TIME`.
Pass `all_rows=True` to `read()` to ignore that window.

### Limitations

Hopsworks Feature Store does not support time-travel queries on external feature groups.

With the Python engine, `.read()` and `.show()` read an external feature group through the ArrowFlight Server with DuckDB, which Hopsworks enables by default.
This supports external feature groups on Snowflake, BigQuery, Redshift, SQL databases (MySQL, PostgreSQL, Oracle, SQL Server and the other SQL database types), SAP HANA, Unity Catalog, MongoDB, Elasticsearch, another Hopsworks cluster, S3, GCS and AWS Glue.
Nevertheless, external feature groups defined top of any data source can be used to create a training dataset from a Python environment invoking one of the following methods: [`FeatureView.create_training_data`][hsfs.feature_view.FeatureView.create_training_data], [`FeatureView.create_train_test_split`][hsfs.feature_view.FeatureView.create_train_test_split] or [`FeatureView.create_train_validation_test_split`][hsfs.feature_view.FeatureView.create_train_validation_test_split].
A training dataset with splits, transformation functions, a format other than Parquet or its own sink is materialized by a Spark job, and Spark cannot read a Hopsworks data source.
For an external feature group on another Hopsworks cluster, use `create_training_data` without those, which the ArrowFlight Server materializes, or copy the remote feature group into a feature group of this cluster with a [dltHub ingestion job][ingest-data-with-dlthub] first.

!!! api "API reference"

    - <code class="doc-symbol doc-symbol-method"></code> [`FeatureStore.get_data_source`][hsfs.feature_store.FeatureStore.get_data_source]
    - <code class="doc-symbol doc-symbol-method"></code> [`FeatureStore.create_external_feature_group`][hsfs.feature_store.FeatureStore.create_external_feature_group]
    - <code class="doc-symbol doc-symbol-class"></code> [`ExternalFeatureGroup`][hsfs.feature_group.ExternalFeatureGroup]
        - <code class="doc-symbol doc-symbol-method"></code> [`save`][hsfs.feature_group.ExternalFeatureGroup.save]
        - <code class="doc-symbol doc-symbol-method"></code> [`insert`][hsfs.feature_group.ExternalFeatureGroup.insert]
        - <code class="doc-symbol doc-symbol-method"></code> [`read`][hsfs.feature_group.ExternalFeatureGroup.read]

    <a class="hops-api-cta" href="../../../../python-api/hopsworks/">Browse the full Python API :material-arrow-right:</a>

## Create using the UI

You can also create a new feature group through the UI.
For this, navigate to the `Data Sources` section and make sure you have a data source for the desired platform, or create a [new](../data_source/index.md) one.
Table browsing is available for database and warehouse sources such as Snowflake, BigQuery, Redshift and SQL databases; the built-in HopsFS and JDBC sources of a project do not offer it.

<p align="center">
  <figure>
    <img src="../../../../assets/images/guides/fs/data_source/data_source.png" alt="Data Sources list">
  </figure>
</p>

Open such a data source, `transactions_mysql` in the figure, with the pencil at the end of its row and click `Next: Select Tables` at the bottom of the form.

<p align="center">
  <figure>
    <img src="../../../../assets/images/guides/fs/data_source/edit.png" alt="Edit data source form with the Next: Select Tables button">
  </figure>
</p>

In the UI you can either select one or more tables or define a custom SQL query.

### Option A: Select tables

The database navigation structure depends on your specific data source.
You'll navigate through the appropriate hierarchy for your platform, such as Database → Schema → Table for Snowflake, or Project → Dataset → Table for BigQuery.

Select one or more tables. For each selected table, you must designate one or more columns as primary keys before proceeding.
You can also optionally select a single column as the event time for the row (supported types are timestamp, date and bigint), and edit names and data types of the individual columns you want to include.
`Preview Metadata` and `Preview Data` show the source schema and a sample of rows before you commit to anything.

<p align="center">
  <figure>
    <img src="../../../../assets/images/guides/fs/data_source/configure_feature_group_table.png" alt="Select a table in the data source and configure its columns">
  </figure>
</p>

### Option B: Define a SQL query

Instead of selecting a table, you can write a custom SQL query to define the feature group.
This is useful when you need to join multiple tables or apply transformations at read time.
The `Query` tab is shown only for data sources that run SQL: SQL databases, Snowflake, Redshift, BigQuery and SAP HANA.
Other sources, such as AWS Glue, read the selected table's files and cannot run a query.
Click `Fetch Schema` to resolve the columns of the query, then, as with the table option, designate one or more columns as primary keys, optionally pick an event time column and give the feature group a name.
A query always creates an external feature group, because the dltHub ingestion job reads tables and cannot run a query.
To copy the data into Hopsworks, select the table in the `Table` tab and [ingest it with dltHub][ingest-data-with-dlthub].

<p align="center">
  <figure>
    <img src="../../../../assets/images/guides/fs/data_source/configure_feature_group_query.png" alt="Define a SQL query in the data source and configure its columns">
  </figure>
</p>

Complete the creation by clicking `Next: Review Configuration` at the bottom of the page.
As the last step, you will be able to rename the feature groups and confirm their creation.

<p align="center">
  <figure>
    <img src="../../../../assets/images/guides/fs/data_source/confirm_feature_group.png" alt="Confirm the creation of a new feature group">
  </figure>
</p>

## Data Source submenu { #external-feature-group-data-source }

An external feature group has a `Data Source` entry in its menu, after `Overview`.
The page shows the data source the feature group reads through, which the overview used to show as a `Storage Connector` panel, and a `Test Connection` button.
`Test Connection` reads one row of the backing table or query as you and shows the result; it takes up to a minute.

For a data source with [provided credentials][data-source-provided-credentials] the page adds a `Your access` section: your access state, when it was last checked, the message the database returned, `My credentials` to add or change your own credentials, and `Test Connection`.
The states and what each one means are listed in the data source guide, under access to mounted tables.

### Greyed-out feature groups in the catalog

In the feature group catalog, an external feature group you cannot read with your own credentials is greyed out, with the reason under its name and one button:

| Your state | Reason shown | Button |
| --- | --- | --- |
| `NO_CREDENTIALS` | Add your credentials for data source `<name>` to use this feature group. | `Add my credentials` |
| `INVALID_CREDENTIALS` | Your credentials for data source `<name>` were rejected. | `Test Connection` |
| `NO_ACCESS` | You don't have privileges to read the backing table `<database>.<table>` in data source `<name>`. | `Test Connection` |
| `ERROR` | Could not check access to data source `<name>`: `<message>`. | `Test Connection` |

While a check is queued (`PENDING`) the card shows `Checking access` and keeps its normal look.
A greyed-out feature group stays clickable, so its pages and its Data Source submenu remain reachable.

### Feature groups from a shared feature store { #external-feature-group-shared-feature-store }

Credentials for a provided data source belong to the project that owns the data source.
To read a feature group from a feature store shared with your project, add your credentials in the project that owns its data source.
In your own project, the Data Source submenu and the greyed-out card point you to the owning project instead of opening the credentials dialog.

### From the API and the CLI { #external-feature-group-data-source-access }

The same state is on the feature group object, and the check can be run from code:

```python
fg = fs.get_feature_group("sales_external", version=1)
fg.data_source_access  # None for a data source with shared credentials

access = fg.test_data_source_access()
if access["status"] != "OK":
    print(access["status"], access["error_code"], access["message"])
```

`hops fg list` has an `ACCESS` column with your state in lower case, and `-` for every other feature group.
`hops fg test-access` runs the check:

```bash
hops fg test-access sales_external --version 1 --json
```

```json
{
  "status": "NO_ACCESS",
  "error_code": "ORA-00942",
  "message": "ORA-00942: table or view does not exist",
  "checked_at": "2026-10-07T09:14:02Z"
}
```

!!! api "API reference"

    - <code class="doc-symbol doc-symbol-class"></code> [`ExternalFeatureGroup`][hsfs.feature_group.ExternalFeatureGroup]
        - <code class="doc-symbol doc-symbol-attribute"></code> [`data_source_access`][external-feature-group-data-source-access]
        - <code class="doc-symbol doc-symbol-method"></code> [`test_data_source_access`][external-feature-group-data-source-access]

    <a class="hops-api-cta" href="../../../../python-api/hopsworks/">Browse the full Python API :material-arrow-right:</a>
