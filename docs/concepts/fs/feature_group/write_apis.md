# Write APIs

You write to feature groups, and read from feature views.

There are 3 APIs for writing to feature groups, as shown in the table below:

| | Stream API | Batch API | Connector API |
| --- | --- | --- | --- |
| Python | X | - | - |
| Spark | X | X | - |
| External Table | - | - | X |

## Stream API

The Stream API is the only API for Python clients, and is
the preferred API for Spark, as it ensures consistent features between offline and online feature stores.
The Stream API first writes data to be ingested to a Kafka topic, and then Hopsworks ensures that the data is synchronized to the Online and Offline Feature Groups through the OnlineFS service and Hudi DeltaStreamer jobs, respectively.
The Kafka transport delivers at-least-once, and Hopsworks upgrades this to exactly-once through idempotent writes to the online feature group (only the latest values of features are stored there, and duplicates in Kafka only cause idempotent updates) and duplicate removal by Apache Hudi for the offline feature group.

--8<-- "concepts/fs/feature_group/write_apis/stream-api.html"

## Batch API

For very large updates to feature groups, such as when you are backfilling large amounts of data to an offline feature group, it is often preferential to write directly to the Hudi tables in Hopsworks, instead of via Kafka - thus reducing write amplification.
Spark clients can write directly to Hudi tables on Hopsworks with Hopsworks libraries and certificates using a HDFS API.
This requires network connectivity between the Spark clients and the datanodes in Hopsworks.
From 5.4, a client outside the Hopsworks cluster needs to reach the external address of every NameNode and DataNode, see [External access to HopsFS][hopsfs-external-access].

--8<-- "concepts/fs/feature_group/write_apis/batch-api.html"

## Connector API

Hopsworks supports external tables as feature groups.
You can mount a table from an external database as an offline feature group using the Connector API: you create an external table using the connector, without ingesting the data into Hopsworks.
This enables you to use features from your external data source (Snowflake, Redshift, Delta Lake, etc) as you would any feature in an offline feature group in Hopsworks.
You can, for example, join features from different feature groups (external or not) together to create feature views and training data for models.

See [External Feature Groups](external_fg.md) for the full list of supported data sources.
