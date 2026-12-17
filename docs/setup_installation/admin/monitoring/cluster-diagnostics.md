---
description: Collect a support archive or configure and use the Hopsworks admin debug terminal.
---

# Cluster diagnostics { #hopsworks-cluster-diagnostics }

Open **Cluster Settings** > **Overview** as a Hopsworks administrator.
Use **Collect logs** for a support archive and **Debug terminal** for an interactive diagnostic session when the terminal is enabled.

## Collect a support archive { #hopsworks-collect-logs }

1. Choose **Collect logs** in the Overview header.
2. When [satellite clusters][satellite-clusters] are in use, choose **Central** or a satellite that a project uses under **Cluster**.
   A satellite's bundle holds the logs, descriptions, events and volumes of the satellite's namespace and always its RonDB logs, since the satellite runs no Hopsworks services.
3. Select the time window and enable **RonDB logs** if the investigation needs them and the option is available.
4. Choose **Collect** and review the collection status.
   While it runs, the sheet shows the collector's current step and, during pod logs and pod descriptions, how many pods it has done.
   The progress bar is an estimate from the files the collector has written so far.
5. Choose **Download** when the archive is ready.
   If the bundle is partial, review the reads the collector could not perform.

The cluster shares one bundle across administrators.
Coordinate with other administrators before canceling a collection or deleting an archive.
Download the bundle before it expires.
The server ends a download that cannot write to the connection for 30 seconds and may end one that runs past 15 minutes, so a large bundle over a slow connection may not finish downloading.
An operator with `kubectl` access to the install namespace can copy the archive from the collection pod instead, and compare its `sha256sum` with the SHA-256 the sheet shows:

```bash
kubectl -n <namespace> cp -c collector admin-log-bundle:/tmp/bundles/bundle.tar.gz bundle.tar.gz
```

If the collection exceeds the size limit, select a shorter time window and retry.
The defaults are a two-hour pod lifetime, including collection and download, and a 2 GiB size limit.
Set `hopsworks.adminDebug.sessionHours` and `hopsworks.adminDebug.bundleMaxSize` in Helm to change those limits.
The collection pod takes its requests and limits from `hopsworks.adminDebug.logBundleResources`, with a CPU limit of 2 and a memory limit of 2 GiB by default.
If a collection fails because the collector ran out of memory, raise `admin_log_bundle_memory_limit` in Cluster Settings > Configuration and collect again.
The new value can take up to 10 minutes to apply.
A Helm upgrade or a restart of the `hopsworks-ca` pod resets it from `hopsworks.adminDebug.logBundleResources.limits.memory`, so set that value to keep the change.
The debug terminal pods take theirs from `hopsworks.adminDebug.resources`, with a CPU limit of 2 by default.

Collection runs in a dedicated pod using the Hopsworks service account.
For a custom role, check that the account can list and create pods, `get`, `watch` and `delete` the `admin-log-bundle` pod, read pod logs, and use the `pods/exec` subresource for archive status and download.
The collection pod runs in the install namespace for a satellite's bundle too; collecting a satellite also needs the account to list pods, read pod logs and use `pods/exec` in the satellite's namespace.
The collector's permissions determine which additional Kubernetes objects it can include.

Treat the archive as sensitive.
It contains logs, resource descriptions, events and volume descriptions from the Hopsworks namespace only, and the node list with each node's usage.
Resource descriptions show literal environment values, and logs hold whatever applications wrote, credentials included.
Review the archive before sharing it and use your organization's secure support channel.

## Configure the debug terminal { #hopsworks-configure-debug-terminal }

The terminal is off by default.
Enable it with `global._hopsworks.adminDebug.enabled` in the Hopsworks Helm values, and keep the service account name empty to run the shell without a Kubernetes service account token.

```yaml
global:
  _hopsworks:
    adminDebug:
      enabled: true
hopsworks:
  adminDebug:
    serviceAccountName: ""
```

Enabling the terminal adds an OpenSearch identity for it and disabling it removes that identity, and each switch rolls OpenSearch once.

To provide Kubernetes access from the shell, deploy a dedicated service account in the Hopsworks release namespace and set `hopsworks.adminDebug.serviceAccountName` to its name.
Grant that account only the permissions you intend to give everyone who uses the debug terminal.
End existing debug sessions before changing this setting, then roll out both the Hopsworks admin and instance deployments before opening new sessions.

The terminal has no database account.
Check RonDB node capacity and table allocation on the [RonDB overview][cluster-overview-rondb].

## Start and stop a debug session { #hopsworks-use-debug-terminal }

1. In **Overview**, choose **Debug terminal** from the sidebar.
2. Choose a session length and select **Start debug terminal**.
3. Use `hw-help` in the shell to list the available diagnostic commands.
4. Stop the session from the page when you finish.

Each administrator has a separate session pod with a maximum lifetime set by `hopsworks.adminDebug.sessionHours`, two hours by default.
The shell can reconnect while the session is still running.
Terminal output is audited, so keep secrets out of commands and output.

For deployment prerequisites, see [Debug terminal credentials on upgrade][upgrade-debug-terminal-credentials].
