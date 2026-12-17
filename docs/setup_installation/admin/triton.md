---
description: Enable NVIDIA Triton Inference Server as a model server for KServe model deployments
---

# Triton Inference Server { #triton-admin }

Hopsworks can serve model deployments with NVIDIA Triton Inference Server on KServe.
Triton is off by default.
An administrator turns it on for the cluster in [Cluster Settings][triton-enable-ui] or in the [Helm values][triton-enable-helm].
Both accept NVIDIA's terms for the cluster, because the image is NVIDIA's and is pulled from NVIDIA's registry.

Triton needs KServe, which the chart installs unless `hopsworks.variables.kube_kserve_installed` is `false`.
Before an upgrade to 5.3 on a cluster that already has its own `kserve-tritonserver` runtime, see [Existing Triton runtime][upgrade-triton-runtime].

With Triton off, the UI does not offer the Triton model server to users, `ms.get_triton_image_tags()` returns an empty list, and the API rejects Triton deployments.

For packaging and deploying Triton models, see the [Triton guide][triton-model-guide].

## NVIDIA's terms { #triton-terms }

The image is licensed under the [NVIDIA Software License Agreement](https://www.nvidia.com/en-us/agreements/enterprise-software/nvidia-software-license-agreement/) and the [Product-Specific Terms for NVIDIA AI Products](https://www.nvidia.com/en-us/agreements/enterprise-software/product-specific-terms-for-ai-products/).
Read both before turning Triton on.
NVIDIA licenses the CUDA libraries in the image for use on NVIDIA hardware only.

## Enable Triton in Cluster Settings { #triton-enable-ui }

1. Click your name in the top right corner of the navigation bar, choose _Cluster Settings_, then choose _Triton_ under _Infrastructure_ in the left sidebar.
2. Keep NVIDIA's image, or enter the registry and repository of another image that meets the [image contract][triton-image-contract], without a tag.
   A cluster that cannot reach `nvcr.io` needs a copy of the image in a registry it can reach.
3. Keep the tag, or add the tags users may choose, see [Image tags][triton-image-tags].
4. Accept NVIDIA's terms and click _Enable_.

Hopsworks first tests the image with the highest of the tags: it starts a pod in the Hopsworks namespace that pulls the image and looks for `tritonserver` in it.
Triton is turned on when the test passes; otherwise the page shows why it failed and changes nothing.
NVIDIA's image is about 8 GiB, so the first pull on a node can take several minutes.
After 90 seconds the page offers to enable Triton without waiting for the test.

The page then shows who accepted the terms and when.
Changing the image or the tags asks for the acceptance again.
Existing deployments move to a changed image when they are next updated or started, and keep their tag, so the new image needs the tags they use.

_Disable_ turns Triton off.
Running Triton deployments keep running, but cannot be updated until Triton is on again.
A deployment that restarts, or that its owner stops and starts, stays on the image entered here.

A `helm upgrade` keeps these settings.
When the Helm values turn Triton on, they take precedence and the page is read-only.
Existing deployments then move to the chart's image in the same way, and back to the image entered here when the Helm values no longer turn Triton on, so both images need the tags the deployments use.

Without KServe the page is read-only, and its settings apply once KServe is installed.

### REST API { #triton-rest-api }

The page uses these endpoints, which an API key of an administrator with the `ADMIN` scope can call too.

```bash
curl -H "authorization: ApiKey <api_key>" \
  "https://<HOPSWORKS_HOST>/hopsworks-api/api/admin/triton"
```

```json
{
  "enabled": false,
  "managedByHelm": false,
  "kserveInstalled": true,
  "image": "nvcr.io/nvidia/tritonserver",
  "tags": ["26.09-py3"],
  "termsVersion": "2026-12-04",
  "terms": [
    {
      "title": "NVIDIA Software License Agreement",
      "url": "https://www.nvidia.com/en-us/agreements/enterprise-software/nvidia-software-license-agreement/"
    },
    {
      "title": "Product-Specific Terms for NVIDIA AI Products",
      "url": "https://www.nvidia.com/en-us/agreements/enterprise-software/product-specific-terms-for-ai-products/"
    }
  ]
}
```

To turn Triton on, send the image, the tags and the `termsVersion` you accept:

```bash
curl -X PUT -H "authorization: ApiKey <api_key>" \
  -H "content-type: application/json" \
  -d '{"image": "nvcr.io/nvidia/tritonserver", "tags": ["26.09-py3"], "acceptedTermsVersion": "2026-12-04"}' \
  "https://<HOPSWORKS_HOST>/hopsworks-api/api/admin/triton"
```

The `PUT` does not test the image.
`POST /admin/triton/image-test` with the same body starts the test, and `GET /admin/triton/image-test` returns its `state`: `PENDING`, `PULLING`, `PASSED` or `FAILED`, or `NONE` when there is no test.
There is one test for the cluster, so starting one replaces the previous one, also when another administrator started it.
Each test has its own `id`, which both calls return.
`DELETE /admin/triton` turns Triton off.

The variables that hold these settings, `kube_serving_triton_admin_settings`, `kube_serving_triton_default_image` and `kube_serving_triton_versions`, are read-only in [Cluster Configuration][cluster-configuration].

## Enable Triton with Helm { #triton-enable-helm }

Setting `enabled: true` accepts [NVIDIA's terms][triton-terms] for the cluster.
Set it on the Hopsworks chart and run `helm upgrade`:

```yaml
global:
  _kserve:
    servingruntime:
      tritonserver:
        enabled: true
```

| Value | Default | Meaning |
| --- | --- | --- |
| `enabled` | `false` | Turns Triton on, with `tag` and `extraTags` as the tags users may choose |
| `imageRegistry` | `nvcr.io` | Registry of the Triton image |
| `image` | `nvidia/tritonserver` | Repository of the Triton image |
| `tag` | `26.09-py3` | Tag of the Triton image |
| `extraTags` | `[]` | Further tags deployments may use, see [Image tags][triton-image-tags] |
| `imagePullSecrets` | `[]` | Pull secrets for the Triton runtime only; empty uses `global._hopsworks.imagePullSecrets` |
| `env` | `[]` | Extra environment variables of the Triton container, as `name` and `value` pairs |

The image values also apply when `enabled` is `false`: they are what the page in Cluster Settings offers.
`helm upgrade` fails with a message naming the value when `imageRegistry`, `image` or `tag` is empty.

The values are listed with the other global values in the [global Helm values][helm-values-global].

## Image tags { #triton-image-tags }

Users choose one of the cluster's tags for a Triton deployment, in the UI or with `triton_image_tag` in the Python client.
A deployment that names no tag gets the highest of them.
The tags are the ones on the Triton page in Cluster Settings or, when Helm turns Triton on, `tag` plus `extraTags`:

```yaml
global:
  _kserve:
    servingruntime:
      tritonserver:
        tag: "26.09-py3"
        extraTags:
          - "26.06-py3"
```

The advertised tags are returned by the REST API:

```bash
curl -H "authorization: ApiKey <api_key>" \
  "https://<HOPSWORKS_HOST>/hopsworks-api/api/project/<project_id>/serving/tritonImageTags"
```

```json
{"tags": ["26.09-py3", "26.06-py3"], "defaultTag": "26.09-py3"}
```

Each deployment stores its tag and keeps it when the tags change, so changing the tags never moves an existing deployment to another Triton release.
A deployment also keeps its stored tag after the tag is no longer advertised, through restarts and edits that leave the tag unchanged.
Users must pick an advertised tag only when they create a deployment or change its tag.

A deployment runs its tag of the configured image, so every tag that deployments use must exist in the configured repository.
Keep the old tags in the repository when you change the image.

Triton images cannot be pinned by digest: KServe does not change the tag of an image that carries a digest, so every deployment would run the pinned image whatever its tag.
The page in Cluster Settings refuses a digest.
`helm upgrade` fails when `tag` or `extraTags` contains one and, with `enabled: true`, when `global.imageDigests` names a Triton image.

## Pull secret { #triton-pull-secret }

A registry that requires credentials needs an image pull secret, for example an NVIDIA AI Enterprise image on `nvcr.io`, which takes an NGC API key.
Name the secret on the Triton runtime, also when Triton is turned on in Cluster Settings:

```yaml
global:
  _kserve:
    servingruntime:
      tritonserver:
        imagePullSecrets:
          - name: ngc-pull
```

Kubernetes looks up an image pull secret in the namespace of the pod, and Triton predictors run in the namespace of their project.
The secret therefore has to exist in every project namespace that runs Triton deployments.

Hopsworks copies the secrets named in the `docker_operations_image_pull_secrets` variable from the Hopsworks namespace into the namespace of each project it creates.
Create the secret in the Hopsworks namespace and add its name to the variable:

```bash
kubectl -n hopsworks create secret docker-registry ngc-pull \
  --docker-server=nvcr.io \
  --docker-username='$oauthtoken' \
  --docker-password='<NGC API key>'
```

```yaml
hopsworks:
  variables:
    docker_operations_image_pull_secrets: "ngc-pull"
```

The image test in Cluster Settings uses the secrets of this variable too, so a secret named only on the runtime does not make it pass.

Projects created before that do not get the secret.
Create it in each of their namespaces with the same `kubectl` command and `-n <project namespace>`.

## Kyverno

On a cluster that enforces Kyverno's restricted policies (`global._hopsworks.kyverno.enabled`), Kyverno rejects the predictor pods of a Triton image that does not pass them.
Such an image needs a policy exception:

```yaml
hw-kyverno:
  policyExceptions:
    triton:
      enabled: true
```

The exception applies to pods labelled `serving.hops.works/model-server: triton`, which Hopsworks sets on Triton predictors.

## Knative

!!! warning "Knative mode is deprecated"
    Hopsworks 5.4 removes Knative mode, so this section applies only to existing Knative-mode deployments.
    Their owners can [convert them to Standard mode][knative-mode-deprecated].

In Knative mode, Knative resolves the image tag to a digest before it creates a revision.
When the Knative controller cannot resolve the tag, for example because it cannot authenticate to the registry or verify its TLS certificate, the deployment fails before a pod is created.
Registries listed in `registries-skipping-tag-resolving` of Knative's `config-deployment` ConfigMap skip this step.
The chart adds the Triton `imageRegistry` to that list, but not a different registry entered in Cluster Settings.
When Knative cannot resolve tags in that registry, set `imageRegistry` to it.

Check the list on a running cluster:

```bash
kubectl -n hopsworks get configmap config-deployment \
  -o jsonpath='{.data.registries-skipping-tag-resolving}'
```

## Image contract { #triton-image-contract }

The `kserve-tritonserver` runtime starts the configured image as follows.
An image that meets these requirements needs no Hopsworks components: Hopsworks places the model files, certificates and API key in the pod itself.

- **Command.** Hopsworks sets the container's arguments and keeps the image's entrypoint, so the entrypoint must run its arguments as a command, as NVIDIA's `/opt/nvidia/nvidia_entrypoint.sh` does, or the image must have no entrypoint.
  `tritonserver` must be on the `PATH`.
  The arguments are:

    ```text
    tritonserver --model-store=/mnt/models --http-port=8080 --grpc-port=9000 --model-control-mode=none --allow-metrics=true --metrics-port=8002
    ```

    An image whose entrypoint is `tritonserver` itself would receive `tritonserver` again as its first argument, so give such an image an entrypoint script that runs its arguments.

    The image test that _Enable_ runs also needs `sh` on the `PATH`.
    An image without it can be enabled with the [REST API][triton-rest-api], which does not test it.

- **Ports.** HTTP on 8080 (Open Inference Protocol REST), gRPC on 9000 (Open Inference Protocol gRPC, served as h2c), and Prometheus metrics on 8002 at `/metrics`.
  In Standard mode, Prometheus scrapes port 8002.
- **Model files.** The model version's files are at `/mnt/models/<deployment-name>/`, so the model repository holds one model named after the deployment.
  With the `MOUNT` [loading strategy][loading-strategy-guide] they are mounted read-only from HopsFS; with `DOWNLOAD` Hopsworks copies them there before Triton starts.
- **User.** With `global._hopsworks.securityContextEnabled`, the container runs as a non-root user (UID 1000, GID 1000) with privilege escalation disabled and all capabilities dropped, so the image must work as that user.
- **Shared memory.** Hopsworks mounts a memory-backed volume at `/dev/shm`, used by the Python backend; it counts against the memory of the deployment.
- **Backends.** The image contains the Triton backends the models need, for example `onnxruntime`, `pytorch`, `tensorrt`, `openvino` or `python`.
  A Python backend model needs a packed environment with the Python version of the image's Python backend, see [Python backend][triton-python-backend].
- **GPUs.** The runtime requests no GPU; a deployment gets GPUs from its own resource configuration.

Hopsworks tests the runtime with NVIDIA's public `nvcr.io/nvidia/tritonserver:<yy.mm>-py3` images, unmodified.
NVIDIA publishes no CPU-only image; its images run models on the CPU on nodes without a GPU.
NVIDIA's `26.09-py3` image is 8.4 GiB compressed for amd64, so a Knative deployment that scales up from zero on a node without the image waits for the pull.
