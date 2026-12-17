---
description: Put the Hopsworks services behind one AWS Network Load Balancer that you create yourself, with a target group per service
---

# Shared load balancers on AWS { #shared-load-balancers }

## Introduction

By default the chart asks the AWS Load Balancer Controller for one load balancer per exposed service, as the [AWS getting started guide][aws-getting-started-with-eks] describes.
This guide puts the services behind one Network Load Balancer (NLB) that you create outside the chart: one address for clients, and a load balancer that your own infrastructure tooling owns.
The chart then creates no load balancers.
It binds each service to a target group of your NLB with a `TargetGroupBinding`, and the AWS Load Balancer Controller registers the nodes in it.

The Hopsworks UI and REST API stay behind the Ingress and its application load balancer.

## Create the load balancer { #shared-load-balancers-aws }

Create one internal NLB in the cluster's subnets, with a listener and a target group for each service you expose.
Every target group has target type `instance`, protocol TCP, and the listener's port, or 443 for the `istio.https` one, which has no listener.
Every listener is TCP except the one for direct inference.

| Service | Listener port | Key under `global.unmanagedLoadBalancers` |
| --- | --- | --- |
| Model serving, HTTP | 80 | `istio.http` |
| Model serving, direct inference | 443, TLS | `istio.http`, the target group of port 80 |
| Model serving, HTTPS port of the gateway | none | `istio.https` |
| Model serving, health | 15021 | `istio.status` |
| Online feature store REST API | 4406 | `rdrs.http` |
| Online feature store MySQL | 3306 | `mysqld` |
| Hopsworks Query Service | 5005 | `arrowflight` |
| OpenSearch | 9200 | `opensearch` |
| Trino | 8443 | `trino` |
| Prometheus, when exposed | 9089 | `prometheus` |
| Hive metastore, when exposed | 9083 | `metastore` |
| Kafka, one listener per broker | 9093 and upward | `kafka` |
| HopsFS NameNodes, one listener per NameNode, from 5.4 | 8020 and upward | `hopsfs.namenode` |
| HopsFS DataNodes, one listener per DataNode, from 5.4 | 50010 and upward | `hopsfs.datanode` |

Kafka clients connect to each broker directly, so every broker needs a listener and a target group of its own: broker 0 on port 9093, broker 1 on 9094, and so on.

The model serving gateway serves no HTTPS by default, so a TCP listener on 443 would reach nothing.
For [direct inference from outside the cluster][model-serving-gateway-external-host-aws], the listener on 443 is a TLS listener that ends TLS with a certificate for the inference host and forwards to the `istio.http` target group.
Without direct inference, port 443 needs no listener.
The `istio.https` target group gets no listener either way, but the chart requires its key and binds it.

The traffic passes two sets of security group rules.
The NLB's security group admits the clients on the listener ports and allows traffic out to the nodes, which the health checks use too.
The nodes' security group admits the NLB's security group on the node port range.
For an NLB without a security group, the nodes' security group admits the NLB's private addresses on the node port range, for the health checks, and the clients' addresses as well while client IP preservation is on, the default for instance targets.

## Values { #shared-load-balancers-values }

Pass the values below in a file of their own after the values of the [AWS getting started guide][aws-getting-started-with-eks]: the chart creates the bindings only with `global._hopsworks.cloudProvider: AWS`, which those values set.
`managed: false` makes the chart create node port Services and bindings in place of load balancers, and each `targetGroupId` is the Amazon Resource Name (ARN) of a target group:

```yaml
global:
  _hopsworks:
    externalLoadBalancers:
      enabled: true
      managed: false
      class: service.k8s.aws/nlb
  unmanagedLoadBalancers:
    istio:
      http:
        targetGroupId: TARGET_GROUP_ARN
      https:
        targetGroupId: TARGET_GROUP_ARN
      status:
        targetGroupId: TARGET_GROUP_ARN
    rdrs:
      http:
        targetGroupId: TARGET_GROUP_ARN
    mysqld:
      targetGroupId: TARGET_GROUP_ARN
    arrowflight:
      targetGroupId: TARGET_GROUP_ARN
    opensearch:
      targetGroupId: TARGET_GROUP_ARN
    trino:
      targetGroupId: TARGET_GROUP_ARN
    kafka:
      targetGroupIds:
        - TARGET_GROUP_ARN_OF_BROKER_0

rondb:
  rondb:
    meta:
      mysqld:
        externalLoadBalancer:
          enabled: true
          managed: false
          class: service.k8s.aws/nlb
      rdrs:
        externalLoadBalancer:
          enabled: true
          managed: false
          class: service.k8s.aws/nlb

kafka:
  cluster:
    kafka:
      externalLoadBalancer:
        managed: false
        dns: NLB_DNS_NAME
        finalizers: []

hopsfs:
  namenode:
    loadBalancer:
      enabled: false
  datanode:
    loadBalancer:
      enabled: false
```

- Every service whose load balancer is enabled needs its key, or the chart fails to render.
  To leave a service out, turn its load balancer off with the `externalLoadBalancer.enabled` value of its chart, listed in the [AWS getting started guide][aws-getting-started-with-eks], and drop its key, listener and target group.
  Model serving has no switch of its own: its three bindings follow `global._hopsworks.externalLoadBalancers.enabled`.
- A key needs every entry shown under it: `istio` takes all three.
  On 5.2, `rdrs` also needs `grpc` with an empty `targetGroupId`, because the values schema of 5.2 requires it, though the chart binds only the HTTP port of the REST API and the NLB needs no gRPC listener.
- From 5.3, a semantic layer gateway that is exposed takes a listener on port 18446 and the key `semanticGateway.targetGroupId`, with the two host name settings described in [Flight SQL load balancer][semantic-connect-admin-lb].
- Prometheus and the Hive metastore are not exposed by default.
  To expose them, also set `prometheus.externalLoadBalancer.enabled: true` with `prometheus.prometheus.server.service.type: NodePort`, or `hive.externalLoadBalancer.enabled: true`, and add their keys.
- `kafka.targetGroupIds` lists one ARN per broker, in broker order, so it has as many entries as `kafka.cluster.kafka.replicas`.
- The RonDB load balancers do not read `global._hopsworks.externalLoadBalancers`, so they repeat its settings.
- `kafka.cluster.kafka.externalLoadBalancer.dns` is the address the brokers advertise to clients: the DNS name of the NLB.
  Broker 0 advertises port 9093, broker 1 port 9094, matching the listeners above.
- `finalizers: []` removes the finalizer that the AWS getting started guide sets on Kafka's load balancers, which applies only to load balancers the chart creates.
- The values above turn the HopsFS load balancers off, so clients outside the cluster cannot reach HopsFS directly.
  Up to 5.3 the chart has no binding for HopsFS; from 5.4, see [HopsFS][shared-load-balancers-hopsfs].

## HopsFS { #shared-load-balancers-hopsfs }

From 5.4, HopsFS can sit behind the NLB too.
Clients connect to each NameNode and DataNode directly, as with the Kafka brokers, so every pod needs a listener and a target group of its own: NameNode 0 on port 8020, NameNode 1 on 8021, DataNode 0 on 50010, DataNode 1 on 50011, and so on.

In place of the `hopsfs` lines above, name the NLB and list one target group per pod, in pod order:

```yaml
global:
  unmanagedLoadBalancers:
    hopsfs:
      namenode:
        targetGroupIds:
          - TARGET_GROUP_ARN_OF_NAMENODE_0
      datanode:
        targetGroupIds:
          - TARGET_GROUP_ARN_OF_DATANODE_0

hopsfs:
  namenode:
    loadBalancer:
      hostname: NLB_DNS_NAME
```

- The chart fails to render with fewer target groups than pods.
  To add a NameNode or a DataNode, create its target group and listener first, then add its ARN and raise the count.
- A Network Load Balancer has at most 50 listeners.
  A cluster that needs more can put HopsFS on an NLB of its own: `hostname` and the target groups then point at that one, and `datanode.loadBalancer.hostname` names another one for the DataNodes.
- Hopsworks gives `hostname` to clients, so HopsFS needs no `loadbalancer_external_domain_*` variable.

[External access to HopsFS][hopsfs-external-access] describes the other settings.

## Addresses that Hopsworks gives to clients { #shared-load-balancers-addresses }

Hopsworks tells its clients where to reach these services.
With load balancers the chart creates, it reads their addresses from the Services.
With a shared NLB there is nothing to read, so set the NLB's DNS name:

```yaml
hopsworks:
  variables:
    loadbalancer_external_domain_feature_query: NLB_DNS_NAME
    loadbalancer_external_domain_mysqld: NLB_DNS_NAME
    loadbalancer_external_domain_online_store_rest_server: NLB_DNS_NAME
    loadbalancer_external_domain_opensearch: NLB_DNS_NAME
    loadbalancer_external_domain_trino: NLB_DNS_NAME
```

Set the variable of every service you expose.
Without it, clients are not told where the service is.
Model serving is the exception: its address is stated with `global._hopsworks.inferenceGateway` (host, protocol and port), or with the older variable `kube_knative_lb_domain`; see [the address clients are given][model-serving-gateway-address].
Either takes the inference host that the TLS listener on 443 serves, not the NLB's DNS name, as described in [Direct inference on AWS][model-serving-gateway-external-host-aws].
Without that listener, leave both empty: clients outside the cluster then call REST deployments through the Hopsworks REST API.
On 5.2, the install also waits for the address of every exposed service whose `loadbalancer_external_domain_*` variable is empty, which a shared NLB never provides, until it times out.

## Check { #shared-load-balancers-check }

After the install, the release's namespace holds one binding per bound service port and per Kafka broker.
The target group of each binding with a listener reports healthy targets, and the `istio.https` target group, which has no listener, reports its targets as `unused`:

```bash
kubectl get targetgroupbindings -n NAMESPACE
aws elbv2 describe-target-health --target-group-arn TARGET_GROUP_ARN
```
