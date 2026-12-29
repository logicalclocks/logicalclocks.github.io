---
description: What to do before and during each upgrade of a self-managed Hopsworks cluster installed with the Helm chart, one minor release at a time from 5.0
---

# Upgrading Hopsworks { #upgrading-hopsworks }

## Introduction

Upgrade a self-managed Hopsworks cluster one minor release at a time, in order.
Skipping a minor release is not supported, and for OpenSearch it fails at startup.
Upgrade from the latest patch release of your current minor release to the latest patch release of the next one.
Patch releases carry fixes for the upgrade itself, and these notes are written for the latest ones: the move to OpenSearch 3.8, for example, needs 5.2.1 or later.
This page covers upgrades from 5.0.x and later.
The commands assume Hopsworks is installed in the `hopsworks` namespace.

Every upgrade starts with [Before every upgrade][upgrade-before-every-upgrade].

| Step | Sections to read |
| ---- | ---------------- |
| Patch upgrade to the latest 5.0 or 5.1 release | Crossing 5.0.14 or 5.1.2, [Trino query history][upgrade-trino-query-history], with the retention set before the first nightly cleanup; crossing 5.1.2, the OpenSearch [security configuration][opensearch-security-configuration] check after the roll; crossing 5.1.3 with the DDL SQL node disabled, [Schema migrations run on the DDL SQL node][upgrade-ddl-sql-node]; crossing 5.0.16 or 5.1.4, [Changes from 5.0.16][upgrade-changes-from-5016], central before its satellites, [Schema migrations wait for the RonDB restart][upgrade-migrations-wait-rondb] and [RonDB disk-column volume with ArgoCD][upgrade-rondb-disk-column-volume]; crossing 5.0.17 or 5.1.4 with Observers in projects, the members check of [Project Observers][upgrade-project-observers] before the upgrade. |
| [5.0.x to 5.1.x][upgrade-50-to-51] | The whole section, with [Kubernetes 1.34][upgrade-kubernetes-134] or later before the upgrade, a [first upgrade with Helm 4][upgrade-51-helm4], and with satellites the central cluster first ([Satellite clusters on 5.0][upgrade-50-to-51-satellites]); outside it, with the DDL SQL node disabled, [Schema migrations run on the DDL SQL node][upgrade-ddl-sql-node], to 5.1.4 or later with Observers in projects, the members check of [Project Observers][upgrade-project-observers] before the upgrade, and the OpenSearch [security configuration][opensearch-security-configuration] check after the roll. |
| [5.1.x to 5.2.x][upgrade-51-to-52] | The whole section, with the read-only checks in Kafka's [Before you start][kafka4-before-you-start] before the upgrade, any KEDA or OpenShift Custom Metrics Autoscaler already on the Kubernetes cluster removed before it or the chart's [KEDA][upgrade-keda] left off, and [Kubernetes 1.37][upgrade-kubernetes-137] only after it; outside it, before the upgrade, every Changes from 5.2.x section, in the 5.2 docs: [5.2.2][docs-52-upgrade-changes-from-522] · [5.2.3][docs-52-upgrade-changes-from-523] · [5.2.4][docs-52-upgrade-changes-from-524] · [5.2.5][docs-52-upgrade-changes-from-525] · [5.2.6][docs-52-upgrade-changes-from-526] · [5.2.7][docs-52-upgrade-changes-from-527] · [5.2.10][docs-52-upgrade-changes-from-5210]; for Istio 1.30, [Istio 1.30][upgrade-istio-130] on this page; with satellites, every satellite before the central cluster ([OpenSearch][opensearch-satellite-clusters], [Kafka][kafka4-before-you-start]). |
| Patch upgrade to the latest 5.2 release | Before the upgrade, the Changes from 5.2.x sections of the releases it crosses, in the 5.2 docs: [5.2.2][docs-52-upgrade-changes-from-522] · [5.2.3][docs-52-upgrade-changes-from-523] · [5.2.4][docs-52-upgrade-changes-from-524] · [5.2.5][docs-52-upgrade-changes-from-525] · [5.2.6][docs-52-upgrade-changes-from-526] · [5.2.7][docs-52-upgrade-changes-from-527] · [5.2.10][docs-52-upgrade-changes-from-5210]; from 5.2.0, [Feature groups shared with a subset of their features][upgrade-trino-subset-shares] and the OpenSearch [security configuration][opensearch-security-configuration] check after the roll; crossing 5.2.4 with satellites, central before its satellites ([Strimzi 1.3][upgrade-strimzi-13]); crossing 5.2.6, [Istio 1.30][upgrade-istio-130] on this page. |
| [5.2.x to 5.3.x][upgrade-52-to-53] | The whole section, read before the upgrade: many of its changes need a step before `helm upgrade`, in its values or after it, such as [Additional upgrade prerequisites][upgrade-additional-prerequisites], [Envoy Gateway][upgrade-envoy-gateway], [LLM Gateway][upgrade-llm-gateway], [Local storage engines on the SQL nodes][upgrade-serving-storage-engines], [RonDB disk tablespace][upgrade-53-rondb-tablespace], [Logstash 9][upgrade-logstash-9] and [Jupyter servers][upgrade-53-jupyter-servers]; to 5.3.1 or later, also [Changes from 5.3.1][upgrade-changes-from-531]; to 5.3.2 or later with Observers in projects, also [Changes from 5.3.2][upgrade-changes-from-532]. |
| Patch upgrade to the latest 5.3 release | Crossing 5.3.1, [Changes from 5.3.1][upgrade-changes-from-531], whose RonDB sizes go in the values before the upgrade; crossing 5.3.2, [Changes from 5.3.2][upgrade-changes-from-532]: before the upgrade, its semantic gateway memory, semantic layer limits and dbt-compatible layout are checked in the values and, with Observers in projects, its members check runs; after it, the semantic projects are rewritten and compiled. |
| [5.3.x to 5.4.x][upgrade-53-to-54], prepared on 5.3 | The whole section, including the [OpenSearch checks][upgrade-54-opensearch] and an existing [Triton runtime][upgrade-triton-runtime], while still on 5.3. The upgrade turns the [Office editor][upgrade-54-office-editor] on unless its values turn it off. The upgrade does not start while [Envoy Gateway][upgrade-envoy-gateway] is off or a Knative-mode deployment is running. |

[docs-52-upgrade-changes-from-522]: https://docs.hopsworks.ai/5.2/setup_installation/admin/upgrade/#upgrade-changes-from-522
[docs-52-upgrade-changes-from-523]: https://docs.hopsworks.ai/5.2/setup_installation/admin/upgrade/#upgrade-changes-from-523
[docs-52-upgrade-changes-from-524]: https://docs.hopsworks.ai/5.2/setup_installation/admin/upgrade/#upgrade-changes-from-524
[docs-52-upgrade-changes-from-525]: https://docs.hopsworks.ai/5.2/setup_installation/admin/upgrade/#upgrade-changes-from-525
[docs-52-upgrade-changes-from-526]: https://docs.hopsworks.ai/5.2/setup_installation/admin/upgrade/#upgrade-changes-from-526
[docs-52-upgrade-changes-from-527]: https://docs.hopsworks.ai/5.2/setup_installation/admin/upgrade/#upgrade-changes-from-527
[docs-52-upgrade-changes-from-5210]: https://docs.hopsworks.ai/5.2/setup_installation/admin/upgrade/#upgrade-changes-from-5210

## Before every upgrade { #upgrade-before-every-upgrade }

1. Take a backup and check that it completed, as described in [Disaster Recovery][disaster-recovery].
2. Set `helm upgrade --timeout` long enough for the upgrade hooks.
   The upgrade from 5.1.x to 5.2.x has two that can run for hours: the [OpenSearch index pass][opensearch-set-the-timeout] and the [Kafka migration][kafka4-kraft-upgrade].
   With `--wait` on chart 5.4 or later, also allow time for shard recovery after each OpenSearch pod restarts.
3. If you run satellite clusters, read the order in which they upgrade relative to the central cluster, for [OpenSearch][opensearch-satellite-clusters], for [Kafka][kafka4-before-you-start] from 5.1.x to 5.2.x and for Strimzi [0.45.2][upgrade-strimzi-0452] and [1.3][upgrade-strimzi-13], and leave [KEDA][keda-satellite-clusters] out of them.
4. If this is the first upgrade of the release with Helm 4, read [Upgrading with Helm 4][upgrading-with-helm-4] first.

## 5.0.x to 5.1.x { #upgrade-50-to-51 }

An upgrade from 5.0.13 or earlier to 5.1.2 or later also stops the Trino query history and strips the details of recorded queries after 7 days, which cannot be undone, as described in [Trino query history][upgrade-trino-query-history].

### Kubernetes 1.34 { #upgrade-kubernetes-134 }

5.1 requires Kubernetes 1.34 or later, up from 1.27 in 5.0, and `helm upgrade` refuses an older Kubernetes cluster.
Upgrade Kubernetes first: 5.0.1 and later support up to 1.36, and 5.0.0 up to 1.34.

### OpenSearch 2.19 { #upgrade-opensearch-219 }

OpenSearch goes from 1.3.x to 2.19.x.
The indices stay as they are, and the upgrade to 5.2 deals with those created by 1.x.
Upgrade from 5.0 to 5.1.2 or later, which avoids the known issues of 5.1.0 and 5.1.1, as described in [Upgrading OpenSearch][opensearch-upgrade-steps] (step 2) and [Security configuration][opensearch-security-configuration].
Then confirm that OpenSearch 2.19 is live and green before the next upgrade, as step 2 there shows.

### First upgrade with Helm 4 { #upgrade-51-helm4 }

The chart changes described in [Upgrading with Helm 4][upgrading-with-helm-4] ship from 5.2.0, so a 5.1.x chart still declares `.spec.replicas` next to the HPA of an autoscaled workload.
A server-side Helm 4 upgrade to 5.1.x therefore fails with `conflict with "kube-controller-manager" with subresource "scale"` on a workload its HPA has rescaled.
A release installed by Helm 3 stays client-side under Helm 4 unless you pass `--server-side=true`, and does not meet that conflict.
An upgrade from 5.0 to 5.1 also conflicted on the `trino-password-file` and `trino-groups-file` Secrets, whose fields the backend owns.
Running it again with `--force-conflicts` overwrites the Trino user database that the backend wrote (`password.db` and `group.db`), so check the Trino users afterwards.
`--force-conflicts` applies to the whole release, as [The RSS ConfigMap][helm4-rss-configmap] explains.

### Satellite clusters on 5.0 { #upgrade-50-to-51-satellites }

Upgrade the central cluster first, as described in [Satellite clusters][opensearch-satellite-clusters].
Until a satellite is on 5.1, the central cluster's 5.1 Python client writes to the satellite's 5.0 online store and searches its OpenSearch 1.3.
The following restrictions apply during this window, also for workloads that use no 5.1 feature:

- Similarity search fails with `[knn] unknown token [START_OBJECT] after [filter]` on an embedding feature group created after the central upgrade.
  The 5.1 central cluster creates its index on faiss, and the client puts the search filters inside the nearest-neighbor query for faiss, which OpenSearch 1.3 cannot parse.
  Embedding feature groups created before the central upgrade keep working, and search recovers once the satellite is on 5.1.
- In a stream feature group, an insert with several rows for one primary key leaves the last of those rows in the online store instead of the one with the latest event time.
  The 5.1 client marks the older rows for the offline store only, in a way the 5.0 online store does not read.
  The offline store is not affected, and feature groups that are not stream feature groups drop those rows in the client.
  The rows stay as they are after the satellite's upgrade, so insert the newest values of the affected keys again once the satellite is on 5.1.
- Creating a new cosine embedding feature group fails while the satellite runs OpenSearch 1.3, for both shared project indexes and dedicated indexes.
  The central cluster creates the embedding fields with the faiss engine, whose OpenSearch 1.3 implementation does not support the `cosinesimil` space type.
  Postpone creation of these feature groups until the target satellite is upgraded to 5.1 and runs OpenSearch 2.19.

Deletes and `upsert_if_newer` work as on 5.1.

## 5.1.x to 5.2.x { #upgrade-51-to-52 }

### OpenSearch 3.8.0 { #upgrade-opensearch-38 }

Upgrade a 5.1.x cluster to 5.2.1 or later.
OpenSearch 3.8.0 refuses to start on an index created before OpenSearch 2.0, so a `pre-upgrade` hook copies those indices on the running 2.19 cluster first.
Follow [Upgrading OpenSearch][upgrading-opensearch]: it covers what keeps working during the pass, the timeout, the report, vector ingestion and the steps.

### Kafka 4 and KRaft { #upgrade-kafka-kraft }

The upgrade migrates every Kafka from ZooKeeper to KRaft and moves Strimzi from 0.45 to 1.2, or to 1.3 from the 5.2.x patch release that uses it.
Run the read-only checks in [Before you start][kafka4-before-you-start] first, and read [Kafka 4 and KRaft upgrade notes][kafka4-kraft-upgrade], including the step that ArgoCD needs and, with Strimzi 1.2, its `ignoreDifferences` entry.

### Migration V109 waits for the statistics cleaner { #upgrade-v109-statistics-cleaner }

Up to 5.1.2, a query of the statistics cleaner can take up to an hour on a cluster with many feature statistics; 5.1.3 fixes it.
The 5.1.x pods keep running while the 5.2 schema migrations run, so each statement of migration V109 waits for that query on an upgrade from 5.1.2 or earlier to 5.2.0 or 5.2.1, or to any 5.2 release on a cluster that disables the DDL SQL node.
From 5.2.2 the migrations run on the DDL SQL node and do not wait for it, as described in [Schema migrations run on the DDL SQL node][upgrade-ddl-sql-node].
When you upgrade to 5.2.0 or 5.2.1, or with the DDL SQL node disabled, upgrade to the latest 5.1.x patch first.

If V109 is already waiting, `Waiting for table metadata lock` shows in the processlist next to a `SELECT fds.* FROM hopsworks.feature_descriptive_statistics`.
Scale `hopsworks-instance` to 0, `KILL` that query on its SQL node, and scale `hopsworks-instance` back up once Flyway has finished.

### KEDA { #upgrade-keda }

From 5.2 the chart installs KEDA 2.21 and its HTTP add-on by default (`hopsworks.variables.kube_keda_installed: true`), so this upgrade adds them to every existing release.
[KEDA Autoscaling][keda-autoscaling] describes what the chart installs and what KEDA needs from the cluster.

- **One external metrics provider per Kubernetes cluster.**
  A Kubernetes cluster that already runs KEDA, or the OpenShift Custom Metrics Autoscaler, must have it removed first, or leave the subchart off with `hopsworks.variables.kube_keda_installed: false`, as described in [Cluster requirements][keda-requirements].
- **The CRDs arrive through a pre-upgrade hook.**
  The `keda-crd-upgrade` hook creates the KEDA CRDs before the operators start, as described in [CustomResourceDefinitions][keda-crds].
  It needs the toolbox image, from 5.2.2 also the `hopsworks/keda-crds` image it reads the CRDs from, and a few seconds of the `--timeout`, and no step before `helm upgrade`.
  A failed upgrade to 5.2.0 or 5.2.1 can leave a ConfigMap behind, which [CustomResourceDefinitions][keda-crds] says how to delete.
- **Six more images to mirror on an airgapped cluster**, seven from 5.2.2: `ghcr.io/kedacore/keda`, `keda-metrics-apiserver` and `keda-admission-webhooks`, `ghcr.io/kedacore/http-add-on-operator`, `http-add-on-interceptor` and `http-add-on-scaler`, and from 5.2.2 `hopsworks/keda-crds`.
  [What the chart installs][keda-components] names the values that override them.
- **The upgrade does not change deployments.**
  A Standard-mode deployment keeps its stored scaling configuration.
  Where it named no autoscaler, KEDA runs it from its next start, with the same CPU or memory threshold as before.
  Nothing scales to zero until a minimum of 0 is set.
- **Uninstall takes longer**, because a cleanup hook waits for the KEDA operators before the release is deleted, as described in [Uninstalling][keda-uninstall].

### Kubernetes 1.37 { #upgrade-kubernetes-137 }

5.2 supports Kubernetes up to 1.37, but 5.1.x stops at 1.36.
Upgrade Hopsworks to 5.2.x before you move the Kubernetes cluster to 1.37.

Under ArgoCD before 3.5.0, an Application with the `ServerSideApply=true` sync option stops syncing on Kubernetes 1.37.
Kubernetes 1.37 adds `spec.preventPodSchedulingIfMissing` to every CSIDriver, and the schema built into those ArgoCD versions lacks it, so the Application shows every resource as Unknown and syncs no new revision:

```text
ComparisonError: ... .spec.preventPodSchedulingIfMissing: field not declared in schema
```

Before you move the Kubernetes cluster to 1.37, do one of the following:

- Upgrade ArgoCD to 3.5.0 or later (argo-cd Helm chart 10.2.3 or later), after reading its [3.4 to 3.5 upgrade notes](https://argo-cd.readthedocs.io/en/stable/operator-manual/upgrading/3.4-3.5/).
  For Hopsworks three of them matter.
  Charts render with Helm 4.2, and `helm.version: v3` is ignored.
  An OCI chart registry over plain HTTP needs `insecureOCIForceHttp: "true"` in its repository Secret, which has no effect if `insecure: "true"` is also set.
  An HPA without metrics is now Degraded, so a sync right after a deploy can fail on the Knative `activator` HPA until `syncPolicy.retry` runs it again; to accept such HPAs, [override](https://argo-cd.readthedocs.io/en/stable/operator-manual/health/) the `autoscaling_HorizontalPodAutoscaler` health check in `argocd-cm`.
- Stay on your ArgoCD version and add this to the Application:

    ```yaml
    spec:
      ignoreDifferences:
        - group: storage.k8s.io
          kind: CSIDriver
          jsonPointers:
            - /spec/preventPodSchedulingIfMissing
    ```

### Trino query history { #upgrade-trino-query-history }

From 5.0.14, 5.1.2 and 5.2.0 the chart no longer enables the Trino MySQL event listener, so `hopsworks.trino_queries` stops receiving rows, and the administrators' Trino query history shows only what was recorded before the upgrade.
To keep it, add the listener in your values:

```yaml
trino:
  trino:
    additionalConfigProperties:
      - internal-communication.shared-secret=${ENV:TRINO_SHARED_SECRET}
      - http-server.process-forwarded=true
      - event-listener.config-files=etc/mysql-event-listener.properties
    coordinator:
      additionalConfigFiles:
        mysql-event-listener.properties: &mysqlEventListenerProperties |
          event-listener.name=mysql
          mysql-event-listener.db.url=jdbc:mysql://${ENV:MYSQL_ADDRESS}/${ENV:MYSQL_DB}?user=${ENV:MYSQL_USER}&password=${ENV:MYSQL_PASSWORD}&useSSL=false&allowPublicKeyRetrieval=true
    worker:
      additionalConfigFiles:
        mysql-event-listener.properties: *mysqlEventListenerProperties
```

`additionalConfigProperties` replaces the chart's list, so it must repeat the chart's other entries.
Both roles need the file, because the property reaches the workers too.

From the same releases, recorded rows also lose their query text, plan and JSON columns after `hopsworks.variables.trino_events_strip_details_after_days` (7) days.
User, state, timing and resource columns stay until `trino_events_delete_after_days` (61).
The first nightly cleanup after the upgrade strips every existing row older than 7 days.
Set the value to 61 or more to keep the details.

### Feature groups shared with a subset of their features { #upgrade-trino-subset-shares }

From 5.2.1, because of a security fix, share the whole feature group with a project that queries it in Trino and may read all its features.
Shares of a whole feature group, and the online and embedding access of a subset share, are unchanged.
`hopsworks.variables.trino_feature_group_subset_shares_enabled: "true"` keeps the behaviour of 5.2.0, without the fix; keep its default, `"false"`.

### `consul-server-acl-init` fails with `field is immutable` { #upgrade-consul-acl-init }

The upgrade can fail on the `consul-server-acl-init` Job with `spec.template: field is immutable`.
Delete that Job and run the upgrade again.

### `opensearch-index-upgrade` gets no answer from `elastic.service.consul` { #upgrade-consul-dns-missing }

The upgrade can fail on the `opensearch-index-upgrade` hook with `FATAL: no answer from https://elastic.service.consul:9200`, and fail the same way when it is run again.
One cause is that the Consul block is missing from the cluster DNS, because something outside the chart has reset the DNS configuration since the last upgrade.
An update of the EKS CoreDNS add-on with conflict resolution `OVERWRITE` does that.
Check the `Corefile` before changing anything:

```sh
kubectl get configmap coredns -n kube-system -o jsonpath='{.data.Corefile}'
```

If it has a `consul` block, the cause is another one: see **No answer from the cluster** under [If the hook fails][opensearch-hook-fails].
If the block is missing, a chart release with the [CoreDNS configuration hook][upgrade-coredns-hook] puts it back by itself.
With an earlier release, add it at the end of the `Corefile`, wait a minute for CoreDNS to load it, and run the upgrade again:

```text
consul {
  errors
  cache 30
  forward . {$CONSUL_SERVER}
}
```

This is the form for the default setup, in which the chart configures the cluster DNS through the `coredns` ConfigMap and sets `CONSUL_SERVER` on the CoreDNS Deployment.

### A HopsFS schema migration is recorded as failed { #upgrade-migration-rondb-restart }

After an upgrade from 5.2.4 or earlier to 5.2.5, the new `namenode` pod can stay in `Init:CrashLoopBackOff`, with its `initialize-flyway` container logging ``ERROR: Schema `hops` contains a failed migration to version 3.4.3.4 !`` on every retry.
The migration started before the upgrade restarted RonDB, and the restart interrupted it.
This is fixed in 5.2.6, as described under [Schema migrations wait for the RonDB restart][upgrade-migrations-wait-rondb].
To recover a cluster in that state, contact Hopsworks support.

## 5.2.x to 5.3.x { #upgrade-52-to-53 }

OpenSearch stays on 3.8.0.
An upgrade from 5.2.0 or 5.2.1 also gets the [changes from 5.2.2][upgrade-changes-from-522].
An upgrade to 5.3.1 or later also gets the [changes from 5.3.1][upgrade-changes-from-531], and to 5.3.2 or later the [changes from 5.3.2][upgrade-changes-from-532].
An upgrade from 5.2.0 also crosses two changes of 5.2.1, described under 5.1.x to 5.2.x: [Feature groups shared with a subset of their features][upgrade-trino-subset-shares], and the OpenSearch [Security configuration][opensearch-security-configuration], which addresses a vulnerability.

Before upgrading, review [Envoy Gateway][upgrade-envoy-gateway] and the [LLM Gateway][upgrade-llm-gateway], both on by default, the [cluster overview permissions][upgrade-cluster-overview-access], [debug terminal credentials][upgrade-debug-terminal-credentials], the [Git custom CA ConfigMap][upgrade-git-custom-ca-label], [Trino resource defaults][upgrade-trino-resource-defaults], the [RonDB disk tablespace][upgrade-53-rondb-tablespace] of a cluster installed before 5.3.0, and [Hopsworks heap with `auto_jvm: false`][upgrade-hopsworks-heap-percentage].
Projects with traced agents lose the traces recorded so far, see [Agent trace feature groups][upgrade-53-agent-trace-ttl].

### Consul ACL initialization with ArgoCD 3.6.4 { #upgrade-53-consul-argocd-diff }

With server-side diff enabled, a completed `consul-server-acl-init` Job can block an upgrade that changes its image or another immutable pod-template field.
ArgoCD 3.6.4 enables server-side diff when the Application uses `ServerSideApply=true`.
The Application reports `ComparisonError` with `spec.template` and `field is immutable` before the upgrade hook runs.

When upgrading to a chart that includes the Consul ACL-init repair hook, set this annotation on the Hopsworks ArgoCD Application before advancing its target revision:

```yaml
metadata:
  annotations:
    argocd.argoproj.io/compare-options: ServerSideDiff=false
```

Preserve any other comma-separated compare options and keep your existing sync options, including `ServerSideApply=true`.
If the upgrade is already blocked on this error, apply the annotation and request a hard refresh of the Application.
Once the target Job has completed and the Application is Synced and Healthy, you can restore its previous comparison setting.

### Additional upgrade prerequisites { #upgrade-additional-prerequisites }

The identity running Helm or syncing ArgoCD must have permission to manage `ValidatingAdmissionPolicy` and `ValidatingAdmissionPolicyBinding` resources in the `admissionregistration.k8s.io` API group.

Before upgrading, check that every project namespace carries the label configured by `global._hopsworks.projectPodSecurity.namespaceLabel`, which defaults to `hopsworks.ai/project`:

```bash
kubectl get namespaces -L hopsworks.ai/project
```

If you supply project namespaces yourself, set `global._hopsworks.projectPodSecurity.namespaceLabel` to an administrator-managed label key, for example `ops.example.org/hopsworks-project`, and add that label to every project namespace.
Include it in `hopsworks.variables.project_namespace_labels` so Hopsworks also labels new project namespaces, preserving any existing entries in that setting.
The `hopsworks.ai/project` label also controls namespace ownership during [uninstallation][uninstalling-hopsworks]; do not add it to a namespace you intend to manage yourself.

For multiple releases on the same Kubernetes cluster, set `global._hopsworks.projectPodSecurity.namespaceMatchLabels` to each release's tenant labels.
Leaving `namespaceMatchLabels` empty selects every namespace carrying `namespaceLabel`, including projects belonging to other releases.
Every release must select a distinct set of project namespaces.
Add these labels to existing and pre-created project namespaces and include them in `hopsworks.variables.project_namespace_labels` before upgrading.

Project pod admission can be turned off with `global._hopsworks.projectPodSecurity.enabled: false`, which skips these prerequisites, but we recommend keeping it on.

### Cluster overview permissions { #upgrade-cluster-overview-access }

A custom Kubernetes role for Hopsworks needs these permissions for the [cluster overview][hopsworks-cluster-overview].

- `get` and `list` on `statefulsets`, `daemonsets`, `replicasets`, and `controllerrevisions` in the `apps` API group for workload and revision information.
- `get` and `list` on `limitranges` and `resourcequotas` in the core API group for checking a Recommendations values file against namespace limits.
- `get` and `list` on `nodes` in the core API group for node information.

The chart-generated ClusterRole includes these permissions.
Sections that depend on permissions or metrics may have partial data.
Check that Hopsworks can list pods across namespaces before relying on per-node pod counts.
Check access to persistent volumes before relying on placement estimates for workloads with local volumes.

### Debug terminal credentials on upgrade { #upgrade-debug-terminal-credentials }

The debug terminal is off by default, and with it off this section needs no action.
While `global._hopsworks.adminDebug.enabled` is `true`, the chart provisions a dedicated OpenSearch identity for the terminal and stores its password in the `admin-debug-credentials` Secret.
Turning the terminal on or off, during the upgrade or later, rolls OpenSearch once to add or remove that identity.
An install that supplies its own standard OpenSearch user Secret can leave that Secret as it is.

If you turn the terminal on and your deployment process sets `global._hopsworks.mode` to `install` or `upgrade`, as Argo CD deployments do, create `admin-debug-credentials` before the first render with the terminal on.
The chart generates the password only when the mode is automatic; in an explicit mode it stops with an error if it cannot read the Secret, even when the render has access to the cluster.
Create it in each release namespace that turns the terminal on, with the key `admin_debug`, and set `olk.adminDebug.createCredentialsSecret: false`.
Use your normal secret management process to provide the password, and keep the Secret afterwards: OpenSearch keeps the password it was first given.
With Helm, you can instead run the upgrade that turns the terminal on with `global._hopsworks.mode` set to `auto`: the chart then generates the password, and later upgrades in an explicit mode reuse it.
An install that uses an external OpenSearch needs no such Secret.

End existing admin debug sessions before upgrading.
Upgrade the chart and backend together and wait for both Hopsworks deployments to roll out before opening new sessions.
Set `hopsworks.adminDebug.serviceAccountName` in Helm to choose the terminal's account, or leave it empty to run without a mounted Kubernetes token.
See [Configure the debug terminal][hopsworks-configure-debug-terminal].

### Git custom CA ConfigMap { #upgrade-git-custom-ca-label }

Only clusters that set `git_custom_ca_configmap` need this step.
Because of a security fix, Hopsworks uses that ConfigMap only where it carries the label `hopsworks.ai/managed`.
Before the upgrade, publish it again in every project namespace from your own copy of the CA certificates, with the label, and add the label where you distribute it, so new projects get it too.
Save this script as `publish-git-ca.sh` and run it with its four values, for example `CA_FILE=corp-ca.pem NAME=corp-ca KEY=ca.crt SELECTOR=hopsworks.ai/project bash publish-git-ca.sh`.
`NAME` and `KEY` are the values of `git_custom_ca_configmap` and `git_custom_ca_configmap_key`.
`SELECTOR` selects the project namespaces of this release as the pod admission policy does in [Additional upgrade prerequisites][upgrade-additional-prerequisites]: the key of `global._hopsworks.projectPodSecurity.namespaceLabel`, followed, when several releases share the cluster, by this release's `namespaceMatchLabels`.

```bash
#!/usr/bin/env bash
set -euo pipefail

CA_FILE="${CA_FILE:-}"   # PEM file of the CA certificates
NAME="${NAME:-}"         # value of git_custom_ca_configmap
KEY="${KEY:-}"           # value of git_custom_ca_configmap_key
SELECTOR="${SELECTOR:-}" # this release's project namespaces, for example hopsworks.ai/project,tenant=team-a

fail() { echo "error: $*" >&2; exit 1; }
[ -n "$SELECTOR" ] || fail "set SELECTOR to the project namespaces of this release"
[ -n "$NAME" ] || fail "set NAME to the value of git_custom_ca_configmap"
[[ "$KEY" =~ ^[-._a-zA-Z0-9]+$ ]] || fail "set KEY to the value of git_custom_ca_configmap_key"
[ -s "$CA_FILE" ] && grep -q -- '-----BEGIN CERTIFICATE-----' "$CA_FILE" \
  || fail "CA_FILE is not a PEM certificate file: '$CA_FILE'"
namespaces=$(kubectl get namespaces -l "$SELECTOR" -o jsonpath='{.items[*].metadata.name}')
[ -n "$namespaces" ] || fail "no namespace matches '$SELECTOR'"

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
kubectl create configmap "$NAME" --from-file="$KEY=$CA_FILE" --dry-run=client -o json \
  | kubectl label --local -f - hopsworks.ai/managed=true -o json > "$tmp/configmap.json"
data=$(kubectl create configmap "$NAME" --from-file="$KEY=$CA_FILE" --dry-run=client -o jsonpath='{.data}')
# One patch: the CA and the label, and the CA's copy under binaryData, if any, removed.
printf '{"metadata":{"labels":{"hopsworks.ai/managed":"true"}},"data":%s,"binaryData":{"%s":null}}' \
  "$data" "$KEY" > "$tmp/patch.json"

publish() { # namespace, dry-run mode (server or none)
  if [ -n "$(kubectl -n "$1" get configmap "$NAME" --ignore-not-found -o name)" ]; then
    kubectl -n "$1" patch configmap "$NAME" --type=merge --patch-file="$tmp/patch.json" --dry-run="$2"
  else
    kubectl -n "$1" create -f "$tmp/configmap.json" --dry-run="$2"
  fi
}
for ns in $namespaces; do publish "$ns" server > /dev/null; done
for ns in $namespaces; do publish "$ns" none; done
```

The script checks every namespace with a server-side dry run before it writes, and stops at the first error with a non-zero exit; running it again is safe.
In a ConfigMap that exists, it changes only the `KEY` entry and the label in one patch, moving the entry out of `binaryData` if it is there, and keeps the other keys, labels and annotations.
Without the label, Git operations started from the UI fail with an error naming the ConfigMap, and Git in Jupyter, terminals and agent jobs trusts the public CAs only.
Hopsworks writes the CA bundle of those pods to a ConfigMap named `hopsworks-git-ca` in each project namespace and leaves one it did not write as it is, so rename a ConfigMap of your own with that name.

### Copilot agent tasks { #upgrade-copilot-agent-tasks }

Because of a security fix, an agent task that runs GitHub Copilot uses the GitHub token saved in **Account settings > Git providers** as its login only in runs its owner starts, when the task has **Give the agent my git credentials** checked.
Other runs of a task that relied on that token have no Copilot login, and their log shows `WARNING: no Copilot credentials found`.
After the upgrade, the owner of each such task either adds a GitHub AI provider key under **Project Settings > Agents** or a Copilot login in the Terminal, or opens the task, checks **Give the agent my git credentials** and saves it.
Scheduled runs start as the task's creator, so they get the token only when the creator is the owner who checked it.

### Hopsworks heap with `auto_jvm: false` { #upgrade-hopsworks-heap-percentage }

With `auto_jvm: false`, the heap of the Hopsworks admin server is now 40% of its container memory limit and that of the instances 45%, instead of 70%, leaving room for the memory the servers use outside the heap.
An `-Xmx` in the servers' Java options still fixes the heap.
The servers restart with the smaller heap during the upgrade.
To keep 70%, add these values before you run the upgrade:

```yaml
hopsworks:
  resources:
    admin:
      jvm:
        maxRamPercentage: 70
    worker:
      jvm:
        maxRamPercentage: 70
```

A `MEM_MAX_RAM_PERCENTAGE` entry in `hopsworks.envs.admin` still takes precedence for the admin server.
Installs with the default `auto_jvm: true` are not affected.

### Trino resource defaults { #upgrade-trino-resource-defaults }

With Trino enabled and the default sizing, the coordinator requests 2 CPU and 8 GiB of memory, and each of the two workers requests 1 CPU and 8 GiB of memory.
The coordinator is limited to 4 CPU and each worker to 2 CPU, their memory limits match their requests, and their JVM heaps are 6 GiB.
Recheck your node and namespace headroom for these requests and limits, and for overlapping pods during a rolling upgrade.

The defaults set `query.max-memory` to `4GB` and `query.max-memory-per-node` to `2GB`, and add these limits, each with the value that overrides it:

- Trino ends a query that executes for longer than 2 hours (`query.max-execution-time=2h`) or scans more than 1 TB (`query.max-scan-physical-bytes=1TB`).
  Both are lines of `trino.trino.server.coordinatorExtraConfig`, which an override replaces as a whole, so set both in it.
- The default resource group runs two queries concurrently, queues up to 50, and queues every new query while the running ones use more than 80% of the cluster's query memory.
  Override it with `trino.trino.resourceGroups.resourceGroupsConfig`, a JSON document that also replaces the default as a whole.
- Kubernetes gives a stopping worker up to 240 seconds before it kills it.
  Override it with `trino.trino.worker.terminationGracePeriodSeconds`, and keep it below the 300 seconds of the HopsFS CSI driver the workers mount through, or a stopping worker can hang in `Terminating`.

```yaml
trino:
  trino:
    server:
      coordinatorExtraConfig: |
        query.max-execution-time=6h
        query.max-scan-physical-bytes=5TB
```

Review any other overrides under `trino.trino` against these defaults.

### Strimzi 1.3 { #upgrade-strimzi-13 }

From the 5.2.x patch release that uses Strimzi 1.3, and in 5.3, the chart deploys Strimzi 1.3.1 in place of 1.2.0.
Kafka stays on 4.3.1 in 5.2 and moves to [4.3.2][upgrade-kafka-432] in 5.3.
An upgrade from a release that already uses Strimzi 1.3 crosses none of this.

- **Upgrade central before its satellites**, the reverse of the order from 5.1.x to 5.2.x.
  A satellite runs on central's operator, and the 1.2.0 operator would replace the satellite's controller onto the 1.3.1 image without the configuration that image reads, which leaves the satellite's Kafka down until central is upgraded.
  The satellite's upgrade therefore refuses to start while its Kafka was last reconciled by an older 1.x operator.
  Upgrade central, wait until the satellite's Kafka reports the 1.3.1 operator, then upgrade the satellite:

    ```sh
    kubectl get kafka <cluster> -n <satellite-namespace> -o jsonpath='{.status.operatorLastSuccessfulVersion}'
    ```

  Until its own upgrade, the satellite keeps its pods on the old image under the 1.3.1 operator, and that upgrade replaces each of them once.
- **No step before `helm upgrade`.**
  The `strimzi-crd-upgrade` hook applies the Strimzi 1.3.1 CRDs before the operator is replaced.
- **The brokers and controllers are replaced once**, by the new operator, for the new image.
  The chart stops the outgoing operator before it starts the new one, through `kafka.strimzi-kafka-operator.deploymentStrategy`, so that the 1.2.0 operator does not act on the new image.
  A pod the 1.2.0 operator replaces onto the 1.3.1 image lacks the configuration that image reads, and restarts until the new operator takes over.
  It then recovers on its own, which can take a few minutes, because Kubernetes waits up to five minutes between restarts of a failing container.
  The setting makes that unlikely rather than impossible: nothing waits for the old operator to exit.
  If your values set `kafka.strimzi-kafka-operator.deploymentStrategy.type: Recreate`, also set `rollingUpdate: null` there, or the merged strategy is rejected.
  A single-broker cluster is unavailable while its broker is replaced, a single-controller cluster has no KRaft quorum while its controller is replaced, and OnlineFS catches up afterwards.
- **Three new tags to mirror on an airgapped cluster**: `strimzi/operator`, `strimzi/kafka` and `strimzi/crds`, which the [image list][private-registry-images] includes.
- **The operator deletes pods with background propagation during a rolling update.**
  Strimzi 1.3 turns its `UseBackgroundPodDeletion` feature gate on by default, so that CNI plugins which remove a pod's network endpoints when its object is deleted, such as Cilium, no longer cut a broker off before it has shut down.
  To keep the earlier foreground deletion, set `kafka.strimzi-kafka-operator.featureGates: "-UseBackgroundPodDeletion"`.
- **Under ArgoCD, the `ignoreDifferences` entry for the Kafka CRD is no longer needed.**
  Strimzi 1.3.1's Kafka CRD no longer has the empty map that the entry in [Under ArgoCD][kafka4-argocd] ignores, and the entry matches nothing on it, so it can stay.

### Kafka 4.3.2 { #upgrade-kafka-432 }

5.3 moves Kafka from 4.3.1 to 4.3.2 and deploys new `strimzi/operator` and `strimzi/kafka` images.

- **No step before `helm upgrade`.**
- **The brokers and controllers are replaced once**, for the new image; an upgrade that crosses [Strimzi 1.3][upgrade-strimzi-13] does it in that same replacement.
  A single-broker cluster is unavailable while its broker is replaced, a single-controller cluster has no KRaft quorum while its controller is replaced, and OnlineFS catches up afterwards.
- **Two new tags to mirror on an airgapped cluster**: `strimzi/operator` and `strimzi/kafka`, which the [image list][private-registry-images] includes.

### CoreDNS configuration hook { #upgrade-coredns-hook }

From the 5.2.x patch release that carries this hook, and in 5.3, an upgrade configures the cluster DNS for the Consul domain before its other hooks run.
The other hooks reach services by their Consul names, so an upgrade used to fail on its first hook when the Consul block was missing from the cluster DNS, as described under [`opensearch-index-upgrade` gets no answer][upgrade-consul-dns-missing].
The hook is rendered when `consul.autoConfigureCoreDNS` is on, which is the default.

- **What runs.**
  The `consul-coredns-pre-upgrade` hook runs the same step as the `consul-coredns-autoconf` Job, which still runs after the release is applied.
  It then waits until `consul.service.consul` has resolved 20 times in a row, for at most 3 minutes, because the CoreDNS pods load a changed configuration one by one.
  On a cluster whose DNS is in order it changes nothing and adds about 20 seconds.
- **The hook does not fail the upgrade by itself.**
  It works with the roles of the previous release, so it cannot follow a change of `consul.corednsConfigMapName` or `consul.corednsDeploymentName` made in the same upgrade; the `consul-coredns-autoconf` Job applies that change afterwards.
  When the hook cannot read or write the DNS configuration, or the name does not resolve in time, it says so in its log and the upgrade continues.
  Its Job gives up after 4 minutes, under the 5 minutes Helm waits for a hook by default.
- **The log says what the hook did.**
  The Job is kept after it finishes, for one day by default, so that its log can be read:

    ```sh
    kubectl logs -n hopsworks job/$(kubectl get jobs -n hopsworks -o name --sort-by=.metadata.creationTimestamp | grep consul-coredns-pre-upgrade | tail -n 1 | cut -d/ -f2)
    ```

  Its lines start with `>> coredns pre-upgrade hook:`.

    | Line | Meaning | What to do |
    | ---- | ------- | ---------- |
    | `consul.service.consul resolved 20 times in a row` | The hook did its work. | Nothing. |
    | `could not read the Service` or `does not exist yet` | The hook could not find the Consul DNS Service and left the DNS configuration alone. | Nothing, unless a later hook fails on a Consul name: then check that Service and run the upgrade again. |
    | `configure-dns.sh ended with status` | The hook could not read or write the DNS configuration; the error is above that line. | Nothing in an upgrade that changes one of the two names above. Otherwise check the Role `consul-autoconfigcoredns-update-dns-role` in `kube-system` and those two values. |
    | `did not resolve 20 times in a row` | Consul names do not resolve reliably yet. | If a later hook fails on a Consul name, check the endpoints of the Consul DNS Service, the Consul server pods and the logs of the CoreDNS pods, then run the upgrade again. |

- **When the hook's Job gets no pod.**
  With `global._hopsworks.mode: upgrade`, as under ArgoCD, the chart cannot see whether the service account of the hook exists.
  Turning `consul.autoConfigureCoreDNS` on for an existing installation in that mode creates the Job before its service account: the Job gets no pod, its events say `error looking up service account hopsworks/consul-autoconfigcoredns-account: serviceaccount "consul-autoconfigcoredns-account" not found`, and the upgrade or sync fails on the hook after 4 minutes.
  Helm reports `pre-upgrade hooks failed` with `job consul-coredns-pre-upgrade-<hash>-r<revision> failed: DeadlineExceeded`, and nothing else of the release has been applied at that point.
  The Job carries the annotation `hopsworks.ai/no-pod` for this case.
  Under ArgoCD, apply the service account, the two Roles and the two RoleBindings of the Job first, with the values of the application, then sync:

    ```sh
    helm template hopsworks hopsworks/hopsworks --version <version> --namespace hopsworks --values <values> \
      --show-only charts/consul/templates/consul-autoconfigcoredns-ServiceAccount.yaml \
      --show-only charts/consul/templates/consul-autoconfigcoredns-role.yaml \
      --show-only charts/consul/templates/consul-autoconfigcoredns-rolebinding.yaml \
      | kubectl apply -f -
    ```

  With Helm, run that upgrade without `global._hopsworks.mode`, so that it takes its default, `auto`: the chart then sees that the service account is missing and leaves the hook out.
  Applying the objects by hand does not work with Helm, which refuses objects it did not create.

### ICEBERG feature groups in Trino { #upgrade-iceberg-trino }

From 5.3, the Trino `iceberg` catalog reads an ICEBERG feature group on HopsFS once Hopsworks has registered its current Iceberg metadata in the Hive metastore.
Hopsworks does that on every commit, and when the client syncs after an empty save or a schema change, so a feature group created before the upgrade is readable from Trino after its next write.

To register every existing ICEBERG feature group at once, call the backfill endpoint as an administrator, passing the returned `nextAfterId` as `afterId`, until it is null:

```text
POST /hopsworks-api/api/admin/featurestore/iceberg/metastore/backfill?afterId=0&limit=100
```

Each item of the response reports one feature group:

- `PUBLISHED`: registered now.
- `UP_TO_DATE`: already registered.
- `NO_METADATA`: nothing committed yet.
- `SKIPPED`: not mirrored, or deleted.
- `FOREIGN_LOCATION`: its metastore table is not at the feature group's location, so it is not registered.
- `FAILED`: with the error.

The call is safe to repeat.
Each feature group costs a few HopsFS reads and one metastore update, and there is no outage.

Two Trino changes come with it:

- The `hive` catalog no longer reads ICEBERG feature groups, because the Trino Hive connector refuses tables registered as Iceberg.
  Queries and Superset datasets that read them through `hive` must move to `iceberg`.
- In the `iceberg` catalog the feature store schema is read-only, for data owners too.

Spark access by name (`spark.table`, `spark.sql`, `DESCRIBE`) to an ICEBERG feature group needs the Iceberg storage handler on the Spark classpath, which the base images carry from 5.2.
Custom Python environments are not rebuilt on upgrade: a project environment cloned from a release before 5.2 keeps its own image, built from that release's base.
Once a feature group is registered as `table_type=ICEBERG`, at its next commit or by the backfill, access by name from such an environment fails with `Failed to load storage handler` until the environment is rebuilt.
Installing or uninstalling a library rebuilds the environment from the current base image.
Reads and writes by path through the feature store client are not affected.

### Filebeat registry { #upgrade-filebeat-registry }

Releases before 5.3 mounted the Filebeat registry at a path Filebeat never wrote to, so every Filebeat restart, pod re-creation and `helm upgrade` shipped all of a node's current container logs again into `.services-*` and the project log indices.
On the upgrade to 5.3:

- The registry moves to `/var/lib/filebeat-data/<namespace>` on each node.
  That directory starts empty, so each node ships its current container logs once more, as every restart did before.
  Later restarts and upgrades resume from the registry.
- Leave the existing contents of `/var/lib/filebeat-data` in place.
  Nothing in the chart reads them, and they may belong to another Filebeat on the node.

### Local storage engines on the SQL nodes { #upgrade-serving-storage-engines }

From 5.3, with the RonDB the chart deploys, the SQL nodes of the `mysqlds` StatefulSet, which serve `mysql.service.consul`, refuse to create a table in a local storage engine: InnoDB, MyISAM, MEMORY, ARCHIVE, CSV, BLACKHOLE, MRG_MYISAM and FEDERATED, the list in `rondb.rondb.mysql.config.disabledStorageEngines`.
A table in one of them lives on the one SQL node that created it: the other SQL nodes do not see it and it is not replicated.
The DDL SQL node, where the schema migrations run, keeps the local engines, and a cluster that disables the DDL SQL node (`rondb.rondb.meta.ddlMySQLd.enabled: false`) disables no engine.
Applications and tools that run SQL on these SQL nodes need a check before the upgrade:

- **Temporary tables fail.**
  `CREATE TEMPORARY TABLE` without an engine uses InnoDB, the default engine of temporary tables, so it fails with error 3161, `Storage engine InnoDB is disabled (Table creation is disallowed).`, even when the application never chose an engine.
  NDB does not hold temporary tables either, so a workload that creates temporary tables has to stop doing so on these SQL nodes.
- **A local engine named in DDL fails.**
  `CREATE TABLE ... ENGINE=InnoDB`, or `ALTER TABLE ... ENGINE=` one of the engines above, fails with the same error.
  A table created without an engine is an NDB table, as before.
- **Existing local tables are not converted to NDB.**
  The setting only refuses new ones.
  A SQL node keeps its data directory on an `emptyDir` volume, so a local table is lost when its SQL node restarts, and the upgrade restarts every SQL node.

Before the upgrade, list the local tables of every SQL node.
The commands run SQL as the RonDB `root` user, whose password the `mysqld` container reads from its own environment, and stop with an error when they cannot list the SQL node pods, find none, or a query fails:

```sh
bash -eu > local-tables.tsv <<'EOF' && sort -k2,3 local-tables.tsv
NAMESPACE=hopsworks
PODS=$(kubectl get pods -n "$NAMESPACE" -l rondbService=mysqld -o name)
if [ -z "$PODS" ]; then
  echo "No SQL node pods in namespace $NAMESPACE" >&2
  exit 1
fi
for pod in $PODS; do
  kubectl exec "$pod" -n "$NAMESPACE" -c mysqld -- sh -c \
    'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" exec mysql -uroot -N -e "$1"' sh \
    "SELECT @@hostname, table_schema, table_name, engine, table_rows FROM information_schema.tables
     WHERE engine <> 'ndbcluster'
       AND table_schema NOT IN ('mysql', 'information_schema', 'performance_schema', 'sys', 'ndbinfo')"
done
EOF
```

Each line gives the SQL node pod, the database, the table, its engine and its approximate number of rows.
Keep the tables you need before the upgrade:

- **A table listed once** becomes an NDB table, with its rows, that every SQL node sees, when you convert it on its pod:

    ```sh
    kubectl exec <pod> -n hopsworks -c mysqld -- sh -c \
      'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" exec mysql -uroot -e "$1"' sh \
      'ALTER TABLE `<database>`.`<table>` ENGINE=ndbcluster'
    ```

- **A table listed for more than one pod** holds different rows on each, and converting one copy makes an NDB table with that copy's rows only.
  `cut -f2,3 local-tables.tsv | sort | uniq -d` lists these tables.
  Export every copy from its own pod, merge the rows into one NDB table, and check the merged table against the exports before the upgrade:

    ```sh
    kubectl exec <pod> -n hopsworks -c mysqld -- sh -c \
      'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" exec mysqldump -uroot "$1" "$2"' sh \
      <database> <table> > <database>.<table>.<pod>.sql
    ```

### Logstash 9 { #upgrade-logstash-9 }

In 5.3, and from the 5.2.x patch release that ships it, Logstash moves from 7.17 to 9.5.
The chart's own pipelines need nothing, and documents keep their field names, because the chart sets `pipeline.ecs_compatibility: disabled`.
Pipelines, outputs and plugins you added through `logstash.extraPipelines`, `logstash.additional_audit_outputs` or `logstash.plugins` need a check before the upgrade:

- **Rename the TLS settings of `elasticsearch`, `http` and `tcp` outputs in the same upgrade.**
  The output plugins move up a major version: `elasticsearch` 11 to 12, `http` 5 to 6, `tcp` 6 to 7 and `opensearch` 1 to 2.
  The new `elasticsearch`, `http` and `tcp` outputs refuse their old SSL settings, such as `cacert`, `ssl` and `ssl_certificate_verification` on `elasticsearch`, `cacert`, `client_cert`, `client_key`, `keystore` and `truststore` on `http`, and `ssl_enable`, `ssl_cert`, `ssl_cacert` and `ssl_verify` on `tcp`.
  The 7.17 versions do not know the replacement names, such as `ssl_enabled` and `ssl_certificate_authorities`, so no TLS setting works on both versions, and the values of the upgrade itself must carry the new names.
  Each plugin's page in the [Logstash plugin reference](https://www.elastic.co/docs/reference/logstash/plugins) lists them.
- **A pipeline that fails to start stops all log shipping.**
  Logstash keeps running the other pipelines, but the routing pipeline waits on every event for the one that did not start, so service, project and audit logs all stop while the Logstash pod stays ready.
  After the upgrade, look for `is obsolete and is no longer available` in the Logstash log.
- **The kafka integration, the `azure_event_hubs` input and the `webhdfs` output are no longer in the image.**
  A pipeline that uses one of them needs it in `logstash.plugins`, which installs it when the Logstash pod starts, so it needs access to `rubygems.org` and cannot run on an airgapped cluster.

### Agent deployments reserve 2 GiB for their OTLP sidecar { #upgrade-agent-otlp-sidecar }

An agent deployment with tracing enabled runs a `hops-otlp` sidecar next to the agent.
`hopsworks.variables.agent_deployment_otel_memory_mb` is both the memory request and the memory limit of that container, so the value is reserved on the node, not only allowed.
From 5.3 the default is 2048, up from 1024, because at 1 GiB the sidecar was OOM-killed under ordinary traffic.

- **Check capacity before you redeploy.**
  A cluster that runs N traced agent deployments reserves 2 GiB x N for their sidecars, where it reserved 1 GiB x N.
  On nodes sized for the old default, an agent pod recreated after the upgrade can stay `Pending` for lack of memory.
  Count the traced agent deployments against the free memory of the nodes that schedule them before you redeploy them.
- **Running pods keep the old reservation until they are recreated.**
  The upgrade does not restart agent deployments, so nothing changes for a running one until it is stopped and started, saved, or rescheduled.
  The increase arrives one deployment at a time, which is also why a shortage shows up later than the upgrade.
- **Keeping 1024 keeps the OOM.**
  `hopsworks.variables.agent_deployment_otel_memory_mb: "1024"` pins the old value on a cluster that cannot spare the memory, at the cost the increase removes.
  The buffering fixes in the 5.3 sidecar image make an OOM much less likely than before, because what the sidecar holds no longer grows with how far the feature store write falls behind, but it remains the trade.
- **What an OOM looks like.**
  `hops-otlp` is an ordinary second container without probes, so the OOM kill restarts that container alone: the agent container's `restartCount` stays 0, and only the sidecar's `lastState` shows `OOMKilled`.
  While the sidecar restarts, the pod reports `Ready=False` and leaves the endpoints of its service, so the agent, healthy and still running, receives no requests.
  Looking for agent restarts finds none.

### Superset 6.1 { #upgrade-superset-61 }

5.3 moves Superset from 6.0.0p4 to 6.1.0.
The `hopsworks-superset-init-db` Job runs Superset's schema migrations on the existing metadata database once, during the upgrade, and the Superset pods wait for it.
On a cluster upgraded from a 6.0.0p4 database it ran 6 migrations in about a minute and kept every database connection and dashboard.

- **Back up Superset first.**
  Run the backup before the upgrade: `kubectl create job -n hopsworks --from=cronjob/create-superset-backup superset-backup-pre-53`.
  The migrations have no downgrade, and the restore Job loads a dump into whatever image the release runs.
  To go back to a 6.0 backup, restore it with the 5.2 chart, whose image matches it, then upgrade again.
- **The Celery worker needs more memory.**
  The worker's request and limit go from 1 GiB to 2 GiB.
  Check that a node in the namespace has 2 GiB free for it.
- **The MCP service runs.**
  A new `hopsworks-superset-mcp` Deployment serves the `hops superset chart` commands over HTTPS, with a certificate from the cluster's CA and a signing key in the Secret `superset-mcp-jwt`.
  Under ArgoCD, set `superset.mcp.jwtSecret`, or the service is not deployed; see [MCP service][superset-mcp-service].
- **Semantic layer dashboards.**
  With the semantic layer enabled, each Data owner and Data scientist of a project with Superset and a semantic project gets one Superset database connection, which reads the metrics of the project's semantic projects, see [Dashboards in Superset][semantic-superset-dashboards].
  Set `hopsworks.variables.superset_semantic_enabled: "false"` to keep that off.

### Semantic layer { #upgrade-semantic-layer }

5.3 adds the semantic layer and installs it by default on a full platform with Trino and the nginx ingress class, see [Install or leave it out][semantic-admin-enable].
A satellite and a release with Trino off get none of it by default.
A release with another ingress class, such as the AWS Load Balancer Controller or the OpenShift router, gets the gateway, which serves nothing there, but not its Ingresses or the backend side, and `helm upgrade` prints a warning that says so; the chart's `values.aws.yaml` and `values.openshift.yaml` set `global._hopsworks.semanticLayer.enabled: false` to leave it out entirely.
To serve the semantic layer behind such a controller, set `global._hopsworks.semanticLayer.enabled: true` and give its Ingresses that controller's settings, see [Ingress annotations][semantic-admin-ingress].
Check the following before the upgrade, or leave the semantic layer out with `global._hopsworks.semanticLayer.enabled: false`:

- **Room in `ts_1`.**
  The query history is the table `hopsworks.semantic_query` in RonDB's disk tablespace `ts_1`, which feature groups with disk columns share, and keeps each query for 30 days at about 13,000 bytes.
  Check the free space of `ts_1` and add a data file when the history will need it, see [Query history storage][semantic-admin-history-storage].
- **The release's library in `python-feature-pipeline`.**
  Export jobs run in each project's `python-feature-pipeline` environment, and fail before they write with an older Hopsworks library there, see [Who runs an export][semantic-exports-owner].
- **Memory and limits.**
  The semantic gateway runs one replica with a memory limit of 5632 MiB and a request of 3200 MiB by default, its MetricFlow compiler processes included, see [Memory][semantic-admin-memory].
  `helm upgrade` stops at render, naming the values, when `rondb.rondb.rondbConfig.MaxDMLOperationsPerTransaction` is below 30002, which the new cluster variable `max_metrics_per_build` needs at its default, see [Metrics per build][semantic-admin-max-metrics].
- **Arrow Flight SQL from outside the cluster.**
  The gateway's Flight SQL load balancer is off by default, so BI tools and other Flight SQL clients outside the cluster reach the gateway only after `semantic-gateway.externalLoadBalancer.enabled: true`, see [The Flight SQL load balancer][semantic-connect-admin-lb].
  Until then, the connection details give the gateway's Service, which clients inside the cluster reach.
  REST goes through the Hopsworks ingress and needs nothing.

The upgrade runs a new pre-upgrade hook Job, `semantic-gateway-signing-init`.
It creates the Secret `semantic-gateway-signing` with a random key when the Secret holds none, and leaves a key that exists alone.
It touches only that Secret, and the gateway's pods start once it has run.
With `semantic-gateway.signingKey.existingSecret` set it does not run, see [The signing key][semantic-connect-admin-signing-key].

### Backend role: Knative revisions { #upgrade-backend-role-knative-revisions }

5.3 gives the pods of an agent deployment an API key of their own, and deletes it once no pod can use it, see [Who the agent queries as][semantic-agent-tools-deployment-identity].
To tell a Knative revision that can still start a pod from one kept only as history, the backend reads each revision, which needs `get` on `revisions` in the API group `serving.knative.dev`.
The chart's own role has the rule and needs nothing.

A release that brings its own backend role, with `hopsworks.rbac.useExistingRole` or with `hopsworks.rbac.create: false`, has to add the rule to that role before the upgrade:

```yaml
- apiGroups: ["serving.knative.dev"]
  resources: ["revisions"]
  verbs: ["get"]
```

Without it nothing fails, but every retained revision counts as one that can start a pod.
The key of a deployment that stopped being an agent, with its `TRINO` scope, then stays valid until the deployment is stopped or deleted.

### Kueue outside the Hopsworks namespace { #upgrade-kueue-external }

Required for a cluster that runs the Kueue bundled with Hopsworks (`global._hopsworks.kueue.enabled=true`); a cluster without Kueue needs nothing.
From the 5.2.x patch release that uses Kueue 0.20, and in 5.3, Hopsworks uses a Kueue installed as its own release, `kueue` in `kueue-system`, in place of the Kueue 0.12.2 bundled in the Hopsworks namespace: the chart ships no Kueue.
The new chart refuses to upgrade a release that still runs the bundled Kueue 0.12, and a cluster that runs it cannot be switched with `helm upgrade` alone: Kueue 0.12 stores Cohorts and Topologies as `v1alpha1`, which no later Kueue reads.
The 5.1 chart's `migrate-to-external.sh` moves it to Kueue 0.18.1 in `kueue-system` and keeps every queue, on 5.1, or on 5.2.0 and 5.2.1 together with the Hopsworks upgrade.
After the Hopsworks upgrade, the new chart's `upgrade-kueue.sh` upgrades Kueue to 0.20.3.
Follow [Kueue outside the Hopsworks namespace](kueue_external.md), and stop submitting jobs while the move runs.

What changes for users and operators ([details](kueue_external.md#what-changes)):

- Spark jobs are queued, with static executors: a job saved with dynamic allocation runs its dynamic-allocation minimum, and `spark.dynamicAllocation.enabled=true` in its Spark properties is refused.
- A workload whose pods are not all ready 30 minutes after admission is evicted and queued again (Kueue 0.19 `waitForPodsReady`).
- The Ray autoscaler and job-submitter sidecars count against quota (Kueue 0.19).
- A workload without a priority class gets the WorkloadPriorityClass named `default`, when one exists (Kueue 0.20).
- Disk limits need Kueue to leave `ephemeral-storage` out of its quota checks, which the upgrade script sets up.
  It stops before changing the cluster when it cannot read the queues, or when disk is budgeted but some ClusterQueues do not cover it ([Disk limits][kueue-disk-limits]).

### Kafka node pool settings apply on every upgrade { #upgrade-kafka-node-pools }

From 5.2.5, and in 5.3, a Helm upgrade applies the Kafka node pool settings in your values again.
On a cluster whose Strimzi CRDs serve only `v1`, which is the case for a cluster installed on 5.2, earlier 5.2 releases left the two `KafkaNodePool` resources as they were on every Helm upgrade.
A change of the replicas, storage, resources, JVM options or placement of the brokers or controllers had no effect, and a deleted pool did not come back.
The `kafka-kraft-migration` pre-upgrade hook now applies both pools on every Helm upgrade.
Under ArgoCD, and with Helm when `global._hopsworks.mode` is set, the pools are part of the release and are applied with it, so they were not affected, and the hook still leaves them to the release.

- **The first upgrade with the fix applies what your values say.**
  That includes settings that earlier upgrades ignored, and it overwrites a change made to a pool by hand, such as a replica count set with `kubectl`, because the hook applies every field the chart renders.
  Compare the live pools with your values before upgrading:

    ```sh
    kubectl get kafkanodepools -n hopsworks -o yaml
    ```

  Strimzi replaces the Kafka pods one by one for a change of placement, resources or JVM options, and adds brokers for a higher replica count.
- **A setting removed from the values can stay on a pool.**
  The hook applies the pools server-side as the field manager `kafka-kraft-migration`, and Kubernetes removes a field that the values no longer set only when that manager is its only owner.
  Helm owns the fields it set at install, and keeps owning each one whose value no upgrade has changed since, so such a field stays on the pool.
  Check the pool after removing a setting, and remove the field from the pool by hand if it is still there.
- **`kafka.migrationJob.enabled` stays on.**
  The hook is the only thing that applies node pool settings during a Helm upgrade without `global._hopsworks.mode`, so with the switch off, pool changes are not applied.
- **The upgrade fails when the pools cannot be applied.**
  When the hook cannot read the `KafkaNodePool` CRD or the pools, or the cluster rejects the apply, the upgrade fails on the `kafka-kraft-migration` hook, where it used to continue without applying anything.
  The log of the hook has the error:

    ```sh
    kubectl logs -n hopsworks job/kafka-kraft-migration
    ```

- **When the hook leaves the pools alone.**
  When `v1beta2` has been removed from the `KafkaNodePool` CRD while a pool still carries ownership records written at that version, the cluster rejects every server-side apply to that pool.
  The hook then applies nothing, and its log says `Not applying the node pools in this upgrade` and names the pools.
  Pool changes are applied by the first upgrade after those records are cleared.
  The `strimzi-crd-upgrade` hook clears them later in the same upgrade when it is enabled (`kafka.crdUpgradeJob.enabled`), the chart runs the Strimzi operator (`kafka.strimzi-kafka-operator.enabled`), and every Strimzi CRD stores only `v1`.
  Otherwise whoever manages the Strimzi CRDs has to clear them, and until then every upgrade leaves the pools as they are.

### Bring your own Kafka: Hopsworks creates and deletes topics { #upgrade-byok-topics }

From 5.3, with `enable_bring_your_own_kafka`, Hopsworks creates and deletes the topics it needs on the [external Kafka][external-kafka-cluster], as it does on the bundled one.
It connects with each feature store's `kafka_connector`.
Before, it created no topics there, so every topic had to exist before ingestion.

- **The backend connects to the external brokers.**
  The operations below make the Hopsworks pods call the brokers of the project's `kafka_connector`, also for a topic that already exists, so those brokers must be reachable from the Hopsworks pods with the connector's settings.
  Otherwise the operations fail with `KAFKA_UNAVAILABLE` (190021) after 30 seconds, `TOPIC_FETCH_FAILED` (190023) when the broker refuses to describe the topic, or `KAFKA_GENERIC_ERROR` (190007) when the client cannot be set up.
- **Topics that already exist are used as they are.**
  Hopsworks describes a topic before creating it, and never deletes a topic it found already there.
  Topics created before the upgrade keep working with the same `kafka_connector` credentials, which already need Describe on them to produce.
- **Missing topics are created.**
  Creating an online or stream feature group, changing a feature group's topic or notification topic, setting the project topic in `Project Settings` → `Kafka`, or creating a topic through the topic API creates the topic on the external cluster when it does not exist.
  A stream feature group that is not online-enabled writes to a topic named after the project, with no suffix, unless the project or the feature group names one.
  For that the `kafka_connector` principal needs Create on those topics, and Delete for Hopsworks to remove them again.
  Without Create, these operations fail with `TOPIC_CREATION_FAILED` (190024) and the broker's reason; before 5.3 they succeeded and ingestion failed later on the missing topic.
- **Hopsworks deletes only the topics it created**, with their feature group or project, or when a feature group moves to another topic, and only those no other project used when they were created.
  A feature group's topic also stays while another feature group names it or while it is the project topic.
  A topic Hopsworks created on the external cluster is deleted by name on the cluster the project's `kafka_connector` points at when it is deleted.
  A delete that Kafka refuses keeps the topic in the project's topic list; one refused while deleting a project is logged by the backend with the topic's name and cluster.
- **Topics recorded before the upgrade stay on the bundled Kafka.**
  Before 5.3 Hopsworks created every topic it recorded on the bundled Kafka, also for projects that had no `kafka_connector` yet.
  The upgrade adds the nullable column `project_topics.external_kafka` (migration V130, an online `ALTER`), and a row without it is deleted on the bundled Kafka, as before, never on the external cluster.
  A project without a `kafka_connector` still creates its topics on the bundled Kafka, so create the connector before the project's first feature group.
- **Partitions and replicas.**
  The project topic and the online and stream feature group topics get `hopsworks.variables.onlinefs_service_thread_number` partitions (default 10) and `hopsworks.variables.kafka_num_replicas` replicas (default 1); topics created through the topic API get the partitions and replicas they ask for.
  Where `min.insync.replicas` is above a topic's replicas, producers that write with `acks=all` fail with `NotEnoughReplicas`, so set `kafka_num_replicas` to the external cluster's replication factor.
  The variable applies to every project: one without a `kafka_connector` creates its topics on the bundled Kafka, which refuses more replicas than it has brokers with `TOPIC_REPLICATION_ERROR` (190005).
- **OnlineFS must subscribe by pattern.**
  OnlineFS picks up new topics only through `onlinefs.configmapOverrides.onlinefssite.kafkaConsumer.topicPattern` (default `.*_onlinefs`).
  A non-empty `topicList` in the same section replaces the pattern and does not include the topics Hopsworks creates.
  A cluster set up with a topic list sets `topicList: ""`, and widens `topicPattern` until it also matches the project topics it consumes that do not end in `_onlinefs`.
- **Model serving does not log to an external Kafka.**
  The inference logger reaches only the bundled Kafka, so a deployment created with inference logging gets no topic, and selecting an existing topic for it is refused.

### Notification topics and shared feature stores { #upgrade-notification-topics }

- **A notification topic belongs to its project.**
  A feature group's notification topic (Change Data Capture) is a topic of its project from 5.3, like its ingestion topic.
  Hopsworks creates it when the feature group is created or moves to another notification topic, if it does not exist yet, and deletes it with the feature group, or on such a move, when Hopsworks created it and no other feature group uses it.
  A feature group whose notification topic is another project's topic is refused with `TOPIC_IN_USE_BY_ANOTHER_PROJECT` (190026).
  A notification topic set before the upgrade is left as it is until its feature group moves to another one.
- **Kafka changes through a shared feature store are refused.**
  Creating or deleting a topic or a schema, or setting a compatibility level, through a feature store shared from another project fails with `CHANGE_THROUGH_SHARED_FEATURE_STORE` (190027).
  Reading through a shared feature store is unchanged.

### Deleting a tag schema in use is refused { #upgrade-tag-schema-delete }

Up to 5.2, deleting a tag schema deleted every tag created from it, in every project.
From 5.3, the delete is refused with `TAG_SCHEMA_IN_USE` (370014, HTTP 409) while a tag created from the schema is attached to any artifact, or while the schema has archived values in the [tag history][archive-tag-history].
The message says how many tags use the schema, per kind of artifact, or how many archived values it has.

- **Automation that deletes tag schemas** has to remove their tags first, with `delete_tag()`.
  A schema with archived values cannot be deleted, because the history keeps them.
- **Wait for the dataset tag migration before deleting a tag schema.**
  Legacy dataset tags stored in HopsFS are moved into the database by a background migration that starts 30 minutes after Hopsworks starts, and the delete does not see tags that have not moved yet.
  A dataset whose legacy tag names a deleted schema fails the migration and keeps its tags in HopsFS.
  The migration has finished when the `dataset_tags_xattr_migration_done` setting is `true`.

- **A deleted schema's name can stay taken.**
  A schema deleted before 5.3 kept its archived values in the tag history, and a new schema of the same name would take them over.
  Creating a schema under such a name is refused with `TAG_SCHEMA_NAME_HAS_HISTORY` (370015, HTTP 409), so choose another name.

See [Deleting a tag schema][deleting-a-tag-schema].

### The extended attributes endpoint is removed { #upgrade-xattrs-endpoint }

From 5.3, `/project/{id}/xattrs/{path}` answers 404: HopsFS extended attributes can no longer be read, written or deleted through the REST API.
Tags on datasets, feature groups, models and the other artifacts are managed through their tag APIs, as before.

A dataset whose legacy tags cannot be moved into the database answers tag changes with `TAG_MIGRATION_PENDING` (370013, HTTP 409), and the Hopsworks log names the dataset and the tags that failed.
A tag fails when its tag schema was deleted or its value no longer validates against the schema.
Re-creating a deleted schema clears the dataset when its values validate.
Otherwise an administrator edits the dataset's `user.tags` extended attribute as the HopsFS superuser, which the NameNode container runs as.
The attribute holds a JSON array with one `{"key": <tag schema>, "value": <tag value as a JSON string>}` entry per tag.

1. **Read the attribute**, with the dataset's HopsFS path, for example `/Projects/<project>/<dataset>`:

    ```bash
    kubectl exec -n hopsworks deploy/namenode -c namenode -- \
      /srv/hops/hadoop/bin/hdfs dfs -getfattr -n user.tags -e text /Projects/<project>/<dataset>
    ```

    The value is the text between the outer quotes:

    ```text
    user.tags="[{"key":"pii","value":"{\"owner\":\"ann\"}"},{"key":"retired","value":"{\"a\":1}"}]"
    ```

2. **Write it back** without the tags that failed, or with their values corrected:

    ```bash
    kubectl exec -n hopsworks deploy/namenode -c namenode -- \
      /srv/hops/hadoop/bin/hdfs dfs -setfattr -n user.tags \
      -v '[{"key":"pii","value":"{\"owner\":\"ann\"}"}]' /Projects/<project>/<dataset>
    ```

    When no tag should be kept, remove the attribute with `-setfattr -x user.tags` instead.

The dataset's tags move into the database the next time they are read, or at the hourly migration pass.

### Envoy Gateway { #upgrade-envoy-gateway }

New in 5.3 and on by default: [Envoy Gateway][envoy-gateway] routes Standard-mode model deployments through the Kubernetes Gateway API, with Istio still the front door.

- **The upgrade moves the Standard-mode deployments.**
  With the default values, one upgrade installs Envoy Gateway and moves each deployment once its new routes are accepted, without a restart; the move itself fails no request.
  The preparation in step 1 below applies to that upgrade too.
  To check the Gateway before any deployment moves, upgrade twice as below.
  To stay on Istio, set `envoyGateway.enabled: false` and `envoyGateway.aiGateway.enabled: false`; 5.4 needs it on.
  A cluster without KServe (`hopsworks.variables.kube_kserve_installed: false`), a satellite included, gets neither gateway and needs no values change.
- **On an airgapped cluster, mirror the three [images][envoy-gateway-images]** before the upgrade.
- **Roll back with `helm upgrade`, not `helm rollback`.**
  Set `kserveStandardMode: false` and `aiGateway.enabled: false`, then `enabled: false` once the deployments are back on Istio, as described under [Turn it off or uninstall][envoy-gateway-uninstall].
- **Two components restart during the upgrade.**
  The KServe controller restarts, and the running deployments keep serving meanwhile.
  From 5.3 it also restarts on any later upgrade that changes its ingress configuration, such as turning Envoy Gateway routing on or off.
  `model-serving-authenticator` restarts with a new listener for the Gateway.
  While its old pod is replaced, a few requests can get a 403, because the 5.2 pod stops without waiting for the new one; from 5.3 its restarts wait, so later ones lose no request.

To move a cluster with running deployments in two upgrades, so that the Gateway is up before any deployment moves:
Clients keep their endpoint, Knative-mode deployments stay on Istio, and no deployment restarts.

1. **Prepare.**
    List the Standard-mode deployments, to check them at the end:

    ```bash
    kubectl get isvc -A -o json | jq -r '.items[] | select(.metadata.annotations["serving.kserve.io/deploymentMode"] == "Standard") | .metadata.namespace + "/" + .metadata.name'
    ```

    !!! warning "OpenShift 4.19 or later, and GKE"

        Set `hw-envoy-gateway.gatewayApiCrds.enabled: false` before you turn the feature on.
        The platform owns the Gateway API CRDs there, and the chart must use them rather than install its own, as described in [CustomResourceDefinitions][envoy-gateway-crds].
        `values.openshift.yaml` already sets it.
        On GKE Standard, enable the Gateway API on the cluster first: GKE installs the CRDs only then, and the upgrade fails without them.

    With `rbac.useExistingRole`, add the permissions listed under [Cluster requirements][envoy-gateway-requirements] to the backend role.

2. **Install Envoy Gateway** with `helm upgrade` and these values:

    ```yaml
    global:
      _hopsworks:
        envoyGateway:
          kserveStandardMode: false
          aiGateway:
            enabled: false
    ```

    Both default to `true`, which would also move the deployments and publish the [LLM Gateway][upgrade-llm-gateway] in this upgrade, and the LLM Gateway needs `kserveStandardMode`.
    The deployments keep their Istio routes, so no traffic moves yet.
    The Gateway is ready when it reports `Programmed`:

    ```bash
    kubectl get gateways.gateway.networking.k8s.io -n <namespace> kserve-ingress-gateway
    ```

    Hopsworks checks the rest itself before it moves a deployment: the Gateway's policy, the routes and a request through Envoy.
    You can stay at this step for as long as you need.

3. **Move the deployments** with `helm upgrade`, without the two values of step 2.
    This also turns the LLM Gateway on, so do its preparation first.
    The KServe controller restarts, and Hopsworks starts moving the Standard-mode deployments within a minute.
    Each one moves once its new routes are accepted, and its Istio route keeps serving until then; a deployment still waiting is retried every minute.
    A deployment that is not ready is picked up after it becomes ready, at the next full pass, every ten minutes.
    The backend log reports each deployment it moves.

4. **Check** against the list from step 1:
    - No Istio Ingress is left for a ready Standard-mode deployment, neither KServe's nor, for a deployment that scales to zero, the idle one:

        ```bash
        kubectl get ingress -A -l serving.kserve.io/inferenceservice
        kubectl get ingress -A -l serving.hops.works/keda-idle=true
        ```

    - Every Standard-mode deployment answers through the usual endpoint, with both URL shapes.
    - The Knative-mode deployments are unchanged.

!!! warning "Headers with underscores"
    Once a deployment has moved, the Gateway drops request headers whose names contain an underscore, such as `session_id`, which Istio passed on.
    The request still succeeds, but a predictor or transformer script that reads such a header no longer receives it.
    Send the value in a header whose name uses hyphens instead.

### OnlineFS offsets move to `onlinefs.kafka_offsets` { #upgrade-onlinefs-offsets }

From 5.3, OnlineFS keeps its consumer offsets in one table, `onlinefs.kafka_offsets`, in the RonDB it writes to, with the ID of the Kafka topic each offset was saved for, in place of a `kafka_offsets` table in the online feature store of each project.
With the topic ID, OnlineFS reads a topic that was deleted and created again under the same name from its start, as after a restore that rebuilt Kafka, instead of resuming at an offset of the earlier topic ([Consumer offsets][onlinefs-offsets]).

- **No step before `helm upgrade`.**
  Each OnlineFS pod runs an `offsets-schema` init container before OnlineFS starts.
  It creates the table, copies the offsets of every project into it, and lists each copied project database in `onlinefs.kafka_offsets_moved`.
  For each consumer group, topic and partition it keeps the highest offset the project tables hold, with the topic's current ID, and leaves out the offsets of topics Kafka no longer has.
  A pod that starts later copies only project tables not listed yet.
- **The project tables stay until every OnlineFS pod runs 5.3.**
  An OnlineFS pod of 5.2 reads its project's table each time Kafka gives it partitions, as during the rollout.
  The `onlinefs-drop-legacy-offsets-<hash>-r<revision>` Job waits for the rollouts of the RonDB StatefulSets and of the OnlineFS Deployment to finish, then drops the listed project tables.
  On a cluster with `global._hopsworks.full_platform: true` it holds the Flyway lease while it drops them, as the schema migrations do.
- **The init container and the Job connect to the DDL SQL node of the release as `hopsworksroot`**, as the schema migrations do: the `ddl-mysqld` Service of the release, or, when RonDB is managed externally on a release with `global._hopsworks.full_platform: true`, the consul name in `onlinefs.dependencies.mysql.ddlConsulServiceName` (`mysqlddl`).
  A satellite cluster (`global._hopsworks.full_platform: false`) always connects to the Service, also with an external RonDB.
  A cluster that disables the DDL SQL node (`rondb.rondb.meta.ddlMySQLd.enabled: false`) sets `onlinefs.dependencies.mysql.serviceName: mysqld`, and also `onlinefs.dependencies.mysql.ddlConsulServiceName: mysql` when it is not a satellite and RonDB is managed externally.
  `onlinefs.dependencies.mysql.url` overrides both.
- **With `onlinefs.rbac.useExistingRole`**, the role needs `get`, `list` and `watch` on `deployments` and `statefulsets`, `get` and `watch` on `statefulsets/status`, and on a cluster with `global._hopsworks.full_platform: true` the lease rules of the chart's `onlinefs-role`, for the Job.
- **A step that fails keeps the pod from starting.**
  It reads every project table before it writes, so a step that fails while it copies leaves every project table as it is, and the next start copies them again.
  The pod stays in `Init:Error` or `Init:CrashLoopBackOff`, and the log names the database:

    ```sh
    kubectl logs <onlinefs-pod> -c offsets-schema -n <namespace>
    ```

  The step gives up after `onlinefs.offsetsSchemaBudgetSeconds`, 900 seconds by default, its wait for Hopsworks to answer with the OnlineFS settings included, and Kubernetes starts it again.
  Fix the cause, as described in [If the offsets-schema step fails][upgrade-onlinefs-offsets-failures], and the next start of the pod runs it again.
- **Records written during the rollout can be written to the online feature store twice, never skipped.**
  A new OnlineFS pod resumes a partition from the offset copied when the first new pod started, so it writes again the records the pods of the earlier release processed since.
- **On satellite clusters upgraded after central**, a project created after central's upgrade has no offsets table on a satellite that is not upgraded yet.
  The satellite's OnlineFS logs `Failed to save offsets` for that project and keeps writing its rows, but reads the project's online topics again from their start when it restarts, and once more at the satellite's upgrade.
- **Rolling OnlineFS back to 5.2** after the Job dropped the project tables makes it read every online topic again from its earliest retained record, because the tables it reads are gone.
  Before the Job ran, it resumes from the project tables, at the offsets they held when the 5.3 pods started.
  An offset set in [Kafka offsets][onlinefs-offsets-admin] that OnlineFS had not applied yet waits in `onlinefs.kafka_offsets`, and applies once OnlineFS is upgraded again if the topic was not created again meanwhile and Kafka still has the offset.
- **A restore needs no step for the offsets on a Kafka that gives its topics IDs**, as the Kafka the chart installs does.
  `onlinefs.kafka_offsets` is in the RonDB backup like any other database, and after a restore that rebuilt Kafka, OnlineFS reads the recreated topics from their start.
  An offset saved without a topic ID, by a consumer group of an earlier Kafka connection or on a Kafka that gives no IDs, has nothing to check against, and OnlineFS resumes from it.

#### If the offsets-schema step fails { #upgrade-onlinefs-offsets-failures }

A step that fails logs `Failed to set up onlinefs.kafka_offsets, OnlineFS does not start`, followed by the error, in the `offsets-schema` container of a pod that is not `Running`:

```sh
kubectl logs <onlinefs-pod> -c offsets-schema -n <namespace>
```

| The error | What it means | What to do |
| --- | --- | --- |
| `Hopsworks did not answer with the OnlineFS settings within 900 s` | Hopsworks did not answer within the step's time, `onlinefs.offsetsSchemaBudgetSeconds`. Nothing was changed. | Wait until the `hopsworks-instance` pods are ready. The next start runs the step again. |
| `Communications link failure`, `UnknownHostException` or `Access denied for user 'hopsworksroot'` | The step cannot reach or log in to the SQL node. Nothing was changed. | While the upgrade restarts the SQL node, this passes on its own. Otherwise check the SQL node the step connects to, as described above, and the `hopsworksroot` key of the `mysql-users-secrets` Secret. |
| `Got error 4009 'No data node(s) available'` | RonDB's data nodes are restarting or down, as while the upgrade restarts them. Nothing was changed. | The next start runs the step again once the data nodes are up. |
| `onlinefs.kafka_offsets has the columns [...], OnlineFS maps [...]` | The table exists with columns OnlineFS does not map, because it was created or changed outside OnlineFS. Nothing was moved. | Do not drop it, it holds the offsets. Change its columns to the ones the message lists after `OnlineFS maps`, keeping its rows. |
| `Failed to read a per-project kafka_offsets, it is kept as it is`, with the database | The table of that project cannot be read. A single such table stops the whole step: nothing was written, and every project table is kept. | Repair that table, from the RonDB backup if needed. A table that cannot be repaired can be dropped, as described below. |
| A Kafka error, such as `org.apache.kafka.common.errors.TimeoutException` | The step could not ask Kafka for the IDs of the topics. Nothing was written. | Check that OnlineFS reaches Kafka, as for its own consumers. |
| `onlinefs.kafka_offsets was not set up within 900 s` | The step ran out of time while it copied the offsets. A project table counts as copied only once every offset is written, so the next start reads every project table and writes every offset again, and needs as long. | Raise `onlinefs.offsetsSchemaBudgetSeconds` and run `helm upgrade`. Offsets written already keep their values. |

The Job logs each table it drops, and `Dropped <n> per-project kafka_offsets, none is left` when it is done:

```sh
kubectl get jobs -n <namespace> | grep onlinefs-drop-legacy-offsets
kubectl logs job/<job> -c drop-legacy-offsets -n <namespace>
```

It fails, and drops no table that is not listed, when a project table was not copied, as while OnlineFS is scaled to 0, or a `DROP TABLE` statement fails.
Until a Job drops them, the tables stay, and each OnlineFS pod logs them as waiting for the drop Job when it starts.
The Job of the next `helm upgrade` runs again; the tables can also be dropped by hand once every OnlineFS pod runs 5.3, as below.

The commands below run SQL as the RonDB `root` user on the chart's `mysqlds-0` pod; with an external RonDB, run the statements on one of its SQL nodes instead.
A project table that cannot be repaired can be dropped, so that the step moves the others:

```sh
NAMESPACE=hopsworks
kubectl exec mysqlds-0 -n "$NAMESPACE" -c mysqld -- sh -c \
  'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" exec mysql -uroot -e "$1"' sh \
  'DROP TABLE `<database>`.kafka_offsets'
```

OnlineFS then has no offsets for the online topics of that project and reads them from their earliest retained record, so it writes the records Kafka still retains to the online feature store again, and skips none.

The move has finished when every OnlineFS pod is `Running`, the Job has completed, and no project table is left:

```sh
kubectl exec mysqlds-0 -n "$NAMESPACE" -c mysqld -- sh -c \
  'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" exec mysql -uroot -N -e "$1"' sh \
  "SELECT table_schema FROM information_schema.tables WHERE table_name = 'kafka_offsets' AND table_schema <> 'onlinefs'"
```

[Kafka offsets][onlinefs-offsets-admin] in `Cluster Settings` → `OnlineFS` then shows the moved offsets as the current offset of each partition.

### Jupyter terminals and settings { #upgrade-53-jupyter-settings }

From 5.3, on Jupyter servers that mount HopsFS, a JupyterLab terminal starts in the user's home directory in the project, `/hopsfs/Users/<username>`, instead of the project root, `/hopsfs`.
The upgrade sets the new default of `hopsworks.variables.jupyter_shell_command`.
If your values set `hopsworks.variables.jupyter_shell_command`, your command is kept, and terminals start where it says.

JupyterLab settings, plugin choices and layout now persist in `Users/<username>/.jupyter` in each project, as described in [Customize Jupyter][jupyterlab-settings].
This applies to Jupyter servers that mount HopsFS and run on an environment built on a 5.3 base image.
The Helm chart mounts HopsFS unless `hopsworks.hopsfsMount.enabled` is `false`.
With the HDFS contents manager, settings last for one server session.
Environments built on an earlier base image keep their settings for one session, as before, until they are rebuilt.

### Jupyter servers { #upgrade-53-jupyter-servers }

Because of a security fix, stop the Jupyter servers that are running when you upgrade: a server keeps the settings it started with until it is stopped.
In Jupyter kernels and terminals, the notebook root is in `JUPYTER_SERVER_ROOT`.
A custom `hopsworks.variables.jupyter_shell_command`, or a script, that reads `JUPYTER_DATA_DIR` for it should read `JUPYTER_SERVER_ROOT` instead.

### Search index rebuild { #upgrade-53-search-reindex }

After the upgrade, the `post-upgrade-opensearch-reindex-job` hook indexes the existing data sources, which 5.3 adds to search, and datasets, which a cluster upgraded from 5.1 may lack, without emptying the index.
No action is needed unless `hopsworks.opensearchReindex.enabled` is `false` or the hook's log reports a run already in progress: then request a reindex with `scope=ADDITIVE` through the [REST API][search-index-rebuild] once no run is in progress.

### LLM Gateway { #upgrade-llm-gateway }

The [LLM Gateway][llm-gateway] is new in 5.3 and on by default, with Envoy Gateway.
On top of Envoy Gateway, `global._hopsworks.envoyGateway.aiGateway.enabled` gives every project one OpenAI-compatible endpoint, `<inference endpoint>/v1/<project>/v1/...`, for its Standard-mode vLLM deployments.
It brings the LLM Gateway controller, its six CRDs and a dedicated AI Gateway, a Redis and Envoy Gateway's rate-limit service for the [rate limits][llm-gateway-rate-limits], an access log on the AI Gateway's Envoy, and Grafana dashboards.
[Tracing][llm-gateway-tracing] has a switch of its own, `aiGateway.tracing.enabled`, also on by default; with an external RonDB, use 26.02.14 or later or turn it off.

To upgrade without it, set `aiGateway.enabled: false`.
Rendering fails when `aiGateway.enabled` is on and `envoyGateway.enabled` or `envoyGateway.kserveStandardMode` is off.
A cluster without KServe (`hopsworks.variables.kube_kserve_installed: false`), a satellite included, gets no LLM Gateway and needs no values change.

Before the upgrade that turns it on, as listed under [Install and upgrade][llm-gateway-enable]:

- Stop the started deployments named `v1`, or recreate them under another name.
  Once the feature is on, such a deployment answers `404` through the Istio ingress and is not served by the LLM Gateway; it keeps answering through the Envoy Gateway.
- Check cert-manager, a network plugin that enforces NetworkPolicies, and the backend's grants in the release namespace.
- On an airgapped cluster, mirror the four images.
- If your values restate the Prometheus `scrape_configs`, keep the chart's two `gen_ai_*` relabel rules, or rendering fails while [external providers][llm-gateway-external-providers] are on.

When it turns on, no predictive pod, Knative pod or `kserve-ingress-gateway` pod restarts, and the AI Gateway's Envoy pods roll once when the first route attaches.
Data Owners can then turn the LLM Gateway off per project and per deployment, both on by default.
Disable with one upgrade with `aiGateway.enabled: false`, as described under [Turn it off][llm-gateway-disable], which also lists what a `helm rollback` leaves behind and how to remove it.

### Platform Intelligence uses the LLM Gateway { #upgrade-platform-intelligence }

[Platform Intelligence][llm-gateway-platform-intelligence] calls each project's default model through the project's LLM Gateway, which holds the provider's key.
The upgrade deletes the variables `platform_intelligence_llm_api_key`, `platform_intelligence_llm_base_url` and `platform_intelligence_llm_model`, and the chart ignores the Helm values of the same names.
Platform Intelligence stays off after the upgrade until an administrator:

1. Enables the LLM Gateway, as described under [Install and upgrade][llm-gateway-enable].
2. Registers the provider as an [external provider][llm-gateway-external-providers], with its key, and gives its model to the projects that use Platform Intelligence.
3. Sets that model as the [cluster default model][llm-gateway-cluster-default], or as the [default model][llm-gateway-project-default] of each project.

Remove the three values from your values files: the chart no longer uses them, and Helm keeps the values of every release.

### Ontology systems in `python-feature-pipeline` { #upgrade-53-ontology-environment }

The ontology app moved from the `python-feature-pipeline` image to `python-agent-pipeline`.
An ontology system whose `system.yaml` records `env.name: python-feature-pipeline` runs its app and jobs in that environment, and they fail at their next start after the upgrade.
A system in an `ontology-<commit>` clone keeps running, since an upgrade does not change a cloned environment.
A Data owner of each such system's project moves it, as described under [Upgrade an ontology system][upgrade-an-ontology-system]:

1. Before the upgrade, pause the schedules of the system's jobs and wait until none of them runs.
2. After the upgrade, move the app and its jobs to `python-agent-pipeline` with the `hops-ontology` skill, which restarts the app.
3. Resume the schedules.

### vLLM image versions { #upgrade-vllm-image-versions }

Because of a security fix, new vLLM deployments default to `vllm/vllm-openai:v0.34.0`, which is the only vLLM image version the chart advertises.
Existing vLLM deployments keep the image version they were created with through the upgrade and later restarts.
Move each of them to v0.34.0 by editing the deployment and selecting v0.34.0 as its image version.
Check its vLLM configuration file first against the [vLLM v0.34.0 upgrade notes](https://github.com/vllm-project/vllm/releases/tag/v0.34.0): v0.34.0 no longer starts with `VLLM_USE_V2_MODEL_RUNNER=0`, and an unset `gpu_memory_utilization` now defaults to `1.0`.
A cluster that pulls from a mirror needs `vllm/vllm-openai:v0.34.0` mirrored before the upgrade, or `vllm/vllm-openai-cpu:v0.34.0` when it runs vLLM on CPU, and keeps the versions its existing deployments use, see [Image tags][vllm-image-tags].

New vLLM-Omni deployments default to `vllm/vllm-omni:v0.34.0`, which is the only vLLM-Omni image version the chart advertises.
Existing vLLM-Omni deployments keep the image version they were created with through the upgrade and later restarts.
Deployments created before the 5.0 upgrade store no image version and run the chart's default, so this upgrade moves them to v0.34.0.
Before upgrading, list them while on 5.2, and edit each one to select `v0.32.0` as its image version, or check its vLLM configuration file against v0.34.0 as described below.
The command runs SQL as the RonDB `root` user on the chart's `mysqlds-0` pod; with an external RonDB, run the query on one of its SQL nodes instead:

```sh
NAMESPACE=hopsworks
kubectl exec mysqlds-0 -n "$NAMESPACE" -c mysqld -- sh -c \
  'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" exec mysql -uroot -e "$1"' sh \
  "SELECT p.projectname, s.name FROM hopsworks.serving_depl_component c
   JOIN hopsworks.serving_deployment d ON d.id = c.serving_depl_id
   JOIN hopsworks.serving s ON s.id = d.serving_id
   JOIN hopsworks.project p ON p.id = s.project_id
   WHERE c.model_server = 2 AND c.vllm_variant = 'VLLM_OMNI' AND c.vllm_image_tag IS NULL"
```

To update an existing Omni deployment, edit it and select `v0.34.0` as its image version.
Before updating, check custom deployment files against the [vLLM-Omni v0.34.0 release notes](https://github.com/vllm-project/vllm-omni/releases/tag/v0.34.0).
Remove `model_runner: v1` from the vLLM configuration file.
v0.34.0 fails at startup when any stage resolves to Model Runner V1, also through the model's upstream deploy profile, see [Stage-level runner selection](https://github.com/vllm-project/vllm-omni/blob/v0.34.0/docs/configuration/stage_configs.md#stage-level-runner-selection).
For multi-stage pipelines, put stage-specific settings such as `max_model_len`, `enforce_eager`, `gpu_memory_utilization`, `kv_cache_memory_bytes`, and `tensor_parallel_size` under `stage_overrides` in the vLLM configuration file, keyed by stage ID, for example `stage_overrides: {"0": {"max_model_len": 2048}}`, see [CLI flags](https://github.com/vllm-project/vllm-omni/blob/v0.34.0/docs/configuration/stage_configs.md#cli-flags).
Remove `shm_threshold_bytes` (`--shm-threshold-bytes`) from the vLLM configuration file and select a supported model for deployments using JoyAI-Image-Edit, whose first-party support was removed.
A cluster that pulls from a mirror needs `vllm/vllm-omni:v0.34.0` mirrored before the upgrade, and keeps the versions its existing Omni deployments use, see [Image tags][vllm-image-tags].
vLLM-Omni can now be disabled per cluster, see [Disable vLLM-Omni][vllm-disable-omni].

### Security response headers { #upgrade-security-headers }

Hopsworks now sets [security response headers][security-headers] itself, including a Content-Security-Policy that the UI enforces.
An upgrade needs no action.
The policy allows what the Hopsworks UI loads from the Hopsworks origin only.
If another site frames the UI, add that site to `hopsworks.payara.securityHeaders.extraSources`, as described under [Embedding Hopsworks in another site][security-headers-embedding].
A page the policy breaks shows a `Content-Security-Policy` error in the browser console; set `cspMode: report-only` while [finding what it needs][security-headers-troubleshooting].

Pages are no longer served from the browser's offline cache, so a page needs the cluster to be reachable.

### Deployments called through Hopsworks { #upgrade-deployments-through-hopsworks }

The UI now calls model and agent deployments through Hopsworks instead of the inference gateway, so a UI on HTTPS works with a gateway on HTTP.
An agent deployed in Knative mode with an agent hostname takes up its new hostname route at its next start or update: restart such agents after the upgrade.
Hopsworks reaches the gateway on its in-cluster HTTP listener, `kserve.knative.http.enabled`, which is on by default; with it off, **Run test**, the OpenAPI card, the A2A section and the agent chat report that the gateway is not available.

A deployment can take as long as its cold start timeout, at most an hour, to send its first byte, and a stream can stay quiet for minutes, so these calls need a longer timeout than the 60 seconds an ingress usually waits.

- **ingress-nginx.**
  With `hopsworks.ingress.ingressClassName: nginx` the chart adds a second Ingress, `hopsworks-inference-proxy`, for the paths under `/hopsworks-api/api/project/<id>/inference/serving/<name>/proxy`, with read and send timeouts of 3660 seconds (`hopsworks.ingress.inferenceProxy.timeoutSeconds`).
  An ingress-nginx class with another name gets it with `hopsworks.ingress.inferenceProxy.controller: nginx`.
  It uses regular expression paths, which ingress-nginx then applies to every Ingress for the Hopsworks host: a path you added on that host in your own Ingress is read as a case-insensitive regular expression prefix.
- **The OpenShift router.**
  `values.openshift.yaml` sets `hopsworks.ingress.inferenceProxy.controller: openshift`: the chart's second Ingress gives the router's 3660 second timeout to every path under `/hopsworks-api/api/project`, since the router has no regular expression paths.
- **Another ingress controller or a proxy in front of Hopsworks.**
  The chart adds no Ingress for these paths.
  Allow 3660 seconds between two reads on them, for example the load balancer's idle timeout on AWS, or a slow or quiet deployment is cut off at your controller's limit.

### Istio 1.31 { #upgrade-istio-131 }

Istio moves from 1.30 to 1.31.
Istio upgrades in place one minor release at a time, so upgrade to 5.3 from 5.2.6 or later, the release that moves Istio to 1.30, as described in [Istio 1.30][upgrade-istio-130].
On a cluster still on Istio 1.29, the Istio install hook stops with an error before it changes anything; upgrade to the latest 5.2 release first.

- **Time.**
  Each wait in the Istio install hook, the install and then istiod and each gateway rolling out, is bounded by `kserve.istio.istioctl.readinessTimeout` (15 minutes), so allow at least an hour for the hook in `helm upgrade --timeout`.
- **Model deployments.**
  The Istio ingress gateway and the cluster-local gateway restart once.
  Each rolls out its new pod before it stops the old one.
- **Your own image registry.**
  Mirror `istio/pilot` and `istio/proxyv2` at `1.31.4` before the upgrade, as [Images to mirror][private-registry-images] describes.
- **Sidecars you injected yourself.**
  The chart injects no Istio sidecar.
  A workload you gave an Istio sidecar keeps its 1.30 proxy until it restarts, so restart it after the upgrade.
- **Going back to 5.2.**
  A `helm rollback` does not run the Istio install hook, so Istio stays on 1.31.
  A later `helm upgrade`, or an ArgoCD sync, with 5.2.6 or a later 5.2 chart stops in that hook before it changes anything, since 5.2 does not install Istio over 1.31.
  Do not run `helm upgrade`, or an ArgoCD sync, with a release older than 5.2.6 afterwards: its hook installs Istio 1.29 over 1.31, a downgrade Istio does not support.
  To go back entirely, restore the backup on a new cluster, as described in [New Cluster Restore][new-cluster-restore].
  An in-place restore does not apply here, since it runs `helm upgrade` with the release of the backup, whose Istio install hook then runs over Istio 1.31.

### Statistics settings { #upgrade-statistics-defaults }

5.3 adds cluster settings for statistics jobs.
Their defaults keep the behaviour of 5.2, so a cluster that changes none of them computes and keeps statistics as before.

- **Feature monitoring covers up to 32 features.**
  `feature_monitoring_max_num_features` rises from 15 to 32, so one configuration can monitor more features, and its runs take longer.
  Set `hopsworks.variables.feature_monitoring_max_num_features: "15"` to keep the old limit.
- **Statistics jobs can be sized on their own.**
  `statistics_job_driver_memory`, `statistics_job_executor_memory`, `statistics_job_executor_cores` and `statistics_job_max_executors` size statistics jobs separately from other Spark jobs, existing ones included, and are empty by default.
  Memory and cores only raise what a job already has, so resources given to a job in the Jobs UI are kept, while the maximum executors replaces the job's.
  `statistics_job_bytes_per_executor` scales the executors of each run with the size of the table, up to the job's maximum, and is off at its default of 0.
- **Old statistics can be pruned.**
  `statistics_retention_rows_per_entity` keeps the newest statistics of each feature group and feature view up to that number, and keeps all of them at its default of 0.
- **Incremental statistics are opt-in.**
  With `statistics_incremental_enabled`, a commit's statistics are merged into the previous ones instead of profiling the whole table again, for feature groups that do not choose for themselves.
  `statistics_incremental_allowed` turns incremental statistics off for the whole cluster, and `statistics_incremental_full_profile_every` sets how many commits are merged before a full profile runs again (50 by default).
- **Change them in the values file.**
  The chart writes its variables on every upgrade, so a change made only on the admin variables page is undone by the next upgrade.

!!! warning "Feature monitoring during the rollout"

    The Hopsworks workers are replaced one at a time, and statistics written in the new format are incomplete when a worker still on 5.2 reads them.
    A feature monitoring run during the rollout can therefore fail, miss a shift or report one that is not there.
    After the upgrade, run again every feature monitoring configuration that ran during the rollout.

### Storage initializer of model deployments { #upgrade-storage-initializer }

The storage initializer, the init container that copies a downloading model deployment's files, now has limits of 2 cores and 2 GiB instead of 1 core and 1 GiB, because the copy was CPU-bound.
A pod's limits count its largest init container, so a small predictor can now exceed a `limits.cpu` or `limits.memory` ResourceQuota or a LimitRange.
Set `kserve.storageInitializer.resources` to keep the old limits.

### Ray clusters { #upgrade-ray-clusters }

5.3 addresses vulnerabilities in Ray clusters and moves the KubeRay operator from 1.4 to 1.7.

- **KubeRay CRDs.**
  A pre-upgrade hook applies the CRDs of the new operator, with no step before `helm upgrade`.
  With your own image registry, mirror the new `hopsworks/kuberay-operator` tag and `hopsworks/kuberay-crds`, which the hook reads the CRDs from; the [image list][private-registry-images] includes both.
- **Several releases on one Kubernetes cluster.**
  Upgrade the release that runs the KubeRay operator first, because the other releases use its operator and its CRDs.
- **`hopsworks.variables.ray_token_auth`.**
  The default, `enabled`, needs no action during the upgrade.
  Because of a security fix, recreate project environments whose Ray is older than 2.52 from a Ray environment of 5.3, and restart Jupyter servers that were started before the upgrade.
  Hopsworks logs a warning that names each Ray cluster still started from such an environment or Jupyter server.
  Once no new warnings appear, set the value to `required`.
  `disabled` keeps the behaviour of 5.2, without the fix.
  Set the value in your Helm values, because the next upgrade resets a change made in the cluster configuration.
- **Ray dashboard.**
  Its Ray Data page no longer shows figures read from Prometheus; its metric panels are unchanged.

### Satellite projects { #upgrade-53-satellite-projects }

Because of a security fix, manage the `onlinefs_connector` and `opensearch_connector` data sources of satellite projects with an administrator's account or API key; requests from other accounts get HTTP 403.

After the upgrade, to address a vulnerability, rotate the passwords that these two data sources hold for the satellite's RonDB and OpenSearch:

- Give the `onlinefs_connector` of each satellite project an account of its own, as described in [Rotate the account's password][satellite-projects-rotate].
- Rotate the satellite's OpenSearch `admin` password and update the `opensearch_connector` of each satellite project, as described in [Rotate the OpenSearch password][satellite-projects-rotate-opensearch].
- Contact Hopsworks support to rotate the password of the satellite's `hopsworksroot` account, which the satellite's own services use.

### Grafana sign-in { #upgrade-grafana-sign-in }

5.3 addresses vulnerabilities in Grafana.
While the upgrade replaces the Grafana and Hopsworks pods, Grafana dashboards opened from Hopsworks answer 401; they work again once both run the new release.
Because of a security fix, remove any `auth.proxy` settings from the `grafana.ini` key under `grafana.grafana` in your own values.
If your values set `grafana.grafana.extraSecretMounts`, add the chart's `assertion-key` entry to your list, since your list replaces the chart's: the Secret `grafana-assertion-key` at `/etc/grafana/assertion`, with the item `jwks.json`.
`helm upgrade` stops with an error that names the entry until the list has it.

### Knative mode is deprecated { #upgrade-knative-mode-deprecated }

!!! warning "Knative mode is deprecated"
    Hopsworks 5.4 removes Knative and Istio.
    Prepare while on 5.3, as described in [5.3.x to 5.4.x][upgrade-53-to-54].

- **New deployments run in Standard mode.**
  The UI no longer offers Knative mode, and creating a Knative-mode deployment from the Python SDK or the REST API fails with error `240082`.
- **Existing Knative-mode deployments keep working** until their owners [convert them to Standard mode][knative-mode-deprecated].
  `helm upgrade` prints how many of them are running.
- **To allow new Knative-mode deployments until 5.4**, set `hopsworks.variables.kube_knative_mode_allowed: "true"` in your values file.
  The chart writes the value on every upgrade, so a change in the admin UI lasts only until the next one.

### Agent trace feature groups { #upgrade-53-agent-trace-ttl }

From 5.3 the traces of agent deployments expire in the online feature store, after seven days by default, see [how long traces are kept][how-long-traces-are-kept].
The four trace feature groups a project created before 5.3, `otel_spans`, `otel_span_attributes`, `otel_events` and `otel_event_attributes`, kept their rows for ever and cannot be made to expire them.
The first time an agent of the project is saved or started after the upgrade, Hopsworks drops the four and creates them again, and the traces recorded until then are deleted, online and offline.
A project none of whose agents is saved or started keeps its feature groups as they are, without expiry, until one is.

Before the upgrade, export the traces to keep, in each project with a traced agent.
The online store has every trace; read the four feature groups from it with the Python API and write them where they should stay:

```python
import hopsworks


project = hopsworks.login()
fs = project.get_feature_store()

for name in (
    "otel_spans",
    "otel_span_attributes",
    "otel_events",
    "otel_event_attributes",
):
    traces = fs.get_feature_group(name, version=1).read(online=True)
    traces.to_parquet(f"{name}.parquet")
```

After the upgrade:

- Restart the project's other running agents once the first one was saved or started: an agent started before that keeps writing to the dropped feature groups, and its traces are lost until it is restarted.
- A feature group the project made itself under one of the four names, before the names were reserved, is not dropped, and the project's agents record no traces until it is removed.
- A trace feature group that feature views read is not dropped either, and keeps its rows without expiry until the feature views are deleted and an agent is saved or started again.

The `agent_trace_features` feature group is retired: Hopsworks drops it from a project the next time one of its agents is saved or started, unless feature views read it.

New agents write their traces to the offline store as well, where they are kept; agents that exist keep the storage they have.

### RonDB disk tablespace { #upgrade-53-rondb-tablespace }

A cluster installed with a release before 5.3.0, other than 5.0.16, created RonDB's disk tablespace `ts_1` with extents of 16 MiB, and keeps them: RonDB reads the extent size only when it creates `ts_1`, and data files added later use it too.
A table with rows in disk columns takes at least one extent for each of its partitions, so on a cluster with 6 partitions per table the default 2 GiB holds about 20 such tables.
5.3 adds many of them: the spans of the [LLM Gateway][upgrade-llm-gateway], which is on by default, the traces and memory of agents, evaluations, app tables and the query history of the semantic layer.

Before the upgrade, or at least before projects use these, [grow `ts_1`][rondb-disk-storage-grow] and the data node volumes for the tables to come.
Read the extent size of `ts_1`, in bytes, and the number of partitions per table:

```sh
NAMESPACE=hopsworks
kubectl exec mysqlds-0 -n "$NAMESPACE" -c mysqld -- sh -c \
  'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" exec mysql -uroot -e "$1"' sh \
  "SELECT DISTINCT EXTENT_SIZE FROM information_schema.FILES WHERE TABLESPACE_NAME = 'ts_1';
   SELECT COUNT(*) / COUNT(DISTINCT table_id) AS partitions FROM ndbinfo.table_fragments"
```

## 5.3.x to 5.4.x { #upgrade-53-to-54 }

!!! info "5.4 is not released yet"
    This section lists what to prepare on 5.3.

5.4 removes Knative and Istio: model deployments run in Standard mode only, and Envoy Gateway replaces the Istio ingress gateway.
The 5.4 upgrade does not start while Envoy Gateway is off or a Knative-mode deployment is running.

1. **Enable Envoy Gateway**, as described in [Envoy Gateway][upgrade-envoy-gateway].
2. **Convert the running Knative-mode deployments.**
    List them, with `<namespace>` the Hopsworks namespace:

    ```bash
    kubectl get isvc -A -l serving.hops.works/id,hopsworks-deployment=<namespace> -o json | jq -r '.items[] | select((.status.deploymentMode // .metadata.annotations["serving.kserve.io/deploymentMode"] // "Knative") | test("^(Knative|Serverless)$")) | .metadata.namespace + "/" + .metadata.name'
    ```

    Their owners [convert each one][knative-mode-deprecated], which restarts it once.
    Stopped Knative-mode deployments can wait: the 5.4 upgrade converts them.
3. **Check the HTTPS certificate.**
    With `kserve.knative.https.enabled`, the Secret named in `kserve.knative.https.credentialsName` must have the type `kubernetes.io/tls`, the only type Envoy Gateway accepts:

    ```bash
    kubectl get secret -n <namespace> <credentialsName> -o jsonpath='{.type}'
    ```

4. **Keep the gateway address.**
    Node ports stay the same, but the upgrade releases the load balancer address of the Istio ingress gateway.
    To keep it, reserve it before the upgrade:

    - With a cloud load balancer, reserve it with your provider.
    - With MetalLB, reserve it, for example in an `IPAddressPool` with `autoAssign: false`, and request it for the Envoy Gateway Service with MetalLB's `loadBalancerIPs` annotation in `kserve.envoyGateway.service.annotations`.

    Otherwise, plan to move your DNS records to the new address.
5. **Move what points at the Istio gateway.**
    Anything outside the chart that names `istio-ingressgateway`, such as an OpenShift Route or a DNS record, moves to the Envoy Gateway Service `kserve-ingress-gateway`.
    On AWS with unmanaged load balancers, the target groups in `global.unmanagedLoadBalancers.istio` move to the Envoy Gateway Service; the 5.4 upgrade notes give the steps.
6. **Check your clients.**
    Envoy Gateway drops request headers whose names contain an underscore, see [Headers with underscores][upgrade-envoy-gateway], and a request path must name the project exactly, see [Expose the Gateway directly][envoy-gateway].
    Hopsworks and the Python clients cache the inference endpoint until they restart.

### OpenSearch rolling updates { #upgrade-54-opensearch }

Before installing or upgrading a multi-node OpenSearch cluster with chart 5.4 or later, allow the OpenSearch pods to reach the Kubernetes API over HTTPS.
The chart grants their service account permission to read the OpenSearch StatefulSet.
If a network policy blocks that request, startup or the rolling update can stall.

Before upgrading, check that all members have joined, cluster health is green and project reads and writes succeed.
An index with no replicas can be unavailable while its primary restarts.
If the rollout stops, see [If a rolling update waits for readiness][opensearch-waiting-for-readiness].

### Existing Triton runtime { #upgrade-triton-runtime }

With KServe, 5.4 offers [Triton Inference Server][triton-admin] for model deployments by default, on NVIDIA's image.
Set `global._kserve.servingruntime.tritonserver.enabled: false` to not offer it.

5.4 installs a `ClusterServingRuntime` named `kserve-tritonserver` for it, also when it is not offered.
`helm upgrade` stops with `invalid ownership metadata` when the Kubernetes cluster already has one that this release does not own.
Before the upgrade, print the owner as `<namespace>/<release>`:

```bash
kubectl get clusterservingruntime kserve-tritonserver --ignore-not-found \
  -o jsonpath='{.metadata.annotations.meta\.helm\.sh/release-namespace}/{.metadata.annotations.meta\.helm\.sh/release-name}{"\n"}'
```

No output, or this release, needs no action.
Another name is the release that owns the runtime; a single `/` means that it was created without Helm.
Agree with its owner on when to move it, then:

1. Save the runtime under another name:

    ```bash
    kubectl get clusterservingruntime kserve-tritonserver -o json \
      | jq '.metadata = {name: "custom-tritonserver"}' > custom-tritonserver.json
    kubectl apply -f custom-tritonserver.json
    ```

2. List the InferenceServices that run on it:

    ```bash
    kubectl get inferenceservice -A -o json | jq -r '.items[]
      | select(.status.servingRuntimeName == null
          and ([.spec.predictor.model.runtime, .status.clusterServingRuntimeName] | map(values) | unique)
            == ["kserve-tritonserver"])
      | .metadata.namespace + "/" + .metadata.name'
    ```

    Move each one to the copy, which can restart its pods:

    ```bash
    kubectl patch inferenceservice <name> -n <namespace> --type merge \
      -p '{"spec":{"predictor":{"model":{"runtime":"custom-tritonserver"}}}}'
    ```

    Services that name another runtime are not listed.

3. List the InferenceServices whose `spec` names another runtime than the one KServe has recorded, when one of the two is `kserve-tritonserver`:

    ```bash
    kubectl get inferenceservice -A -o json | jq -r '.items[]
      | .spec.predictor.model.runtime as $spec
      | (.status.clusterServingRuntimeName // .status.servingRuntimeName) as $recorded
      | select($spec != null and $recorded != null and $spec != $recorded
          and ($spec == "kserve-tritonserver" or $recorded == "kserve-tritonserver"))
      | "\(.metadata.namespace)/\(.metadata.name) spec=\($spec) recorded=\($recorded)"'
    ```

    KServe records the runtime once it has validated a change, so these services have a change that is pending or that failed.
    Do not patch them from this list.
    Settle each one with its owner, and repeat steps 2 and 3 until this step lists none, before you remove the runtime in step 5.

4. List the Triton InferenceServices that name no runtime and for which KServe has recorded none, as versions before 0.16 never do:

    ```bash
    kubectl get inferenceservice -A -o json | jq -r '.items[]
      | select(.spec.predictor.model.modelFormat.name == "triton" and .spec.predictor.model.runtime == null
          and .status.clusterServingRuntimeName == null and .status.servingRuntimeName == null)
      | .metadata.namespace + "/" + .metadata.name'
    ```

    KServe chose a runtime for each of them, which can be another one.
    Compare the image of each service with the image of `kserve-tritonserver`, and move only the services that run it, with the `kubectl patch` of step 2:

    ```bash
    kubectl get clusterservingruntime kserve-tritonserver -o jsonpath='{.spec.containers[0].image}{"\n"}'
    kubectl get deployment -n <namespace> -l serving.kserve.io/inferenceservice=<name> \
      -o jsonpath='{.items[*].spec.template.spec.containers[?(@.name=="kserve-container")].image}{"\n"}'
    ```

5. Remove `kserve-tritonserver`.
    When another release owns it, remove it from that release's chart or values and upgrade that release, because deleting only the object brings it back with that release's next upgrade.
    Without a release, delete it:

    ```bash
    kubectl delete clusterservingruntime kserve-tritonserver
    ```

### Office editor { #upgrade-54-office-editor }

5.4 adds the [Office editor][office-editor-admin], in which project members edit Word, Excel and PowerPoint files in the browser.
The upgrade turns it on, except on a cluster that does not meet its [requirements][office-editor-requirements], such as OpenShift.
Hopsworks starts an editor in a project when a member opens a document, so the upgrade itself adds no pods.

To upgrade without it, add this to the values file you pass to the 5.4 `helm upgrade`:

```yaml
hopsworks:
  office:
    enabled: false
```

Add it for the 5.4 chart only, since a 5.3 chart refuses the value as unknown.
Keep it in the values file for later upgrades, because without it the chart turns the editor on again.

If you leave the editor on and pull images from your own registry, mirror the editor's image before the upgrade, see [Private registries and air gap][office-editor-registry].
To turn the editor off after the upgrade, see [Turn it on or off][office-editor-enable].

### Service logs { #upgrade-54-service-logs }

5.4 changes how service logs are collected and indexed, for the [Service Logs][services-logs] pages.
Before the upgrade, check these values if you set them:

- `olk.filebeat.logs_locations`: a location of your own keeps its `logtype`, usually `log`, which leaves each line of a stack trace a line of its own.
  Set `logtype: filestream`, the chart's default, to join them; `filestream` reads the CRI and Docker log formats and takes over the read positions of the `log` input.
- `olk.logstash.extendServicesPipeline`: `mutateRenameFields` also renames the keys of JSON lines, and a rename into a field the index does not map lands under `attrs`, as `attrs.<name>`, see [Services you add][services-logs-extend].
  An entry for a service that Service Logs now covers no longer applies, and no entry applies to pods in project namespaces.
- `olk.logstash.extraPipelines` entries with `logType: service`: these pipelines now get each JSON line as written, in `message`, rather than decoded into the event, so a condition on a key of the line no longer matches.
  Decode the line in the pipeline first, with a `json` filter on `message`.
- `docker-registry.config`: the registry's S3 log level is now `docker-registry.s3LogLevel`, `off` by default, and a `REGISTRY_STORAGE_S3_LOGLEVEL` entry in your `config` list takes precedence over it.
- `airflow.common.core_config.logging_config_class` is no longer used: Airflow writes its logs as one JSON object per line.

During the upgrade, the upgraded Filebeat pods send only to Logstash pods of the new version, at `filebeat.logstash-beats-v2.service.consul`, so Consul's catalog sync (`consul.consul.syncCatalog.enabled`) must stay on, as it is for the current Logstash address.
Until the new Logstash is ready, Filebeat holds its lines and sends them again: service log collection pauses for the few minutes Logstash takes to start, and Filebeat then ships the lines written meanwhile from the container log files.
Filebeat takes over the read positions of the `log` input, so it goes on from where that input stopped in each file, and the current day's `.services-*` index gets the new fields.
A line sent but not yet acknowledged when a Filebeat or Logstash pod restarts can be indexed twice, and the lines a Logstash pod held in memory when it was killed are lost.
A line in a container log file that is removed before Filebeat reads it, such as during a long pause, is not indexed.

A field that index already holds with another type keeps it until the next UTC day, and OpenSearch refuses the lines that set it with an incompatible value until then, so they are not indexed; this lists such fields:

```bash
kubectl logs -n <namespace> deploy/opensearch-dashboard -c install-opensearch-templates | grep 'keeps its mapping'
```

Logstash starts once the `install-opensearch-templates` init container of OpenSearch Dashboards has installed the index templates: until then the Logstash pods wait in `Init`, restarting the wait every 30 minutes, and collection pauses.
If they stay there, read the logs of both init containers:

```bash
kubectl logs -n <namespace> deploy/opensearch-dashboard -c install-opensearch-templates
kubectl logs -n <namespace> deploy/logstash-deployment -c logstash-init
```

Logstash collects its pipeline statistics again, on port 9600 of each Logstash pod, where `non_retryable_failures` counts the lines OpenSearch refused; this reads them from every pod:

```bash
for pod in $(kubectl get pods -n <namespace> -l app=logstash -o name); do
  echo "$pod"
  kubectl exec -n <namespace> "$pod" -- curl -s localhost:9600/_node/stats/pipelines/services.conf \
    | jq '.pipelines["services.conf"].plugins.outputs[] | select(.id == "output-services") | .documents'
done
```

The lines of jobs and Python apps no longer reach the service logs: they stay in the logs of the job or app.
Kafka's quota plugin, `io.strimzi.kafka.quotas`, now logs at `WARN`, so its `INFO` lines no longer reach the service logs.
Lines indexed before the upgrade lack most of the fields the Service Logs pages filter on: read them in [Discover][services-logs-discover].

A rollback to a release whose Filebeat uses the `log` input, such as 5.3, needs the registry from before the take-over, or Filebeat ships each node's current container logs again.
Filebeat keeps it as `registry/filebeat/log.json-<timestamp>.bak` in `/var/lib/filebeat-data/<namespace>` on each node; contact Hopsworks support to restore it before the rollback.

### Built-in transformation functions in Arrow mode { #upgrade-54-arrow-transformation-functions }

5.4 adds the [`arrow` execution mode](../../user_guides/fs/transformation_functions.md#arrow-mode) for transformation functions, and the built-in functions run in it.
Feature views and feature groups that exist keep the functions they were created with, and so do the functions stored in the feature store of an existing project.

- **Update cloned Python environments first.**
  A client older than 5.4 cannot load a feature view or feature group with an Arrow function, which includes one created with a built-in function imported from the 5.4 library.
  Before you create one, update the Hopsworks library in each environment and external client that trains, runs jobs or serves with it.
  In a project created after the upgrade, such a client cannot list the stored transformation functions either, since the built-in ones are among them.
- **Results that change.**
  With a 32-bit float feature, the scalers compute in double precision.
  `top_k_categorical_binner`, `impute_mode` and `impute_category` return strings, as they declare, for a feature of another type.
- **Going back to 5.3.**
  5.3 cannot read Arrow functions, and a project created on 5.4 stores the built-in functions as Arrow functions.
  Going back means restoring the backup taken before the upgrade, as described in [New Cluster Restore][new-cluster-restore], which loses everything created or changed after the upgrade, in every project.

### Columns of dropped and overwritten features { #upgrade-54-transformed-columns }

With the 5.4 Python library, training data, its schema, feature vectors and batch data of a feature view have the same columns.
They differed in two cases:

- **A transformation function drops the output of another one.**
  Feature vectors, the schema, and batch data created with Spark contained that output.
  So did training data created with Spark, which includes `create_training_data` in a Python client, unless a function in the feature view needs statistics of another one's output.
  They no longer do, as data created with the Python engine.
- **The output of a transformation function has the name of its input.**
  Feature vectors and the schema contained the feature twice, and now contain it once, after the features that are not transformed.
  If the function also drops that input, data created with the Python engine lacked the output, and now contains it.

Training data that is already written keeps its columns.
Before updating the library of a deployment, check whether its model was trained on data with a column that this changes.
If it was, create a new version of the training data with the 5.4 library, retrain the model on it, and serve it with that library.

### Prometheus collects only project namespaces { #upgrade-prometheus-namespace-scope }

Releases before 5.4 collected metrics from every namespace of the cluster.
From 5.4, Prometheus collects only from the Hopsworks namespace, the project namespaces its [namespace selector][prometheus-namespace-scope] selects, the namespaces of its satellites, and the platform namespaces: those without the selector's labels where a Service is annotated with `prometheus.io/scrape` or `prometheus.io/scrape_slow`.
On the upgrade:

- The Prometheus server restarts once and keeps its data volume.
  A helper container in its pod writes the scoped configuration, and Prometheus starts once that configuration is written.
- Every project namespace must carry the selector's labels.
  By default these are the labels of project pod admission, so check them as described in [Additional upgrade prerequisites][upgrade-additional-prerequisites], also when you have turned that admission off.
  A project namespace the selector misses loses its metrics, including those that model deployment autoscaling reads.
  Give namespaces you provision in advance a label of your own, as described there, not `hopsworks.ai/project`: uninstalling Hopsworks deletes the namespaces that carry it.
- On a cluster shared by several Hopsworks installations, set `global._hopsworks.tenant.id` in each, which adds the tenant label to the default selector unless you set `namespaceMatchLabels`.
  Label the namespaces of each installation, its projects and its satellites with their tenant, `kubectl label namespace <namespace> hopsworks.ai/tenant=<tenant-id>`.
  Otherwise each Prometheus collects the projects, or the namespace, of every installation.
  Upgrade the installation that runs the prometheus-adapter last: it reads the autoscaling metrics of the other installations from their Prometheus, which it finds only once they run 5.4.
- Workloads outside these namespaces are no longer collected; their stored series remain until the retention period ends.
  The alerts on pods and workloads no longer cover them, except Kueue's when it is enabled, and OpenCost no longer attributes their costs.
  To keep collecting a namespace, for example that of Velero or of an NVIDIA DCGM exporter installed without the GPU operator, add it to `prometheus.namespaceScope.extraNamespaces`.
  To keep collecting every namespace as before, set `extraNamespaces: ["*"]` there.
- Prometheus no longer stores the kubelets' own metrics, such as `kubelet_running_pods`, except the two kinds Hopsworks reads, `kubelet_node_name` and `kubelet_volume_stats_*`.
  If dashboards or alerts of your own read others, name them in `prometheus.kubeletMetrics.extra`; `["*"]` keeps them all.
- The limits of kube-state-metrics rise to 2 GiB of memory and 500m CPU; its requests stay the same.
  On a cluster with thousands of other pods, also raise the limits of Prometheus, see [Memory sizing][prometheus-memory-sizing].
- `prometheus.prometheus.server.configFromSecret` and `prometheus.prometheus.server.configMapOverrideName` fail rendering, because the helper generates the Prometheus configuration from the chart's values.
  So do a disabled config reloader (`prometheus.prometheus.configmapReload.prometheus.enabled: false`), `prometheus.prometheus.server.defaultFlagsOverride`, a `config.file` in `prometheus.prometheus.server.extraArgs` or `extraFlags`, another `prometheus.prometheus.server.configPath`, and a selector that is not a valid Kubernetes label selector.
- Values that set `server.extraInitContainers`, `server.extraVolumes` or `server.extraVolumeMounts`, or `extraVolumeMounts` or `extraVolumeDirs` of `configmapReload.prometheus`, under `prometheus.prometheus`, must restate the chart's entries, which wire in the helper; rendering fails otherwise.
- `--reuse-values` keeps the earlier values of these settings and fails the same way, so upgrade with `--reset-then-reuse-values` instead.
- With your own image registry, take the `server.extraInitContainers` entry under `prometheus.prometheus` from the `values.airgap.yaml` of the new chart: the helper's image, `hopsworks/hwutils`, does not follow `global._hopsworks.imageRegistry`.
  Rendering fails when Prometheus itself comes from your registry and the helper does not.
- With `prometheus.prometheus.rbac.create: false`, allow the service account of the Prometheus server to list namespaces, Services and pods in the whole cluster before the upgrade; Prometheus does not start without it.

## Changes from 5.0.16 { #upgrade-changes-from-5016 }

These changes ship in 5.0.16 and 5.1.4.
They apply to an upgrade to 5.0.16 or later from an earlier 5.0 release, and to 5.1.4 or later from an earlier 5.1 release.

### Strimzi 0.45.2 images { #upgrade-strimzi-0452 }

5.0.16 and 5.1.4 deploy rebuilt Strimzi 0.45.2 images, and 5.0.16 moves Strimzi from 0.45.1 to 0.45.2 and Kafka from 3.9.1 to 3.9.2, the versions 5.1 runs.

- **No step before `helm upgrade`.**
  The Strimzi CRDs are the same in 0.45.1 and 0.45.2.
- **Kafka restarts.**
  The operator restarts ZooKeeper, the brokers and the entity operator onto the new images.
  A single-broker cluster is unavailable while its broker restarts, and OnlineFS catches up afterwards.
- **Upgrade central before its satellites.**
  A satellite runs on central's operator, so central's upgrade also restarts the satellite's Kafka.
  The operator of a central cluster on 5.0.15 or earlier does not run Kafka 3.9.2, which a satellite's upgrade to 5.0.16 sets.
- **Your own image registry.**
  Mirror the new tags under `strimzi/` before the upgrade, as [Images to mirror][private-registry-images] describes.
  Its image list includes the broker image of every Kafka version the operator runs, the satellites' included.

## Changes from 5.2.2 { #upgrade-changes-from-522 }

These changes ship in 5.2.2 and 5.3.0.
They apply to an upgrade from 5.1.x to 5.2.2 or later, from 5.2.0 or 5.2.1 to a later 5.2 release, and from 5.2.0 or 5.2.1 to 5.3.

### OnlineFS drops records that arrive on another topic { #upgrade-onlinefs-topics }

To address a vulnerability, OnlineFS writes a record only if it arrived on the online topic of the feature group that its headers name.
A record that fails the check is dropped, logged by OnlineFS (`Record dropped, it did not arrive on the online topic of the feature group in its headers`) and counted in `onlinefs_topic_mismatch_total`, on the Topics row of the OnlineFS dashboard.

- **Producers that hold on to an old topic.**
  After a project's topic changes, or a feature group moves from the project topic to a topic of its own, the records that producers keep writing to the old topic are dropped until those producers restart.
  Producers that hold on to their topic include the inference logger of model deployments, streaming jobs and long-lived sessions.
- **Records that reach OnlineFS on another topic name.**
  A Kafka where records reach OnlineFS on a topic other than the one Hopsworks resolves for their feature group, such as a multi-region secondary that reads topics renamed or prefixed by mirroring, needs `onlinefs.configmapOverrides.onlinefssite.service.verifyFeatureGroupTopic: false`.
  With the check off, OnlineFS logs a warning at startup and keeps the behaviour of 5.2.1, without the fix.
- **Projects that use another project's topic.**
  Creating a project, changing its topic, creating an online feature group or changing its topic, or creating a Kafka topic fails with `TOPIC_IN_USE_BY_ANOTHER_PROJECT` (190026) when the topic is the online topic of another project, the topic of another project's feature group, or a topic another project owns.
  Because of a security fix, give each project and online feature group that already uses another project's topic a topic of its own after the upgrade, then restart its producers as above; the upgrade leaves such a topic in place, and updates that keep it still succeed.
  A project whose own topic is taken that way cannot create online feature groups until it gets a topic of its own, while the project that created the topic, or whose default `<project>_onlinefs` topic it is, keeps using it.
  With an external Kafka (`enable_bring_your_own_kafka`), where Hopsworks owns no topics, the same security fix needs each project to have topics of its own there, and Kafka credentials that write only to them.
  From 5.3 a topic on an external Kafka is refused only when another project owns it because Hopsworks created it for that project, as described in [Bring your own Kafka][upgrade-byok-topics].
- **After the upgrade**, check that the topic mismatch panels stay at zero.
  A drop means one of the cases above: its insert never completes its online ingestion, and the project's `get_failures` does not list the dropped records.

### Schema migrations run on the DDL SQL node { #upgrade-ddl-sql-node }

The hopsworks and HopsFS Flyway migrations and the Hive `schematool` connect to the DDL SQL node (`mysqlddl`, `rondb.rondb.meta.ddlMySQLd`), as the Airflow migrations already do.
A migration no longer waits for application queries on the other SQL nodes that hold a related table, such as the statistics cleaner's query during migration V109.
On a table that an application query holds itself, each statement waits up to `ndb_schema_dist_lock_wait_timeout` (30 seconds) and then completes with warning 1296 (`Distribution of ALTER TABLE ... failed`).
The SQL node running that query keeps the old table definition: the query's transaction gets error 1412 (`Table definition has changed`) on its next statement on the table, and the first statement on the table after the transaction ends loads the new definition.
The migration pods wait for the rollout of the DDL SQL node before they start.
5.1.3 carries the same change, so it also applies to an upgrade to 5.1.3.

The DDL SQL node is on by default.
A cluster that disables it (`rondb.rondb.meta.ddlMySQLd.enabled: false`) points the migrations back at the application SQL nodes:

```yaml
hopsworks:
  dependencies:
    mysql:
      ddlConsulServiceName: mysql
hopsfs:
  dependencies:
    mysql:
      ddlConsulServiceName: mysql
hive:
  metastore:
    dependencies:
      mysql:
        ddlConsulServiceName: mysql
```

The Airflow `ddlConsulServiceName` cannot point at `mysql`, because its migrations need a single SQL node, so a cluster without the DDL SQL node runs with `global._hopsworks.airflow.enabled: false`.

## Changes from 5.2.3 { #upgrade-changes-from-523 }

These changes ship in 5.2.3.
They apply to an upgrade from 5.1.x to 5.2.3 or later, and from 5.2.0, 5.2.1 or 5.2.2 to a later 5.2 release.

### Envoy image of Python apps { #upgrade-python-app-envoy }

Python apps pull their Envoy sidecar from `global._hopsworks.imageRegistry`, as `<registry>/envoyproxy/envoy:<tag>` with the tag in `hopsworks.variables.python_app_envoy_image_version` (`v1.38.0`); before, the chart did not set the backend's `python_app_envoy_image`, so clusters pulled `envoyproxy/envoy:v1.38.0` from Docker Hub.
The default registry, `docker.hops.works`, has the image.
A cluster whose `global._hopsworks.imageRegistry` is its own registry mirrors `envoyproxy/envoy:v1.38.0` there, at the path `envoyproxy/envoy`, before the upgrade, or its Python apps cannot start.
The chart now writes `python_app_envoy_image` on every upgrade, replacing a value set by hand, so a cluster that pointed it at another image mirrors that image as above.

## Changes from 5.2.6 { #upgrade-changes-from-526 }

These changes ship in 5.2.6 and 5.3.0.
They apply to an upgrade from 5.1.x to 5.2.6 or later, from an earlier 5.2 release to 5.2.6 or later, and from 5.2.5 or earlier to 5.3.
5.1.4 and 5.0.16 carry [Schema migrations wait for the RonDB restart][upgrade-migrations-wait-rondb] and [RonDB disk-column volume with ArgoCD][upgrade-rondb-disk-column-volume], so those also apply to an upgrade to 5.1.4 or to 5.0.16.

### Schema migrations wait for the RonDB restart { #upgrade-migrations-wait-rondb }

The pods that run schema migrations, of the HopsFS namenode, the Hopsworks CA and the Hive metastore, wait until the upgrade has restarted RonDB before they migrate.

- **Availability.**
  The Hopsworks CA is unavailable from the moment the upgrade replaces its pod until the RonDB restart has finished, and so is the Hopsworks admin server when the release changes the Hopsworks schema.
- **Time.**
  On a cluster whose RonDB restart takes longer than an hour, raise `global._hopsworks.rondbRolloutProgressDeadlineSeconds` (3600 seconds) together with `helm upgrade --timeout`.
  Past that deadline, Helm 4 and ArgoCD report the upgrade as failed although the rollout continues.
- **ArgoCD.**
  Sync the RonDB StatefulSets in the same sync and sync wave as the Deployments, because those pods wait until the sync has updated the StatefulSets.
- **If the upgrade fails.**
  Those pods keep waiting.
  Fix the cause and run the upgrade again: they continue without being deleted.

### RonDB disk-column volume with ArgoCD { #upgrade-rondb-disk-column-volume }

A cluster that keeps RonDB's on-disk columns on a volume of their own (`rondb.rondb.resources.requests.storage.classes.diskColumns`) and is upgraded with ArgoCD states the size of that volume before the upgrade.
The chart now sizes that volume larger for a new cluster, and ArgoCD cannot read the size of an existing one, so without the value the sync fails on the `node-group` StatefulSets, whose volume claims Kubernetes does not let change.
Read the size of the existing volume claim:

```sh
kubectl get statefulset node-group-0 -n hopsworks \
  -o jsonpath='{.spec.volumeClaimTemplates[?(@.metadata.name=="rondb-ndbmtd-dc")].spec.resources.requests.storage}'
```

Set `rondb.rondb.resources.requests.storage.diskColumnVolumeGiB` to that number of GiB, and keep it set in later upgrades.
An upgrade with Helm keeps the existing size by itself.

### Istio 1.30 { #upgrade-istio-130 }

Istio moves from 1.29 to 1.30 on an upgrade to 5.2.6 or a later 5.2 release.
Istio 1.30 supports Kubernetes 1.32 to 1.36, and Istio supports the 1.30 release until about December 2026; 5.3 moves to Istio 1.31.

- **Time.**
  Each wait in the Istio install hook, the install and then istiod and each gateway rolling out, is bounded by `kserve.istio.istioctl.readinessTimeout` (15 minutes), so allow at least an hour for the hook in `helm upgrade --timeout`.
- **Model deployments.**
  The Istio ingress gateway and the cluster-local gateway restart once.
  Each rolls out its new pod before it stops the old one.
- **Your own image registry.**
  Mirror `istio/pilot` and `istio/proxyv2` at `1.30.8` before the upgrade, as [Images to mirror][private-registry-images] describes.
- **Sidecars you injected yourself.**
  The chart injects no Istio sidecar.
  A workload you gave an Istio sidecar keeps its 1.29 proxy until it restarts, so restart it after the upgrade.
- **If the hook fails.**
  Fix the cause and run `helm upgrade` again.
  The hook stops with an error, and changes nothing, when istiod or the gateways run a release other than 1.29 or 1.30.
- **Going back to an earlier 5.2 release.**
  A `helm rollback` does not run the Istio install hook, so Istio stays on 1.30.
  Do not run `helm upgrade`, or an ArgoCD sync, with a release older than 5.2.6 afterwards: its hook installs Istio 1.29 over 1.30, a downgrade Istio does not support.
  To go back entirely, restore the backup on a new cluster, as described in [New Cluster Restore][new-cluster-restore].
  An in-place restore does not apply here, since it runs `helm upgrade` with the release of the backup, whose Istio install hook installs Istio 1.29 over 1.30.

## Changes from 5.3.1 { #upgrade-changes-from-531 }

These changes ship in 5.3.1.
They apply to an upgrade from 5.2.x to 5.3.1 or later, and from 5.3.0 to a later 5.3 release.

### RonDB disk tablespace size { #upgrade-rondb-tablespace-size }

A new cluster gets 16 GiB for RonDB's disk tablespace `ts_1`, where it got 2 GiB, and a 50 GiB volume for each RonDB data node, where it got 30 GiB.
The values are `rondb.rondb.resources.requests.storage.diskColumnGiB` and `rondb.rondb.resources.requests.storage.ndbmtdGiB`.
[RonDB disk storage][rondb-disk-storage] describes what `ts_1` holds.

An existing cluster keeps its tablespace and its volumes: RonDB creates `ts_1` only at an initial start of the cluster, and an upgrade with Helm keeps the size of the existing volume claims.
Before the upgrade, set both values to the sizes the cluster was installed with, which are these unless your values set them:

```yaml
rondb:
  rondb:
    resources:
      requests:
        storage:
          diskColumnGiB: 2
          ndbmtdGiB: 30
```

- **`diskColumnGiB` keeps the RonDB configuration at the size of the existing `ts_1`.**
  An in-place restore is an initial start of the cluster and creates `ts_1` from the values: with the new default it would create a 16 GiB data file on a volume sized for 2 GiB.
  A changed size also restarts the RonDB management server, data nodes, MySQL servers and REST API servers once.
- **`ndbmtdGiB` is needed under ArgoCD**, which cannot read the existing volume claims: with the new default the sync fails, because the RonDB chart refuses to render or Kubernetes refuses the changed volume claims of the `node-group` StatefulSets.
  Read the size of the existing volume claim with:

    ```sh
    kubectl get statefulset node-group-0 -n hopsworks \
      -o jsonpath='{.spec.volumeClaimTemplates[?(@.metadata.name=="rondb-ndbmtd")].spec.resources.requests.storage}'
    ```

- **To give an existing cluster more room**, grow its data node volumes and then [grow the tablespace][rondb-disk-storage-grow].
  A cluster installed before 5.3.0 keeps its extents of 16 MiB, see [RonDB disk tablespace][upgrade-53-rondb-tablespace].

## Changes from 5.3.2 { #upgrade-changes-from-532 }

These changes ship in 5.3.2.
They apply to an upgrade to 5.3.2 or later from 5.2.x, 5.3.0 or 5.3.1.
The two semantic layer sections apply from 5.3.0 or 5.3.1, whose semantic layer runs MetricFlow v1.
[Project Observers][upgrade-project-observers] also applies to an upgrade to 5.0.17, 5.1.4 or 5.2.10, or a later release of the same line.

### Semantic layer on MetricFlow v2 { #upgrade-semantic-layer-v2 }

5.3.2 moves the semantic layer from MetricFlow v1 to MetricFlow v2: definitions become `knowledge:` YAML of datasets, calculations, relationships and constellations, and queries become MetricFlow SQL, see [Write definitions][semantic-define-metrics] and [Query the semantic layer][semantic-query-metrics].
The upgrade does not convert v1 definitions, and 5.3.2 does not read them.

- **Memory.** The gateway container's memory limit is 5632 MiB per replica, up from 4 GiB, since it also runs the compiler processes, and its request 3200 MiB: check the node size, quotas and LimitRanges.
  `helm upgrade` stops at render, with an error that names the values, when the heap, the Arrow buffers, the compiler processes and the JVM's own memory exceed the memory limit, or the heap cannot hold the caches and a JSON answer per query slot, counted at 4 times `maxJsonBytes`, see [Memory][semantic-admin-memory].
  The 5.3 values `resources` of 4 GiB, `jvmOptions: -XX:MaxRAMPercentage=50` and `maxJsonBytes: 67108864` fail it: before the upgrade, remove them from your values, or set a memory limit of at least 4608 MiB, a `-XX:MaxRAMPercentage` of at most 36, and `maxJsonBytes: 16777216`, the new default.
  `--reuse-values` keeps those 5.3 values and leaves out the new `compiler` values, which also stops it at render, so upgrade with `--reset-then-reuse-values` instead.
- **Limits.** `helm upgrade` also stops at render, naming the values, when `rondb.rondb.rondbConfig.MaxDMLOperationsPerTransaction` is below 30002, which the new cluster variable `max_metrics_per_build` needs at its default, see [Metrics per build][semantic-admin-max-metrics], or when `semantic-gateway.queryTimeoutSeconds` is above 400 or `httpResponseTimeoutSeconds` above 1100, which the new `semantic_layer_history_grace_seconds` does not cover at its default, see [Cluster variables][semantic-admin-variables].
- **Ingresses.** With the dbt-compatible layout on, set `hopsworks.semanticLayer.dbtCompatibleLayout.enabled` to `false` before the upgrade, or `helm upgrade` stops with an error that names it.
  The upgrade deletes the Ingress `hopsworks-semantic-layer-graphql` and, with the layout on before, `hopsworks-semantic-layer-dbt-flight` and `hopsworks-semantic-layer-dbt-graphql`.
  Under ArgoCD without automatic pruning, prune them in the sync, or delete them with `kubectl -n hopsworks delete ingress <name>`.
  The layout's DNS record and TLS Secret can then be removed.
  Arrow Flight SQL through nginx on port 443 goes with them: clients outside the cluster need the [Flight SQL load balancer][semantic-connect-admin-lb], `semantic-gateway.externalLoadBalancer`.
- **Removed, with no replacement:** the REST paths under `/semantic-layer/v1/`, which answer 404; GraphQL; dbt's JDBC dialect, `{{ semantic_layer.query(...) }}`; the `metrics` table of Arrow Flight SQL; queries answered from an export's feature group.
  dbt Semantic Layer clients, such as `dbt-sl-sdk` and dbt's Tableau and Power BI connectors, no longer connect: use an [Arrow Flight SQL client][semantic-connect-clients].
- **Kept:** semantic projects, with their settings, owners and tags, their builds, the feature groups exports wrote, and the query history, whose v1 records keep their requests as they were.
- **Clients.** Use the Hopsworks Python library 5.3.2 or later, with its MetricFlow SQL methods, such as `SemanticProject.query(sql)` and `catalog()`, in clients and in each project's `python-feature-pipeline` environment, which runs the export jobs; the v1 methods, such as `dimensions()` and `query(metrics=..., group_by=...)`, are removed.
  The Superset image moves to 6.1.0.4, whose driver reads the v2 tables.

### Semantic projects after the upgrade { #upgrade-semantic-projects-v2 }

- **Rewrite each semantic project's definitions in v2, and compile it.**
  Until it compiles, a semantic project whose current build is v1 answers every query with 409 and a message to compile the semantic project again, and a compile of v1 files is `INVALID` with an `UNSUPPORTED_FORMAT` issue.
  [MetricFlow's v1 to v2 guide](https://github.com/dbt-labs/metricflow/blob/v2/docs/from_v1.md) maps the concepts: a semantic model becomes a dataset, a metric a calculation, `metric_time` a time column with `DATE_TRUNC`, and a saved query a [`.sql` file][semantic-saved-queries-define].
- **Exports** move into the saved query's header, with `primary_key` and `event_time` named, see [Define an export][semantic-exports-define].
  A v1 export's job stops once a build without it is served, and its feature group stays.
  A v2 export with the `feature_group` and `version` of a v1 export of the same semantic project goes on writing that feature group, which refuses other columns: give it a `version` of its own, or delete the v1 export's feature group first.
- **Superset.** Datasets, charts and dashboards on the v1 tables stop working: delete them, and create the dashboards again, see [Dashboards in Superset][semantic-superset-dashboards].
  A new dashboard of a table that still has a v1 dataset, such as a saved query's, is refused with `SEMANTIC_LAYER_DATASET_CONFLICT` until that dataset is deleted.
- **Ontology systems** need the ontology app of 5.3.2, semantic access for their app and their old definitions removed, see [Upgrade an ontology system][upgrade-an-ontology-system].
- **Rollback.** Keep the v1 definition files, in a git branch or a folder of their own, until the cluster stays on 5.3.2.
  5.3.1 does not read the builds 5.3.2 makes: after a rollback to 5.3.1, point each semantic project at its v1 files and compile it again.

### Project Observers { #upgrade-project-observers }

This section applies to a cluster whose projects have [Observers][observer-role], whatever the value of `enable_project_observer_role`.
The variable controls only whether the role can be given: Observers added while it was `true` stay Observers after it is set to `false`.

From 5.3.2, and from 5.0.17, 5.1.4 and 5.2.10 in the earlier releases, Observers can download their project certificates and read the project's feature data from their own machine, offline and online.
Members who are Observers already get the same access with the upgrade.
Before upgrading, check the Observers in each project's members list, and remove those who should not read its feature data.

After the upgrade, Hopsworks gives existing Observers access to the online database project by project, in a background task that runs every 15 minutes, so on a cluster with many projects some wait longer.
To give it to one project's Observers at once, call the REST API with an administrator's API key that has the `ADMIN` scope:

```bash
curl -X POST "https://<hopsworks>/hopsworks-api/api/admin/projects/<project id>/fix-permission" \
  -H "Authorization: ApiKey $HOPSWORKS_API_KEY"
```

It answers HTTP 204 when every member of the project has the access their role gives.

The same task ends the online database access of a Python app that an Observer was the last to start.
Have a Data owner or a Data scientist start the app again, which gives it access.

### Superset content of Observers { #upgrade-observer-superset-content }

This section applies to a cluster with Superset whose projects have [Observers][observer-role].

After the upgrade, Hopsworks deletes the Superset connections of members who are Observers, with the datasets, charts, alerts and reports built on them, as changing a member to Observer does, see [What happens to a member's Superset content][member-superset-content].
On 5.3.0 or 5.3.1, check before upgrading what each Observer would lose, with a Data owner's API key that has the `SUPERSET` scope:

```bash
curl "https://<hopsworks>/hopsworks-api/api/project/<project id>/superset/members/<email>/connection-impact?change=REMOVE" \
  -H "Authorization: ApiKey $HOPSWORKS_API_KEY"
```

It answers the number of connections, and of the datasets, charts, alerts and reports on them, and of the dashboards that lose charts.
5.2 has no such check.
Before upgrading, export from Superset what an Observer built that should be kept.

### Custom project roles { #upgrade-532-custom-roles }

This section applies to a cluster with [custom project roles][custom-project-roles].

Some actions move to another permission, so a custom role created before the upgrade can do things it could not before:

| Action | Before | From 5.3.2 |
| --- | --- | --- |
| Switching a deployment's tracing on or off | _Model deployments: Create & edit_ | The base role: no custom role can remove it |
| Issuing the key another agent sends notifications to a deployment with | _Model deployments: Create & edit_ | _Model inference: Send predictions_, which follows the base role |
| Creating or customizing a deployment's chat app | _Model deployments: Create & edit_ | _Jobs: Create & edit_ |
| Deleting a Gmail, Outlook or Confluence sync job | _Jobs: Delete_ | _Jobs: Create & edit_ |
| Setting the compatibility level of the project's Kafka schemas | _Kafka: Manage schemas_ | _Project settings: Change_ |

After the upgrade, review the permissions of each custom role, see [Change or delete a custom role][change-a-custom-project-role].
