---
description: How to read a semantic project in Excel and ODBC tools, through the Apache Arrow Flight SQL ODBC driver or the REST API as CSV, with the connection strings, the Power Query steps and what the driver passes through.
---

# Excel and ODBC { #semantic-excel-odbc }

Excel and other ODBC tools read a semantic project in two ways:

- **ODBC:** the Apache Arrow Flight SQL ODBC driver connects to the semantic gateway's Arrow Flight SQL port and shows the semantic project's [tables][semantic-connect-tables], which MetricFlow SQL statements query.
- **REST as CSV:** a `GET` of the [query endpoint][semantic-query-rest] with the statement or a saved query in the URL answers CSV, which Excel reads with no driver: through **From Web** on Windows, and through the [Power Query template][semantic-excel-power-query] elsewhere.

Both authenticate with an API key with the `FEATURESTORE` and `TRINO` scopes, and both run each statement as a query of the key's user, see [Who a query runs as][semantic-overview-identity].
The examples query the `shop` semantic project of [Write definitions][semantic-define-metrics], with id 7.

## The ODBC driver { #semantic-odbc-driver }

| Platform | Install |
| --- | --- |
| Windows | `Apache-Arrow-Flight-SQL-ODBC-<version>-win64.msi` from the assets of an [Apache Arrow release](https://github.com/apache/arrow/releases) (25.0.0 and later). The driver is named `Apache Arrow Flight SQL ODBC Driver`. |
| Linux (RHEL, AlmaLinux, Rocky 9) | The `arrow-flight-sql-odbc-devel` package from the Apache Arrow repository, with unixODBC, see below. |
| macOS | No released installer yet. |

On AlmaLinux 9:

```bash
sudo dnf install -y epel-release dnf-plugins-core
sudo dnf config-manager --set-enabled crb
sudo dnf install -y https://packages.apache.org/artifactory/arrow/almalinux/9/apache-arrow-release-latest.rpm
sudo dnf install -y unixODBC arrow-flight-sql-odbc-devel
```

The library is `/usr/lib64/libarrow_flight_sql_odbc.so.2600.1.0` for Arrow 26.0.1, and `/usr/share/arrow/flight/sql/odbc/arrow-flight-sql-odbc-template.ini` registers it in `odbcinst.ini`.

### Connection string { #semantic-odbc-connection-string }

```text
Driver={Apache Arrow Flight SQL ODBC Driver};host=semantic.hopsworks.example.com;port=18446;environmentid=7;token=<api key>;useEncryption=true;trustedCerts=C:\certs\hopsworks_semantic_119_7_ca.pem;useSystemTrustStore=false
```

| Key | Value |
| --- | --- |
| `host`, `port` | The gateway's Arrow Flight SQL address, from the [connection details][semantic-connect-details]. |
| `environmentid` | The semantic project's id. The driver sends keys it does not know as headers, which is how the gateway reads it. |
| `token` | The API key, sent as `Authorization: Bearer`. |
| `trustedCerts` | The cluster's CA as a PEM file, which `hops semantic connect <name> --ca-path <file>` writes. Leave it and `useSystemTrustStore=false` out when the system already trusts the gateway's certificate. |

A DSN in `odbc.ini` holds the same keys:

```ini
[hopsworks-shop]
Driver = Apache Arrow Flight SQL ODBC Driver
host = semantic.hopsworks.example.com
port = 18446
environmentid = 7
useEncryption = true
trustedCerts = /home/me/hopsworks_semantic_119_7_ca.pem
useSystemTrustStore = false
```

### Query { #semantic-odbc-query }

The tables are in the catalog `semantic_layer`, under the schema named after the semantic project, `shop`, as views.
From Python with pyodbc:

```python
import os

import pyodbc


api_key = os.environ["HOPSWORKS_API_KEY"]
conn = pyodbc.connect("DSN=hopsworks-shop;token=" + api_key, autocommit=True)
cursor = conn.cursor()
print([row.table_name for row in cursor.tables(catalog="semantic_layer")])
cursor.execute(
    "SELECT customer.country AS country, SUM(revenue) AS revenue "
    "FROM orders GROUP BY 1 ORDER BY 1"
)
print(cursor.fetchall())
```

```text
['orders', 'customers', 'payments', 'regions', 'sales', 'revenue_by_country']
[('NO', 8.0), ('SE', 78.0)]
```

`SUM(revenue)` means `AGG(revenue)` over Arrow Flight SQL, see [Statements over Arrow Flight SQL][semantic-connect-statements].

### What the driver passes through { #semantic-odbc-limits }

The driver passes a statement to the gateway as it is written, so it must be MetricFlow SQL:

- an ODBC function escape, such as `{fn CONVERT(x, SQL_DOUBLE)}`, is not SQL the gateway reads, and is refused with the parser's message;
- `SELECT *` over a dataset returns its rows: its columns, its scalar calculations, each relationship as a row of its key, and NULL for each metric, since a metric is read only through an aggregate, `SUM(...)` or `AGG(...)`;
- `SELECT *` over a saved query's table returns its rows, which makes a saved query the simplest table to import whole.

## Excel through ODBC { #semantic-excel-odbc-steps }

With the driver installed on Windows:

1. **Data** > **Get Data** > **From Other Sources** > **From ODBC**.
2. Under **Data source name (DSN)**, pick the DSN, or **(None)** with the connection string under **Advanced options**.
3. To import a fixed query, type it under **SQL statement (optional)** in **Advanced options**, for example `SELECT customer.country AS country, AGG(revenue) AS revenue FROM orders GROUP BY 1`.
4. Without a statement, the **Navigator** lists the tables under `semantic_layer` and the semantic project's name; pick a saved query's table.
5. **Load** imports the rows; **Data** > **Refresh All** runs the query again.

Excel imports a copy of the rows: each refresh is one query.
Not yet tested in Excel itself.

## Excel from the web, no driver { #semantic-excel-web }

`GET` on the query endpoint takes a saved query, or a URL-encoded statement, as URL parameters, and answers CSV with `format=csv`:

```text
https://<hopsworks host>/semantic-layer/v2/projects/7/query?savedQuery=revenue_by_country&format=csv
```

```text
country,revenue
SE,78.0
NO,8.0
```

```text
https://<hopsworks host>/semantic-layer/v2/projects/7/query?sql=SELECT%20DATE_TRUNC(%27month%27%2C%20ordered_at)%20AS%20month%2C%20AGG(revenue)%20AS%20revenue%20FROM%20orders%20GROUP%20BY%201%20ORDER%20BY%201&format=csv
```

```text
month,revenue
2026-01-01 00:00:00,50.0
2026-02-01 00:00:00,36.0
```

In Excel on Windows:

1. **Data** > **From Web**, then **Advanced**.
2. Put the URL in **URL parts**.
3. Under **HTTP request header parameters**, add `Authorization` with the value `ApiKey <api key>`.
4. When Excel asks how to sign in to the site, choose **Anonymous**: the header carries the key.
5. **Load** the table; **Refresh All** queries again.

Excel for Mac has no **Advanced** dialog under **From Web**; there, the [Power Query template][semantic-excel-power-query] goes into **Get Data** > **Blank Query** > **Advanced Editor**, untested.
Excel checks the gateway's certificate against the computer's trust store, so a cluster whose certificate comes from the Hopsworks CA needs that CA trusted on the computer.
Not yet tested in Excel itself.

### Power Query template { #semantic-excel-power-query }

The same query as a POST from Power Query's **Advanced Editor**, for a statement too long for a URL:

```text
let
    ApiKey = "<api key>",
    Body = "{""sql"": ""SELECT DATE_TRUNC('month', ordered_at) AS month, AGG(revenue) AS revenue FROM orders GROUP BY 1 ORDER BY 1""}",
    Response = Web.Contents(
        "https://<hopsworks host>/semantic-layer/v2/projects/7/query",
        [
            Headers = [Authorization = "ApiKey " & ApiKey, #"Content-Type" = "application/json", Accept = "text/csv"],
            Content = Text.ToBinary(Body)
        ]
    ),
    Rows = Csv.Document(Response, [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Table = Table.PromoteHeaders(Rows, [PromoteAllScalars = true])
in
    Table
```

The URL takes `sql` or `savedQuery`, `cache` (`true` or `false`) and `format`, see [Query over REST][semantic-query-rest].
A CSV answer holds at most the gateway's JSON row cap, 100,000 rows by default, and 64 MiB counted as JSON text; a larger answer is refused with 413 `SEMANTIC_LAYER_INVALID_QUERY`, see [Limits][semantic-query-limits].
A cut answer carries the header `X-Semantic-Truncated: true`, which Excel does not show: a query that may return more rows needs a `LIMIT`, a coarser grain or a `WHERE`.
