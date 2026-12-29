---
description: Admin guide to Service Logs, the Cluster Settings pages that list every Hopsworks service with its errors and warnings and search the logs of one service, and to their OpenSearch Dashboards dashboards.
---

# Service Logs { #services-logs }

Hopsworks collects the logs of its services with Filebeat, parses them with Logstash and indexes them in OpenSearch.
**Service Logs** lists every service with its recent errors and warnings, and opens a search page made for each service.
Each service also has a dashboard in OpenSearch Dashboards.

Sign in as a Hopsworks administrator, open your user menu, and select **Cluster Settings** > **Service Logs**, under **Observability**.
The **Service Logs** button of the **Monitoring** page opens it too.

For the logs of a single platform pod, see [Inspect Kubernetes resources][cluster-overview-kubernetes].
For a support archive, see [Collect a support archive][hopsworks-collect-logs].

## Overview { #services-logs-overview }

The overview lists the services by group.
For each service it shows the number of errors and warnings in the last hour and the last 24 hours, the number of lines per hour over the last 24 hours, and the time of its last line.
A service without lines in the last 24 hours shows instead:

| Shown | Meaning |
| --- | --- |
| No lines in 24 h | No line of the service was indexed in the last 24 hours: the service wrote none, it wrote only lines that Hopsworks drops as noise, such as health checks, or its lines did not reach OpenSearch. |
| No lines in 24 h, followed by `olk.filebeat.extraNamespaces` and namespaces | The service runs outside the Hopsworks namespace and no line of it was indexed in the last 24 hours: if it runs, check that its namespaces are in `olk.filebeat.extraNamespaces`, see [Services outside the Hopsworks namespace][services-logs-other-namespaces]. |
| Disabled | The service is turned off on this cluster. |

When Hopsworks cannot reach OpenSearch, for example while OpenSearch restarts, the page shows **Search unavailable** instead of the services.

Select a service to open its page.

## Search the logs of a service { #services-logs-search }

The page of a service searches only the lines of that service:

- **Time range**: from the last 15 minutes up to the [retention period][services-logs-retention].
- **Levels**: `TRACE`, `DEBUG`, `INFO`, `WARN`, `ERROR` and `FATAL`.
  Hopsworks maps the level word each service writes to one of these, for example `SEVERE` to `ERROR`, and keeps the word as written in the `priority` field.
  A JSON line whose level no parser finds takes it from its own `level`, `severity`, `lvl` or `levelname` key, and a line without a level word is `INFO`.
- **Components**: the parts of the service, such as the NameNodes and DataNodes of HopsFS.
- **Filters**: the fields of the service, such as a Kafka topic or the HTTP status of a request.
  A list offers the values found in the time range, a text field matches one value exactly, and a range takes a minimum and a maximum.
- **Search**: text matched in the message and the stack trace of each line, up to 500 characters.
  The text is plain: quotes, wildcards and words such as `AND` are not query syntax.
- **Saved searches**: ready-made searches for what usually goes wrong in the service, such as a failed model deployment or a change of Kafka partition leaders.
  The other controls still apply to a saved search.

The histogram counts the lines over the time range, stacked by level.
Lines indexed before the upgrade to 5.4 have no level: the histogram counts them as `UNKNOWN`, and a level filter leaves them out.
Drag across the histogram to zoom into an interval.

The results list the newest lines first, with their time, level and message, and the columns of the service.
The page address holds the search, so another administrator who opens a copy of it gets the same search.
A relative time range in the address, such as **Last hour**, counts back from the moment the address is opened.
When some of the log indices do not answer, the pages show what the others returned, with the warning "Some log indices did not answer; the results may be incomplete."

Select a line to open it in a side panel, with its message, its stack trace, its fields, and the lines the same container wrote just before and after it.
A message and a stack trace are stored up to 65,536 characters each; a longer one is cut and its line has the tag `svc_truncated`.
The fields are the level as written, the component, logger, pod, container, host, project and user, the columns of the service, the other `svc.<service>.*` fields of the service, and, under `attrs`, the keys of a JSON line that no parser took.
Other fields a parser takes from a line are in [Discover][services-logs-discover].
**Copy link** in the side panel copies an address that opens the line with the absolute time range of the current results.

### Backend lines { #services-logs-backend-lines }

Part of the work of some services runs in the Hopsworks backend, such as the compiles of the semantic layer, the operations on Python environments and the cost updates from OpenCost.
The **Backend lines** section of their page shows the lines the Hopsworks backend writes about the service.
These lines belong to the Hopsworks backend service and are kept apart from the results of the service.

### Kubernetes events { #services-logs-kubernetes-events }

**Kubernetes events** opens the **Events** page of the [cluster overview][cluster-overview-kubernetes] on the namespace of the service: the Hopsworks namespace, or the first namespace of a [service outside it][services-logs-other-namespaces].
The Events page shows a namespace outside the Hopsworks namespace only when `hopsworks.adminCluster.namespaces` in the Helm values lists it.
The page lists the events of the whole namespace.
Some failures show only as events, such as a pod that cannot be scheduled or an image that cannot be pulled.

## Dashboards { #services-logs-dashboards }

**Open dashboard** opens the dashboard of the service in OpenSearch Dashboards, in a new tab.
Each service dashboard shows the lines over time by level, the components that write the most lines, the latest `WARN`, `ERROR` and `FATAL` lines, and panels for the failures of the service.
An overview dashboard covers all services.

Every administrator opens OpenSearch Dashboards from Hopsworks as the same service log viewer user, in its private tenant, so the dashboards and every object saved there are shared by all administrators.
Hopsworks installs the dashboards, with their visualizations and saved searches, and replaces them after an upgrade that changes them, so a change made to one of them in place is lost.
To keep a change, save it under a new title with **Save as new dashboard**, **Save as new visualization** or **Save as new search** in the save dialog.

With an external OpenSearch, Hopsworks installs no dashboards and **Open dashboard** is not available.

## Services { #services-logs-services }

| Group | Service | Lines from |
| --- | --- | --- |
| Platform | Hopsworks backend | The Hopsworks instances, the admin instance and its sidecar, the certificate authority, the schema migrations, the audit log shipper and the init jobs. |
| | Consul | The Consul servers, the catalog sync and the ACL setup jobs. |
| | Image registry | The Docker registry, its configurer and the jobs that load the preset images. |
| | Python environments | The operations on Python environments, such as image builds and library listings, one component per operation, and BuildKit. |
| | Certificates | The cert-manager controller, CA injector and webhook, and the certificates operator. |
| Data | RonDB | The data nodes, management nodes and MySQL servers, the REST API server, the exporter, the backups and the setup jobs. |
| | HopsFS | The NameNodes and DataNodes, the CSI node plugin, the FUSE mounts and the setup jobs. |
| | OnlineFS | OnlineFS and its setup job. |
| | Hive metastore | The metastore and its setup job. |
| | Object store (MinIO) | MinIO and its bucket sidecar. |
| Query and streaming | Kafka | The brokers, the controllers and the Strimzi operators. |
| | Trino | The coordinator, the workers, their sidecar and the setup jobs. |
| | ArrowFlight (Flying Duck) | The ArrowFlight server. |
| | Semantic layer | The semantic gateway and its signing key job. |
| | Superset | The web server, the workers, the MCP server, the metadata database, Redis, and the init and backup jobs. |
| Serving | Model and agent serving | The KServe controller, the model serving webhook and authenticator, and the Knative and Istio components where they run. |
| | LLM gateway | Envoy Gateway, the AI Gateway controller, the gateway proxies and their external processor, the rate limit service and its Redis, and the OTLP collector. |
| | Autoscaling (KEDA) | The KEDA operator, metrics API server and admission webhooks, and the KEDA HTTP add-on. |
| Compute | Airflow | The API server, the scheduler, the DAG processor, StatsD, the database migrations and the orphan cleanup. |
| | Spark | The Spark operator controller and webhook, and the Spark history server. |
| | Remote shuffle service | The shuffle coordinator, the shuffle servers, and the operator controller and webhook. |
| | Ray | The KubeRay operator. |
| | Kueue | The Kueue controller, when [collected][services-logs-other-namespaces]. |
| | Run:ai | The Run:ai scheduler, binder, pod grouper, queue controller, admission, agent, cluster sync and operator, when [collected][services-logs-other-namespaces]. |
| | OpenCost | The OpenCost exporter, when [collected][services-logs-other-namespaces]. |
| | Backups (Velero) | The Velero server, when [collected][services-logs-other-namespaces], and the job that updates the backup schedules. |
| Observability | OpenSearch | The OpenSearch nodes, OpenSearch Dashboards, and the setup and snapshot jobs. |
| | Metrics and alerting | Prometheus, the Prometheus adapter, Alertmanager, Pushgateway, node exporter, kube-state-metrics, the other exporters and Grafana. |

A container in the Hopsworks namespace that none of these services claims writes its lines with the service `other`, and its container name as the component.
In a namespace of `olk.filebeat.extraNamespaces`, such a line gets the service `other`, the component `<namespace>/<container>` and the tag `svc_unclassified`.
Filebeat and Logstash do not collect their own lines: read them with `kubectl logs`.
The lines of jobs, Python apps, Jupyter servers, Spark applications and deployments are not service logs, nor are those of the HopsFS FUSE mounts in their pods: they stay in the logs of the job, app, server or deployment.

## Services outside the Hopsworks namespace { #services-logs-other-namespaces }

Kueue, Run:ai, OpenCost and the Velero server run in their own namespaces, and Filebeat does not collect them by default.
To collect them, add their namespaces to `olk.filebeat.extraNamespaces` in the Helm values and run `helm upgrade`.
Helm replaces lists, so keep any namespaces the list already holds:

```yaml
olk:
  filebeat:
    extraNamespaces:
      - kueue-system
      - runai
      - opencost
      - velero
```

| Service | Default namespaces |
| --- | --- |
| Kueue | `kueue-system` |
| Run:ai | `runai`; `runai-backend` for the control plane; `kai-scheduler` for KAI Scheduler installed alone |
| OpenCost | `opencost` |
| Backups (Velero) | `velero` |

Service Logs recognises Kueue, OpenCost and Velero by their labels in any namespace of `olk.filebeat.extraNamespaces`, so one installed in another namespace is recognised once that namespace is listed.
Run:ai is recognised only in the namespaces in the table, and the lines of one installed in another namespace get the service `other`.

When several Hopsworks releases share a Kubernetes cluster, collect these namespaces in one release only.
These services serve every release on the cluster, so their lines name the workloads and projects of every tenant, and each release that collects them shows those lines to its own administrators.

## Services you add { #services-logs-extend }

`olk.logstash.extendServicesPipeline` names a service by a pod label, for pods that none of the services above claims:

```yaml
olk:
  logstash:
    extendServicesPipeline:
      - serviceLabelKey: app
        serviceLabelValue: payments
        mutateRenameFields:
          msg: log_message
          severity: level
          time: logdate
          customerId: "[attrs][customer]"
```

The lines of these pods get the service `payments` and their container name as the component.
`mutateRenameFields` renames a field of the line, or a key of a JSON line, into another field.
Rename into a common field listed under [Discover][services-logs-discover], such as `log_message`, `level` or `logger_name`, into `logdate` for a time in ISO 8601, or into `[attrs][<name>]`, quoted in YAML.
A rename into a field the index does not map, or into `svc`, lands under `attrs` with the same name: `code: status_code` gives `attrs.status_code`.
The keys of a JSON line that nothing renames are kept in `attrs` under their own names.
Entries do not apply to pods in project namespaces, whose labels the members of the project set.
These services have no page on Service Logs: search them in [Discover][services-logs-discover].

## Retention { #services-logs-retention }

Service logs are indexed in one `.services-YYYY.MM.dd` index per day, the UTC day each line was indexed.
Each of these indices has one primary shard, as the chart creates it, and must keep it: do not split or shrink them, and restore them only from snapshots of the same Hopsworks installation.
The search pages rely on it to page through the lines without skipping any, and answer that the search is unavailable when they detect an index that breaks it.
Once a day, Hopsworks deletes the indices created longer ago than `elastic_logs_index_expiration`, in milliseconds: 7 days (`604800000`) by default.
The same setting limits the time range of a search on the Service Logs pages.
It also applies to the other log indices of Hopsworks, such as those of jobs, model deployments and the REST API audit.

Set it in the Helm values, because a value changed only on the [Cluster Configuration][cluster-configuration] page goes back at the next upgrade:

```yaml
hopsworks:
  variables:
    elastic_logs_index_expiration: '1209600000' # 14 days
```

## Discover { #services-logs-discover }

**Discover (older lines)** on the Service Logs page opens Discover in OpenSearch Dashboards on the `.services-*` index pattern, with the lines of every service.
Use it to:

- read the lines indexed before the upgrade to 5.4, which lack most of the fields the Service Logs pages filter on, until their indices are deleted;
- read the [services you add][services-logs-extend], which have no page;
- search across services, for example `service:hopsfs and component:namenode and level:ERROR`.

The index pattern selector also offers `.rest_api_audit-*`, the [REST API audit logs][access-audit-logs].

The main fields of a service log line:

| Field | Content |
| --- | --- |
| `@timestamp` | The time the line was written, taken from the line, else the time the container runtime logged it. |
| `service`, `component` | The service and the component that wrote the line. |
| `level` | The level, one of `TRACE`, `DEBUG`, `INFO`, `WARN`, `ERROR` and `FATAL`. |
| `priority` | The level word as the line wrote it. |
| `logger_name` | The logger, for services that name one. |
| `log_message` | The message, or the whole line when Hopsworks could not parse it. |
| `stacktrace` | The stack trace, joined with the line it belongs to. |
| `exception.*` | The class and message of the exception in the stack trace. |
| `http.*` | The method, path, status and duration of the request, for lines that log one. |
| `project`, `user`, `trace_id` | The project, user and trace a line names. |
| `svc.<service>.*` | Fields of one service, such as `svc.kafka.topic`. |
| `attrs` | The other keys of a JSON line. |
| `kubernetes.*` | The namespace, pod, container, node and labels of the pod that wrote the line, see [Service Log Labels][service-log-labels]. |

A line Hopsworks could not parse carries the tag `svc_parse_miss`.

See the [OpenSearch Dashboards documentation](https://docs.opensearch.org/latest/dashboards/) for Discover and the dashboards.
