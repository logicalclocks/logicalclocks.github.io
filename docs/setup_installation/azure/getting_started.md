# Azure - Getting started with AKS

Kubernetes and Helm are used to install & run Hopsworks and the Feature Store
in the cloud.
They both integrate seamlessly with third-party platforms such as Databricks,
SageMaker and KubeFlow.
This guide shows how to set up the Hopsworks platform in your organization's Azure account.

## Prerequisites

To follow the instruction on this page you will need the following:

- Kubernetes Version: Hopsworks can be deployed on AKS clusters running Kubernetes >= 1.33.0 and < 1.38.0.
- An Azure resource group in which the Hopsworks cluster will be deployed.
- The [azure CLI](https://learn.microsoft.com/en-us/cli/azure/install-azure-cli) installed and [logged in](https://docs.microsoft.com/en-us/cli/azure/authenticate-azure-cli).
- kubectl (to manage the AKS cluster)
- helm (to deploy Hopsworks)

### Permissions

The deployment requires cluster admin access to create ClusterRoles, ServiceAccounts, and ClusterRoleBindings in AKS.

A namespace is also required for deploying the Hopsworks stack.
If you don’t have permissions to create a namespace, ask your AKS administrator to provision one for you.

To run all the commands on this page, the user needs the *Owner* role on the Azure resource group, or *Contributor* together with *User Access Administrator*, because the commands create a custom role and role assignments.

You will also need a role such as *Application Administrator* in Microsoft Entra ID to create the service principal of Step 1.5.

## Step 1: Azure Kubernetes Service (AKS) Setup

### Step 1.1: Create an Azure Blob Storage Account

Create a storage account to host project data.
Ensure that the storage account is in the same region as the AKS cluster for performance and cost reasons:

```bash
az storage account create --name $STORAGE_ACCOUNT_NAME --resource-group $RESOURCE_GROUP --location $REGION
```

Also, create the corresponding container:

```bash
az storage container create --account-name $STORAGE_ACCOUNT_NAME --name $CONTAINER_NAME
```

### Step 1.2: Create an Azure Container Registry (ACR)

Create an ACR to store the images used by Hopsworks:

```bash
az acr create --resource-group $RESOURCE_GROUP --name $CONTAINER_REGISTRY_NAME --sku Basic --location $REGION

export ACR_ID=`az acr show --name $CONTAINER_REGISTRY_NAME --resource-group $RESOURCE_GROUP --query "id" --output tsv`
```

### Step 1.3: Create a User-Assigned Managed Identity

Create a user-assigned managed identity to grant AKS access to the storage account and container registry:

```bash
az identity create --name $UA_IDENTITY_NAME --resource-group $RESOURCE_GROUP

export UA_IDENTITY_PRINCIPAL_ID=`az identity show --name $UA_IDENTITY_NAME --resource-group $RESOURCE_GROUP --query principalId --output tsv`
export UA_IDENTITY_CLIENT_ID=`az identity show --name $UA_IDENTITY_NAME --resource-group $RESOURCE_GROUP --query clientId --output tsv`
export UA_IDENTITY_RESOURCE_ID=`az identity show --name $UA_IDENTITY_NAME --resource-group $RESOURCE_GROUP --query id --output tsv`
```

### Step 1.4: Grant permissions to the User-Assigned Managed Identity

Create a custom role definition with the minimum permissions needed to read and write to the storage account:

```bash
export STORAGE_ID=`az storage account show --name $STORAGE_ACCOUNT_NAME --resource-group $RESOURCE_GROUP --query "id" --output tsv`

az role definition create --role-definition '{
  "Name": "hopsfs-storage-permissions",
  "IsCustom": true,
  "Description": "Allow HopsFS to access the storage container",
  "Actions": [
    "Microsoft.Storage/storageAccounts/blobServices/containers/write",
    "Microsoft.Storage/storageAccounts/blobServices/containers/read",
    "Microsoft.Storage/storageAccounts/blobServices/write",
    "Microsoft.Storage/storageAccounts/blobServices/read",
    "Microsoft.Storage/storageAccounts/listKeys/action"
  ],
  "NotActions": [],
  "DataActions": [
    "Microsoft.Storage/storageAccounts/blobServices/containers/blobs/delete",
    "Microsoft.Storage/storageAccounts/blobServices/containers/blobs/read",
    "Microsoft.Storage/storageAccounts/blobServices/containers/blobs/move/action",
    "Microsoft.Storage/storageAccounts/blobServices/containers/blobs/write"
  ],
  "AssignableScopes": [
    "'$STORAGE_ID'"
  ]
}'

az role assignment create --role hopsfs-storage-permissions --assignee-object-id $UA_IDENTITY_PRINCIPAL_ID --assignee-principal-type ServicePrincipal --scope $STORAGE_ID
```

### Step 1.5: Create Service Principal for Hopsworks services

Create a service principal to grant Hopsworks applications with access to the container registry.
For example, Hopsworks uses this service principal to push new Python environments created via the Hopsworks UI.

```bash
export SP_PASSWORD=`az ad sp create-for-rbac --name $SP_NAME --scopes $ACR_ID --role AcrPush --years 1 --query "password" --output tsv`
export SP_USER_NAME=`az ad sp list --display-name $SP_NAME --query "[].appId" --output tsv`
export SP_RESOURCE_ID=`az ad sp list --display-name $SP_NAME --query "[].id" --output tsv`

az role assignment create --role AcrDelete --assignee-object-id $SP_RESOURCE_ID --assignee-principal-type ServicePrincipal --scope $ACR_ID
```

### Step 1.6: Create an AKS Kubernetes Cluster

Provision an AKS cluster with a number of nodes:

```bash
az aks create --resource-group $RESOURCE_GROUP --name $KUBERNETES_CLUSTER_NAME --network-plugin azure \
    --enable-cluster-autoscaler --min-count 1 --max-count 6 --node-count 6 --node-vm-size Standard_D8_v4 \
    --attach-acr $CONTAINER_REGISTRY_NAME \
    --assign-identity $UA_IDENTITY_RESOURCE_ID --assign-kubelet-identity $UA_IDENTITY_RESOURCE_ID \
    --enable-managed-identity --generate-ssh-keys
```

The Hopsworks pods request almost all the CPU of five Standard_D8_v4 nodes, so the example uses six nodes to leave room for user jobs and notebooks.

## Step 2: Configure kubectl

```bash
az aks get-credentials --resource-group $RESOURCE_GROUP --name $KUBERNETES_CLUSTER_NAME --file ~/my-aks-kubeconfig.yaml
export KUBECONFIG=~/my-aks-kubeconfig.yaml
kubectl config current-context
```

## Step 3: Create Secret for the Service Principal

### Step 3.1: Create Hopsworks namespace

```bash
kubectl create namespace hopsworks
```

### Step 3.2: Create secret

```bash
kubectl create secret docker-registry azregcred \
    --namespace hopsworks \
    --docker-server=$CONTAINER_REGISTRY_NAME.azurecr.io \
    --docker-username=$SP_USER_NAME \
    --docker-password=$SP_PASSWORD
```

## Step 4: Setup Hopsworks for Deployment

### Step 4.1: Add the Hopsworks Helm repository

To obtain access to the Hopsworks helm chart repository, please [obtain](https://www.hopsworks.ai/try) an evaluation/startup licence.

Once you have the helm chart repository URL, replace the environment
variable $HOPSWORKS_REPO in the following command with this URL.

```bash
helm repo add hopsworks $HOPSWORKS_REPO
helm repo update hopsworks
```

### Step 4.2: Install the NGINX Ingress controller

The Hopsworks chart exposes the UI and the REST API through an Ingress of the `nginx` class.
Install the NGINX Ingress controller behind an Azure load balancer:

```bash
helm repo add ingress-nginx https://kubernetes.github.io/ingress-nginx
helm repo update ingress-nginx
helm install ingress-nginx ingress-nginx/ingress-nginx \
  --version 4.15.1 \
  --namespace ingress-nginx \
  --create-namespace \
  --set controller.service.annotations."service\.beta\.kubernetes\.io/azure-load-balancer-health-probe-request-path"=/healthz
```

The annotation points the health probe of the Azure load balancer at `/healthz`, the path on which the controller answers.
Version 4.15.1 is the last release of ingress-nginx, which its maintainers have retired, and it is tested on Kubernetes versions up to 1.35.

Get the external IP address of the load balancer:

```bash
kubectl get service ingress-nginx-controller --namespace ingress-nginx
```

If `EXTERNAL-IP` shows `<pending>`, wait a minute and retry.
In your DNS provider, create an A record that maps the domain name you will use for Hopsworks, `HOST_DOMAIN` below, to this address.

### Step 4.3: Create helm values file

Below is a simplifield values.azure.yaml file to get started which can be updated for improved performance and further customisation.
See the [Helm chart values reference][helm-chart-values-reference] for the full list of configurable values.

```yaml
global:
  _hopsworks:
    storageClassName: null
    cloudProvider: "AZURE"
    managedDockerRegistery:
      enabled: true
      domain: "CONTAINER_REGISTRY_NAME.azurecr.io"
      namespace: "hopsworks"
      credHelper:
        enabled: false
        secretName: ""

    minio:
      enabled: false

    # Backups are not supported on Azure.
    backups:
      enabled: false

hopsworks:
  variables:
    admin_password: "ADMIN_PASSWORD"
    docker_operations_managed_docker_secrets: &azregcred "azregcred"
    docker_operations_image_pull_secrets: *azregcred
  dockerRegistry:
    preset:
      usePullPush: false
      secrets:
        - *azregcred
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
    provider: "AZURE"
    azure:
      storage:
        account: "STORAGE_ACCOUNT_NAME"
        container: "CONTAINER_NAME"
        identityClientId: "UA_IDENTITY_CLIENT_ID"

kserve:
  istio:
    envoyFilter:
      corsAllowedOrigins:
        - https://HOST_DOMAIN
```

During the install, the chart issues the Ingress TLS certificate for `HOST_DOMAIN` from the Hopsworks certificate authority, so set the host before you install.
Browsers do not trust that authority, so they show a certificate warning.
The `corsAllowedOrigins` entry lets the Hopsworks UI call the model serving endpoints.

`admin_password` sets the password of the administrator account, `admin@hopsworks.ai`.
Without it the password is `admin`, which is public, so set it before you install.
The value only takes effect on the first install; change the password in the UI after that.

The chart also creates a load balancer for each service that clients outside the cluster connect to, such as the Python client in a notebook outside Hopsworks: ArrowFlight, Kafka, MySQL, RDRS, OpenSearch, Trino, and the HopsFS NameNode and DataNodes.
AKS gives each of them a public IP address.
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

## Step 5: Deploy Hopsworks

Deploy Hopsworks in the created namespace.

```bash
helm install hopsworks hopsworks/hopsworks --namespace hopsworks --values values.azure.yaml --timeout=3600s
```

Check that Hopsworks is installing on your provisioned AKS cluster.

```bash
kubectl get pods --namespace=hopsworks

kubectl get svc -n hopsworks -o wide
```

Once all pods in the `hopsworks` namespace are running (about 20 minutes), open `https://HOST_DOMAIN` in your browser and log in as `admin@hopsworks.ai` with the password you set as `ADMIN_PASSWORD`.

## Step 6: Next steps

Check out our other guides for how to get started with Hopsworks and the Feature Store:

- Get started with the [Hopsworks Feature Store](https://colab.research.google.com/github/logicalclocks/hopsworks-tutorials/blob/master/quickstart.ipynb){:target="_blank"}
- Follow one of our [guides](../../user_guides/index.md)
