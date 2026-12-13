# Data Source Usage

Here, we look at how to use a Data Source after it has been created.
Data Sources provide an important first step for integrating with external data.
The 4 fundamental functionalities where data sources are used are:

1. Reading data into Spark Dataframes
2. Creating external feature groups
3. Writing training data
4. Creating managed feature groups

We will walk through each functionality in the sections below.

## Retrieving a Data Source

We retrieve a data source simply by its unique name.

=== "PySpark"

    ```python
    import hopsworks


    # Connect to the Hopsworks feature store
    project = hopsworks.login()
    feature_store = project.get_feature_store()
    # Retrieve data source
    ds = feature_store.get_data_source("data_source_name")
    connector = ds.storage_connector
    ```

=== "Scala"

    ```scala
    import com.logicalclocks.hsfs._
    val connection = HopsworksConnection.builder().build();
    val featureStore = connection.getFeatureStore();
    // get directly via connector sub-type class, e.g., for GCS type
    val connector = featureStore.getGcsConnector("data_source_name")
    ```

## Reading a Spark Dataframe from a Data Source

One of the most common usages of a Data Source is to read data directly into a Spark Dataframe.
It's achieved via the `read` API of the connector object, which hides all the complexity of authentication and integration with a data storage source.
The `read` API primarily has two parameters for specifying the data source, `path` and `query`, depending on the data source type.
The exact behaviour could change depending on the fdata source type, but broadly they could be classified as below

### Data lake/object based connectors

For data sources based on object/file storage such as AWS S3, ADLS, GCS, we set the full object path in the `path` argument and users should pass a Spark data format (parquet, csv, orc, hudi, delta) to the `data_format` argument.

=== "PySpark"

    ```python
    # read data into dataframe using path
    df = connector.read(
        data_format="data_format", path="fileScheme://bucket/path/"
    )
    ```

=== "Scala"

    ```scala
    // read data into dataframe using path
    val df = connector.read("", "data_format", new HashMap(), "fileScheme://bucket/path/")
    ```

#### Prepare Spark API

Additionally, for reading file based data sources, another way to read the data is using the `prepare_spark` method.
This method can be used if you are reading the data directly through Spark.

Firstly, it handles the setup of all Spark configurations or properties necessary for a particular type of connector and prepares the absolute path to read from, along with bucket name and the appropriate file scheme of the data source.
A Spark session can handle only one configuration setup at a time, so Hopsworks cannot set the Spark configurations when retrieving the connector since it would lead to only always initialising the last connector being retrieved.
Instead, user can do this setup explicitly with the `prepare_spark` method and therefore potentially use multiple connectors in one Spark session. `prepare_spark` handles only one bucket associated with that particular connector, however, it is possible to set up multiple connectors with different types as long as their Spark properties do not interfere with each other.
So, for example a S3 connector and a Snowflake connector can be used in the same session, without calling `prepare_spark` multiple times, as the properties don’t interfere with each other.

If the data source is used in another API call, `prepare_spark` gets implicitly invoked, for example,
when a user materialises a training dataset using a data source or uses the data source to set up an External Feature Group.
So users do not need to call `prepare_spark` every time they do an operation with a connector, it is only necessary when reading directly using Spark.
Using `prepare_spark` is also not necessary when using the `read` API.

For example, to read directly from a S3 connector, we use the `prepare_spark` as follows:

=== "PySpark"

    ```python
    connector.prepare_spark()
    spark.read.format("json").load("s3a://[bucket]/path")
    # or
    spark.read.format("json").load(connector.prepare_spark("s3a://[bucket]/path"))
    ```

### Data warehouse/SQL based connectors

For data sources accessed via SQL such as data warehouses and JDBC compliant databases, e.g., Redshift, Snowflake, BigQuery, JDBC, users pass the SQL query to read the data to the `query` argument.
In most cases, this will be some form of a `SELECT` query.
Depending on the connector type, users can also just set the table path and read the whole table without explicitly passing any SQL query to the `query` argument.
This is mostly relevant for Google BigQuery.

=== "PySpark"

    ```python
    # read results from a SQL
    df = connector.read(query="SELECT * FROM TABLE")
    # or directly read a table if set on connector
    df = connector.read()
    ```

=== "Scala"

    ```scala
    // read results from a SQL
    val df = connector.read("SELECT * FROM TABLE", "" , new HashMap(),"")
    ```

### Streaming based connector

For reading data streams, the Kafka Data Source supports reading a Kafka topic into Spark Structured Streaming Dataframes instead of a static Dataframe as in other connector types.

=== "PySpark"

    ```python
    df = connector.read_stream(topic="kafka_topic_name")
    ```

Producers and consumers of your own, written with `confluent-kafka`, get their client configuration from the Kafka Data Source.
The `kafka_connector` data source of a project is the connection the feature store clients write to Kafka with:

=== "Python"

    ```python
    from confluent_kafka import Producer

    connector = feature_store.get_data_source("kafka_connector").storage_connector
    producer = Producer(connector.confluent_options())
    ```

## Creating an External Feature Group

Another important aspect of a data source is its ability to facilitate creation of external feature groups with the [Connector API](../../../concepts/fs/feature_group/external_fg.md). [External feature groups](../feature_group/create_external.md) are basically offline feature groups and essentially stored as tables on external data sources.
The `Connector API` relies on data sources behind the scenes to integrate with external datasource.
This enables seamless integration with any data source as long as there is a data source defined.

To create an external feature group, we use the `create_external_feature_group` API, also known as `Connector API`, and simply pass the data source created before to the `data_source` argument.
Depending on the external source, we should set either the `query` argument for data warehouse based sources, or the `path` and `data_format` arguments for data lake based sources, similar to reading into dataframes as explained in above section.

Example for any data warehouse/SQL based external sources, we set the desired SQL to `query` argument, and set the `data_source` argument to the data source object of desired data source.

=== "PySpark"

    ```python
    ds.query = "SELECT * FROM TABLE"

    fg = feature_store.create_external_feature_group(
        name="sales",
        version=1,
        description="Physical shop sales features",
        data_source=ds,
        primary_key=["ss_store_sk"],
        event_time="sale_date",
    )
    ```

`Connector API` (external feature groups) only stores the metadata about the features within Hopsworks, while the actual data is still stored externally.
This enables users to create feature groups within Hopsworks without the hassle of data migration.
For more information on `Connector API`, read detailed guide about [external feature groups](../feature_group/create_external.md).

When creating an external feature group from the UI, the review step also offers an **Add Trino Catalog** checkbox, which makes the same data source queryable from the query engine; see [Trino catalogs][trino-catalogs].

## Ingesting Data into a Managed Feature Group

Data Sources can also be used to create a managed feature group and ingest data from the source into Hopsworks.
In this workflow, Hopsworks creates a sink-enabled feature group together with an ingestion job that copies data from the source into the feature group.

This is different from an external feature group:

- An **external feature group** keeps the data in the external source and stores only metadata in Hopsworks.
- A **managed feature group with ingestion enabled** copies the source data into Hopsworks and can keep it synchronized through recurring ingestion jobs.

This workflow is especially useful when you want to:

- Materialize source data inside Hopsworks.
- Schedule recurring ingestions.
- Use full-load or incremental ingestion strategies.
- Build managed feature groups from SQL, CRM, Google Sheets, or REST API sources.

For the full workflow, including schema selection, ingestion job configuration, loading strategies, and REST pagination, see [Ingest Data with dltHub][ingest-data-with-dlthub].

## Copying Files into a Dataset

An S3, GCS or ADLS data source can also copy the files under a prefix, whatever their format, into a dataset of the project with the same ingestion job in its files mode, once or on a schedule, with optional mirroring of deletions and a feature group that indexes the files.
See [Copy files from S3, GCS or ADLS into a dataset][files-ingestion].

## Writing Training Data

Data Sources are also used while writing training data to external sources.
While calling the [Feature View](../../../concepts/fs/feature_view/fv_overview.md) API `create_training_data`, we can pass the `data_source` argument which is necessary to materialise the data to external sources, as shown below.

=== "PySpark"

    ```python
    # materialise a training dataset
    version, job = feature_view.create_training_data(
        description="describe training data",
        data_format="spark_data_format",  # e.g., data_format = "parquet" or data_format = "csv"
        write_options={"wait_for_job": False},
        data_source=ds,
    )
    ```

For a detailed walkthrough on managing and utilizing training data, refer to the [training data guide](../feature_view/training-data.md).

## Deleting a Data Source

Deleting a data source also deletes every feature group that uses it.
By default, the offline data those feature groups store on an S3, GCS or Glue data source is deleted with them.
To keep that data, tick **Keep the data its feature groups store on it** in the delete dialog, or pass `--keep-data` on the command line:

```bash
hops datasource delete <name> --keep-data
```

Keeping the data needs Hopsworks 5.3 or later.
Feature groups whose offline data is stored in Hopsworks, such as ones a dltHub job ingests from the data source, are deleted with their data either way.
A feature group that a feature view uses stops the deletion, but other feature groups of the data source can already be deleted by then, while the data source stays.
To avoid that partial deletion, delete such feature groups first, as [How to delete a Feature Group][how-to-delete-a-feature-group] describes, with `delete_data=False` to keep their data.

## Next Steps

We have gone through the basic use cases of a data source.
For more details about the API functionality for any specific connector type, checkout the [API section][hsfs.storage_connector.StorageConnector].
