# How-To set up a Snowflake Data Source

## Introduction

Snowflake provides a cloud-based data storage and analytics service, used as a data warehouse in many enterprises.

Data warehouses are often the source of raw data for feature engineering pipelines and Snowflake supports scalable feature computation with SQL.
However, Snowflake is not viable as an online feature store that serves features to models in production, with its columnar database layout its latency is too high compared to OLTP databases or key-value stores.

In this guide, you will configure a Data Source in Hopsworks to save all the authentication information needed in order to set up a connection to your Snowflake database.
When you're finished, you'll be able to query the database using Spark through Hopsworks APIs.

!!! note
    This guide creates the data source in the Hopsworks UI.
    You can also create it with `fs.create_data_source(...)` in the Python library, or with `hops datasource create` in the `hops` CLI.

## Prerequisites

Before you begin this guide you'll need to retrieve the following information from your Snowflake account and database, the following options are **mandatory**:

- **Snowflake Connection URL:** Consult the documentation of your target snowflake account to determine the correct connection URL.
  This is usually some form of your [Snowflake account identifier](https://docs.snowflake.com/en/user-guide/admin-account-identifier.html).
For example:

```plaintext
<account_identifier>.snowflakecomputing.com
```

OR:

```plaintext
https://<orgname>-<account_name>.snowflakecomputing.com
```

The account and organization details can be viewed in the Snowsight UI under **Admin > Account** or by querying it in
SQL, as explained in [Snowflake
documentation](https://docs.snowflake.com/en/user-guide/organizations-gs.html#viewing-the-name-of-your-organization-and-its-accounts).
Below is an example of how to view the account and organization to get the account identifier from the Snowsight UI.
<figure markdown>
  ![Viewing Snowflake account identifier](../../../../assets/images/guides/fs/data_source/snowflake_account_url.png)
  <figcaption>Viewing Snowflake account identifier</figcaption>
</figure>

!!! note "Authentication methods"
    The Snowflake data source supports username and password, token-based, key-pair based and OAuth client credentials authentication options.
    General information on snowflake key pair authentication and setup is at [Snowflake key-pair authentication](https://docs.snowflake.com/en/user-guide/key-pair-auth).

- **Username and Password:** Login name for the Snowflake user and password.
  This is often also referred to as `sfUser` and `sfPassword`.
- **Warehouse:** The warehouse to use for the session after connecting
- **Database:** The database to use for the session after connecting.
- **Schema:** The schema to use for the session after connecting.

These are a few additional **optional** arguments:

- **Role:** The role field can be used to specify which [Snowflake security role](https://docs.snowflake.com/en/user-guide/security-access-control-overview.html#system-defined-roles) to assume for the session after the connection is established.
- **Application:** The application field can also be specified to have better observability in Snowflake with regards to which application is running which query.
  The application field can be a simple string like “Hopsworks” or, for instance, the project name, to track usage and queries from each Hopsworks project.

### OAuth client credentials

With OAuth client credentials, Hopsworks keeps an OAuth client ID and secret and gets a new access token from your identity provider whenever a read, an ingestion or a preview needs one.
Hopsworks sends the client ID and secret only to the token URL you set; readers and jobs get the access token, never the secret.
This needs [Snowflake External OAuth](https://docs.snowflake.com/en/user-guide/oauth-ext-overview) with an identity provider such as Microsoft Entra ID or Okta: Snowflake's own OAuth server does not issue tokens for client credentials.

- **Token URL:** the identity provider's token endpoint, such as `https://login.microsoftonline.com/<tenant id>/oauth2/v2.0/token` for Entra ID.
  Its host must resolve to public addresses.
  For an identity provider on a private network, an administrator lists its host in the cluster configuration variable `oauth_token_private_hosts`, a comma-separated list that is empty by default.
  A listed host may resolve to private-network addresses, never to loopback or link-local ones.
- **Client ID** and **Client secret:** the OAuth client that may get tokens for Snowflake.
- **Scope:** the scope the token is requested with.
  Left empty, it is `session:role:<role>` with the data source's role, so set a role or a scope.
  With Entra ID, use `api://<Snowflake resource application id>/.default`; the Snowflake role then comes from an app role whose value is `session:role:<role>`, granted to the client as an application permission.
- In Snowflake, a security integration of type `EXTERNAL_OAUTH` that trusts the identity provider, and a user whose login name matches the token's user claim, such as the client's service principal for Entra ID.

A token lasts as long as the identity provider allows, about an hour for Entra ID and Okta.
A Snowflake session that started with it keeps running after it expires, but a job that opens a new connection after that fails.
Reading Snowflake with OAuth client credentials from Spark needs the Python or Java client of Hopsworks 5.4 or later, which fetches a new access token for each read.

## Creation in the UI

### Step 1: Set up new Data Source

Head to the `Data Sources` view on Hopsworks (1) and click `New data source` (2).
The `Set up data source` form opens, and `Select data source` groups the sources under `Object storage`, `Data warehouse`, `Database`, `Streaming`, `API & SaaS` and `Files & documents`.
Pick `Snowflake` there.

<figure markdown>
  ![Data Source Creation](../../../../assets/images/guides/fs/data_source/data_source_overview.png)
  <figcaption>The Data Source View in the User Interface</figcaption>
</figure>

### Step 2: Enter Snowflake Settings

Enter the details for your Snowflake connector.
Start by giving it a **name** and an optional **description**.

01. The form opens with `Source` set to `Snowflake`.
    Click `Change source` to pick a different one.
02. Specify the hostname for your account in the following format `<account_identifier>.snowflakecomputing.com` or `https://<orgname>-<account_name>.snowflakecomputing.com`.
03. Login name for the Snowflake user.
04. **Authentication** Choose between user account Password, Token, Private Key or OAuth client credentials options.
    In case of private key, upload your snowflake user Private Key file and set Passphrase if applicable.
    With OAuth client credentials, enter the token URL, client ID, client secret and, optionally, the scope.
05. The warehouse to connect to.
06. The database to use for the connection.
07. Add any additional optional arguments.
    For example, you can specify `Schema`, `Table`, `Role`, and `Application`.
08. Optional additional key/value arguments.
09. Click on "Save Credentials".

<figure markdown>
  ![Snowflake Connector Creation](../../../../assets/images/guides/fs/data_source/snowflake_creation.png)
  <figcaption>Snowflake Connector Creation Form</figcaption>
</figure>

## Next Steps

Move on to the [usage guide for data sources](../usage.md) to see how you can use your newly created Snowflake connector.
