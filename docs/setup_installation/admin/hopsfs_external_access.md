---
description: How clients outside the Kubernetes cluster reach the HopsFS NameNodes and DataNodes, with a load balancer per pod or behind a load balancer you run yourself, and what to prepare before adding a NameNode or a DataNode
---

# External access to HopsFS { #hopsfs-external-access }

## Introduction

This page applies from Hopsworks 5.4.
Up to 5.3, the NameNodes share one external address and the DataNodes another.

A client outside the Kubernetes cluster, such as a Python client that writes a Delta feature group, talks to HopsFS directly: to a NameNode for metadata and to the DataNode that holds each block for data.
Every NameNode and DataNode pod therefore has an external address of its own, which it advertises to those clients.
A client must be able to reach all of them.

The values on this page belong to the `hopsfs` subchart: set them under `hopsfs:` in the values of the Hopsworks chart.
The NameNodes are configured under `namenode.loadBalancer` and the DataNodes under `datanode.loadBalancer`, with the same keys.
A key left unset follows `global._hopsworks.externalLoadBalancers`.

Clients need the Python client of Hopsworks 5.4 or later once the cluster runs more than one NameNode or more than one DataNode.

- Upgrade the clients before you raise `namenode.count`: an older client reaches a cluster with one NameNode, and fails on one with more.
- An older client sends all its DataNode traffic to the address of DataNode 0.
  On a cluster with more than one DataNode, upgrade the clients together with the cluster.

A change to a role's load balancer settings restarts the pods of that role, one at a time, so that they advertise the new address.

## A load balancer per pod { #hopsfs-external-access-managed }

With `managed: true`, the default, the chart creates one `LoadBalancer` Service per pod, and each pod advertises the address its Service gets.
Pod 0 of each role uses `namenode-external` and `datanode-external`, and the other pods `namenode-external-1`, `datanode-external-1` and so on.
A cluster with one NameNode and five DataNodes takes six load balancers.

Where addresses are assigned on request, as with MetalLB, reserve one per pod before the install or upgrade, and before you add a NameNode or a DataNode.
A pod does not start until its Service has an address.

`annotations` apply to every Service of the role.
An annotation that must differ per pod, such as one that pins an address, goes under `podAnnotations`, keyed by pod number.
With more than one pod, the chart refuses to render when `annotations` holds an annotation it knows to name a single address, such as `metallb.io/loadBalancerIPs` or `service.beta.kubernetes.io/aws-load-balancer-eip-allocations`.

```yaml
hopsfs:
  datanode:
    count: 3
    loadBalancer:
      annotations:
        metallb.io/address-pool: hopsfs
      podAnnotations:
        "0":
          metallb.io/loadBalancerIPs: 10.0.0.50
        "1":
          metallb.io/loadBalancerIPs: 10.0.0.51
        "2":
          metallb.io/loadBalancerIPs: 10.0.0.52
```

## A load balancer you run yourself { #hopsfs-external-access-unmanaged }

With `managed: false`, the chart creates one `NodePort` Service per pod and no load balancer.
You run the load balancer, with one listener per pod that forwards to that pod's node port.

| Pod | Listener port | Forwards to node port |
| --- | --- | --- |
| NameNode N | `namenode.loadBalancer.advertisedPort` + N, 8020 by default | `namenode.loadBalancer.nodePort` + N |
| DataNode N | `datanode.loadBalancer.advertisedPort` + N, 50010 by default | `datanode.loadBalancer.nodePort` + N |

```yaml
hopsfs:
  namenode:
    count: 2
    loadBalancer:
      managed: false
      hostname: hopsfs.example.com
      nodePort: 31020
  datanode:
    count: 3
    loadBalancer:
      managed: false
      nodePort: 31010
```

- `hostname` is the name or address clients reach the load balancer at.
  The DataNodes use the NameNodes' unless they set their own, for a load balancer per role.
  The chart refuses to render without it.
- The first NameNode listener must be on the NameNode RPC port, 8020, because that is the port a client first connects to.
- Set `nodePort` so the load balancer can target fixed ports.
  The two ranges must not overlap: with the values above the NameNodes take 31020 and 31021, and the DataNodes 31010 to 31012.
  The same holds for the listener ports of two roles behind one `hostname`.
- Hopsworks gives `hostname` to clients as the address of the NameNodes and DataNodes.
  To give them another one, set `hopsworks.variables.loadbalancer_external_domain_namenode` and `loadbalancer_external_domain_datanode`.

Before you add a NameNode or a DataNode, add its listener to the load balancer, then raise the count.

On AWS, see [Shared load balancers on AWS][shared-load-balancers-hopsfs] for the target groups.

## Turn it off { #hopsfs-external-access-off }

On a cluster without clients outside it, or without a load balancer provider, set `enabled: false` for both roles:

```yaml
hopsfs:
  namenode:
    loadBalancer:
      enabled: false
  datanode:
    loadBalancer:
      enabled: false
```
