---
description: How RonDB stores disk columns in the tablespace ts_1, how to watch its free space, and how to grow it with more data files
---

# RonDB disk storage { #rondb-disk-storage }

## Introduction

RonDB stores disk columns in tablespaces, in data files on the volume of each RonDB data node.
The RonDB chart creates the tablespace `ts_1`.
It holds the [query history of the semantic layer][semantic-admin-history-storage] and the traces of model deployments, and, unless the configuration variable `featurestore_online_tablespace` names another tablespace, the disk columns of online feature groups and the spans of the [LLM Gateway][llm-gateway].

At install, `ts_1` gets `ts_1_data_file_0.dat` and one more data file per entry of `rondb.rondb.rondbConfig.InitialTablespaceAdditionalDataFilesGiB`, which is empty by default.
File 0 has `rondb.rondb.rondbConfig.InitialTablespaceSizeGiB` GiB when that is above 0, else `rondb.rondb.resources.requests.storage.diskColumnGiB` (16 GiB by default, and 2 GiB on a cluster installed before 5.3.1).
RonDB cannot resize a data file in use, so `ts_1` grows by adding data files.
Every data file of `ts_1` has the extent size `ts_1` was created with, `rondb.rondb.rondbConfig.InitialTablespaceExtentSizeMiB`: 1 MiB on a cluster installed with 5.3.0, 5.0.16 or later, and 16 MiB on one installed with an earlier release.
A table with rows in disk columns takes at least one extent for each of its partitions.

## Watch the free space { #rondb-disk-storage-watch }

Under **Disk data**, the **RonDB** page of the [cluster overview][cluster-overview-rondb] shows each tablespace with its used, free and total space and a row per data file.
Its **Alerts** page reports the known issue **RonDB tablespace below 20% free** while a tablespace has less than 20% free.

Two alerts watch `ts_1`, summed over its data files:

| Alert | Fires when |
| ----- | ---------- |
| `LowDiskDataFileExtents` | less than 20% of `ts_1` has been free for 5 minutes |
| `OutOfDiskDataFileExtents` | less than 10% of `ts_1` has been free for 1 minute |

When `ts_1` has no free extent left, inserts that need new space in it fail.
Deleted and expired rows free space only for later rows of the same table; dropping or truncating a table returns its space to the tablespace.

## Grow the tablespace { #rondb-disk-storage-grow }

Set the new data files in the values of the Hopsworks chart and upgrade.
For example, a cluster installed with 2 GiB, the default before 5.3.1, grows by 14 GiB to 16 GiB with:

```yaml
rondb:
  rondb:
    rondbConfig:
      InitialTablespaceSizeGiB: 2
      InitialTablespaceAdditionalDataFilesGiB: [14]
    resources:
      requests:
        storage:
          diskColumnGiB: 16
```

- `InitialTablespaceSizeGiB` is the size of `ts_1_data_file_0.dat` on the running cluster.
- `InitialTablespaceAdditionalDataFilesGiB` lists one size in GiB per added data file, named `ts_1_data_file_1.dat` and up.
  Later growth appends to the list.
  The list takes at most 32 entries, because the RonDB management server refuses a configuration line longer than 1023 characters and the chart writes all data files on one line, so grow in few, large steps.
  Past 32 files, `ts_1` grows only through a backup and a [restore into a new cluster][rondb-disk-storage-restore] whose values list fewer, larger files.
  RonDB cannot remove or resize a data file in use, so the data file Job fails an upgrade that changes or leaves out the entry of an existing file: keep every entry.
  An emptied list is not refused, because it runs no data file Job: `ts_1` keeps its files, and a restore from those values creates a smaller tablespace.
- `diskColumnGiB` must hold `ts_1_data_file_0.dat` and every listed file, or the chart refuses to render.

Before the upgrade, grow every RonDB data node volume to the size these values need, as the [RonDB documentation](https://docs.rondb.com/rondb_helm/#growing-the-disk-data-tablespace) describes.
The data files share the volume `rondb-ndbmtd-node-group-<g>-<r>` with the other files of the data node, unless `rondb.rondb.resources.requests.storage.classes.diskColumns` gives them the volume `rondb-ndbmtd-dc-node-group-<g>-<r>`.
With Helm, the upgrade refuses before any change while a volume is too small, and its message names the volume and the parts of the size it needs.
Once the list is set, every upgrade runs this check, and the size of a shared volume also counts the local checkpoints and the redo, undo and log sizes, so an upgrade that raises `rondb.rondb.resources.limits.memory.ndbmtdsMiB` or a log size can be refused too until the volumes are grown.
Under Argo CD, keep `rondb.rondb.resources.requests.storage.ndbmtdGiB` as installed and, when the data files have a volume of their own, set `diskColumnVolumeGiB` to that volume's installed size: Argo CD takes the volume claim templates of the RonDB StatefulSets from the values, and a sync fails when they change.
Argo CD skips the volume check before the change, so grow the volumes first: a file that does not fit fails the data file Job after the sync with NDB error 1509, on a shared volume with free space it takes space the other data node files are sized for, and an in-place restore whose list does not fit stops at its initial start.
Argo CD renders the RonDB chart as a new install unless `global._hopsworks.mode` is `upgrade`: set it once Hopsworks is installed, or a sync publishes the list and adds no data file.
Sync the whole application: the data file Job is a hook, and a sync of selected resources runs no hooks, so it adds no data file.

A change to the list restarts only the RonDB management server: the data nodes and MySQL servers keep running.
The Job `rondb-tablespace-data-files` then adds the missing data files online.
Give `helm upgrade` a `--timeout` that covers the file writes, since Helm waits for the Job only that long.
When the timeout runs out first, Helm reports the upgrade as failed while the Job keeps running, which `kubectl get job rondb-tablespace-data-files` shows.
Let the Job finish before upgrading again, because the next upgrade deletes it, even in the middle of a write.
Running the upgrade again with the same values completes an upgrade that failed part way.
The RonDB StatefulSets keep the volume size of the installation for data replicas added later: before adding one, recreate them with the grown size as the RonDB documentation describes.

Data files added to `ts_1` by hand with `ALTER TABLESPACE ... ADD DATAFILE` must be the first entries of the list, in the order of their names and with their sizes, because the Job refuses data files the list does not name.
A data file added by hand under another name than `ts_1_data_file_<n>.dat`, or with a size that is not a whole number of GiB, blocks growth through these values: contact support for such a cluster.

The chart manages only `ts_1`.
Grow another tablespace, such as one created for `featurestore_online_tablespace`, from a MySQL server with `ALTER TABLESPACE <name> ADD DATAFILE '<file>' INITIAL_SIZE = <n>G ENGINE ndbcluster`, once the data node volumes have room for the file.

## Restore into a new cluster { #rondb-disk-storage-restore }

A [restore into a new cluster][new-cluster-restore] creates `ts_1` from the values of the new cluster, not from the backup.
Give it the same `InitialTablespaceSizeGiB`, `InitialTablespaceAdditionalDataFilesGiB`, `InitialTablespaceExtentSizeMiB` and `diskColumnGiB` as the backed-up cluster, or a `ts_1` at least as large with an extent size no larger, so that the restored disk columns fit: every table fragment with rows on disk takes at least one extent.
