---
description: How to connect JDBC, ADBC and ODBC clients and BI tools to a Hopsworks semantic project over Arrow Flight SQL, the tables they see, the MetricFlow SQL statements they send, and the limits and administration of the Flight SQL port.
---

# Connect Arrow Flight SQL Clients { #semantic-connect-clients }

The semantic gateway serves each semantic project over Arrow Flight SQL: its datasets, entities, constellations and saved queries are tables, and a statement is [MetricFlow SQL][semantic-query-sql], as over REST.
JDBC, ADBC and ODBC clients, BI tools and Superset connect with a host, an API key and the id of a semantic project, or of a Hopsworks project.
A query runs on Trino as the API key's user, as a query from Python or the CLI does, unless the result cache answers it, see [Who a query runs as][semantic-overview-identity].

The examples use the `shop` semantic project of [Write definitions][semantic-define-metrics], with id 7, in the project `shop` with id 119.
The Hopsworks host is `hopsworks.example.com`, and the load balancer of the Flight SQL port is `semantic.hopsworks.example.com`.

## Endpoints { #semantic-connect-endpoints }

| API | Address | Used by |
| --- | --- | --- |
| REST | `https://<hopsworks host>/semantic-layer/v2/` | The Python client, the CLI, the UI, apps, Excel's From Web, see [Query over REST][semantic-query-rest] |
| Arrow Flight SQL | `grpc+tls://<flight host>:18446` | ADBC, the Arrow Flight SQL JDBC and ODBC drivers, BI tools, Superset |

- A Flight SQL call sends the API key as `authorization: Bearer <api key>`, and one of two headers: `environmentid`, a semantic project's id, or `projectid`, a Hopsworks project's id, see [One connection for a Hopsworks project][semantic-connect-project-scope].
  A call with both headers, or neither, is refused with `UNAUTHENTICATED`.
- The API key needs the `FEATURESTORE` and `TRINO` scopes, and its user must be a member of the semantic project's project.
- The Flight SQL host is the one in the connection details: the semantic gateway's load balancer when an administrator set one up, see [For administrators][semantic-connect-admin].
  Otherwise it is the gateway's Service, `semantic-gateway.<namespace>.svc.cluster.local`, which only clients inside the cluster reach.
  Inside the cluster, `semantic-gateway.service.consul` and `semantic-gateway.<namespace>.svc` work as well, on the same port.
- The Flight SQL port presents a certificate issued by the cluster's CA, so a client outside the cluster needs that CA unless it already trusts it.

## Connection details { #semantic-connect-details }

Hopsworks hands out what a client needs, apart from the API key.

=== "Python"

    ```python
    import hopsworks


    project = hopsworks.login()
    shop = project.get_semantic_layer_api().get_project("shop")
    info = shop.connection_info()
    print(info["jdbc_url"])
    print(info["adbc_uri"], info["catalog"], info["schema"], info["ca_path"])
    ```

    ```text
    jdbc:arrow-flight-sql://semantic.hopsworks.example.com:18446?environmentid=7
    grpc+tls://semantic.hopsworks.example.com:18446 semantic_layer shop /tmp/hopsworks_semantic_119_7_ca.pem
    ```

=== "CLI"

    ```bash
    hops semantic connect shop
    ```

    ```text
    FIELD        VALUE
    -----------  ----------------------------------------------------------------------------
    catalog      semantic_layer
    schema       shop
    flight host  semantic.hopsworks.example.com
    flight port  18446
    jdbc url     jdbc:arrow-flight-sql://semantic.hopsworks.example.com:18446?environmentid=7
    adbc uri     grpc+tls://semantic.hopsworks.example.com:18446
    rest url     https://hopsworks.example.com/semantic-layer/v2/projects/7
    ca path      /tmp/hopsworks_semantic_119_7_ca.pem
    ```

`connection_info()` and `hops semantic connect` write the cluster's CA to `hopsworks_semantic_<project id>_<semantic project id>_ca.pem` in the temporary directory, or to `ca_path` and `--ca-path`, and give its path as `ca_path`, `None` when the cluster's certificates need no private CA.

In the UI, open the semantic project and click **Connect a client**.
The dialog shows the **REST URL**, the **Flight host** and **Flight port**, the **Flight SQL JDBC URL**, the **ADBC URI**, the **Catalog** and **Schema**, and the **Cluster CA** with a download of `ca.pem`.

Over REST, `GET /hopsworks-api/api/project/<project id>/semantic/projects/<semantic project id>/connection` answers:

```json
{
  "semanticProjectId": 7,
  "catalog": "semantic_layer",
  "schema": "shop",
  "restUrl": "https://hopsworks.example.com/semantic-layer/v2/projects/7",
  "flightHost": "semantic.hopsworks.example.com",
  "flightPort": 18446,
  "jdbcUrl": "jdbc:arrow-flight-sql://semantic.hopsworks.example.com:18446?environmentid=7",
  "adbcUri": "grpc+tls://semantic.hopsworks.example.com:18446",
  "caPem": "-----BEGIN CERTIFICATE-----\n..."
}
```

Data owners, Data scientists and Observers of the project read it; an API key needs the `FEATURESTORE` scope.
`caPem` is null when Hopsworks could not read the CA.

## The tables { #semantic-connect-tables }

| Level | Name |
| --- | --- |
| Catalog | `semantic_layer` |
| Schema | The semantic project, by its name and not its id: `shop` |
| Tables | The datasets, entities, constellations and saved queries: `orders`, `customers`, `payments`, `regions`, `sales`, `revenue_by_country` |

- Every table has the type `VIEW`; a tool that lists only `TABLE` objects finds none.
- A table's columns are its fields, except relationships and roles that reference a table; a statement still reads a field across them, as `customer.country`.
- Each column carries the Arrow field metadata `semantic.kind`, such as `column`, `calculation`, `metric` or `role`, so a tool can tell the metrics, which it aggregates, from the columns it groups by.
- A result's column types are the ones Trino gives the compiled statement.
- The tables are those of the semantic project's current build, and a [prepared statement][semantic-connect-handles] keeps the build it was prepared on.
- A statement names a table as `orders` or `shop.orders`.

### One connection for a Hopsworks project { #semantic-connect-project-scope }

A client that sends `projectid: <Hopsworks project id>` in place of `environmentid` connects to every semantic project of that project at once, which is how Superset connects:

| Level | Name |
| --- | --- |
| Catalog | `semantic_layer` |
| Schema | One per semantic project of the project, named as the semantic project: `shop` |
| Tables | In each schema, the semantic project's tables |

- A statement names at least one table with its schema, `shop.orders`, and reads the tables of one schema: without a schema it is refused with `name the statement's table with its schema, the semantic project, as <schema>.<table>; the schemas are [shop]`.
  It runs as a query of that semantic project, which the result cache, the query history and the limits count it under.
- SQL names do not tell case apart, so a statement that names one of two semantic projects whose names differ only in case is refused; connect to one of them with `environmentid` instead.
- A semantic project without a valid build has a schema and no tables, and so has one whose current build an earlier Hopsworks release made, until it compiles again; a project without semantic projects has no schemas.
- Creating or deleting a semantic project changes the schemas, and needs no change to the connection.

## Statements over Arrow Flight SQL { #semantic-connect-statements }

A statement is MetricFlow SQL, with one addition for tools that write their own aggregates: `SUM`, `AVG`, `MIN`, `MAX`, `COUNT` and `ANY_VALUE` around a metric column mean `AGG` of that metric.

```sql
SELECT customer.country AS country, SUM(revenue) AS revenue
FROM orders
GROUP BY 1
ORDER BY 1
```

| country | revenue |
| --- | --- |
| NO | 8.0 |
| SE | 78.0 |

!!! warning "An aggregate around a metric column is the metric itself"

    `SUM(revenue)`, `AVG(revenue)` and `COUNT(revenue)` all return `revenue`, computed by its definition at the grain of the `GROUP BY`: `COUNT(revenue)` is not a count.
    A ratio such as `AVG(avg_order_value)` is the ratio at that grain, never an average of finer rows.
    BI tools wrap a metric in the aggregate their user picks, and get the metric whichever it is.

- Over a dataset, `COUNT(*)` counts its rows; over a constellation, it is refused with `Only AGG(metric) can aggregate over a constellation: COUNT(*)`.
- A statement over REST takes `AGG` only, see [MetricFlow SQL][semantic-query-sql].
- A statement runs as any query: it uses the [result cache][semantic-result-cache], it fails when its result is over the row cap of [Limits][semantic-connect-limits], its time values are UTC wall time, see [Timestamps][semantic-connect-timestamps], and it is recorded in the [query history][semantic-query-history] with the surface `FLIGHT`.

## Arrow Flight SQL JDBC driver { #semantic-connect-jdbc }

The Apache Arrow Flight SQL JDBC driver, `org.apache.arrow:flight-sql-jdbc-driver`, connects with the JDBC URL of the connection details and the API key:

```text
jdbc:arrow-flight-sql://semantic.hopsworks.example.com:18446?environmentid=7&token=<api key>
```

With a private CA, add the CA file:

```text
jdbc:arrow-flight-sql://semantic.hopsworks.example.com:18446?environmentid=7&token=<api key>&useEncryption=true&tlsRootCerts=/home/me/hopsworks_semantic_119_7_ca.pem
```

The driver sends `environmentid` as a header of that name, and `token` as `Authorization: Bearer <token>`.
The examples use version 19.0.0 of the driver.

In DBeaver and other JDBC tools, add the driver:

| Setting | Value |
| --- | --- |
| Driver class | `org.apache.arrow.driver.jdbc.ArrowFlightJdbcDriver` |
| URL | The JDBC URL above, without `token` |
| Driver property `token` | The API key |

The tables show under the catalog `semantic_layer`, the schema `shop`, and **Views**.
Run the client JVM with `-Duser.timezone=UTC` to see the time values as stored, see [Timestamps][semantic-connect-timestamps].

## ADBC { #semantic-connect-adbc }

`adbc-driver-flightsql` connects to the ADBC URI, with the API key and the semantic project's id as headers:

```bash
pip install "adbc-driver-flightsql==1.13.0" pyarrow
export SSL_CERT_FILE=/tmp/hopsworks_semantic_119_7_ca.pem
export HOPSWORKS_API_KEY=<api key>
```

```python
import os

import adbc_driver_flightsql.dbapi as flight_sql
from adbc_driver_flightsql import DatabaseOptions


conn = flight_sql.connect(
    "grpc+tls://semantic.hopsworks.example.com:18446",
    db_kwargs={
        DatabaseOptions.AUTHORIZATION_HEADER.value: "Bearer "
        + os.environ["HOPSWORKS_API_KEY"],
        DatabaseOptions.RPC_CALL_HEADER_PREFIX.value + "environmentid": "7",
    },
)
with conn.cursor() as cur:
    cur.execute(
        "SELECT customer.country AS country, AGG(revenue) AS revenue "
        "FROM orders GROUP BY 1 ORDER BY 2 DESC"
    )
    print(cur.fetch_arrow_table().to_pandas())
conn.close()
```

```text
  country  revenue
0      SE     78.0
1      NO      8.0
```

ADBC reads a private CA from `SSL_CERT_FILE`.

## ODBC and BI tools { #semantic-connect-odbc }

The Apache Arrow Flight SQL ODBC driver, shipped for Windows and Linux with Apache Arrow releases since 25.0.0, takes a connection string:

```text
Driver={Apache Arrow Flight SQL ODBC Driver};host=semantic.hopsworks.example.com;port=18446;environmentid=7;token=<api key>;useEncryption=true;trustedCerts=C:\certs\hopsworks_semantic_119_7_ca.pem;useSystemTrustStore=false
```

The driver sends connection properties it does not know, such as `environmentid`, as headers.
Install, a DSN, and Excel: [Excel and ODBC][semantic-excel-odbc].

| Tool | How |
| --- | --- |
| DBeaver and other JDBC tools | The [JDBC driver][semantic-connect-jdbc]. |
| Tableau | **Other Databases (JDBC)**, with the JDBC driver and URL, browsing the tables; Tableau wraps each metric in `SUM`, which means the metric. Not tested. |
| Power BI | **Get Data** > **ODBC**, with the connection string, in Import mode. Not tested. |
| Superset | Each member's semantic connection of a project, see [Dashboards in Superset][semantic-superset-dashboards]. |

A tool that runs as a service, such as Tableau Cloud, reaches the gateway from the internet, and needs a certificate from a public CA.
dbt's Semantic Layer clients, such as `dbt-sl-sdk` and dbt's Tableau and Power BI connectors, do not connect: they send dbt's own request model, which the gateway does not serve.

## Timestamps { #semantic-connect-timestamps }

A `TIMESTAMP` column comes back as a timestamp without a time zone, Arrow `timestamp[ms]`, holding UTC wall time: the queries run on Trino in UTC.
pyarrow and pandas show them as they are.
The Arrow Flight SQL JDBC driver 19.0.0 shows them shifted by the client JVM's offset from UTC, such as `2025-12-31 23:00` for `2026-01-01 00:00` on a client in CET; run the client JVM with `-Duser.timezone=UTC` to read the values as stored.

## Query handles { #semantic-connect-handles }

A Flight SQL ticket and a prepared statement are signed handles that carry the statement, the build it was compiled on, the user and the semantic project.
Any replica of the gateway serves a handle, so a client can fetch from another replica than the one that compiled the statement.

- A handle is valid for 1 hour after it was issued, and then refused with `UNAUTHENTICATED: the query handle expired, prepare the statement again`.
- A handle whose build was deleted is refused with `NOT_FOUND` and the same message; a semantic project keeps its 20 newest builds.
- A prepared statement answers from the build it was prepared on, even after a newer build answers queries, so its columns do not change under a client.
- A handle used by another user, or with another semantic project, is refused with `UNAUTHENTICATED`.

## Limits { #semantic-connect-limits }

| API | Most rows | When a result is larger |
| --- | --- | --- |
| Arrow Flight SQL | 1,000,000 | The call fails after the first 1,000,000 rows with an error that says the result was cut, so a client that reads the whole result gets the error, not the rows. |
| REST, JSON or CSV | 100,000 | The result stops there, with `truncated: true` and the `X-Semantic-Truncated: true` header. |
| REST, Arrow | 1,000,000 | The result stops there; `X-Semantic-Truncated: true` is set when the cut is known before the first rows are sent, and `X-Semantic-Max-Rows` gives the cap. |

- Both APIs share the query slots of a gateway replica, 16 by default, and the query time, 300 seconds, of [Query the semantic layer][semantic-query-limits].
- A replica's Arrow buffers are bounded, half the JVM heap by default; a query that finds them full fails with `UNAVAILABLE`, as does one that finds no free query slot or compiler thread in time, or whose user already has 4 requests to the compiler in flight, and can be sent again.
- A client that cancels a statement's stream, or disconnects, ends the statement's query on Trino and frees its query slot at once; the [query history][semantic-query-history] records it `CANCELLED`.
- A statement whose handle would be larger than 64 KiB is refused with `the statement is too large`; the other limits of a statement are those of [Query the semantic layer][semantic-query-limits].

## For administrators { #semantic-connect-admin }

The semantic gateway is installed with `global._hopsworks.semanticLayer.enabled`, which by default, `null`, installs it on a full platform with Trino and the nginx ingress class, see [Install or leave it out][semantic-admin-enable].
REST needs nothing more: the `hopsworks` chart adds an Ingress for `/semantic-layer/` on the ingress hosts.
Clients outside the cluster reach the Flight SQL port through a load balancer.

```yaml
semantic-gateway:
  externalLoadBalancer:
    enabled: true
    hostname: semantic.hopsworks.example.com

hopsworks:
  variables:
    loadbalancer_external_domain_semantic_gateway: semantic.hopsworks.example.com
```

### The Flight SQL load balancer { #semantic-connect-admin-lb }

- `semantic-gateway.externalLoadBalancer.enabled: true` makes the Service `semantic-gateway-external` on `flightPort`, 18446.
  It is off by default, since REST reaches the gateway through the Hopsworks ingress; `null` follows `global._hopsworks.externalLoadBalancers.enabled`.
  The other settings are those of the chart's other external load balancers: `class` and `annotations`, `managed: false` for a NodePort Service with an optional `nodePort`, and on AWS a TargetGroupBinding to `global.unmanagedLoadBalancers.semanticGateway.targetGroupId`.
- Clients check the name they dial against the gateway's certificate, so put the load balancer's DNS name, or IP address, in `externalLoadBalancer.hostname`.
  The chart adds it to the gateway's certificate, which otherwise holds only the names inside the cluster.
  Set it at install: the names of the certificate do not change on an upgrade unless the HopsworksCert `semantic-gateway` is deleted first.
- Set `hopsworks.variables.loadbalancer_external_domain_semantic_gateway` to the same name, so the connection details carry it.
  Left unset, the connection details carry the gateway's Service inside the cluster, which clients outside it cannot reach.
- `hopsworks.variables.semantic_gateway_flight_port`, `"18446"`, is the port the connection details carry; change it with `flightPort`, or when the load balancer listens on another port.

### The signing key { #semantic-connect-admin-signing-key }

The gateway signs query handles with a key from a Secret, under `current`, and also accepts a key under `previous`.
Each key is at least 32 characters.

- With `signingKey.existingSecret: null`, a pre-install and pre-upgrade hook Job, `semantic-gateway-signing-init`, creates the Secret `semantic-gateway-signing` with a random key when it holds none, and leaves a key that exists alone.
  This works under ArgoCD too.
  Uninstalling Hopsworks deletes the Secret, with `hopsworks.cleanupOnUninstall.enabled`, `true` by default.
- To manage the key yourself, create a Secret and name it in `existingSecret`; the hook Job then does not run:

```bash
kubectl -n hopsworks create secret generic semantic-gateway-signing-key \
  --from-literal=current="$(openssl rand -hex 32)"
```

Rotate the key in two rollouts, restarting the gateway after each change of the Secret with `kubectl -n hopsworks rollout restart deployment/semantic-gateway`:

1. Add the new key under `previous`, so every replica accepts it.
2. Move the new key to `current` and the old key to `previous`.

Handles signed with the old key keep working until they expire, after `handleTtlSeconds`; then the old key can be removed.

### Gateway values { #semantic-connect-admin-values }

| `semantic-gateway` value | Default | Meaning |
| --- | --- | --- |
| `flightPort` | `18446` | The Flight SQL port. |
| `handleTtlSeconds` | `3600` | How long a Flight SQL ticket or prepared statement stays valid. |
| `arrowMemoryLimitBytes` | `null` | The Arrow buffers a replica's queries hold at once; null is half the JVM heap. |
| `maxRows` | `1000000` | The rows of an Arrow result, over Flight SQL and REST. |

The [result cache][semantic-result-cache-admin] has its own values, and [Semantic Layer administration][semantic-admin] lists every value of the service.

!!! api "API reference"

    - <code class="doc-symbol doc-symbol-class"></code> [`SemanticProject`][hopsworks_common.semantic_layer.SemanticProject]
        - <code class="doc-symbol doc-symbol-method"></code> [`connection_info`][hopsworks_common.semantic_layer.SemanticProject.connection_info]
    - <code class="doc-symbol doc-symbol-docs"></code> [Arrow Flight SQL](https://arrow.apache.org/docs/format/FlightSql.html)

    <a class="hops-api-cta" href="../../../../python-api/hopsworks/">Browse the full Python API :material-arrow-right:</a>
