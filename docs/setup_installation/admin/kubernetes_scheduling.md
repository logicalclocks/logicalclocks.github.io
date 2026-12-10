---
description: Configure the node labels, priority classes and Kueue queues that Hopsworks projects can use.
---

# Kubernetes Scheduling { #admin-kubernetes-scheduling }

Hopsworks admins control which node labels and priority classes can be used in the Hopsworks cluster and in each project, and which Kueue queues new projects use.
How users apply them to jobs, notebooks and deployments is described in the [Scheduler][scheduler] guide.

## Affinity and priority classes { #admin-scheduler-affinity-and-priority-classes }

Hopsworks admins can control the affinity labels and priority classes available on the Hopsworks cluster from the `Cluster Settings -> Scheduler` page:

![Cluster Configuration - Node Labels and Priority Classes](../../assets/images/admin/scheduler/admin_cluster_scheduler.png)

Hopsworks Cluster can run within a shared Kubernetes Cluster.
The first configuration level is to limit the subset of labels and priority classes that can be used within the Hopsworks Cluster.
This can be done from the `Available in Hopsworks` sub-section.

!!! note "Permissions"

    In order to be able to list all the Kubernetes Node Labels, Hopsworks requires the following cluster role:

    ```yaml
    - apiGroups: [""]
      resources: ["nodes"]
      verbs: ["get", "list"]
    ```

    In order to be able to list all the Kubernetes Cluster Priority Classes, Hopsworks requires this cluster role:

    ```yaml
    - apiGroups: ["scheduling.k8s.io"]
      resources: ["priorityclasses"]
      verbs: ["get", "list"]
    ```

    If the roles above are configured properly (default behaviour), admins can only select values from the drop down menu.
    If the roles are missing, admins would be required to enter them as free text and should be careful about typos.
    Any typos here will be propagated in the other configuration and use levels leading to errors or misbehaviour when running computation.

Admins can also change node labels and priority classes in Kubernetes from this page, once the Helm values grant Hopsworks the permissions.
Both are off by default.

- **Node labels**, with `hopsworks.rbac.nodeLabels.edit: true`: **Label nodes** adds the label to the nodes you select and removes it from the unselected nodes where Hopsworks had set it.
  Running pods stay where they are, and labels set outside Hopsworks are read-only.
- **Priority classes**, with `hopsworks.rbac.priorityClasses.edit: true`: **New priority class** creates a class with a name, a value and a preemption policy; the value and the policy cannot be changed later.
  You can delete only the classes Hopsworks created, after you uncheck **Hopsworks** for them.

`hopsworks.rbac.nodeLabels.edit` gives Hopsworks the `patch` permission on all nodes.
Kubernetes RBAC cannot limit this permission to labels, so it also covers node taints.

## Queues { #admin-scheduler-queues }

Every new project gets automatic access to the default Hopsworks queue.
An administrator sets the default queues in `hopsworks.variables` of the Helm values: `kueue_project_default_cluster_queue` and `kueue_project_default_local_queue` for user jobs, and `kueue_system_jobs_cluster_queue` and `kueue_system_jobs_local_queue` for system jobs.
System jobs use the user job queues when their own are not set.
The chart writes these variables when Hopsworks is upgraded, so a value changed only in **Cluster settings** → **Configuration** goes back after an upgrade.

![Default queue for user and system jobs](../../assets/images/guides/project/scheduler/default_queue.png)

## Project configuration { #admin-scheduler-project-configuration }

Hopsworks admins can configure the labels and priority classes that can be used by default within a project.
This will be a subset of the ones configured for Hopsworks.
In the `Available in Project` sub-section of the `Cluster Settings -> Scheduler` page, shown in the first figure on this page, Hopsworks admins can configure the labels and priority classes available by default in any Hopsworks Project.

Hopsworks admins can also override the default project configuration on a per-project basis.
That is, Hopsworks admins can make certain labels and priority classes available only to certain projects.
This is done in the `Cluster settings` > `Projects` section, by clicking the pencil icon of the project and opening its `Kubernetes` tab:

![Custom Project Configuration - Node Labels and Priority Classes](../../assets/images/admin/scheduler/admin_project_scheduler.png)
