# How-To set up a JDBC Data Source

## Introduction

JDBC is an API provided by many database systems.
Using JDBC connections one can query and update data in a database, usually oriented towards relational databases.
Examples of databases you can connect to using JDBC are MySQL, Postgres, Oracle, DB2, MongoDB or Microsoft SQLServer.

In this guide, you will configure a Data Source in Hopsworks to save all the authentication information needed in order to set up a JDBC connection to your database of choice.
When you're finished, you'll be able to query the database using Spark through Hopsworks APIs.

!!! note
    This guide creates the data source in the Hopsworks UI.
    You can also create it with `fs.create_data_source(...)` in the Python library, or with `hops datasource create` in the `hops` CLI.

## Prerequisites

Before you begin this guide you'll need to retrieve the following information from your JDBC compatible database:

- **JDBC Connection URL:** Consult the documentation of your target database to determine the correct JDBC URL and parameters.
  As an example, for MySQL the URL could be:

```plaintext
jdbc:mysql://10.0.2.15:3306/[databaseName]?useSSL=false&allowPublicKeyRetrieval=true
```

- **Username and Password:** Typically, you will need to add username and password in your JDBC URL or as key/value parameters.
  So make sure you have retrieved a username and password with the suitable permissions for the database and table you want to query.

## Creation in the UI

### Step 1: Set up new Data Source

Head to the `Data Sources` view on Hopsworks (1) and click `New data source` (2).
The `Set up data source` form opens, and `Select data source` groups the sources under `Object storage`, `Data warehouse`, `Database`, `Streaming`, `API & SaaS` and `Files & documents`.
Pick `JDBC` there.

<figure markdown>
  ![Data Source Creation](../../../../assets/images/guides/fs/data_source/data_source_overview.png)
  <figcaption>The Data Source View in the User Interface</figcaption>
</figure>

### Step 2: Enter JDBC Settings

Enter the details for your JDBC enabled database.

<figure markdown>
  ![JDBC Connector Creation](../../../../assets/images/guides/fs/data_source/jdbc_creation.png)
  <figcaption>JDBC Connector Creation Form</figcaption>
</figure>

1. The form opens with `Source` set to `JDBC`.
   Click `Change source` to pick a different one.
2. Enter the JDBC connection url.
   This can for example also contain the username and password.
3. Add additional key/value arguments to be passed to the connection, such as username or password.
   These might differ by database.

   !!! note
       Driver class name is a mandatory argument even if using the default MySQL driver.
       Add it by specifying a property with the name `driver` and class name as value.
       The driver class name will differ based on the database.
       For MySQL databases, the class name is `com.mysql.cj.jdbc.Driver`, as shown in the example image.

4. Click on "Save Credentials".

!!! note
    To be able to use the connector, you need to upload the driver JAR file to the [Jupyter configuration](../../../projects/jupyter/spark_notebook.md) or [Job configuration](../../../projects/jobs/pyspark_job.md) in `Additional Jars`.
    For MySQL connections the default JDBC driver is already included in Hopsworks so this step can be skipped.

## Next Steps

Move on to the [usage guide for data sources](../usage.md) to see how you can use your newly created JDBC connector.
