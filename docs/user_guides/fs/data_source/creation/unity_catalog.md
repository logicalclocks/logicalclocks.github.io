# How-To set up a Unity Catalog Data Source

## Introduction

A Unity Catalog data source provides integration with [Databricks Unity Catalog](https://docs.databricks.com/aws/en/data-governance/unity-catalog/).
Unity Catalog is Databricks' unified governance layer for data and AI assets, organised as a catalog → schema → table hierarchy.

In this guide, you will configure a Data Source in Hopsworks that points at a Databricks workspace.
Once configured, you can browse catalogs, schemas, and tables, and mount Delta tables as external Feature Groups whose data is read through the Arrow Flight query service.

!!! warning "Databricks on AWS only"
    Unity Catalog is currently only supported on **Databricks on AWS**.
    Databricks on Azure and Databricks on GCP are not supported in this release.
    Their Unity Catalog temporary-table-credentials responses use cloud-specific credential shapes (Azure SAS tokens, GCP service-account tokens) that the Hopsworks Arrow Flight read path does not yet handle.
    If you point this connector at a non-AWS Databricks workspace the browse flow may succeed but every preview and feature-group read will fail.

!!! note
    Only Delta-formatted Unity Catalog tables are supported in this release.
    Managed non-Delta tables, Iceberg tables, views, streaming tables, and materialised views are filtered out when browsing.

!!! note
    This guide creates the data source in the Hopsworks UI.
    You can also create it with `fs.create_data_source(...)` in the Python library, or with `hops datasource create` in the `hops` CLI.

!!! warning
    Direct Spark reads from Unity Catalog are not supported in this release.
    Reads flow through the Arrow Flight query service, which resolves each Delta table via the Unity Catalog REST API and reads it using the `deltalake` Python package (delta-rs) against the S3 location that Databricks returns.

## Prerequisites

Before you begin you need all of the following.
The first three are on the Databricks side and are the most common source of 400 / 403 errors from the read path.

### Databricks side

- **External Data Access enabled on the metastore.**
  In the Databricks account console, go to Catalog → the metastore backing your workspace → Details, and turn on "External data access".
  Without this toggle, every call to `/api/2.1/unity-catalog/temporary-table-credentials` returns `403 Forbidden` for any principal.
  This is an account-admin setting, workspace admin alone cannot flip it.
- **`EXTERNAL USE SCHEMA` grant on the schemas you want to read.** In Databricks SQL:

  ```sql
  GRANT EXTERNAL USE SCHEMA ON SCHEMA <catalog>.<schema> TO `<principal>`;
  ```

  where `<principal>` is the user or service principal whose credentials you are about to enter in Hopsworks.
  Without this grant the temporary-table-credentials endpoint returns `400 Bad Request`.
- **`USE CATALOG`, `USE SCHEMA`, and `SELECT` grants** on the specific catalog / schema / tables you want to mount.
- **Delta format.** Unity Catalog tables backed by Iceberg, non-Delta file formats, views, or streaming / materialised views cannot be read through this connector in v1.

### Hopsworks side

- **Databricks workspace URL**, for example `https://<workspace>.cloud.databricks.com`.
- **Credentials** of the principal to which the grants above were issued: a personal access token, or the client ID and secret of a service principal for OAuth machine-to-machine authentication.
- **A catalog name** containing the Delta tables you want to mount. It is optional but recommended to set this as the default catalog on the connector so the UI opens the browse view directly.
- Optional: an **AWS region** (for example `us-west-2`). If you omit it, the backend guesses the region by parsing the STS session-token returned with the table credentials. For FIPS regions or for any workspace where the guess has been wrong once, set the region explicitly on the connector.

The personal access token or client secret is stored encrypted in the Hopsworks `secrets` table.
It is never written to the connector table in plaintext.
PAT rotation is manual in this release: when the token expires, edit the connector and paste in a fresh one. Unity Catalog PATs are typically short-lived (hours to a few days), so expect to do this periodically.
With OAuth, Hopsworks requests short-lived tokens with the client secret, so only the secret needs rotating.

## Feature flag

Unity Catalog connectors are gated by the `enable_unity_catalog_storage_connectors` Hopsworks variable.
An administrator must set it to `true` in the admin variables UI before the connector type appears in the create form.

## Creation in the UI

### Step 1: Set up new Data Source

Head to the `Data Sources` view in Hopsworks (1) and click `New data source` (2).
The `Set up data source` form opens: pick `Databricks Unity Catalog` under `Select data source`.

<figure markdown>
  ![Data Source Creation](../../../../assets/images/guides/fs/data_source/data_source_overview.png)
  <figcaption>The Data Source view in the user interface</figcaption>
</figure>

### Step 2: Enter source details

Enter the details for your Unity Catalog workspace.
Start by giving it a unique **name** and an optional **description**.

1. The form opens with `Source` set to `Databricks Unity Catalog`.
   Click `Change source` to pick a different one.
2. **Databricks Workspace URL**: the full `https://` URL of your workspace.
3. **Authentication method**: `Personal access token` or `OAuth (service principal)`.
   For a token, paste it in **Personal Access Token**.
   For OAuth, pick a **Token endpoint** and fill in its fields:
    - `Workspace`: the **Client ID** and **Client Secret** of the service principal, from its Secrets tab in the workspace settings.
    - `Account`: the service principal's **UUID** and **Client Secret**, the **Account ID**, and the **Account host** of the Databricks account console.
      The host must be in the `databricks_account_host_allowlist` cluster variable, which allows the AWS, Azure and GCP account hosts by default.
4. **Default Catalog**: optional; the Unity Catalog catalog to pre-select when browsing.
5. **AWS Region**: optional; set explicitly (for example `us-west-2`) when the backend's region guess from the STS session-token is wrong or your workspace is in a FIPS region. Leave empty to use the guess.
6. **Arguments**: optional key/value pairs passed through to the query service.
7. Click "Save Credentials".

Saving only checks that the fields are filled in.
Wrong credentials show up when you browse the catalogs in the next step.

### Step 3: Browse and mount a table

After saving, open the connector and click **Configure**.
The "Catalog" dropdown lists catalogs visible to your token; pick one and the schema/table browser lists Delta tables grouped by schema.
Select a table to create an external Feature Group pointing at it.
Reads will flow through the Arrow Flight query service.

## Next Steps

Move on to the [usage guide for data sources](../usage.md) to see how you can use your newly created Unity Catalog connector.
