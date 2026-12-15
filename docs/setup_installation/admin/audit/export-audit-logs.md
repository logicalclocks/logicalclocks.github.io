# Export Audit Logs

## Introduction

Audit logs can be exported to your storage of preference.
See [Access Audit Logs](../audit/audit-logs.md) for what the audit logs contain.

## Prerequisites

You need access to the Helm values of the Hopsworks installation.

## Add an output

Logstash sends the audit logs to OpenSearch.
To send them to your own storage as well, add a Logstash output to `olk.logstash.additional_audit_outputs` in the Helm values, for example:

```yaml
olk:
  logstash:
    additional_audit_outputs: |
      http {
        url => "https://audit.example.com/hopsworks"
        http_method => "post"
        format => "json"
      }
```

Then apply the values with `helm upgrade`.
Logstash then sends every audit log entry, with the fields listed in [Access Audit Logs](../audit/audit-logs.md), to your output as well as to OpenSearch.
