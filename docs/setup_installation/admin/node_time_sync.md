---
description: How Hopsworks turns on network time synchronisation on Kubernetes nodes that lack it, how to set internal NTP servers or turn it off, and the alerts that watch the node clocks
---

# Node Clock Synchronisation { #node-time-sync }

## Introduction

Pods read the clock of their node, and Hopsworks compares timestamps taken on different nodes: the TTL of online feature groups (OnlineFS drops a row whose TTL has passed by its own node's clock, and each RonDB data node purges expired rows by its own clock), token and certificate expiry, Kafka retention and job schedules.
A node whose clock drifts expires online rows early or late by the drift.

The `node-time-sync` DaemonSet of the `docker-registry` subchart runs on every Linux node.
It turns on network time synchronisation on nodes that have none, and it reports each node's clock to Prometheus, which alerts on a node that is off.
Its values are listed in [Docker registry values][helm-values-docker-registry].

## What it changes on a node { #node-time-sync-remediation }

With `docker-registry.nodeTimeSync.enabled: true`, the default, an init container reads the node's time service with `timedatectl` each time the pod starts:

- A node whose clock is synchronised is left alone, whatever keeps it so: an NTP service, PTP or the hypervisor.
  This covers the nodes of the cloud providers and of most Linux distributions.
- A running chrony, ntpd or PTP daemon that has not synchronised the clock is left alone, and the alerts report the node.
- A running systemd-timesyncd that has not synchronised the clock gets the servers in `docker-registry.nodeTimeSync.servers`, when they are set, and a restart.
- On a node where no time service runs, it turns one on and checks that it runs: systemd-timesyncd with those servers when they are set, and otherwise the service that `timedatectl set-ntp true` picks.
- A node whose services cannot be read is left alone and reported as failed.
- A node without `timedatectl`, such as Talos or Bottlerocket, or without any time service installed, is left alone.

The init container runs privileged, as root, in a pod with `hostPID`, at the `system-node-critical` priority.
The pods tolerate every taint, so they run on control-plane nodes too.
`docker-registry.nodeTimeSync.nodeSelector` and `docker-registry.nodeTimeSync.affinity` narrow the nodes; a node left out has no clock measurement, so `NodeClockMeasurementMissing` fires for it.
Where Kyverno enforces its policies, the chart adds a policy exception for these pods, `hw-kyverno.policyExceptions.nodeTimeSync`.
A hook Job deletes the exception after an upgrade that turns remediation or the exception off, and on uninstall.

### Internal NTP servers { #node-time-sync-servers }

Nodes that cannot reach the NTP servers their distribution configures need servers inside the network:

```yaml
docker-registry:
  nodeTimeSync:
    servers:
      - ntp1.example.com
      - 10.0.0.10
```

Each entry is a host name or an IPv4 or IPv6 address.
The servers are written to `/etc/systemd/timesyncd.conf.d/hopsworks.conf`, and only on nodes whose clock is not synchronised and that use systemd-timesyncd.
A node whose clock is synchronised is never changed, so it keeps its current time source.

!!! warning "chrony and ntpd do not read `servers`"
    A node that runs chrony or ntpd keeps its own configuration.
    A node without systemd-timesyncd, where chrony or ntpd is installed but stopped, is left as it is, and `NodeTimeSyncFailed` fires for it.
    Configure the internal servers in chrony or ntpd on the host instead, and check the source the node uses before relying on its clock:

    ```bash
    chronyc sources -v                # chrony
    ntpq -p                           # ntpd
    timedatectl timesync-status       # systemd-timesyncd
    ```

The file, and a time service the DaemonSet turned on, stay on a node when remediation is turned off or Hopsworks is uninstalled.

### When a change fails { #node-time-sync-failure }

A change that fails, a node whose services cannot be read, or a node command that takes over 20 seconds raises the `NodeTimeSyncFailed` alert for the node after 5 minutes, and the log of the pod's `sync` container says why.
The pod stays ready, so it holds up neither `helm upgrade --wait` nor Argo CD.
The alert needs [monitoring][node-clock-monitoring], which is on by default.
With monitoring off nothing reports a failed change, so check the logs after an install or upgrade:

```bash
kubectl logs -n <namespace> -l app.kubernetes.io/name=node-time-sync -c sync --prefix --tail=-1
```

Fix the node's time service and delete the pod, which runs the check again, or turn remediation off as described below.

## Turning remediation off { #node-time-sync-off }

```yaml
docker-registry:
  nodeTimeSync:
    enabled: false
```

The pods then run unprivileged, without `hostPID`, the init container or a priority class, and only report the node clocks.
Remediation is also off, whatever `enabled` says, where it cannot or need not run:

| Platform | Why |
| -------- | --- |
| OpenShift | `restricted-v2` refuses the privileged init container and `hostPID`, and the Machine Config Operator manages chronyd on the nodes. |
| GCP (`global._hopsworks.cloudProvider: GCP`) | The nodes keep time with the metadata server. |

The overlay `values.airgap.yaml` turns it off too, since the nodes cannot reach a public NTP server.
With an NTP server inside the network, turn remediation on and list that server in `servers`.
Turning remediation off does not undo what it changed on a node earlier.

## Monitoring { #node-clock-monitoring }

On every Linux node, with or without remediation, a `node-clock` container runs node_exporter with only its time and timex collectors.
Prometheus scrapes it with the `node-clock` job, and the `Node-Clock` rule group raises these system alerts, which reach the receivers configured in [Alerts][configure-alerts]:

| Alert | Fires when |
| ----- | ---------- |
| `NodeClockSkew` | A node's clock is more than 0.5 s off Prometheus's clock. |
| `NodeClockSpread` | The fastest and the slowest node clock are more than 0.5 s apart. |
| `NodeClockNotSynchronised` | For 10 minutes, a node's kernel has marked its clock unsynchronised with an estimated maximum error of 16 s or more. |
| `NodeClockMeasurementMissing` | Prometheus has no usable clock reading for a Linux node: its pod is missing, not running or not scraped. |
| `NodeClockTimexMissing` | Prometheus has no kernel clock status for a Linux node, so `NodeClockNotSynchronised` cannot cover it. |
| `NodeClockInventoryMissing` | Prometheus lists no Linux node at all, so the two alerts above cannot tell which nodes are missing. |
| `NodeClockDuplicateTargets` | More than one `node-clock` pod is scraped on a node. |
| `NodeTimeSyncFailed` | For 5 minutes, the node-time-sync pod of a node has reported that it could not turn on or configure the node's time service. |

The container's image is the node_exporter image of the Prometheus chart, pulled from `global._hopsworks.imageRegistry`, so a registry mirrored for an air-gapped install already holds it.

To leave out the scrape job and the alerts, and the DaemonSet while remediation is off:

```yaml
global:
  _hopsworks:
    nodeClockMonitoring:
      enabled: false
```

### Satellite clusters { #node-clock-satellites }

A satellite install (`global._hopsworks.full_platform: false`) runs neither remediation nor monitoring, while its OnlineFS and RonDB still expire online rows by their own nodes' clocks.
Keep the nodes of a satellite cluster synchronised on the host, and monitor them with the cluster's own monitoring.
With node_exporter's `timex` collector, alert on a node whose kernel has marked its clock unsynchronised:

```promql
node_timex_sync_status == 0 and node_timex_maxerror_seconds >= 16
```
