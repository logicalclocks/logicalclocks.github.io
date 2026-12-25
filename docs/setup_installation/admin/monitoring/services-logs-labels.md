# Service Log Labels

## Introduction

Filebeat attaches Kubernetes metadata to every service log document before Logstash forwards it to OpenSearch.
Only an explicit set of pod, namespace and node labels is kept.

The set is bounded because every distinct label key becomes a field in the shared `.services-*` index mapping.
OpenSearch rejects documents once an index exceeds `index.mapping.total_fields.limit`, which defaults to 1000 fields.
A cluster that attaches every pod and node label, including the label sets that cloud providers and node feature discovery add, reaches that limit and then stops indexing service logs.

In this guide you will learn which labels are kept by default, and how to append to or replace that set.

## Default pod labels

| Label | Purpose |
| --- | --- |
| `name` | Identifies some services, such as the Strimzi operator, and Filebeat's own pods. |
| `app` | Service identification, read by most pipelines. |
| `app.kubernetes.io/name` | Service identification for charts using the recommended Kubernetes labels. |
| `app.kubernetes.io/component` | Component within a service, for charts using the recommended Kubernetes labels. |
| `strimzi.io/broker-role` | Marks a Kafka broker. |
| `strimzi.io/controller-role` | Marks a Kafka controller. |
| `service` | Service name. |
| `component` | Component within a service. |
| `rondbService` | RonDB process type. |
| `user` | Owner of a job, notebook or serving instance. |
| `deployment-type` | Marks the pod of a job or a Python app. |
| `job-type` | Job type. |
| `job-id` | Job identifier. |
| `job-name` | Job name. |
| `execution` | Execution identifier of a job run. |
| `jupyter` | Marks a Jupyter pod. |
| `jupyter-id` | Jupyter instance identifier. |
| `jupyter-settings-id` | Jupyter settings identifier. |
| `kernel-id` | Jupyter kernel identifier. |
| `spark-role` | Driver or executor. |
| `spark-app-selector` | Spark application identifier. |
| `sparkoperator.k8s.io/launched-by-spark-operator` | Marks pods created by the Spark operator. |
| `serving.hops.works/id` | Deployment identifier. |
| `serving.hops.works/name` | Deployment name. |
| `serving.hops.works/tool` | Serving tool. |
| `serving.hops.works/model-name` | Model name. |
| `serving.hops.works/model-version` | Model version. |
| `serving.hops.works/model-server` | Model server. |
| `serving.hops.works/project-id` | Project that owns the deployment. |

## Default namespace labels

| Label | Purpose |
| --- | --- |
| `hopsworks.ai/project` | Marks a project namespace. |
| `hopsworks.ai/onlinefs-cluster` | Marks an online feature store namespace. |

Filebeat collects logs from the release namespace, from namespaces carrying either of these two labels, and from any namespace listed in `olk.filebeat.extraNamespaces`.
With a namespace selector, `olk.filebeat.namespaceSelector` or the one `global._hopsworks.tenant.id` sets, such a labelled namespace must also match it.

## Default node labels

| Label | Purpose |
| --- | --- |
| `kubernetes.io/hostname` | Node name. |

## How labels appear in a log document

```json
{
  "kubernetes": {
    "labels": { "app": "namenode", "app_kubernetes_io/name": "hopsfs" },
    "namespace_labels": { "hopsworks_ai/project": "demo" },
    "node": { "labels": { "kubernetes_io/hostname": "worker-1" } }
  }
}
```

Filebeat replaces the dots in a label key with underscores, in pod, namespace and node labels alike, and keeps the slash.
In OpenSearch Dashboards, search for `kubernetes.labels.app_kubernetes_io/name`, not `kubernetes.labels.app.kubernetes.io/name`.

## Labels Hopsworks' log filtering reads

The defaults above are the `logFiltering*` values, the labels that Filebeat's collection rules and the Logstash pipelines read:

```yaml
olk:
  filebeat:
    kubernetesMetadata:
      logFilteringPodLabels: [ ... ]
      logFilteringNamespaceLabels:
        - "hopsworks.ai/project"
        - "hopsworks.ai/onlinefs-cluster"
      logFilteringNodeLabels:
        - "kubernetes.io/hostname"
```

The labels Filebeat keeps for a dimension are its `logFiltering*` list and its `extra*` list, de-duplicated, and also:

- for pods, the `serviceLabelKey` of each `olk.logstash.extendServicesPipeline` entry;
- for namespaces, the label keys of the namespace selector.

Nothing else is added: a key removed from a `logFiltering*` list is not kept, and whatever reads it stops matching.
These defaults decide what is collected or where it is filed:

| Label | Dimension | Without it |
| --- | --- | --- |
| `hopsworks.ai/project` | namespace | Project namespaces are not collected, and lines lose their project. |
| `hopsworks.ai/onlinefs-cluster` | namespace | Online feature store namespaces are not collected. |
| `name` | pod | The lines of the services the pipelines identify by it, such as the Strimzi operator and Velero, are no longer filed under them. |

Each kept label key costs two fields of the 1000-field limit, since a string label is indexed as `text` with a `.keyword` sub-field.

A log location that needs different metadata sets `addKubernetesMetadata: false` and supplies its own processors, as described below.

## Metadata collection per log location

Collection is switched on per entry of `olk.filebeat.logs_locations`:

```yaml
olk:
  filebeat:
    logs_locations:
      - name: containerd
        path: /var/log/containers
        mountPaths:
          - /var/log/containers
          - /var/log/pods
        logtype: filestream
        glob: "/*.log"
        addKubernetesMetadata: true
        processors: []
```

Helm replaces lists instead of merging them, so overriding `logs_locations` replaces the chart's entry in full, `addKubernetesMetadata` included.

!!! warning

    An override that omits `addKubernetesMetadata` and does not supply its own `add_kubernetes_metadata` processor collects no Kubernetes metadata at all.
    Log lines still reach OpenSearch, but every pipeline branch that routes on `kubernetes.*` stops matching, and nothing reports an error.

Set `addKubernetesMetadata: false` only for a location that supplies its own `add_kubernetes_metadata` in `processors`, which keeps two metadata processors from running on the same location.

## Append a label

Use the `extra` lists to keep the defaults and add to them:

```yaml
olk:
  filebeat:
    kubernetesMetadata:
      extraPodLabels:
        - "my.corp/team"
      extraNamespaceLabels:
        - "my.corp/cost-center"
      extraNodeLabels:
        - "topology.kubernetes.io/zone"
```

The extra lists are appended to the defaults and de-duplicated, so repeating a default is harmless.
Label keys named by `olk.logstash.extendServicesPipeline` are added automatically and do not need an entry here.

A kept label of any dimension is searchable in OpenSearch Dashboards, and aggregatable through its `.keyword` sub-field.
Routing and field extraction are done by the Logstash pipelines, which read a fixed set of keys, so an appended label does not change how a log line is parsed.

## Replace the filtering set

Override a `logFiltering*` list to replace its labels.
A key left out is no longer kept, and whatever reads it stops matching, as listed above:

```yaml
olk:
  filebeat:
    kubernetesMetadata:
      logFilteringPodLabels:
        - "app"
        - "my.corp/team"
```

## Collect annotations

Annotations are not collected by default.
Add the keys you need:

```yaml
olk:
  filebeat:
    kubernetesMetadata:
      podAnnotations:
        - "my.corp/owner"
      namespaceAnnotations: []
      nodeAnnotations: []
```

!!! warning

    Annotations count towards the same 1000-field limit as labels.
    List individual keys rather than collecting all annotations.

## Deployment and cron job names

Two toggles control whether `kubernetes.deployment.name` and `kubernetes.cronjob.name` are attached:

```yaml
olk:
  filebeat:
    kubernetesMetadata:
      deployment: true
      cronjob: true
```

Set a toggle to `true` to add the field, `false` to drop it, or leave it unset to keep Filebeat's own default.

!!! note

    Set the toggle explicitly if you depend on the field.
    Elastic documents the default inconsistently: the `add_kubernetes_metadata` processor reference says the name is added unless disabled, while the autodiscover provider reference says it is not added unless enabled.
    To see what your cluster does, look for `kubernetes.deployment.name` on a service log document in Dashboards.

## Going Further

See [Service Logs][services-logs] for searching the collected logs and opening their dashboards.
