---
description: Inspect Hopsworks services, Kubernetes workloads, RonDB memory and disk, HopsFS, alerts, and resource recommendations from Cluster Settings.
---

# Cluster overview { #hopsworks-cluster-overview }

Sign in as a Hopsworks administrator, open your user menu, and select **Cluster Settings** > **Overview**.
The overview shows platform service health and items that need attention.
Use the overview tiles or its sidebar pages to investigate the affected service or resource.
When projects use [satellites][satellite-projects-admin], the tiles of the installation are grouped under **Central**, and the **Satellites** tiles show the state of each satellite and open its namespace.
A satellite is **Ready** when every service is ready, **Degraded** when some service is not, **Down** when no service is ready, **Stopped** when every service is scaled to 0, and **Not available** when Hopsworks cannot read its namespace.
The tile names each service that is not ready, as the Satellites page reads it.
A satellite does not change the overview's status, but it adds items to the attention list:

- A satellite that is Down or Stopped is critical; one that is Degraded or Not available is a warning.
- A project's `kafka_connector` certificate that has expired is critical, since the project's inserts no longer reach the satellite.
- A certificate that expires within 30 days, or that the satellite has replaced, is a warning; see [`kafka_connector`][satellite-projects-kafka].
- A project on a satellite without `kafka_connector` is critical, since its inserts go to Central's Kafka and never reach the satellite.
- Projects whose `onlinefs_connector` names no satellite namespace are one warning that lists them: their satellite was removed, its namespace lost its label, or Hopsworks could not read the labels.

These items open the Satellites page.
Hopsworks reads the satellites at most once every 10 seconds, however many administrators have the overview open.

While a Helm release in the Hopsworks namespace has been pending for less than 30 minutes and a workload is rolling out a change, the overview shows **Upgrade in progress**.
It then leaves the rolling workloads, their pods, the services they back, and the events out of the status and the attention list.
The status follows Helm within about a minute, and only for installs that Helm manages with `--wait`, since Helm marks a release deployed before its pods restart without it.
A node that is not ready lowers the overall status to **Degraded** at most, since the services show what it took down.

Snapshot times show when Hopsworks obtained the data.
If a refresh fails and an older snapshot is available, the page identifies it as stale.
Check the snapshot time and any unavailable-data notices before acting on a reading.

## Inspect Kubernetes resources { #cluster-overview-kubernetes }

- Open **Workloads** to check replica readiness, failed runs, events, and the pods controlled by a workload.
- Open **Pods** and select a pod to inspect its container states, restart counts, resource requests and limits, and recent events.
  On a platform pod, open **Logs** and choose a container to read or download its logs if the Hopsworks service account has access.
- Open **Events** to inspect Kubernetes events, including warnings about scheduling, pulls, and mounts.
- Open **Nodes** to check node conditions and capacity when Hopsworks has permission to list nodes.
  Resource usage also depends on metrics availability.
  If the node reports allocatable ephemeral storage, check how much of it pods request.
  Each node shows how full the filesystem that holds `/var/lib/kubelet` is, and the overview warns below 20% free, ahead of the kubelet's default thresholds for removing unused images (15% free) and evicting pods.
  For each node, Hopsworks reads the first of `/var/lib/kubelet`, `/var/lib`, `/var`, and `/` that node-exporter reports.
  If the kubelet's data is on another mount, list the mountpoints to read, in order, in `hopsworks.adminCluster.kubeletMountpoints` in the Hopsworks Helm values, for example `/data/kubelet,/`.
  When Hopsworks is pinned to some nodes of a shared cluster, the page lists only the nodes Hopsworks services can run on: nodes with the labels in `global._hopsworks.nodeSelector` and in the platform namespace's `openshift.io/node-selector` or `scheduler.alpha.kubernetes.io/node-selector` annotation, whose `NoSchedule` and `NoExecute` taints are tolerated by `global._hopsworks.tolerations` or the namespace's `scheduler.alpha.kubernetes.io/defaultTolerations` annotation.
  The taints Kubernetes sets for a node's state, such as not ready or cordoned, do not move a node out, so a Hopsworks node that fails stays on the overview.
  Turn on **Show all nodes** to list the others, each marked **Outside Hopsworks** with the label or taint that keeps Hopsworks off it.
  Only Hopsworks nodes count in the overview's node status and attention items and in the capacity the recommendations use, and a firing alert for another node stays in the alert list.
  A subchart's own `nodeSelector` or `tolerations` and OpenShift's cluster-wide default node selector are not taken into account.
- Open **Storage** to see persistent volume claims and their measured usage where available.
- Open **Registry** to see tags, sizes, referenced images, and possible cleanup candidates for the built-in registry.
  Identifying a candidate leaves the image in the registry.

When Kubernetes does not answer in time, **Workloads**, **Pods**, **Events**, **Storage**, and **Nodes** show the last list Hopsworks read, with the time it was read and a notice that Kubernetes is not responding.

The namespace selector lists the platform namespace, the namespaces set in `hopsworks.adminCluster.namespaces` in the Hopsworks Helm values, the [satellite][satellite-projects-admin] namespaces that projects use, and the project namespaces.
Select a project namespace in **Workloads**, **Pods**, **Events**, or **Storage** to inspect that project's Kubernetes objects.
Pod logs and resource recommendations are available for platform and satellite namespaces.
The overview's status, counts and alerts cover the platform namespaces only.
A log bundle collects the platform namespaces or the namespace of one satellite, as described in [Collect a support archive][hopsworks-collect-logs].

For a custom Kubernetes role, check the [cluster overview upgrade permissions][upgrade-cluster-overview-access].
For indexed logs across services and time ranges, see [Services Logs][services-logs].

## Review alerts and changes { #cluster-overview-alerts }

Open **Alerts** for currently firing alerts and automated checks for known operational issues.
Check the time and coverage of the data behind each result.
An alert without a `namespace` label is marked, because on a cluster where several installs share Prometheus it may come from another install.
The alert delivery check reads Alertmanager's notification counters per receiver, which the Hopsworks chart turns on with Alertmanager's `receiver-name-in-metrics` feature.
Without it, Alertmanager counts per integration only, and the check sees a receiver's failures only when every receiver of that integration fails.

Open **Changes** to correlate Kubernetes changes and Helm releases with the time an issue began.
Open **Certificates** to inspect expiry for certificates issued by the Hopsworks certificate operator.
An expired certificate lowers the overall status to **Degraded** at most, because the register does not record whether a service still uses the certificate.

## Interpret RonDB memory and disk { #cluster-overview-rondb }

Open **RonDB** to compare data-node status and DataMemory usage, to check the space left in its tablespaces, and to search table allocations by database and table name.
The overview tile reports the highest DataMemory utilization among data nodes with readings.
The RonDB page reports node status, DataMemory, disk data, and table allocation independently, so available readings remain visible if one source is unavailable.

- **DataMemory used** and **DataMemory total** describe the shared DataMemory pool on each node.
  Check individual nodes and whether all data nodes have a reading when assessing how much the cluster can grow.
- **Disk data** shows each tablespace with its used, free and total space and a row per data file, and the undo log space each data node uses.
  [RonDB disk storage][rondb-disk-storage] describes how to grow the tablespace `ts_1`.
- **Memory** and **Disk** under **Table allocation** describe the space allocated to a table, with the unused space within it underneath.
  Select either header to order the tables by that allocation, largest first.
  Use per-node DataMemory for cluster capacity planning, since tables share that pool and can request further allocations.
  Table allocation alone cannot establish a row growth limit.

The table listing is capped at the 10,000 tables with the largest memory allocations.
When the page reports an incomplete listing, search and counts cover only the retained tables.

## Check HopsFS { #cluster-overview-hopsfs }

Open **HopsFS** to check whether HopsFS is in safe mode, how full the DataNode disks are, the state of each DataNode, and missing or corrupt blocks.
When HopsFS keeps its blocks in an object store, **Storage** names the store and the bucket.
On MinIO it also shows the bucket's size and MinIO's free space; for a cloud bucket, check its size in the provider's console.
The DataNode disk figures are the DataNodes' local disks, split into HopsFS data, other data, and free space, because those disks also hold container images and other volumes.
With an object store, they do not count the bucket.
For a HopsFS outside Kubernetes the page names no object store, because the Helm chart does not configure that HopsFS's storage.
The page warns when less than 20% of the DataNode disks is free.
While HopsFS is in safe mode, writes fail, and the HopsFS service on the overview shows as degraded.
The page also lists the projects, up to 1,000 with the largest first, with the space and items (files and directories) each project's directory and offline feature store use against their quotas.
The offline feature store is a Hive database outside the project directory, with a quota of its own.
HopsFS records usage only for a directory with a quota, so a directory without one shows **No quota set**; select **Size** in its cell to measure it.

To size another directory, enter its absolute path under **Path lookup**.
The lookup reads metadata only.
A directory with a quota is answered from its quota counters, which HopsFS updates asynchronously, so writes of the last few seconds can be missing.
Other directories are measured by walking their tree, which the page refuses for a directory above the project directories and feature stores, such as `/`, `/Projects`, or `/apps/hive/warehouse`.
On a very large directory tree the page stops waiting after 30 seconds while HopsFS finishes the measurement, and each Hopsworks server runs at most two lookups at a time.

## Review resource recommendations { #cluster-overview-recommendations }

Open **Recommendations** and select a workload to review CPU, memory, and replica advice.
Check the observation window, its sample coverage, and whether the pod template changed during that window.
Use a window that covers your busiest periods and the current workload configuration.
Savings come from requests: the advice never lowers a limit and never adds one to a container that has none.
Trino is the exception: its sizing rules set the memory request equal to the limit and the CPU request to half the CPU limit, so for a Trino that can save, the values file lowers its limits too.
It raises a limit when the advised request exceeds it, or when the container is often CPU throttled or was killed for running out of memory.
When the advice changes a container's CPU request, the replica advice is sized for the advised request, so apply both together.

1. After changing the namespace or a filter, wait for the table to finish refreshing.
   Select the workloads you intend to change and choose **Values file**.
2. Review the proposed values, the included workloads, and any fields that were skipped or require a manual change.
   The file writes only values that change; containers already at the advice are listed as unchanged.
3. Check the namespace and chart version in the suggested Helm command and review the file against your release values.
4. Check requests, namespace quotas, and capacity during the rollout.
   Stage changes that compete for headroom, especially workloads with local volumes that need to stay on a specific node.
5. Apply the reviewed values through your normal [Hopsworks upgrade procedure][upgrade-before-every-upgrade], and check workload readiness before applying the next group.

With `auto_jvm: false`, the heap of the Hopsworks admin and instance servers is a percentage of their container memory limit, set by `hopsworks.resources.admin.jvm.maxRamPercentage` and `hopsworks.resources.worker.jvm.maxRamPercentage`.
An `-Xmx` in the servers' Java options still fixes the heap, and the advice then treats it as a fixed size.
For these servers the values file sets the container memory and that percentage together, so both the heap and the memory outside it fit the new limit.
A server without a memory limit is left out of the file, because a first limit would change what its heap is sized from.

The recommendations and capacity checks use observed metrics and the available cluster data.
The placement check estimates whether the requested resources fit and cannot predict the order in which Kubernetes schedules replacement pods.
Downloading the file leaves the cluster unchanged.

For a support archive or an interactive shell, see [Cluster diagnostics][hopsworks-cluster-diagnostics].
