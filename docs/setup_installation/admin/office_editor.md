---
description: Turn off or size the Office editor, in which project members edit Word, Excel and PowerPoint files in the browser
---

# Office Editor { #office-editor-admin }

With the Office editor, project members open the `.docx`, `.xlsx` and `.pptx` files of a project in an editor in the browser, from the file browser, and edit one document together.
It is on by default.
Turned off, a Hopsworks installation includes none of it: no editor image is pulled or listed for mirroring, and the About page does not list Euro-Office.
[Edit Office Documents][office-editor] describes it for members.

## Turn it on or off { #office-editor-enable }

The chart turns the editor on, except on a cluster where the [requirements][office-editor-requirements] say it keeps the editor off.
To turn it off, set `hopsworks.office.enabled` to `false` in the values file of the installation:

```yaml
hopsworks:
  office:
    enabled: false
```

- **On a new installation**, add it before `helm install`.
- **On an upgrade from 5.3**, add it to the values of the upgrade to 5.4, see [Office editor][upgrade-54-office-editor] in the upgrade guide.
- **On a running cluster**, add it and run `helm upgrade` with the chart version that is installed.

Keep the value in the file, because an upgrade without it turns the editor on again.

Turn the editor on and off with this value and not by changing `enable_office` on the configuration page, because the chart writes `enable_office` again on every upgrade and also installs what the editor's pods need on a cluster with [Kyverno][office-editor-requirements].

The values are under `hopsworks.office`, and while the editor is on the chart writes each one to the [configuration variable][cluster-configuration] named beside it on every install and upgrade.
With the editor off it writes only `enable_office`.

| `hopsworks.office` value | Variable | Default | Meaning |
| --- | --- | --- | --- |
| `enabled` | `enable_office` | `true` | Opens `.docx`, `.xlsx` and `.pptx` files from the file browser in the editor, and lets Hopsworks start editors. |
| `host` | `office_host` | empty | Host name the editor is served on, see [Give the editor its own host name][office-editor-host]. Empty serves it on the Hopsworks address. |
| `tlsSecretName` | | empty | Secret with the certificate of `host`, see [Give the editor its own host name][office-editor-host]. |
| `image` | `office_image` | `office` | Name of the editor's image, under the `hopsworks` project of the image registry. |
| `tag` | `office_image` | `0.1` | Tag of the editor's image, written to the variable together with the registry and the name. |
| `extensions` | `office_extensions` | `docx,xlsx,pptx` | Comma-separated file types the file browser opens in the editor, out of the three the editor opens. |
| `maxFileSizeMb` | `office_max_file_size_mb` | `100` | Largest file, in MB, that the editor opens or writes. |
| `idleTimeoutMinutes` | `office_idle_timeout_minutes` | `30` | Minutes without use after which Hopsworks stops a project's editor. |
| `resources.cores` | `office_cores` | `0.5` | CPU request of the editor container, which has no CPU limit. |
| `resources.memoryMb` | `office_memory_mb` | `2048` | Memory request and limit of the editor container, in MB. |
| `converterWorkers` | `office_converter_workers` | `2` | Converter processes in an editor. |
| `maxVersions` | `office_max_versions` | `200` | Earlier versions kept per document for the [version history][office-editor-versions], oldest removed first; `0` keeps none. |

A running editor keeps the image, file types, size limit, resources, converter workers and version limit it started with until it stops, and changed values apply to the editors started afterwards.

With `enabled` set to `false` on a running cluster, the file browser no longer opens files in the editor, Hopsworks refuses requests to editors, and it stops the running editors.
Before an editor stops, it saves the open documents, waiting up to a minute.
A save that fails or does not finish in that time is reported in the Hopsworks server log.

## Give the editor its own host name { #office-editor-host }

The editor can have a host name of its own, so that browsers treat its pages as another site origin than the Hopsworks UI.
Set it for clusters that have a DNS name:

```yaml
hopsworks:
  office:
    host: office.hopsworks.example.com
```

The name needs:

- **The domain of the Hopsworks UI.**
  With the UI at `hopsworks.example.com`, use a name under `example.com`.
  Browsers do not send the editor's session cookie to a name under another domain, and the chart refuses the name of the UI itself.
- **A DNS record** to the same address as the UI.
  The editor is reached on the same port as the UI.
- **A certificate that members' browsers trust.**
  A page inside another page cannot ask a member to accept a certificate, so the editor stays empty with one that is not trusted.
  Name the secret that holds it in `hopsworks.office.tlsSecretName`.
  Without one, and with TLS on the UI's ingress, the chart uses a certificate from the Hopsworks certificate authority, which browsers trust only where that authority was added to them.

With an ingress enabled, the chart adds the ingress `<release>-office`, which sends only `/hopsworks-api/office/` of that name to Hopsworks.
When you route to Hopsworks in another way, such as through a load balancer of your own, send the name to the same backend and keep the `Host` header.
The chart also adds the name to the UI's content security policy.

Hopsworks then serves the editor on that name only, and nothing else there.
The UI opens a session of 15 minutes for the editor and renews it while a document is open, so a member who logs out loses the editor within 15 minutes.
**Open in a new tab** opens the document's page in Hopsworks, with the editor in it.

## What runs { #office-editor-pod }

Hopsworks runs at most one editor per project, which the project's members share.
It starts the editor when a member opens the first file, and stops it after `idleTimeoutMinutes` without use.
An editor is one pod in the project's namespace:

- The `office` container runs the `hopsworks/office` image, which is built on the Euro-Office 9.3.9 document server and is about 1.2 GB compressed.
- The HopsFS mount sidecar serves the project's files to the editor at `/hopsfs`, as the member who started the editor.
  Every member's saves are written through that mount, see [Who a save is written as][office-editor-identity].

The first editor on a node waits for the image to be pulled.
Members' browsers reach an editor through Hopsworks, under `/hopsworks-api/office/` on the Hopsworks address or on the [editor's own host name][office-editor-host], over HTTP and WebSocket.

The first editor of a project is ready about ten seconds after a member opens a file, once its node has the image.

### When Kubernetes stops the pod { #office-editor-pod-stop }

When a node is drained or the pod is evicted, the editor saves the open documents before the pod ends, waiting up to a minute, within a termination grace period of 90 seconds.
A `FailedPreStopHook` event on the pod says that a document was not saved.
The members who had documents open see that the editor stopped, and the next file opened starts another.
A pod that is killed without that wait, such as one that runs out of memory or whose node fails, loses the changes made since the last save, at most about five minutes for a document being edited.

### Logs { #office-editor-logs }

The `office` container's log has the output of the document server, its converter and the Hopsworks connector:

```bash
kubectl logs -n <project namespace> -l office-server=true -c office
```

RabbitMQ runs in the same container and starts beside the document server, so connection errors marked `[AMQP]` in the first seconds of the log are expected.

## Private registries and air gap { #office-editor-registry }

The editor's image takes its registry from `global._hopsworks.imageRegistry`, like the other Hopsworks images.
The rendered chart names the image in the `office_image` variable only while the editor is on, so make the list under [Images to mirror][private-registry-images] with the values files of the installation: it includes the image unless they turn the editor off.

## Resources { #office-editor-resources }

Each running editor requests `resources.cores` CPU and `resources.memoryMb` of memory for the `office` container.
The HopsFS mount sidecar adds its own CPU and memory request, as it does in a Jupyter server: 1 CPU and a memory limit of 1024 MB with the chart's defaults (`kube_scheduling_hopsfsmount_cpu_requests`, `kube_scheduling_hopsfsmount_memory_limits_mb`).
In a test with the default two converter workers, an editor used about 700 Mi of memory after a document was edited.
Each converter process adds to the editor's memory use, so raise `resources.memoryMb` together with `converterWorkers`.

Every version the version history keeps is a whole copy of the document in the project, counted against the project's storage quota.
A 5 MB presentation saved 200 times takes 1 GB, so lower `maxVersions` where documents are large and saved often.

Both containers count towards the project's resource quota, if it has one.
A member whose editor has to wait for resources, or is refused them, sees the reason in the editor's tab.

## Requirements { #office-editor-requirements }

- **The HopsFS mount for workloads and the HopsFS CSI driver**, `hopsworks.hopsfsMount.enabled` and `global._hopsworks.csi.enabled`, both `true` by default.
  The editor reads and writes files only through the mount, so the chart keeps the editor off without either of them.
  [HopsFS CSI Driver][hopsfs-csi-driver] describes the driver.
- **Project pod admission**, `global._hopsworks.projectPodSecurity.enabled`, `true` by default.
  The chart keeps the editor off without it.
- **A cluster that admits a root container.**
  The `office` container runs as root, in an unprivileged container with a reduced set of capabilities, so OpenShift is not supported in this version and a project namespace that enforces the `restricted` Pod Security level refuses the editor's pod.
  On a cluster that enforces Kyverno's restricted policies (`global._hopsworks.kyverno.enabled`), the chart adds a policy exception for the editor's pods while the editor is on.
  The chart keeps the editor off on OpenShift, which it recognises by `global._hopsworks.openshift.enabled` being `true` or `global._hopsworks.securityContextEnabled` being `false`, as `values.openshift.yaml` sets it.
- **A network plugin that enforces NetworkPolicies**, for the boundary between projects described under [Who can reach an editor][office-editor-access].

## Who can reach an editor { #office-editor-access }

- **Project members, through the Hopsworks UI.**
  Hopsworks admits only current members of the editor's project, so an administrator who is not a member of the project is refused.
- **Pods in the project's namespace.**
  A project's namespace is shared by its members, and its pods can connect to the project's editor on the network.
- **Other projects are kept out** by the project network policy, which Hopsworks creates in every project namespace (`hopsworks.variables.project_namespace_network_policy_enabled`, `true` by default).
