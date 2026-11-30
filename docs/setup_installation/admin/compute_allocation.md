---
description: Guarantee compute to departments and projects, and let them borrow idle capacity, with Kueue
---

# Compute Allocation

Compute Allocation sets how much CPU, memory and GPUs each department and project is guaranteed, and how much more it can borrow while the cluster has idle capacity.
Hopsworks applies the allocation as Kueue Cohorts and ClusterQueues.

## Prerequisites

The cluster runs Kueue and is installed with `global._hopsworks.kueue.queueModel: per_project` in the Helm values.
Set it when you install Hopsworks: a running cluster cannot be switched from the default `shared` model.

*Compute Allocation* then appears in the cluster settings sidebar, under *Infrastructure*.

## Set the allocation

On the *Allocations* tab, select the cluster, a department or a project to edit its allocation of each resource:

- **Configured** (cluster only): the capacity that the departments' guarantees come from.
  Lower it when the cluster loses nodes.
- **Guaranteed**: what the department or project always gets.
  A department's guarantee comes from the cluster, and a project's from its department.
- **Can borrow up to**: how much idle capacity it can use on top of its guarantee; empty means no limit.
- **Protected from lending**: the part of its guarantee that others cannot borrow.
- **Share weight**: who gets idle capacity first when borrowers compete.

Saving applies the change to Kueue.
If Kueue refuses part of it, Hopsworks keeps retrying and the *Audit* tab shows the operation.

## Monitor usage

- **Overview**: the guarantees of each department and project, what is reserved now, and what needs attention.
- **Workloads**: admitted and pending workloads; a pending workload waits for its project's guarantee or for idle capacity.
- **Analytics**: usage per project and department over time, and how much of it was borrowed.
- **Node pools**: the configured capacity of each pool against what its nodes can allocate.
- **Audit**: the changes Hopsworks applied to Kueue, with their state and attempts.
