---
description: Connect a Hopsworks project to an Elasticsearch cluster and read its indices, aliases and data streams as external feature groups.
---

# How-To set up an Elasticsearch Data Source { #data-source-elasticsearch }

## Introduction

An Elasticsearch data source connects a Hopsworks project to an Elasticsearch cluster.
Its indices, aliases and data streams can be browsed, previewed and mounted as [external feature groups][create-external-feature-group], which feature views and training data read through the Hopsworks Query Service.
There is no ingestion job for this source.

The `Elasticsearch` card is on by default.
An administrator can turn it off with `hopsworks.variables.enable_elasticsearch_storage_connectors` in the Helm values.

!!! note
    This guide creates the data source in the Hopsworks UI.
    You can also create it with `fs.create_data_source(...)` in the Python library, or with `hops datasource create elasticsearch` in the `hops` CLI.

## Prerequisites

- **Host**: the host name of the cluster, without scheme or port, for example `my-cluster.es.example.com`.
- **Port**: `9200` by default.
- **Credentials**: a username and password, an encoded API key, or none for a cluster without authentication.
- **Truststore**: if the cluster's certificate is signed by a private certificate authority, a JKS or PKCS12 truststore uploaded to the project, and its password.

## Creation in the UI

### Step 1: Set up a new Data Source

Head to the `Data Sources` view on Hopsworks and click `New data source`.
The `Set up data source` form opens: pick `Elasticsearch` under `Select data source`, in the `Database` group.

### Step 2: Enter Elasticsearch Settings

Start by giving the data source a **name** and an optional **description**.

1. Enter the **Host** and the **Port**.
2. Choose the **Protocol**, `HTTPS` by default or `HTTP`.
3. Choose the **Authentication** (`Username and password`, `API key` or `None`) and fill in the fields it shows.
   [Trino catalogs][trino-catalogs] cannot use an API key, since the Trino Elasticsearch connector does not sign in with one.
4. Optionally set a **Default index**: an index, alias, data stream or pattern.
5. For `HTTPS`, `Verify the server certificate and hostname` is on by default.
   Set the **Truststore path** and **Truststore password** when the certificate is signed by a private certificate authority.
6. Optionally add **Arguments** as key/value pairs.
7. Click `Save Credentials`.

## Next Steps

Move on to the [usage guide for data sources][data-source-usage] to learn how to use the data source.
