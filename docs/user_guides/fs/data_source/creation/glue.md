# How-To set up an AWS Glue Data Source { #data-source-glue }

## Introduction

The Glue Data Source integrates with the AWS Glue Data Catalog.
It points at a Glue database backed by Amazon S3, where the data always lives.
For this reason the Glue Data Source provides the same S3 credentials (`access_key`, `secret_key`, `session_token`, `region`) as the [S3 Data Source](s3.md).
This works for any data format: Apache Iceberg, Delta Lake and Apache Hudi, as well as plain file formats such as `csv` and `parquet`.

How the Glue Data Catalog itself is used depends on the format:

- Iceberg: the catalog owns the table's current-metadata pointer, so reads and writes are mediated by the catalog (the table is addressed by `<database>.<table>`).
- Delta and Hudi: the on-path transaction log or timeline stays authoritative; the catalog is a discoverability mirror that is registered on create and synced on write so external engines (Athena, EMR, ...) can find the table by name.
- Plain file formats (`csv`, `parquet`, ...): the Data Source is used only for S3 access; nothing is registered in the catalog.

In this guide, you will configure a Data Source in Hopsworks to save all the authentication information needed in order to set up a connection to your AWS Glue database.
When you're finished, you'll be able to read tables using Spark through Hopsworks APIs, and to create managed feature groups whose offline data is stored in the Glue-registered location on S3.

!!! note
    This guide creates the data source in the Hopsworks UI.
    You can also create it with `fs.create_data_source(...)` in the Python library, or with `hops datasource create` in the `hops` CLI.

## Prerequisites

Before you begin this guide you'll need to retrieve the following information from your AWS Glue and S3 setup:

- **Database:** You will need the name of the Glue database that contains, or will contain, your tables.
- **Region:** You will need the AWS region in which the Glue Data Catalog and the backing S3 bucket reside.
  The region is identified by its code.
- **Authentication Method:** You can authenticate using Access Key/Secret, or use IAM roles.
  If you want to use an IAM role it either needs to be attached to the entire Hopsworks cluster or Hopsworks needs to be able to assume the role.
  See [IAM role documentation](../../../../setup_installation/admin/roleChaining.md) for more information.
  The credentials must grant access both to the Glue Data Catalog and to the backing S3 bucket.

## Creation in the UI

### Step 1: Set up new Data Source

Head to the `Data Sources` view on Hopsworks (1) and click `New data source` (2).
The `Set up data source` form opens: pick `AWS Glue` under `Select data source`.
Glue data sources are on by default.
An administrator can turn them off with the `enable_glue_storage_connectors` variable on the cluster's Configuration page.
While they are off, `Select data source` does not list `AWS Glue`, and its card in the `Add a data source` catalog below the list of data sources is greyed out, with `Not enabled on this feature store` on hover.

<figure markdown>
  ![Data Source Creation](../../../../assets/images/guides/fs/data_source/data_source_overview.png)
  <figcaption>The Data Source View in the User Interface</figcaption>
</figure>

### Step 2: Enter Glue Settings

Enter the details for your Glue connector.

01. The form opens with `Source` set to `AWS Glue`.
    Click `Change source` to pick a different one.
02. Give the data source a **name** and an optional **description**.
03. Set the name of the Glue **database** you want to point the connector to.
04. Optionally set the **Catalog ID**, the AWS account ID that owns the Glue Data Catalog.
    Leave it empty to use the catalog of the account the credentials belong to.
05. Optionally set the AWS **region** of the Glue Data Catalog and its backing S3 bucket.
06. Choose the **Authentication method**, see the options below.
07. Optionally add **Spark options** as key-value pairs to pass to the Spark context at runtime.
08. Click on "Save Credentials".

<figure markdown>
  ![Glue Connector Creation](../../../../assets/images/guides/fs/data_source/glue_creation.png)
  <figcaption>Glue Connector Creation Form</figcaption>
</figure>

The credentials must grant access both to the Glue Data Catalog and to the backing S3 bucket.
The available authentication methods are the same as for the [S3 Data Source](s3.md):

#### Instance Role

Choose instance role if you have an EC2 instance profile attached to your Hopsworks cluster nodes with a role which grants access to the Glue Data Catalog and the backing S3 bucket.

#### Temporary Credentials

Choose temporary credentials if you are using [AWS Role chaining](../../../../setup_installation/admin/roleChaining.md) to control the access permission on a project and user role base.
Once you have selected *Temporary Credentials* select the role that gives access to the Glue Data Catalog and the backing S3 bucket.
For this role to appear in the list it needs to have been configured by an administrator, see the [AWS Role chaining documentation](../../../../setup_installation/admin/roleChaining.md) for more details.

!!! warning "Session Duration"
    By default, the session duration that the role will be assumed for is 1 hour or 3600 seconds.
    This means if you want to use the data source for example to write [training data to S3](../usage.md#writing-training-data), the training dataset creation cannot take longer than one hour.

    Your administrator can change the default session duration for AWS data sources, by first [increasing the max session duration of the IAM Role](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_use.html#id_roles_use_view-role-max-session) that you are assuming.
    And then changing the `fs_data_source_session_duration` [configuration variable](../../../../setup_installation/admin/variables.md) to the appropriate value in seconds.

#### Access Key/Secret

The most simple authentication method are Access Key/Secret, choose this option to get started quickly, if you are able to retrieve the keys using the IAM user administration.

## Feature group path

When creating a feature group from this Data Source and the Glue database has a location, the feature group path is generated automatically by appending the new table to that database location, so no path needs to be set.
The database location is the **Location** set on the Glue database in the AWS console.

<figure markdown>
  ![Glue Database Location](../../../../assets/images/guides/fs/data_source/glue_database_location.png)
  <figcaption>The Location of a Glue database in the AWS console</figcaption>
</figure>

Otherwise, the path must be set explicitly on the data source, for example:

=== "PySpark"

    ```python
    ds = fs.get_data_source("glue")
    ds.path = "s3://mybucket/iceberg-warehouse/myglue.db/fg_1/"
    ```

An explicitly set path always takes precedence over the generated one.

## Glue catalog over another data source { #data-source-glue-catalog }

A Glue data source can also serve only as the catalog of a feature group whose files are on an [S3][data-source-s3] or [GCS][data-source-gcs] data source.
This keeps the catalog in Glue while the files sit on GCS, or on S3 under other credentials than the Glue ones.
The feature group's data source then names the S3 or GCS data source as its `storage_connector` and the Glue data source as its `catalog`:

```python
from hsfs.core.data_source import DataSource


fs = project.get_feature_store()

fg = fs.create_feature_group(
    name="transactions",
    version=1,
    primary_key=["id"],
    time_travel_format="ICEBERG",
    data_source=DataSource(
        storage_connector=fs.get_data_source("gcs_lake").storage_connector,
        catalog=fs.get_data_source("glue_catalog").storage_connector,
        database="sales",
        path="transactions",
    ),
)
fg.insert(df)
```

The Glue data source's credentials are used for the Glue Data Catalog, and the storage data source's credentials for the files.
A user reading or writing the feature group needs access to both data sources.
`path` is relative to the storage data source, as for an S3 or GCS feature group.
For a table that already exists in the catalog, the catalog's location sets the path, and it must lie under the storage data source's bucket and path, since the storage credentials read the files.
A `path` naming another folder than the existing table's is refused, so that the feature group cannot point the catalog at other files than it holds.
`database` and `table` name the Glue table and default to the Glue data source's database and to `<name>_<version>`.

When the table does not exist yet, Hopsworks registers the folder at `path` in the Glue data source on create, so that data already on S3 or GCS, such as the folder of a feature group deleted with `delete_data=False`, can be put under the catalog:

- `ICEBERG`: the table points at the folder's current `v<N>.metadata.json`, which a feature group on the storage data source alone writes.
  A folder whose Iceberg metadata was written through a catalog has no such file and is refused, since only that catalog knows the current metadata: register the table there, or in Glue, first.
- `DELTA`: the table is registered at the folder, and the Delta log stays authoritative.
- Files such as `parquet` and `csv`, for external feature groups: the table takes the feature group's features as columns and the format's options, such as the CSV `delimiter` and `header`.
  `path` must name the folder holding the files, since a catalog table is a folder, and a single file is refused.
- An empty folder: a cached or stream feature group creates the table on its first write, and an external feature group is refused, since it has nothing to read.

A feature group created from the folder of a deleted one gets the files only: it starts without the commit history, statistics and online data of the deleted one, as described under [`FeatureGroup.delete`][hsfs.feature_group.FeatureGroup.delete], and feature views of the deleted feature group do not move to it.
To keep them, [move the feature group under the catalog][data-source-glue-catalog-move] instead.

If the feature group is not created after all, the table registered for it is dropped again.
Deleting a cached or stream feature group deletes its files and its Glue table.
Deleting an external feature group keeps both, since it never owns its data.

!!! api "API reference"

    - <code class="doc-symbol doc-symbol-method"></code> [`FeatureStore.create_feature_group`][hsfs.feature_store.FeatureStore.create_feature_group]
    - <code class="doc-symbol doc-symbol-class"></code> [`DataSource`][hsfs.core.data_source.DataSource]
        - <code class="doc-symbol doc-symbol-attribute"></code> [`storage_connector`][hsfs.core.data_source.DataSource.storage_connector]

    <a class="hops-api-cta" href="../../../../../python-api/hopsworks/">Browse the full Python API :material-arrow-right:</a>

In the UI, Glue is an external catalog and S3 and GCS are data sources: the gallery lists Glue under `External catalog`, and the list of data sources marks it `External catalog`.
A feature group can start from either side:

- From a Glue table, pick the data source that reads its files in `Data source`, for each table.
  It lists the data sources whose bucket and path hold the table's folder, the same rule the create checks, so a table on S3 can be read with other AWS credentials than the Glue data source's.
  Leave it empty to read a table on S3 with the Glue data source's credentials, as above.
  A table on GCS needs a GCS data source, and shows no preview until one is picked.
  The table list shows each table's location.
- From an S3 or GCS folder, pick the Glue data source in `External catalog`.
  The folder is registered as described above, in the Glue data source's database as `<name>_<version>`.

A feature group's page shows the Glue data source as its `External catalog`.

A Glue data source used on its own reads only tables on S3, since its credentials are AWS credentials.
Reading a table on GCS this way, or creating a feature group on it, is refused with error `270390`; name a GCS data source as the storage data source, with the Glue data source as its catalog.

| Feature group | Supported table formats |
| --- | --- |
| Cached and stream | `ICEBERG`, `DELTA` |
| External | `ICEBERG`, `DELTA` and files such as `parquet` and `csv`, on an existing Glue table or a folder registered on create |

`HUDI` feature groups, external feature groups defined by a query, spine groups and training datasets cannot have a catalog, and are refused when they are created, because they would read or write the storage data source without the catalog.

A client that does not support catalogs gets error `270389` for a feature group with a catalog, because it would read the storage data source without the catalog and reach the wrong table, and its list of all feature groups leaves such feature groups out.
These clients do not support catalogs:

- The Java client, which writes managed feature groups through the Hive metastore.
- Python clients and job images older than Hopsworks 5.3.

Under Spark Connect, an `ICEBERG` feature group with a catalog is refused, since the catalog credentials are set through the driver JVM, which Spark Connect does not reach.
A `DELTA` feature group with a catalog can be read under Spark Connect, but writes are refused, since Spark Connect does not register the table in the catalog.

!!! warning "One GCS service account per process"
    Spark and PyIceberg configure GCS access once per process, so a job or notebook can read and write catalog feature groups of one GCS data source at a time.
    Use separate jobs for feature groups on GCS data sources with different service accounts.

!!! warning "One Glue principal per Spark session"
    Spark's Glue client takes its AWS credentials from the session's JVM, so the Glue data source a Spark job used last serves every Glue catalog in that job.
    Use separate Spark jobs for catalogs with different credentials.
    For the same reason, in Spark an S3 storage data source of an `ICEBERG` feature group must have access keys or temporary credentials, since without them Spark would read the files with the catalog's credentials; such a feature group is refused there.
    `DELTA` feature groups register their table with the catalog's own credentials, so this does not apply to them.

Engines outside Hopsworks see the tables in the Glue Data Catalog.
Engines without a GCS file system, such as Athena and Redshift Spectrum, cannot read a table whose location is `gs://`; a Spark cluster can once Google's GCS connector is installed.
An `ICEBERG` table that Spark wrote on an S3 data source before it was put under the catalog names its files as `s3a://`, so an engine that reads it from Glue must accept that scheme.
A Trino catalog created from the Glue data source reads S3 with the Glue credentials, so it cannot read the files of a catalog feature group on GCS, nor on S3 when the Glue credentials have no access to the bucket.
The semantic layer does not mount feature groups with a catalog.

### Move a feature group under a catalog { #data-source-glue-catalog-move }

`FeatureGroup.update_catalog` moves an existing feature group under a Glue catalog.
The feature group keeps its id, features, commits, statistics, online data and feature views.

A feature group on an S3 or GCS data source keeps its data source and folder.
Its table is `table` in `database`, by default `<name>_<version>` in the Glue data source's database, and is registered as on create when it does not exist yet:

```python
fg = fs.get_feature_group("transactions", version=1)
fg.update_catalog(fs.get_data_source("glue_catalog").storage_connector)
```

A feature group on a Glue data source alone keeps its database and table, and gets an S3 data source whose bucket and path hold the table's folder, to read the files with its credentials:

```python
fg.update_catalog(
    fs.get_data_source("glue").storage_connector,
    storage_connector=fs.get_data_source("s3_lake").storage_connector,
)
```

The same checks as on create apply, and these are refused:

- A feature group that already has a catalog: its catalog cannot be changed or removed.
- A feature group on another data source than S3, GCS or Glue, and a `HUDI` or query-based feature group or a spine group.
- A table that another feature group uses, or that exists in another format or at another folder.

A move that races another move or a delete of the feature group fails with error `270391`; get the feature group again to see its state.

!!! warning "Stop the writers of an `ICEBERG` feature group first"
    After the move, writes commit through the catalog.
    A job or client that loaded the feature group before the move still writes by path, and its commits do not reach the catalog table.

In the UI, `Add external catalog` on the feature group's `Data source` page runs the move, for a feature group of the project's own feature store.

## Direct Spark or PyIceberg access

For direct Spark or PyIceberg access outside the feature group APIs, the Data Source supplies the matching catalog properties.
See [`GlueConnector.catalog_options`][hsfs.storage_connector.GlueConnector.catalog_options] (Spark) and [`GlueConnector.pyiceberg_catalog_options`][hsfs.storage_connector.GlueConnector.pyiceberg_catalog_options] (PyIceberg).
Call them on the Glue data source's `storage_connector`, `fs.get_data_source("glue").storage_connector`.
For a catalog over another data source, pass that data source's `storage_connector` as `storage_connector`, so that the file access uses its credentials.
The PyIceberg properties carry the Glue credentials as `glue.*` properties.
The Spark properties do not: Spark's Glue client takes its credentials from the AWS default credential chain of the driver, so set the Glue data source's keys, from [`GlueConnector.connector_options`][hsfs.storage_connector.GlueConnector.connector_options], as the `aws.accessKeyId`, `aws.secretAccessKey` and `aws.sessionToken` JVM system properties before the catalog is first used, as the feature group APIs do; the one Glue principal per Spark session warning above applies.
Both carry S3 file credentials only.
For GCS, call [`GcsConnector.prepare_spark`][hsfs.storage_connector.GcsConnector.prepare_spark] on the GCS data source before Spark reads the files, or point the `GOOGLE_APPLICATION_CREDENTIALS` environment variable at the service account key for PyIceberg.

## Next Steps

Move on to the [usage guide for data sources](../usage.md) to see how you can use your newly created Glue connector.
