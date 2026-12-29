# Prometheus namespace scope and memory

## Namespace scope { #prometheus-namespace-scope }

Prometheus collects metrics only from the Hopsworks installation namespace, the project namespaces that `prometheus.namespaceScope.selector` selects, the namespaces of its [satellites][satellite-clusters], labelled `hopsworks.ai/onlinefs-cluster`, and the platform namespaces.
A platform namespace carries none of the labels the selector or its default reads, and holds a Service annotated with `prometheus.io/scrape: "true"` or `prometheus.io/scrape_slow: "true"`; the NVIDIA GPU operator's DCGM exporter, for example, keeps reporting GPU metrics this way.
So does Consul installed in a namespace of its own, where only the pods are annotated.
The default selector is the one of [project pod admission][upgrade-additional-prerequisites]: the label that `global._hopsworks.projectPodSecurity.namespaceLabel` names, `hopsworks.ai/project` unless you change it, and the `namespaceMatchLabels` there.
A helper container in the Prometheus pod evaluates the selector, finds the platform namespaces, and writes the Prometheus configuration for these namespaces.
Project creation, deletion and label changes update monitoring automatically; no namespace list or Helm upgrade is needed.
The helper checks the namespaces and Services every 30 seconds by default, and the configuration reload adds a few seconds.

To collect from more namespaces, whatever their labels, list them in your `my-values.yaml`:

```yaml
prometheus:
  namespaceScope:
    extraNamespaces:
      - gpu-monitoring
```

Use it for a namespace where only the pods carry the `prometheus.io/scrape: "true"` annotation, such as that of Velero or of an NVIDIA DCGM exporter installed without the GPU operator.
Only the pods and Services with that annotation are scraped there, as in every other namespace.

A `*` matches any characters, anywhere in a name: `gpu-*`, `"*-metrics"` or `team-*-prod`.
Namespaces created later that match are collected too.
Quote an entry that starts with `*`, which has a meaning of its own in YAML.
`extraNamespaces: ["*"]` collects from every namespace of the cluster, for example when you also monitor other workloads with this Prometheus.
Prometheus then needs memory for the whole cluster, see [Memory sizing][prometheus-memory-sizing].
Avoid it on a cluster shared by several Hopsworks installations, where it also collects the metrics of the other installations.

When multiple Hopsworks installations share a cluster, give each a tenant ID in its `my-values.yaml`:

```yaml
global:
  _hopsworks:
    tenant:
      id: tenant-a
```

The default selector then becomes `hopsworks.ai/project,hopsworks.ai/tenant=tenant-a`, unless you set `namespaceMatchLabels`, whose labels it then uses instead of the tenant's, and Hopsworks adds the tenant label to the project namespaces it creates.
Label the namespace of each installation, and of each of its satellites, with its tenant, `kubectl label namespace <namespace> hopsworks.ai/tenant=tenant-a`.
An installation's or satellite's namespace without the tenant label is a platform namespace for every installation, so each Prometheus collects it.
Existing and externally provisioned project namespaces must also carry the selector's labels.
Do not add `hopsworks.ai/project` to a namespace you manage yourself, because [uninstalling Hopsworks][uninstalling-hopsworks] deletes the namespaces that carry it: set `global._hopsworks.projectPodSecurity.namespaceLabel` to a label of your own instead.
For externally provisioned namespaces, a tenant selector such as `hopsworks.ai/tenant=tenant-a` can be used on its own when that label identifies exactly the intended project namespaces.
A selector that tests only for the presence of `hopsworks.ai/project` includes labelled projects from every Hopsworks installation in the cluster.

A cluster has one prometheus-adapter, which serves the autoscaling metrics of every installation.
With a tenant ID, the Prometheus of the installation that runs it federates those metrics from the Prometheus of the other installations.
It takes only the metrics of each installation's own namespace, so an autoscaler of your own on RDRS metrics does not work in a satellite of another installation.

A project namespace the selector misses loses its metrics, including the model deployment metrics that autoscaling reads.

Namespace changes reload the configuration without restarting Prometheus.
If the Kubernetes API is unavailable, the helper keeps the last configuration and retries.
When the pod starts, Prometheus waits for the helper's first configuration instead of starting with cluster-wide collection, so a pod that starts while the Kubernetes API is unavailable waits for the API.
An empty selector result still includes the installation namespace.

The namespace selection limits the pod and service targets of `serverFiles.prometheus.yml.scrape_configs` and templated `extraScrapeConfigs`.
Prometheus discovers each selected namespace on its own, so it holds only their pods in memory and a new project leaves the targets of the others alone.
With more than 250 selected namespaces, which `prometheus.namespaceScope.maxNamespaceDiscoveries` changes, it discovers the whole cluster at once instead and drops the targets outside the selection.
With that many namespaces, discovering each one makes Prometheus slow to start and to pick up a new project.
A job whose discovery already names its namespaces keeps it, and a relabel rule drops the targets outside the selection; static targets remain configured.
Node-discovery jobs retain samples for the selected namespaces and samples without a namespace label, preserving node metrics.
Node discovery and node metrics remain cluster-wide.
kube-state-metrics keeps collecting the whole cluster, and Prometheus stores its series only for the selected namespaces.
Container resource requests and limits are kept for every namespace, together with node allocatable and capacity, so cluster utilisation counts the resources other workloads hold.
Series without a namespace, such as those of nodes, are kept.
The Kueue metrics job keeps discovering in its configured Kueue namespace, and its series are scoped like those of kube-state-metrics.
When Kueue is enabled (`global._hopsworks.kueue.enabled`), the kube-state-metrics and container series of its namespace are kept, so the alerts on pods and workloads keep covering Kueue, which Hopsworks jobs depend on.
Platform dependencies that no annotated Service announces are discovered cluster-wide by label through `namespaceScope.dependencies`.
The default finds OpenCost, whose pods are labelled `app.kubernetes.io/name=opencost`, in any namespace, so the cost metrics the admin Costs page reads back remain available, and the chart's node exporter, which only one installation can run on a shared cluster.
Each entry gets a scrape job of its own, a copy of the scrape job it names that scrapes only the entry's label selection outside the selected namespaces; if you replace the scrape jobs, adjust or empty the list.
The copy does not add the target's namespace to its series, so OpenCost's `kube_` series without a namespace, such as node capacities, are kept.
Static scrape targets and federation jobs retain their configured scope.
Jobs supplied through additional scrape files need their own namespace restrictions.
Only node metrics and the kube-state-metrics and Kueue series are filtered by the namespace they describe; an exporter that watches the whole cluster, such as KEDA, cert-manager or Knative, reports on every namespace it serves.
Cluster-wide views therefore cover the selected namespaces only: the alerts on pods and workloads, the totals of the Kubernetes overview dashboard, and the costs OpenCost attributes to namespaces outside the selection.
The namespace selector controls metrics collection; it does not replace Kubernetes RBAC or provide namespace access isolation.

Of the kubelets' own metrics, about 2,700 series per node, Prometheus stores only those Hopsworks reads: `kubelet_node_name` and `kubelet_volume_stats_*`.
The container metrics from the kubelets' cAdvisor are not affected.
To store more, for example for a dashboard of your own, name them in your `my-values.yaml`; `*` matches any characters, and `["*"]` stores them all:

```yaml
prometheus:
  kubeletMetrics:
    extra:
      - kubelet_running_*
```

The helper generates the Prometheus configuration from the chart's values, so the chart requires the Prometheus ConfigMap reloader and the default Prometheus config-file flags, and refuses `server.configFromSecret` and `server.configMapOverrideName`.
Rendering also fails when the selector, or a dependency's label selector, is not a valid Kubernetes label selector, since the Kubernetes API would reject it on every refresh.
The chart grants the Prometheus service account permission to list namespaces, Services and pods.
With `prometheus.prometheus.rbac.create: false`, grant it yourself; Prometheus does not start without it.
The helper is wired through the Prometheus chart's `server.extraInitContainers`, `server.extraVolumes`, `server.extraVolumeMounts`, `configmapReload.prometheus.extraVolumeMounts` and `configmapReload.prometheus.extraVolumeDirs`.
Helm replaces lists instead of merging them, so values that set one of these lists must restate the chart's entries; rendering fails otherwise.
`values.airgap.yaml` restates `server.extraInitContainers`, because the helper's image does not follow `global._hopsworks.imageRegistry`.
Rendering fails when Prometheus itself comes from your own registry and the helper does not.

## Memory sizing { #prometheus-memory-sizing }

The chart defaults are starting points, not capacity guarantees:

| Component | Memory request | Memory limit |
| --- | --- | --- |
| Prometheus server | `512Mi` | `3072Mi` |
| kube-state-metrics | `400Mi` | `2Gi` |
| Namespace scope helper, in the Prometheus pod | `64Mi` | `256Mi` |

Size Prometheus for the selected namespaces' pods, containers, exported labels and scrape frequency, plus cluster-wide node metrics and container resource requests and limits.
The scope reduces Prometheus memory but does not bound it.
On every scrape Prometheus still reads the container metrics of each node and the output of kube-state-metrics, which cover the whole cluster, and it keeps a cache entry for each series it drops.
A pod outside the scope costs Prometheus about 120 KB this way, most of it for its container metrics.
A fixed memory limit can be insufficient on a large shared cluster even when Hopsworks itself is small.

As a starting point for the limits on such a cluster:

- **Prometheus memory**: 2 GiB, plus 2.5 GiB for every 10,000 pods outside the scope and 0.5 GiB for every 100 nodes.
  With more than 250 selected namespaces, add 1 GiB for every 10,000 pods of the cluster.
  In a test with 20,000 such pods on 150 nodes Prometheus used 6.4 GiB soon after its start, and ran out of memory at the default limit.
- **Prometheus CPU**: 2 cores from about 5,000 pods outside the scope.
  The same test used 1.5 cores; with too little CPU, scrapes time out and metrics are missing.
- **kube-state-metrics memory**: about 60 KB per pod of the whole cluster, so the default limit covers about 30,000 pods.
  Its request is much lower, so raise the request too on a cluster of that size, or it is among the first pods evicted when its node runs out of memory.

Measure Prometheus `process_resident_memory_bytes`, `prometheus_tsdb_head_series` and `prometheus_tsdb_head_chunks` through normal load and restart recovery.
Set requests to reserve the memory the workloads need and leave limit headroom for peak ingestion, queries and write-ahead log replay.
Measure kube-state-metrics separately, since its resource requirements depend on the objects and labels it exports.
It collects the whole cluster, so its memory grows with the cluster's pods.
Adjust the defaults through Helm values:

```yaml
prometheus:
  prometheus:
    server:
      resources:
        requests:
          memory: 4Gi
        limits:
          cpu: 2
          memory: 8Gi
    kube-state-metrics:
      resources:
        requests:
          memory: 1Gi
        limits:
          memory: 2Gi
```

These example overrides illustrate the configuration paths; choose values from measurements of your installation.
Restricting the namespace selector reduces future collection but does not remove existing data or the write-ahead log.
An instance that is already restarting during log replay can still need temporary additional memory to complete recovery.
Check restart recovery before reducing that memory again.
