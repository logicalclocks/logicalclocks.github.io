# Access Audit Logs

## Introduction

Hopsworks collects audit logs on all URL requests to the application server.
A Filebeat sidecar of the `hopsworks-instance` pods ships them to Logstash, which writes them to OpenSearch, into the daily `.rest_api_audit-*` indices.

## Prerequisites

You need an administrator account on the Hopsworks cluster.

## Step 1: Configure Audit logs

Set the audit log variables in `hopsworks.variables` of the Helm values.
The chart writes them from the Helm values when Hopsworks is upgraded, so a value changed only on the Configuration page goes back after an upgrade.
The exception is `audit_log_date_format`, which the chart does not set: change it on the _Cluster Settings_ Configuration page.
You can access the page by clicking on your name, in the top right corner, choosing _Cluster Settings_ from the dropdown menu, then choosing _Configuration_ under _Infrastructure_ in the left sidebar.

<figure>
 <img src="../../../../assets/images/admin/audit/audit-log-vars.png" alt="Audit log configuration" />
 <figcaption>Audit log configuration</figcaption>
</figure>

Type _audit_ in the search box to see the configuration variables associated with audit logs.
To edit a configuration variable, you can click on the edit button (:material-pencil:), insert the new value and save changes clicking on the check mark (:material-check:).

!!! info "Audit logs configuration variables"

    | Name                  | Description                                                                                                                                                                                        |
    | --------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
    | audit_log_count       | the number of files to keep when rotating logs (java.util.logging.FileHandler count)                                                                                                               |
    | audit_log_date_format | the Java date pattern of the `dateTime` field, `yyyy-MM-dd HH:mm:ss` by default.                                                                                                                  |
    | audit_log_file_format | log file name pattern. (java.util.logging.FileHandler.pattern)                                                                                                                                     |
    | audit_log_file_path   | the directory the audit log files are written to, `/audit-logs` by default.                                                                                                                        |
    | audit_log_file_type   | the output format of the log file. Can be one of io.hops.hopsworks.audit.helper.JSONLogFormatter (default), java.util.logging.SimpleFormatter, or io.hops.hopsworks.audit.helper.HtmlLogFormatter. |
    | audit_log_size_limit  | the maximum number of bytes to write to any one file. (java.util.logging.FileHandler.limit)                                                                                                        |

!!! warning
    Hopsworks reads these variables when it starts, so restart the `hopsworks-instance` pods to apply changes.
    OpenSearch parses only the JSONLogFormatter file type, so keep it.

## Step 2: Access the Logs

Open OpenSearch Dashboards from the _Monitoring_ page, as described in [Services Logs](../monitoring/services-logs.md), and select the `.rest_api_audit-*` index pattern.

The files themselves are in the `hopsworks-instance` pods, under `audit_log_file_path`:

```bash
kubectl exec -n <namespace> deploy/hopsworks-instance -c hopsworks-instance -- ls /audit-logs
```

!!! note "Example of audit logs using JSONLogFormatter"

    ```json
    {"className":"io.hops.hopsworks.api.user.AuthService","methodName":"login","parameters":"[admin@hopsworks.ai, org.apache.catalina.connector.ResponseFacade@2de6dd0b, org.apache.catalina.connector.RequestFacade@7a82f674]","outcome":"200","caller":{"username":null,"email":"admin@hopsworks.ai","userId":null},"clientIp":"10.0.2.2","userAgent":"Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/107.0.0.0 Safari/537.36","pathInfo":"/auth/login","dateTime":"2022-11-09 12:00:08"}
    ```

Regardless the format, each line in the audit logs can contain the following variables:

!!! info "Audit log variables"

    | Name       | Description                                                                 |
    | ---------- | --------------------------------------------------------------------------- |
    | className  | the class called by the request                                             |
    | methodName | the method called by the request                                            |
    | parameters | parameters sent from the client                                             |
    | outcome    | response code sent from the server                                          |
    | caller     | the logged in user that made the request. Can be username, email, or userId |
    | clientIp   | the IP address of the client                                                |
    | userAgent  | the browser used by the client                                              |
    | pathInfo   | the URL path called by the client                                           |
    | dateTime   | time of the request                                                         |

## Going Further

You can [export audit logs](../audit/export-audit-logs.md) to use them outside Hopsworks.
