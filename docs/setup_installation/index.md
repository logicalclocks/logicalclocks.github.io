# Setup and Administration

This section covers installing Hopsworks on Kubernetes, in the cloud or on your own hardware, and running it afterwards; for the client libraries, see the [Client Installation Guide][client-installation-guide].
The guides follow a cluster's lifecycle: install, configure, add optional services, manage users and access, operate, then upgrade.

<!-- markdownlint-disable MD030 -->
<div class="grid cards hops-start" markdown>

-   :material-kubernetes:{ .lg .middle } **Start here**

    ---

    Every installation starts from the Hopsworks Helm chart repository, whose URL comes with your licence.
    Set `HOPSWORKS_REPO` to that URL and add the repository, then follow the getting started guide of your cloud, from an empty account to a running cluster with a first project.

    ```bash
    helm repo add hopsworks $HOPSWORKS_REPO
    helm repo update hopsworks
    ```

    [AWS][aws-getting-started-with-eks] · [Azure][azure-getting-started-with-aks] · [GCP][gcp-getting-started-with-gke]

</div>
<!-- markdownlint-enable MD030 -->

<div class="hops-task-index" markdown>

<div class="hops-task-group" markdown>
:material-cloud-outline:{ .hops-role-ico } Install
{ .hops-role-cap }

- [On-premises][hopsworks-on-premise-installation]
  Run Hopsworks on your own hardware, with the Hopsworks engineering teams.
- [Private registries and air gap][private-registry]
  Pull every image from your own registry, for a cluster without internet access.
- [Satellite clusters][satellite-clusters]
  Give some projects an online feature store of their own, isolated from the other projects' load.
- [Kueue][fresh-install]
  With Kueue, install it before Hopsworks, outside the Hopsworks release.
- [Helm chart values][helm-chart-values-reference]
  Every value of the Hopsworks chart and its subcharts.

</div>

<div class="hops-task-group" markdown>
:material-tune:{ .hops-role-ico } Configure
{ .hops-role-cap }

- [Configuration variables][cluster-configuration]
  View and change the cluster's configuration, with the full reference.
- [Envoy Gateway][envoy-gateway]
  Route model deployments through the Kubernetes Gateway API.
- [Dedicated node pools][dedicated-node-pools]
  Pin the Hopsworks services to node pools of their own.
- [Kubernetes scheduling][admin-kubernetes-scheduling]
  Node labels, priority classes and queues for each project.
- [HopsFS CSI driver][hopsfs-csi-driver]
  How HopsFS is mounted into jobs, notebooks and deployments.

</div>

<div class="hops-task-group" markdown>
:material-puzzle-outline:{ .hops-role-ico } Optional services
{ .hops-role-cap }

- [LLM Gateway][llm-gateway]
  One OpenAI-compatible endpoint for every LLM deployment of a project.
- [Query engine (Trino)][trino-admin]
  Monitor and manage the Trino cluster that runs queries for all projects.
- [Superset][superset]
  Manage the dashboards and data exploration service.
- [Semantic layer][semantic-admin]
  What the semantic layer installs and how to configure it.
- [Office editor][office-editor-admin]
  Let project members edit Word, Excel and PowerPoint files in the browser.

</div>

<div class="hops-task-group" markdown>
:material-account-group-outline:{ .hops-role-ico } Users and access
{ .hops-role-cap }

- [Cluster Settings][users-and-access]
  Where an administrator manages users, projects and access.
- [Authentication][authentication-methods]
  OAuth2 identity providers, LDAP and Kerberos.
- [Group to project mapping][group-to-project-mapping]
  Add the members of a Hopsworks, OAuth2 or LDAP group to a project.
- [Custom project roles][custom-project-roles]
  Project roles with some permissions removed.
- [IAM role chaining][aws-iam-role-chaining]
  Let projects assume AWS roles.

</div>

<div class="hops-task-group" markdown>
:material-shield-check-outline:{ .hops-role-ico } Operate
{ .hops-role-cap }

- [Cluster overview][hopsworks-cluster-overview]
  Platform health, Kubernetes resources, RonDB and resource recommendations; [cluster diagnostics][hopsworks-cluster-diagnostics] collects a support archive or starts a debug session.
- [Monitoring][services-dashboards]
  Service dashboards, exported metrics and service logs.
- [Alerts][configure-alerts]
  Cluster-wide alert receivers.
- [Audit logs][access-audit-logs]
  Who accessed what, with [service operations][service-operations] for the background operations of each service.
- [High availability and disaster recovery][high-availability-and-disaster-recovery]
  Replicated services, backup and restore.

</div>

<div class="hops-task-group" markdown>
:material-arrow-up-circle-outline:{ .hops-role-ico } Upgrade and uninstall
{ .hops-role-cap }

- [Upgrading Hopsworks][upgrading-hopsworks]
  What to do before and during each upgrade, one minor release at a time.
- [Upgrading with Helm 4][upgrading-with-helm-4]
  Upgrade a release with Helm 4, which applies manifests server-side.
- [AWS Kubernetes upgrades][aws-kubernetes-upgrade]
  Upgrade the Kubernetes version of an EKS cluster that runs Hopsworks.
- [Migration 3.X to 4.0][40-migration-guide]
  Python code, pipeline images and transformations from 3.x to 4.0.
- [Uninstalling Hopsworks][uninstalling-hopsworks]
  Remove a release and what Helm does not track.

</div>

</div>
