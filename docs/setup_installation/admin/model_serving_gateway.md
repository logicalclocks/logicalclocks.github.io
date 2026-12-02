---
description: How the Hopsworks Helm chart exposes the Istio ingress gateway of model serving, how to run it without NodePort or LoadBalancer Services, and how clients outside the cluster reach model deployments then
---

# Model Serving Ingress Gateway { #model-serving-ingress-gateway }

## Introduction

!!! warning "Replaced by Envoy Gateway in 5.4"
    Hopsworks 5.4 removes the Istio ingress gateway, and the [Envoy Gateway][envoy-gateway] becomes the entry point for model deployments.
    Prepare while on 5.3, as described in [5.3.x to 5.4.x][upgrade-53-to-54].

Inference requests to KServe model deployments enter through the Istio ingress gateway, the `istio-ingressgateway` Service in the Hopsworks namespace.
It routes on the path: `/v1/<project namespace>/<deployment>/...` reaches that deployment.
By default the chart creates the Service with three node ports, 32080 (HTTP), 32443 (HTTPS) and 32021 (status):

- as a `NodePort` Service when the chart's external load balancers are unmanaged;
- as a `LoadBalancer` Service otherwise.

`kserve.istio.gateways.ingress.serviceType` sets the type instead.
Leave it empty to keep the default.

| `serviceType` | Service type | Node ports |
| --- | --- | --- |
| `""` (default) | `NodePort` or `LoadBalancer`, as above | 32080, 32443, 32021 |
| `ClusterIP` | `ClusterIP` | none |
| `NodePort` | `NodePort` | 32080, 32443, 32021 |
| `LoadBalancer` | `LoadBalancer` | 32080, 32443, 32021 |

The values are listed in [KServe values][helm-values-kserve].

## Where clients send inference requests { #model-serving-gateway-endpoints }

The Hopsworks backend tells clients where the gateway is:

- `KUBE_CLUSTER`: the gateway's ClusterIP, for clients inside the cluster.
- `LOAD_BALANCER`: where clients outside the cluster reach the gateway, with its protocol and base URL, as described [below][model-serving-gateway-address].

The Python client in a cluster pod calls the gateway directly.
Outside the cluster it calls the `LOAD_BALANCER` endpoint.
Without one, it sends requests to REST deployments through the Hopsworks REST API, which forwards them to the gateway.
The REST API does not forward gRPC, so a gRPC deployment can be called from outside the cluster only through a `LOAD_BALANCER` endpoint that carries gRPC to the gateway.

The client reads the endpoints once, on its first inference request, and keeps them until the Python process ends.

## The address clients are given { #model-serving-gateway-address }

One place decides where the gateway is reached from outside the cluster, and over which protocol: the backend, from what the Helm chart states.
The deployment pages, the chat panel, the code snippets, the Python client and an agent's path-form URL (`<gateway>/v1/<namespace>/<deployment>`) all use that answer, as `scheme` and `url` on the `LOAD_BALANCER` endpoint.
An agent that has its own hostname is reached at that hostname instead.
None of them works the protocol out for itself.

The chart writes what it knows to the `inference-gateway` ConfigMap in the release namespace:

- the gateway Service clients reach: the Istio ingress gateway's.
  It is the one gateway every deployment answers at: it routes Knative-mode deployments itself and forwards Standard-mode ones to the Hopsworks Gateway of [Envoy Gateway][envoy-gateway], which has routes for Standard-mode deployments only.
  This holds whether or not the Hopsworks Gateway's own Service is exposed;
- the protocol that gateway terminates: HTTPS when `kserve.knative.https.enabled` is set, with a certificate in `kserve.knative.https.credentialsName`, else HTTP;
- what you say about anything in front of the gateway, in `global._hopsworks.inferenceGateway`.

The backend reads the ConfigMap again within half a minute of a chart upgrade, without a restart.

| Part | What the backend uses, first that applies |
| --- | --- |
| Host | `global._hopsworks.inferenceGateway.host`; the variable `kube_knative_lb_domain`; the external address of the gateway's Service |
| Protocol | `global._hopsworks.inferenceGateway.scheme`; HTTPS when a host or domain is set; what the gateway terminates |
| Port | `global._hopsworks.inferenceGateway.port`; 443 or 80 when a host or domain is set; the port the gateway's Service exposes for the protocol |

Leave `global._hopsworks.inferenceGateway` empty when clients reach the gateway's own Service.
Set it when something in front of the gateway decides what clients use:

```yaml
global:
  _hopsworks:
    inferenceGateway:
      # a load balancer that terminates TLS in front of a gateway serving HTTP
      scheme: https
      host: inference.example.com
```

| Situation | Values |
| --- | --- |
| The gateway terminates TLS itself | `kserve.knative.https.enabled: true` and its certificate; nothing in `inferenceGateway` |
| A load balancer or Route with a DNS name terminates TLS in front of the gateway | `inferenceGateway.host`: the DNS name |
| A load balancer terminates TLS in front of the gateway and is reached at an IP address | `inferenceGateway.host`: the address, or nothing when it is the address of the gateway's own Service, and `scheme: https` |
| A DNS name served without TLS | `inferenceGateway.host` and `scheme: http` |
| A load balancer that remaps the port | `inferenceGateway.port` |
| The gateway's Service is a `ClusterIP` behind a Route or a load balancer that terminates TLS | `inferenceGateway.host`, and `inferenceGateway.port` when it is not 443 |
| The gateway's Service is a `NodePort` reached at a node over HTTP | `inferenceGateway.host`: the node's address, `inferenceGateway.port`: the HTTP node port, and `scheme: http` |

Without a host, a gateway whose Service has no external address is not advertised at all.
A host makes the protocol HTTPS unless `scheme` says otherwise, so a host reached over HTTP always needs `scheme: http`.

`inferenceGateway.host` is a DNS name or an IPv4 address, without a scheme, a port or a path.
It must not be one label under the agent domain (`global._hopsworks.agents.hostnames.domain`), where it would be read as an agent's hostname: the chart refuses such a value.

!!! warning "A gateway on HTTP behind a UI on HTTPS"

    A browser does not let a page served over HTTPS call an HTTP address.
    When Hopsworks is opened over HTTPS and the gateway is reached over HTTP, the parts of the UI that call a deployment directly cannot reach it.
    The chat panel says so; the deployment pages and their code snippets only show the `http://` URL.
    Serve the gateway over HTTPS, at the gateway or in front of it.

!!! note "The UI is allowed to call the address it is given"

    The UI calls a deployment from the browser, and its Content-Security-Policy lets a page call only the origins it lists.
    The backend adds the origin of the address it advertises to the policy's `connect-src` by itself, within a minute of finding it, so there is nothing to configure for the inference gateway.
    An address the backend does not advertise, such as a second gateway reached under another name, is added with `hopsworks.payara.securityHeaders.extraSources.connect-src`.
    A page that was open before the address changed keeps the policy it was loaded with: reload it.

    The gateway's origin is shared by the deployments of every project, so allowing it lets the UI call code a project deploys, not only the platform's API.
    Set `hopsworks.payara.securityHeaders.platformOrigins: false` to keep `connect-src` to the UI's own origin and the sources you list; see [Security headers][security-headers-inference].

    A browser matches a `connect-src` source against a domain name.
    A gateway advertised at an IP address, which is the default when it has no DNS name, is allowed by Chrome; the specification does not promise it, and other browsers may refuse it.
    Give the gateway a DNS name (`inferenceGateway.host`) where the chat panel must work in every browser.

A release installed by a chart that predates the ConfigMap is answered as before: HTTPS on 443 at the host in `kube_knative_lb_domain` when it is set, else the Istio ingress gateway's HTTP port.

!!! note "Changed in 5.3: `kube_knative_lb_domain` must be a plain host name"

    The value is written into every URL a client is given, so it is held to the same rule as `inferenceGateway.host`: a DNS name or an IPv4 address, without a scheme, a port or a path.
    A value that is anything else used to be passed on as it was; it is now ignored, with a warning in the backend's log, and the address is worked out as if the variable were unset.

## Namespaces without NodePort or LoadBalancer Services { #model-serving-gateway-clusterip }

A namespace whose ResourceQuota sets `services.nodeports: 0` and `services.loadbalancers: 0` rejects the default gateway Service, and the install fails in the `istioctl-install-job` hook:

```text
services "istio-ingressgateway" is forbidden: exceeded quota: ..., requested: services.loadbalancers=1,services.nodeports=3, ...
```

Install with a ClusterIP gateway:

```yaml
kserve:
  istio:
    gateways:
      ingress:
        serviceType: ClusterIP
```

The other Services the chart creates must not need node ports or load balancers either:

- The bundled container registry is a `NodePort` Service, because the kubelet pulls from it through the node port.
  Use a managed registry, `global._hopsworks.managedDockerRegistery`.
- The external load balancers of RonDB, Kafka, OpenSearch, HopsFS, Hive Metastore, Trino and Arrow Flight are `LoadBalancer` Services.
  Turn them off, which also removes access to these services from outside the cluster:

```yaml
global:
  _hopsworks:
    externalLoadBalancers:
      enabled: false
rondb:
  rondb:
    meta:
      mysqld:
        externalLoadBalancer:
          enabled: false
      rdrs:
        externalLoadBalancer:
          enabled: false
```

The RonDB lines are needed because the chart's root values set these two from `global._hopsworks.externalLoadBalancers.enabled` when the file is read, so overriding the global value later does not reach them.

With a ClusterIP gateway the backend advertises only `KUBE_CLUSTER`.
Clients outside the cluster send requests to REST deployments through the Hopsworks REST API, unless an address in front of the gateway is set up, as described below.
gRPC deployments cannot be called from outside the cluster without such an address.

### Unmanaged load balancers on AWS { #model-serving-gateway-aws }

With unmanaged load balancers on AWS, the chart binds the gateway to the target groups in `global.unmanagedLoadBalancers.istio`.
Their targets reach the gateway through its node ports, so the chart refuses `serviceType: ClusterIP` there:

```text
istio.gateways.ingress.serviceType ClusterIP cannot be used with unmanaged load balancers on AWS: the istio target groups reach the ingress gateway through its node ports
```

## Direct inference from outside the cluster { #model-serving-gateway-external-host }

To let clients outside the cluster call the gateway directly, put a host in front of it and set `kube_knative_lb_domain` to that host.
The host must serve HTTPS on port 443 and forward to the gateway's `http2` port (80) with the path unchanged.

On OpenShift, an edge Route does this for REST deployments:

```bash
oc -n <namespace> create route edge istio-inference \
  --service=istio-ingressgateway \
  --port=http2 \
  --hostname=inference-hopsworks.apps.<cluster domain>
```

The Route carries HTTP/1.1 to the gateway, since the gateway's ports declare no `h2c` application protocol, so it does not carry gRPC.

Check it with a REST deployment and an API key with the `SERVING` scope.
The model name in the path is the deployment name:

```bash
curl -H "Authorization: ApiKey <api key>" \
  -H "Content-Type: application/json" \
  -d '{"instances": [[5.1, 3.5, 1.4, 0.2]]}' \
  https://inference-hopsworks.apps.<cluster domain>/v1/<project namespace>/<deployment>/v1/models/<deployment>:predict
```

Then set `global._hopsworks.inferenceGateway.host` to the host, without a scheme, and upgrade the release; see [the address clients are given][model-serving-gateway-address].
The older variable `kube_knative_lb_domain` does the same when it is set through the chart, as `hopsworks.variables.kube_knative_lb_domain`.
Do not set it on the configuration page: the chart writes the variable from its values whenever its migration runs, on an upgrade or a restart of that pod, and a value set by hand is replaced.
The backend advertises the host as the `LOAD_BALANCER` endpoint on HTTPS 443, without a restart.
Python clients started afterwards call it directly; running ones keep the endpoints they read first.

### On AWS { #model-serving-gateway-external-host-aws }

On AWS, the host is a Network Load Balancer (NLB) with a TLS listener on port 443.
The listener ends TLS with a certificate for the inference host and forwards the requests over TCP to a target group of the gateway's `http2` port.
The steps cover REST deployments.

With the [shared load balancer][shared-load-balancers], that target group is the one in `global.unmanagedLoadBalancers.istio.http`, which the chart binds to the gateway already.
Give the NLB a TLS listener on 443 that forwards to it, in place of the TCP listener on 443.

Without the shared load balancer, create the NLB and a target group of target type `instance`, protocol TCP, with a TCP health check on the traffic port.
Install with a `NodePort` gateway, which keeps the node ports without a load balancer of its own:

```yaml
kserve:
  istio:
    gateways:
      ingress:
        serviceType: NodePort
```

Then bind the target group to the gateway's `http2` port, in the Hopsworks namespace, as the chart does for the shared load balancer:

```yaml
apiVersion: elbv2.k8s.aws/v1beta1
kind: TargetGroupBinding
metadata:
  name: istio-inference
  namespace: hopsworks
spec:
  serviceRef:
    name: istio-ingressgateway
    port: 80
  targetGroupARN: TARGET_GROUP_ARN
```

The AWS Load Balancer Controller registers the nodes on node port 32080.
The NLB's security group admits the clients on 443, and the nodes' security group admits the NLB on the node port range, as described for the [shared load balancer][shared-load-balancers-aws].

The certificate on the listener must cover the inference host, and a DNS record points that host at the NLB.
A public certificate from AWS Certificate Manager (ACM) needs the host's domain to be validated through public DNS.
A host that resolves only inside the VPC can still have one when its domain is public, since only the validation record must be in public DNS.
For a domain with no public DNS, import a certificate into ACM or issue one from AWS Private CA, as on a [private EKS cluster][aws-private-cluster-load-balancers].

Check it with the `curl` call above and set `kube_knative_lb_domain` to the inference host.
A project's inference endpoints then show the host as the `LOAD_BALANCER` endpoint on HTTPS 443:

```bash
curl -H "Authorization: ApiKey <api key>" \
  https://<Hopsworks host>/hopsworks-api/api/project/<project id>/inference/endpoints
```

From 5.3, the listener and binding stay on the Istio gateway when [Envoy Gateway][envoy-gateway] is on, because Istio forwards Standard-mode requests to Envoy Gateway inside the cluster.
Keep `kserve.envoyGateway.service.type` at `ClusterIP`: with unmanaged load balancers on AWS, the chart refuses to expose Envoy Gateway directly.

## Changing the type of an existing gateway { #model-serving-gateway-change }

`helm upgrade` with a new `serviceType` changes the existing Service in place, in the `istioctl-install-job` hook.
The ClusterIP stays the same and the gateway pods are not restarted, so running deployments keep serving without a redeploy.

After a switch away from `LoadBalancer`, clients outside the cluster keep calling the old load balancer address until three things are done, in this order:

1. If `kube_knative_lb_domain` names the old load balancer, point it at the new host in front of the gateway, or clear it to use the REST API.
   The backend advertises this variable whatever the Service type is.
2. Restart `hopsworks-instance`.
   The backend keeps the gateway's addresses in memory until it restarts, so without a restart it keeps advertising the old load balancer address.
   Read the replica count first, since the Deployment returns to it:

    ```bash
    REPLICAS=$(kubectl -n <namespace> get deployment hopsworks-instance -o jsonpath='{.spec.replicas}')
    kubectl -n <namespace> scale deployment hopsworks-instance --replicas=0
    kubectl -n <namespace> wait pod -l app=hopsworks-instance --for=delete --timeout=10m
    kubectl -n <namespace> scale deployment hopsworks-instance --replicas="$REPLICAS"
    ```

3. Restart the Python processes that already sent inference requests, such as notebook kernels and long-running jobs.
   The client keeps the endpoints it read first until its process ends.

A ResourceQuota rejects only creates and updates that raise its usage, and the switch to `ClusterIP` lowers it, so the quota can be added before or after the upgrade.
