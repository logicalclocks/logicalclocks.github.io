# GCP - Getting started with GKE

Kubernetes and Helm are used to install & run Hopsworks and the Feature Store
in the cloud.
They both integrate seamlessly with third-party platforms such as Databricks,
SageMaker and KubeFlow.
This guide shows how to set up the Hopsworks platform in your organization's Google Cloud Platform's (GCP) account.

## Prerequisites

To follow the instruction on this page you will need the following:

- Kubernetes Version: Hopsworks can be deployed on GKE clusters running Kubernetes >= 1.33.0 and < 1.38.0.
- [gcloud CLI](https://cloud.google.com/sdk/gcloud) to provision the GCP resources
- [gke-gcloud-auth-plugin](https://cloud.google.com/blog/products/containers-kubernetes/kubectl-auth-changes-in-gke) to manage authentication with the GKE cluster
- [helm](https://helm.sh/) to deploy Hopsworks

### Permissions

- The deployment requires cluster admin access to create ClusterRoles, ServiceAccounts, and ClusterRoleBindings.

- A namespace is required to deploy the Hopsworks stack.
If you don’t have permissions to create a namespace, ask your GKE administrator to provision one.

## Step 1: GCP GKE Setup

Set the names that the commands on this page use:

```bash
export PROJECT_ID=<your GCP project id>
export REGION=europe-north1
export ZONE=europe-north1-a
export CLUSTER_NAME=hopsworks
export BUCKET_NAME=<a globally unique bucket name>
export REPO_NAME=hopsworks
```

Enable the Kubernetes Engine and Artifact Registry APIs in the project:

```bash
gcloud services enable container.googleapis.com artifactregistry.googleapis.com --project=$PROJECT_ID
```

### Step 1.1: Create a Google Cloud Storage (GCS) bucket

Create a bucket to store project data, in the same region as the GKE cluster for performance and cost:

```bash
gcloud storage buckets create gs://$BUCKET_NAME --project=$PROJECT_ID --location=$REGION
```

Enable object versioning on the bucket, because the Hopsworks chart checks for it before it installs and stops the install without it:

```bash
gcloud storage buckets update gs://$BUCKET_NAME --versioning
```

### Step 1.2: Create Service Account

Create a file named `hopsworksai_role.yaml` with the following content:

```yaml
title: Hopsworks AI Instances
description: Role that allows Hopsworks AI Instances to access resources
stage: GA
includedPermissions:
- storage.buckets.get
- storage.buckets.update
- storage.multipartUploads.abort
- storage.multipartUploads.create
- storage.multipartUploads.list
- storage.multipartUploads.listParts
- storage.objects.create
- storage.objects.delete
- storage.objects.get
- storage.objects.list
- storage.objects.update
- artifactregistry.repositories.create
- artifactregistry.repositories.get
- artifactregistry.repositories.uploadArtifacts
- artifactregistry.repositories.downloadArtifacts
- artifactregistry.tags.list
- artifactregistry.tags.delete
```

Execute the following gcloud command to create a custom role from the file:

```bash
gcloud iam roles create hopsworksai_instances \
  --project=$PROJECT_ID \
  --file=hopsworksai_role.yaml
```

Execute the following gcloud command to create a service account for Hopsworks AI instances:

```bash
gcloud iam service-accounts create hopsworks-ai-instances \
  --project=$PROJECT_ID \
  --description="Service account for Hopsworks AI instances" \
  --display-name="Hopsworks AI instances"
```

Execute the following gcloud command to bind the custom role to the service account:

```bash
gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:hopsworks-ai-instances@$PROJECT_ID.iam.gserviceaccount.com" \
  --role="projects/$PROJECT_ID/roles/hopsworksai_instances"
```

GKE also needs the Kubernetes Engine Default Node Service Account role on the service account, to write the logs and metrics of the nodes:

```bash
gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:hopsworks-ai-instances@$PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/container.defaultNodeServiceAccount"
```

### Step 1.3: Create a GKE Cluster

```bash
gcloud container clusters create $CLUSTER_NAME \
  --project $PROJECT_ID \
  --zone $ZONE \
  --machine-type n2-standard-8 \
  --disk-size 250 \
  --num-nodes 6 \
  --enable-ip-alias \
  --gateway-api=standard \
  --service-account hopsworks-ai-instances@$PROJECT_ID.iam.gserviceaccount.com \
  --scopes cloud-platform
```

`--gateway-api=standard` makes GKE install the Gateway API CRDs, which [Envoy Gateway][envoy-gateway], on by default, uses; the chart does not install its own on GKE, as described in [CustomResourceDefinitions][envoy-gateway-crds].

With `--scopes cloud-platform`, the roles of the service account decide what the nodes can access.
The default scopes only allow reading from Cloud Storage, and Hopsworks writes its data to the bucket.

The image builder, which installs libraries and builds custom environments, requests 70Gi of ephemeral storage.
GKE keeps about half of the boot disk for itself, so with the default 100 GB disk the builds never start, and the example uses 250 GB.

The Hopsworks pods request almost all the CPU of five n2-standard-8 nodes, so the example uses six nodes to leave room for user jobs and notebooks.

Once the creation process is completed, you should be able to access the cluster using the kubectl CLI tool:

```bash
kubectl get nodes
```

### Step 1.4: Create an Artifact Registry repository

Hopsworks allows users to customize images for Python jobs, Jupyter Notebooks, and (Py)Spark applications.
These images are stored in Artifact Registry, and the GKE cluster pushes project images to a repository there.

Create a Docker repository to store images:

```bash
gcloud artifacts repositories create $REPO_NAME \
  --project=$PROJECT_ID \
  --repository-format=docker \
  --location=$REGION
```

## Step 2: Setup Hopsworks for Deployment

### Step 2.1: Add the Hopsworks Helm repository

To obtain access to the Hopsworks helm chart repository, please [obtain](https://www.hopsworks.ai/try) an evaluation/startup licence.

Once you have the helm chart repository URL, replace the environment
variable $HOPSWORKS_REPO in the following command with this URL.

```bash
helm repo add hopsworks $HOPSWORKS_REPO
helm repo update hopsworks
```

### Step 2.2: Create Hopsworks namespace

```bash
kubectl create namespace hopsworks
```

### Step 2.3: Install the NGINX Ingress controller

The Hopsworks chart exposes the UI and the REST API through an Ingress of the `nginx` class.
Install the NGINX Ingress controller behind a GKE load balancer:

```bash
helm repo add ingress-nginx https://kubernetes.github.io/ingress-nginx
helm repo update ingress-nginx
helm install ingress-nginx ingress-nginx/ingress-nginx \
  --version 4.15.1 \
  --namespace ingress-nginx \
  --create-namespace \
  --set controller.service.type=LoadBalancer
```

Version 4.15.1 is the last release of ingress-nginx, which its maintainers have retired, and it is tested on Kubernetes versions up to 1.35.

Get the external IP address of the load balancer:

```bash
kubectl get service ingress-nginx-controller --namespace ingress-nginx
```

If `EXTERNAL-IP` shows `<pending>`, wait a minute and retry.
In your DNS provider, create an A record that maps the domain name you will use for Hopsworks, `HOST_DOMAIN` below, to this address.

### Step 2.4: Create helm values file

Below is a simplifield values.gcp.yaml file to get started which can be updated for improved performance and further customisation.
Replace `PROJECT_ID`, `REGION`, `REPO_NAME` and `BUCKET_NAME` with the values you exported in Step 1, `HOST_DOMAIN` with the domain name of Step 2.3, and `ADMIN_PASSWORD` with the password of the administrator account.
See the [Helm chart values reference][helm-chart-values-reference] for the full list of configurable values.

```yaml
global:
  _hopsworks:
    storageClassName: null
    cloudProvider: "GCP"
    managedDockerRegistery:
      enabled: true
      domain: "REGION-docker.pkg.dev"
      namespace: "PROJECT_ID/REPO_NAME"
      credHelper:
        enabled: true
        secretName: &gcpregcred "gcpregcred"

    minio:
      enabled: false

    # Backups are not supported on GCP.
    backups:
      enabled: false

hopsworks:
  variables:
    admin_password: "ADMIN_PASSWORD"
    docker_operations_managed_docker_secrets: *gcpregcred
    # GKE nodes pull from Artifact Registry with the node service account,
    # so project namespaces need no copied pull secret.
    docker_operations_image_pull_secrets: ""
  dockerRegistry:
    preset:
      usePullPush: false
      secrets:
        - *gcpregcred
  ingress:
    host: &host HOST_DOMAIN
    hosts:
      - *host
    tls:
      - hosts:
          - *host
        secretName: hopsworks-ingress-crypto-material

hopsfs:
  objectStorage:
    enabled: true
    provider: "GCS"
    gcs:
      bucket:
        name: "BUCKET_NAME"
        location: "REGION"

kserve:
  istio:
    envoyFilter:
      corsAllowedOrigins:
        - https://HOST_DOMAIN

# GKE owns the Gateway API CRDs: Envoy Gateway uses them instead of installing its own.
hw-envoy-gateway:
  gatewayApiCrds:
    enabled: false

# GKE nodes keep time with the metadata server: monitor the node clocks only.
docker-registry:
  nodeTimeSync:
    enabled: false
```

During the install, the chart issues the Ingress TLS certificate for `HOST_DOMAIN` from the Hopsworks certificate authority, so set the host before you install.
Browsers do not trust that authority, so they show a certificate warning.
The `corsAllowedOrigins` entry lets the Hopsworks UI call the model serving endpoints.
`docker-registry.nodeTimeSync.enabled: false` keeps the node clocks monitored without changing the nodes, as described in [Node Clock Synchronisation][node-time-sync].

`admin_password` sets the password of the administrator account, `admin@hopsworks.ai`.
Without it the password is `admin`, which is public, so set it before you install.
The value only takes effect on the first install; change the password in the UI after that.

The chart also creates a load balancer for each service that clients outside the cluster connect to, such as the Python client in a notebook outside Hopsworks: ArrowFlight, Kafka, MySQL, RDRS, OpenSearch, Trino, and the HopsFS NameNode and DataNodes.
GKE gives each of them an external IP address.
If every client runs inside the cluster, turn them off in the values file.
The MySQL and RDRS load balancers need their own switches, because the chart copies the global default into them and an override of the global value does not reach them:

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

The chart installs the [Office editor][office-editor-admin], in which project members edit Word, Excel and PowerPoint files in the browser.
To install without it, set `hopsworks.office.enabled: false` in the values file.

## Step 3: Deploy Hopsworks

Deploy Hopsworks in the created namespace.

```bash
helm install hopsworks hopsworks/hopsworks \
  --namespace hopsworks \
  --values values.gcp.yaml \
  --timeout=3600s
```

Check that Hopsworks is installing on your provisioned GKE cluster.

```bash
kubectl get pods --namespace=hopsworks

kubectl get svc -n hopsworks -o wide
```

Once all pods in the `hopsworks` namespace are running (about 20 minutes), open `https://HOST_DOMAIN` in your browser and log in as `admin@hopsworks.ai` with the password you set as `ADMIN_PASSWORD`.

## Step 4: Next steps

Check out our other guides for how to get started with Hopsworks and the Feature Store:

- Get started with the [Hopsworks Feature Store](https://colab.research.google.com/github/logicalclocks/hopsworks-tutorials/blob/master/quickstart.ipynb){:target="_blank"}
- Follow one of our [guides](../../user_guides/index.md)
