---
description: Guide on how to manage Superset as a Hopsworks administrator
---

# Superset

As a Hopsworks administrator, you can manage the Apache Superset integration, which provides data visualization and business intelligence capabilities.
Superset enables users across all projects to create interactive dashboards, explore data through SQL queries, and build advanced visualizations on top of feature data stored in Hopsworks.

## Accessing Superset Admin

The Superset admin interface is accessible from the Hopsworks cluster settings.
In **Cluster Settings**, choose **Superset** under _External_ in the left sidebar to access administrative controls for the Superset deployment.

<figure>
  <img width="263px" src="../../../assets/images/admin/superset/admin-superset.png" alt="Superset admin tab" />
  <figcaption>Superset administration in cluster settings</figcaption>
</figure>

From this interface, you can manage users, roles, and configure Superset settings that apply across all Hopsworks projects.

## Superset Overview

Once you access the Superset interface, you will see the main dashboard that provides access to:

- **Dashboards**: Interactive visualizations created by users across projects
- **Charts**: Individual visualization components
- **Datasets**: Configured data sources from Hopsworks Feature Store
- **SQL Lab**: Interactive SQL query interface for data exploration

<figure>
  <img src="../../../assets/images/admin/superset/superset-landing.png" alt="Superset home page" />
  <figcaption>Superset home page</figcaption>
</figure>

## Managing Users

The user management interface allows you to view and manage all Superset users across the cluster.
Navigate to **Settings** → **Users** in the Superset interface (or by navigating to `https://<hopsworks-domain>/hopsworks-api/superset/users/`) to access user administration.

### User Overview

The users list displays:

- **First name** and **Last name**: User identity information
- **Username**: Unique identifier for each user
- **Email**: Auto-generated email
- **Is active?**: Whether the user account is enabled
- **Roles**: Assigned roles determining permissions
- **Groups**: Group memberships for organizational access control
- **Actions**: Edit or delete user

<figure>
  <img src="../../../assets/images/admin/superset/users.png" alt="Superset users list" />
  <figcaption>Superset user management</figcaption>
</figure>

### User Integration with Hopsworks

Superset users are automatically synchronized with Hopsworks project members.
When users are added to a project, their accounts are created automatically with appropriate permissions.
Superset runs queries, which is compute, so Observers cannot query project data in it even though they can read feature groups.
An Observer's Superset account has only the project's public role, which shows the dashboards members made public to the project, and no connections.
Changing a member to Observer deletes their connections, with the datasets and charts built on them, as removing the member does, and keeps their account with only that role.

For each Hopsworks user in a project, a corresponding Superset user is created with the naming pattern `<project_name>__<username>_superset`.
This per-user-per-project mapping ensures proper data isolation and access control between projects.

## Managing Roles

Roles define the permissions and capabilities available to Superset users.
Navigate to **Settings** → **Roles** (or by navigating to `https://<hopsworks-domain>/hopsworks-api/superset/roles/`) to manage role configurations.

### Default Roles

Superset in Hopsworks includes several pre-configured roles:

- **Admin**: Full administrative access to all Superset features
- **Alpha**: Can create and edit all content types
- **Gamma**: Read-only access to dashboards and charts
- **sql_lab**: Access to SQL Lab for query execution
- **Public**: Minimal read-only access for public dashboards
- **Examples**: Role for example dashboards and datasets (added only if `superset.loadExamples` is set to `true`)
- **Dataset**: Role for dataset management

<figure>
  <img src="../../../assets/images/admin/superset/roles.png" alt="Superset roles list" />
  <figcaption>Superset role management</figcaption>
</figure>

### Project- and User-Specific Roles

Each Hopsworks project user, except Observers, has a dedicated Superset role with the naming pattern `HW_role_<project_name>__<username>_superset` that controls access to that project's data sources.
These roles are automatically created and managed by Hopsworks to maintain proper access control and data isolation.

With the semantic layer enabled, the role of a Data owner or Data scientist also has access to that member's semantic connection of the project, named `Semantic__<project_name>__<username>_superset`, as described in [Dashboards in Superset][semantic-superset-access].

<!-- markdownlint-disable-next-line MD042 -->
[](){ #database-connections }

## Database Connections { #superset-database-connections }

Superset uses database connections to access data from the Hopsworks Feature Store.
Database connections are created automatically based on project configuration and Feature Store setup.

Navigate to **Settings** → **Database connections** in the Superset interface to view and manage database connections.

<figure>
  <img src="../../../assets/images/admin/superset/database-connections.png" alt="Superset database connections" />
  <figcaption>Database connections in Superset</figcaption>
</figure>

### Connection Types

Each project member has up to two database connections to the Feature Store, created based on Feature Store configuration, and one to the semantic layer while the project has a semantic project:

#### Online Feature Store Connection (MySQL)

- **Naming pattern**: `<project_name>__<username>_superset`
- **Backend**: MySQL
- **Purpose**: Access to the Online Feature Store for exploration
- **Use cases**: Real-time dashboards, monitoring online features
- **Created when**: The project has an Online Feature Store, for each Data owner and Data scientist, and for each Feature store restricted member who holds a grant on an online feature group
- **Deleted when**: The member is removed or their role changes to Observer, or they lose access to the project's online database: their role changes to Feature store restricted without a grant on an online feature group, or their last such grant is revoked or its feature group is deleted or stops serving online

#### Offline Feature Store Connection (Trino)

- **Naming pattern**: `Trino__<project_name>__<username>_superset`
- **Backend**: Trino
- **Purpose**: Access to the Offline Feature Store for analytical queries
- **Use cases**: Historical analysis, training data exploration, complex aggregations
- **Created when**: Trino is enabled for the project, for each member except Observers
- **Deleted when**: The member is removed or their role changes to Observer
- **Multi-catalog**: Enabled.
  The connection is created with Superset's **Allow changing catalogs** option turned on, so users can pick any Trino catalog (`hive`, `delta`, `iceberg`, `hudi`) from the **Catalog** selector in SQL Lab and when adding a dataset, rather than being limited to the one set in [`trino_default_catalog`][trino_default_catalog].

#### Semantic Layer Connection (Arrow Flight SQL)

- **Naming pattern**: `Semantic__<project_name>__<username>_superset`
- **Backend**: The semantic gateway, over Arrow Flight SQL
- **Purpose**: Access to the datasets, entities, constellations and saved queries of the project's semantic projects, as tables, with one schema per semantic project
- **Use cases**: Dashboards of metrics, charts on metrics, and MetricFlow SQL in SQL Lab
- **SQL dialect**: Superset parses the connection's SQL Lab statements and custom SQL in Trino's dialect, which keeps `AGG(...)` and relationship paths and refuses `PER`, `WITH FILL` and `PARTITION BY EXCLUDING`; see [Build charts on the tables][semantic-superset-charts]
- **Created when**: The project has a semantic project and [`superset_semantic_enabled`](#superset_semantic_enabled) is on, for each Data owner and Data scientist; see [Dashboards in Superset][semantic-superset-access]

### Connection Properties

Database connections support various capabilities indicated in the connections list:

- **AQE (Asynchronous Query Execution)**: Whether the connection supports async queries (false by default)
- **DML (Data Manipulation Language)**: Whether INSERT/UPDATE/DELETE operations are allowed (true by default)
- **File upload**: Whether data can be uploaded directly through this connection (false by default)
- **Expose in SQL Lab**: Whether the connection is available in SQL Lab interface (true by default)

### Managing Connections

Database connections are automatically created and configured by Hopsworks.
Hopsworks also deletes them: a member's online feature store connection when the member loses access to the online database, both of a removed member's Feature Store connections, and every member's connections when a project is deleted.
Superset deletes the saved queries and SQL Lab tabs on a connection with it.
Superset refuses to delete a connection that datasets or alerts use, or a chart that a report uses, so Hopsworks deletes a connection together with its datasets, the charts built on them, and the alerts and reports on those charts or on the connection.
Dashboards keep their other charts.
The project members page warns a Data owner before a change that deletes Superset content, see [What happens to a member's Superset content][member-superset-content].

Manual connection management is typically not required, but administrators can:

- View connection details and properties
- Monitor connection usage and performance
- Test connection availability
- Modify advanced connection settings if needed

## MCP Service { #superset-mcp-service }

The chart runs Superset's MCP service, which the `hops superset chart generate` and `chart types` commands call (see [Charts from the CLI][superset-cli-mcp]).

| Object | Purpose |
| --- | --- |
| Deployment and Service `hopsworks-superset-mcp` | `superset mcp run` on port 5008, with the Superset image and configuration, reached in the cluster as `https://app.superset-mcp.service.<domain>:5008`. |
| HopsworksCert `hopsworks-superset-mcp` | The service's TLS certificate, issued by the cluster's CA for `app.superset-mcp.service.<domain>`, in the Secret `hopsworks-superset-mcp-crypto-material`. The SDK and the CLI verify it against the cluster's CA. |
| Secret `superset-mcp-jwt` | The key Hopsworks signs the service's tokens with, each for the caller's Superset user in the project. The service applies that user's roles. |

The chart creates the secret on install and keeps it on upgrade.
Where the chart is rendered without cluster access, as under ArgoCD (`global._hopsworks.mode` other than `auto`), set `superset.mcp.jwtSecret`; without it the chart renders no MCP objects.
Without the secret, Hopsworks answers the token request with `503` and the error `MCP_UNAVAILABLE`, and the commands report Superset MCP as unavailable.

| Value | Default | Meaning |
| --- | --- | --- |
| `superset.mcp.enabled` | `true` | Run the MCP service. |
| `superset.mcp.replicas` | `1` | Replicas of the service. |
| `superset.mcp.port` | `5008` | Port the service's container listens on. The Service, which the SDK and the CLI call, stays on 5008. |
| `superset.mcp.jwtSecret` | `null` | Signing key; generated when null and the chart can read the cluster. |
| `superset.mcp.resources` | requests `100m`, `1Gi`; limits `1`, `2Gi` | Container resources. |

## Configuration

Superset behavior can be customized through Hopsworks cluster configuration variables.
In **Cluster Settings**, choose **Configuration** under _Infrastructure_ in the left sidebar and search for `superset` to view all Superset-related variables.

<figure>
  <img src="../../../assets/images/admin/superset/superset-configuration.png" alt="Superset configuration variables" />
  <figcaption>Superset configuration in Hopsworks cluster settings</figcaption>
</figure>

### Available Variables

#### superset_admin_roles

- **Description**: Comma-separated list of Superset roles Hopsworks Admins should be assigned.
- **Default**: `Admin`
- **Format**: Comma-separated list of role names
- Superset roles listed here are assigned to Hopsworks Admins.

#### superset_enabled

- **Description**: Enable or disable Superset cluster-wide
- **Default**: `false`
- **Values**: `true` or `false`
- When set to `false`, Superset becomes unavailable for all projects across the cluster.

#### superset_proxy_connect_timeout_ms

- **Description**: Time the Hopsworks proxy waits to establish a connection to Superset, in milliseconds.
- **Default**: `10000`
- **Format**: Integer

#### superset_proxy_connection_request_timeout_ms

- **Description**: Time the Hopsworks proxy waits for a connection from its pool, in milliseconds.
- **Default**: `10000`
- **Format**: Integer

#### superset_proxy_max_connections

- **Description**: Maximum number of connections the Hopsworks proxy keeps open to Superset.
- **Default**: `50`
- **Format**: Integer

#### superset_proxy_read_timeout_ms

- **Description**: Time the Hopsworks proxy waits for a response from Superset, in milliseconds.
- **Default**: `180000`
- **Format**: Integer
- Raise this if long running SQL Lab queries are cut off by the proxy.

#### superset_semantic_enabled

- **Description**: Enable or disable the members' semantic connections in Superset and dashboards of metrics
- **Default**: `true`
- **Values**: `true` or `false`
- Takes effect only while the semantic layer and Superset are enabled; turned off, the members' semantic keys and connections are removed within ten minutes, see [Dashboards in Superset][semantic-superset-admin].

#### superset_user_roles

- **Description**: Default roles automatically assigned to new Superset users
- **Default**: `Gamma,sql_lab,Dataset`
- **Format**: Comma-separated list of role names
- These roles determine the initial permissions granted to users when they first access Superset from a project.

#### trino_default_catalog

- **Description**: Default catalog to use for the Offline Feature Store Connection
- **Default**: `delta`
- **Values**: `hive`, `delta`, `iceberg`, and `hudi`.

The value is applied when a member's connection is created, so connections created before a change keep the catalog they were created with.

Trino connections are created with multi-catalog enabled (Superset's **Allow changing catalogs** option), so users are not limited to this default.
They select the catalog matching their table format from the **Catalog** dropdown in SQL Lab or when adding a dataset.
Querying a table whose format does not match the selected catalog raises a Trino `UNSUPPORTED_TABLE_TYPE` error; see the [Trino table type error][trino-table-type-error] troubleshooting in the Superset user guide.

### Applying Configuration Changes

After modifying any configuration variable:

1. Click **Save** next to the variable to save the change
2. Verify the change has taken effect by checking Superset behavior
3. Monitor Superset logs for any configuration-related errors

### Configuration Best Practices

- **Limited admin access**: Only grant `superset_admin_roles` to trusted administrators
- **Role defaults**: Set `superset_user_roles` to provide appropriate baseline permissions
- **Testing changes**: Test configuration changes in a development environment first
- **Documentation**: Document any custom configuration changes and update your Helm values accordingly.
