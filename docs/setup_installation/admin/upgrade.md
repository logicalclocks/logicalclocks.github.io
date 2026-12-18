---
description: What to do before and during each upgrade of a self-managed Hopsworks cluster installed with the Helm chart, one minor release at a time from 5.0
---

# Upgrading Hopsworks { #upgrading-hopsworks }

## Introduction

Upgrade a self-managed Hopsworks cluster one minor release at a time, in order.
Skipping a minor release is not supported, and for OpenSearch it fails at startup.
This page covers upgrades from 5.0.x and later.
The commands assume Hopsworks is installed in the `hopsworks` namespace.

| Upgrade | OpenSearch | What needs action |
| ------- | ---------- | ----------------- |
| [5.0.x to 5.1.x][upgrade-50-to-51] | 1.3.x to 2.19.x | Kubernetes 1.34 or later before the upgrade, a first Helm 4 upgrade, and from 5.0.13 or earlier to 5.1.2 or later [the Trino query history][upgrade-trino-query-history]. |
| [5.1.x to 5.2.x][upgrade-51-to-52] | 2.19.x to 3.8.0: upgrade to 5.2.1 or later | The index pass, Kafka moves to KRaft, KEDA, Kubernetes 1.37 only afterwards, Trino, from 5.2.2 [OnlineFS and the schema migrations][upgrade-changes-from-522], from 5.2.3 with your own image registry [the Envoy image of Python apps][upgrade-changes-from-523], from 5.2.4 [Strimzi 1.3][upgrade-strimzi-13], from 5.2.6 [Istio 1.30][upgrade-istio-130], and from 5.2.10 [what Observers can read][upgrade-changes-from-5210]. |
| 5.2.x to a later 5.2.x | stays on 3.8.0 | From 5.2.0, [the subset shares in Trino][upgrade-trino-subset-shares] and the OpenSearch [security configuration][opensearch-security-configuration] of 5.2.1, from 5.2.0 or 5.2.1 [OnlineFS and the schema migrations][upgrade-changes-from-522], from 5.2.0, 5.2.1 or 5.2.2 with your own image registry [the Envoy image of Python apps][upgrade-changes-from-523], to 5.2.4 or later [Strimzi 1.3][upgrade-strimzi-13] with central before its satellites, and to 5.2.10 or later with Observers in projects, [what they can read][upgrade-changes-from-5210]. |

## Before every upgrade { #upgrade-before-every-upgrade }

1. Take a backup and check that it completed, as described in [Disaster Recovery][disaster-recovery].
2. Pass `helm upgrade --timeout` long enough for the hooks of that upgrade.
   The upgrade from 5.1.x to 5.2.x has two that can run for hours: the [OpenSearch index pass][opensearch-set-the-timeout] and the [Kafka migration][kafka4-kraft-upgrade].
3. If you run satellite clusters, read the order in which they upgrade relative to the central cluster, for [OpenSearch][opensearch-satellite-clusters], for [Kafka][kafka4-before-you-start] from 5.1.x to 5.2.x, and for [Strimzi 1.3][upgrade-strimzi-13] from an earlier 5.2.x to 5.2.4 or later.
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

## 5.1.x to 5.2.x { #upgrade-51-to-52 }

### OpenSearch 3.8.0 { #upgrade-opensearch-38 }

Upgrade a 5.1.x cluster to 5.2.1 or later.
OpenSearch 3.8.0 refuses to start on an index created before OpenSearch 2.0, so a `pre-upgrade` hook copies those indices on the running 2.19 cluster first.
Follow [Upgrading OpenSearch][upgrading-opensearch]: it covers what keeps working during the pass, the timeout, the report, vector ingestion and the steps.

### Kafka 4 and KRaft { #upgrade-kafka-kraft }

The upgrade migrates every Kafka from ZooKeeper to KRaft and moves Strimzi from 0.45 to 1.2, or to 1.3 on an upgrade to 5.2.4 or later.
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
If the block is missing, the [CoreDNS configuration hook][upgrade-coredns-hook] of 5.2.5 and later puts it back by itself.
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

## Changes from 5.2.2 { #upgrade-changes-from-522 }

These changes ship in 5.2.2.
They apply to an upgrade from 5.1.x to 5.2.2 or later, and from 5.2.0 or 5.2.1 to a later 5.2 release.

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

### Agent deployments reserve 2 GiB for their OTLP sidecar { #upgrade-agent-otlp-sidecar }

An agent deployment with tracing enabled runs a `hops-otlp` sidecar next to the agent.
`hopsworks.variables.agent_deployment_otel_memory_mb` is both the memory request and the memory limit of that container, so the value is reserved on the node, not only allowed.
From 5.2.2 the default is 2048, up from 1024, because at 1 GiB the sidecar was OOM-killed under ordinary traffic.

- **Check capacity before you redeploy.**
  A cluster that runs N traced agent deployments reserves 2 GiB x N for their sidecars, where it reserved 1 GiB x N.
  On nodes sized for the old default, an agent pod recreated after the upgrade can stay `Pending` for lack of memory.
  Count the traced agent deployments against the free memory of the nodes that schedule them before you redeploy them.
- **Running pods keep the old reservation until they are recreated.**
  The upgrade does not restart agent deployments, so nothing changes for a running one until it is stopped and started, saved, or rescheduled.
  The increase arrives one deployment at a time, which is also why a shortage shows up later than the upgrade.
- **Keeping 1024 keeps the OOM.**
  `hopsworks.variables.agent_deployment_otel_memory_mb: "1024"` pins the old value on a cluster that cannot spare the memory, at the cost the increase removes.
  The buffering fixes in the 5.2.2 sidecar image make an OOM much less likely than before, because what the sidecar holds no longer grows with how far the feature store write falls behind, but it remains the trade.
- **What an OOM looks like.**
  `hops-otlp` is an ordinary second container without probes, so the OOM kill restarts that container alone: the agent container's `restartCount` stays 0, and only the sidecar's `lastState` shows `OOMKilled`.
  While the sidecar restarts, the pod reports `Ready=False` and leaves the endpoints of its service, so the agent, healthy and still running, receives no requests.
  Looking for agent restarts finds none.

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

## Changes from 5.2.3 { #upgrade-changes-from-523 }

These changes ship in 5.2.3.
They apply to an upgrade from 5.1.x to 5.2.3 or later, and from 5.2.0, 5.2.1 or 5.2.2 to a later 5.2 release.

### Envoy image of Python apps { #upgrade-python-app-envoy }

Python apps pull their Envoy sidecar from `global._hopsworks.imageRegistry`, as `<registry>/envoyproxy/envoy:<tag>` with the tag in `hopsworks.variables.python_app_envoy_image_version` (`v1.38.0`); before, the chart did not set the backend's `python_app_envoy_image`, so clusters pulled `envoyproxy/envoy:v1.38.0` from Docker Hub.
The default registry, `docker.hops.works`, has the image.
A cluster whose `global._hopsworks.imageRegistry` is its own registry mirrors `envoyproxy/envoy:v1.38.0` there, at the path `envoyproxy/envoy`, before the upgrade, or its Python apps cannot start.
The chart now writes `python_app_envoy_image` on every upgrade, replacing a value set by hand, so a cluster that pointed it at another image mirrors that image as above.

## Changes from 5.2.4 { #upgrade-changes-from-524 }

These changes ship in 5.2.4.
They apply to an upgrade from 5.1.x to 5.2.4 or later, and from 5.2.0, 5.2.1, 5.2.2 or 5.2.3 to a later 5.2 release.

### Strimzi 1.3 { #upgrade-strimzi-13 }

From 5.2.4, the chart deploys Strimzi 1.3.1 in place of 1.2.0, and Kafka stays on 4.3.1.
An upgrade from 5.2.0, 5.2.1, 5.2.2 or 5.2.3 crosses all of the following.
An upgrade from 5.1.x goes from Strimzi 0.45 straight to 1.3, satellites before central, as described in [Kafka 4 and KRaft][upgrade-kafka-kraft], and crosses only the last four points.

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
  A single-broker cluster is unavailable while its broker is replaced, a single-controller cluster has no KRaft quorum while its controller is replaced, and OnlineFS catches up afterwards.
- **A `Recreate` operator strategy also needs `rollingUpdate: null`.**
  The chart now sets `rollingUpdate` on the operator Deployment, so if your values set `kafka.strimzi-kafka-operator.deploymentStrategy.type: Recreate`, also set `rollingUpdate: null` there, or the merged strategy is rejected.
- **Three new tags to mirror on an airgapped cluster**: `strimzi/operator`, `strimzi/kafka` and `strimzi/crds`, which the [image list][private-registry-images] includes.
- **The operator deletes pods with background propagation during a rolling update.**
  Strimzi 1.3 turns its `UseBackgroundPodDeletion` feature gate on by default, so that CNI plugins which remove a pod's network endpoints when its object is deleted, such as Cilium, no longer cut a broker off before it has shut down.
  To keep the earlier foreground deletion, set `kafka.strimzi-kafka-operator.featureGates: "-UseBackgroundPodDeletion"`.
- **Under ArgoCD, the `ignoreDifferences` entry for the Kafka CRD is no longer needed.**
  Strimzi 1.3.1's Kafka CRD no longer has the empty map that the entry in [Under ArgoCD][kafka4-argocd] ignores, and the entry matches nothing on it, so it can stay.

## Changes from 5.2.5 { #upgrade-changes-from-525 }

These changes ship in 5.2.5.
They apply to an upgrade from 5.1.x to 5.2.5 or later, and from 5.2.0, 5.2.1, 5.2.2, 5.2.3 or 5.2.4 to a later 5.2 release.

### CoreDNS configuration hook { #upgrade-coredns-hook }

From 5.2.5, an upgrade configures the cluster DNS for the Consul domain before its other hooks run.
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

### Kafka node pool settings apply on every upgrade { #upgrade-kafka-node-pools }

From 5.2.5, a Helm upgrade applies the Kafka node pool settings in your values again.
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

## Changes from 5.2.6 { #upgrade-changes-from-526 }

These changes ship in 5.2.6.
They apply to an upgrade from 5.1.x to 5.2.6 or later, and from 5.2.0, 5.2.1, 5.2.2, 5.2.3, 5.2.4 or 5.2.5 to a later 5.2 release.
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
  To go back entirely, restore from the backup, as described in [Disaster Recovery][disaster-recovery].

## Changes from 5.2.7 { #upgrade-changes-from-527 }

These changes ship in 5.2.7.
They apply to an upgrade from 5.1.x to 5.2.7 or later, and from 5.2.0, 5.2.1, 5.2.2, 5.2.3, 5.2.4, 5.2.5 or 5.2.6 to a later 5.2 release.

### vLLM image versions { #upgrade-vllm-image-versions }

Because of a security fix, new vLLM deployments default to `vllm/vllm-openai:v0.34.0`, which is the only vLLM image version the chart advertises.
Existing vLLM deployments keep the image version they were created with through the upgrade and later restarts.
Move each of them to v0.34.0 by editing the deployment and selecting v0.34.0 as its image version.
Check its vLLM configuration file first against the [vLLM v0.34.0 upgrade notes](https://github.com/vllm-project/vllm/releases/tag/v0.34.0): v0.34.0 no longer starts with `VLLM_USE_V2_MODEL_RUNNER=0`, and an unset `gpu_memory_utilization` now defaults to `1.0`.
A cluster that pulls from a mirror needs `vllm/vllm-openai:v0.34.0` mirrored before the upgrade, and keeps the versions its existing deployments use, see [Images to mirror][private-registry-images].

Because of a security fix, new vLLM-Omni deployments default to `vllm/vllm-omni:v0.34.0`, which is the only vLLM-Omni image version the chart advertises.
Existing vLLM-Omni deployments keep the image version they were created with through the upgrade and later restarts.
Deployments created before the 5.0 upgrade store no image version and run the chart's default, so this upgrade moves them to v0.34.0.
Before upgrading, list them, and either check each one's vLLM configuration file against v0.34.0 as described below, or edit it to select `v0.32.0` as its image version, which keeps it on the image of earlier 5.2 releases, without the fix.
The command runs SQL as the RonDB `root` user on the chart's `mysqlds-0` pod; with an external RonDB, run the query on one of its SQL nodes instead:

```sh
NAMESPACE=hopsworks
ROOT_PW=$(kubectl get secret mysql-users-secrets -n "$NAMESPACE" -o jsonpath='{.data.root}' | base64 -d)
kubectl exec mysqlds-0 -n "$NAMESPACE" -c mysqld -- env MYSQL_PWD="$ROOT_PW" mysql -uroot -e \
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
A cluster that pulls from a mirror needs `vllm/vllm-omni:v0.34.0` mirrored before the upgrade, and keeps the versions its existing Omni deployments use, see [Images to mirror][private-registry-images].

## Changes from 5.2.10 { #upgrade-changes-from-5210 }

These changes ship in 5.2.10.
They apply to an upgrade from 5.1.x to 5.2.10 or later, and from an earlier 5.2 release to 5.2.10 or later.

### Project Observers { #upgrade-project-observers }

This section applies to a cluster whose projects have [Observers][observer-role], whatever the value of `enable_project_observer_role`.
The variable controls only whether the role can be given: Observers added while it was `true` stay Observers after it is set to `false`.

From 5.2.10, Observers can download their project certificates and read the project's feature data from their own machine, offline and online.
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
