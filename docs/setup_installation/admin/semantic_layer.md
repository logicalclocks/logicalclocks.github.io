---
description: How Helm installs the Hopsworks Semantic Layer and how to leave it out, what runs where, the semantic gateway and its MetricFlow compiler processes, their values, memory and time limits, the readiness probe, the cluster variables, the metrics per build, the endpoints for clients outside the cluster, the storage of the query history, and the gateway's metrics.
---

# Semantic Layer { #semantic-admin }

The Semantic Layer compiles MetricFlow definitions written in YAML over feature groups, and answers MetricFlow SQL over REST and Arrow Flight SQL.
This page covers what it installs and how to configure it; [Semantic Layer Guides][semantic-layer-guides] cover its use.

## Install or leave it out { #semantic-admin-enable }

The semantic layer is:

- the `semantic-gateway` subchart, the semantic gateway;
- the Ingress that routes `/semantic-layer/` on the Hopsworks ingress hosts to the gateway;
- the backend and UI side: the cluster variable `semantic_layer_enabled` is `true`, and projects show **Semantic Layer** in their sidebar.

`global._hopsworks.semanticLayer.enabled` decides whether a release has it:

| Value | The release has the semantic layer |
| --- | --- |
| Unset (`null`), the default | On a full platform with Trino and the nginx ingress class: `global._hopsworks.full_platform` and `global._hopsworks.trino.enabled` are not `false`, and `hopsworks.ingress.ingressClassName` is `nginx` or unset. |
| `true` | Always. The install fails on a satellite (`global._hopsworks.full_platform: false`), which has no backend for it, and with Trino off, since the gateway runs its queries on Trino. |
| `false` | Never. |

A satellite and a release with Trino off install none of it by default.
With another ingress class, such as the AWS Load Balancer Controller or the OpenShift router, the default leaves out the Ingress and the backend side, while the gateway subchart, which cannot read the ingress class, is still installed and serves nothing.
The chart's `values.aws.yaml` and `values.openshift.yaml` therefore set `false`.
To serve the semantic layer behind another controller, set `true` and give the Ingress that controller's settings, see [Ingress annotations][semantic-admin-ingress].
With neither set, `helm install` and `helm upgrade` print a warning, `The semantic gateway runs but serves nothing`, that names both ways out.

To leave the semantic layer out:

```yaml
global:
  _hopsworks:
    semanticLayer:
      enabled: false
```

While it is off, the semantic layer endpoints answer 404 `SEMANTIC_LAYER_DISABLED`.

### Ingress annotations { #semantic-admin-ingress }

`hopsworks.semanticLayer.ingress.annotations` apply over `hopsworks.ingress.annotations`, so the main Ingress's access rules and load balancer settings hold for the semantic layer too.
Their defaults are nginx's: the gateway serves TLS only, so `backend-protocol: HTTPS`, read and send timeouts of 360 seconds, which a JSON answer needs since it sends nothing until its query ends, and a request body of at most 1 MiB.
With another ingress class, set that controller's equivalents there, its backend TLS setting first: for the AWS Load Balancer Controller, `alb.ingress.kubernetes.io/backend-protocol: HTTPS`; for the OpenShift router, `route.openshift.io/termination: reencrypt`.

## What runs where { #semantic-admin-components }

| Component | Runs in | Does |
| --- | --- | --- |
| Control plane | Hopsworks (Payara) | Semantic projects and their builds, sessions for the gateway, the definitions editor, tags, exports and their jobs, the query history and its cleaner. Its tables are in the `hopsworks` database in RonDB, and the compiled definitions of each build are files in the project's directory in HopsFS, which only Hopsworks reads and writes and which go with the project. |
| Semantic gateway | The Deployment `semantic-gateway`, 1 replica by default; set `semantic-gateway.replicas` to 2 or more to keep queries running through a pod's restart | Runs the MetricFlow compiler as child processes, see [The compiler processes][semantic-admin-compiler], builds the definitions for the control plane, compiles each query, runs it on Trino as the caller, and serves REST, Arrow Flight SQL and the result cache. It keeps no state of its own beyond memory. |
| Trino | The `trino` chart | Runs the SQL the gateway compiles, as the caller's own Trino user, see [Who a query runs as][semantic-overview-identity]. |
| Export jobs | Python jobs in each project, in the `python-feature-pipeline` environment | Write saved queries into feature groups, see [Metric exports][semantic-exports]. |
| Superset | The `superset` chart | Dashboards of metrics: each member's database connection of a project reads the gateway's Arrow Flight SQL port inside the cluster, at `semantic-gateway.<namespace>.svc.cluster.local:18446`, see [Dashboards in Superset][semantic-superset-dashboards]. |

The gateway's Service, `semantic-gateway`, has four ports:

| Port | Name | Serves |
| --- | --- | --- |
| 18443 | `public` | REST, behind the Ingress. |
| 18444 | `internal` | Hopsworks' compile and validation requests; not for clients. It asks for a client certificate of the cluster's CA and answers 403 to any but Payara's, `hopsworks.glassfish.service.<consul domain>`. |
| 18445 | `metrics` | Prometheus metrics and the probes, `/health` and `/ready`, in the release namespace. |
| 18446 | `flight` | Arrow Flight SQL. The Service keeps this port when `flightPort`, the port of the container and of the external load balancer, changes. |

All but `metrics` serve TLS with a certificate from the cluster's CA, the HopsworksCert `semantic-gateway`.
Prometheus and the gateway's probes read `metrics` over plain HTTP.

## Endpoints for clients outside the cluster { #semantic-admin-endpoints }

| Client | Reaches the gateway through | Configured by |
| --- | --- | --- |
| Python, the CLI, the UI, REST | `https://<hopsworks host>/semantic-layer/` | Nothing more: the Ingress on the Hopsworks ingress hosts. |
| Arrow Flight SQL: ADBC, JDBC, ODBC, BI tools | `grpc+tls://<load balancer>:18446` | `semantic-gateway.externalLoadBalancer`, see [The Flight SQL load balancer][semantic-connect-admin-lb]. |

```yaml
semantic-gateway:
  externalLoadBalancer:
    enabled: true
    hostname: semantic.hopsworks.example.com

hopsworks:
  variables:
    loadbalancer_external_domain_semantic_gateway: semantic.hopsworks.example.com
```

Set `externalLoadBalancer.hostname` at install: the gateway's certificate takes its names then, and keeps them on an upgrade unless the HopsworksCert `semantic-gateway` is deleted first.
The gateway signs query handles with a key from a Secret; [The signing key][semantic-connect-admin-signing-key] covers creating and rotating it.

## Semantic gateway values { #semantic-admin-gateway-values }

Under `semantic-gateway:`:

| Value | Default | Meaning |
| --- | --- | --- |
| `replicas` | `1` | Replicas of the Deployment; not rendered while `hpa.enabled`, which then uses it as its minimum. |
| `hpa.enabled`, `hpa.maxReplicas`, `hpa.targetCPUUtilizationPercentage` | `false`, `4`, `80` | Autoscale the Deployment on CPU. |
| `podDisruptionBudget.enabled`, `podDisruptionBudget.minAvailable` | `true`, `1` | Keep replicas available through voluntary disruptions, with more than one replica. |
| `resources` | requests `500m`, `3200Mi`; limits `2`, `5632Mi` | Resources of the gateway container, the compiler processes included, see [Memory][semantic-admin-memory]. |
| `jvmOptions` | `-XX:MaxRAMPercentage=36` | JVM options, as `JAVA_TOOL_OPTIONS`. |
| `queryTimeoutSeconds` | `300` | Seconds a query runs on Trino before the gateway cancels it. The Ingress read timeouts must be at least this plus the 30 seconds a query may wait for a slot. |
| `queryConcurrency` | `16` | Queries a replica runs at once; a query that finds no slot within 30 seconds gets 503. |
| `maxRows`, `maxJsonRows` | `1000000`, `100000` | Rows of an Arrow result and of a JSON result. |
| `maxJsonBytes` | `16777216` | Bytes of a JSON or CSV result, counted as JSON text; a larger result is refused with 413. Each query slot may hold one on the heap, counted at 4 times its size, see [Memory][semantic-admin-memory]. |
| `sessionCacheSeconds` | `60` | Seconds a replica keeps a caller's session before it asks Hopsworks again. |
| `flightPort` | `18446` | The Arrow Flight SQL port of the gateway and of its external load balancer; change `hopsworks.variables.semantic_gateway_flight_port` with it. Superset and other clients inside the cluster keep using port 18446 of the Service. |
| `flight.threads`, `flight.queuedCalls` | `64`, `256` | Arrow Flight SQL calls a replica runs at once, and calls that wait for a thread; a call past both is refused. |
| `flight.maxMessageBytes`, `flight.maxHeaderBytes` | `4194304`, `65536` | The largest request message and the largest header list of an Arrow Flight SQL call. |
| `compiler.processes`, `compiler.memoryLimitMb`, `compiler.maxBundles`, `compiler.threads`, `compiler.heavyThreads`, `compiler.maxPerCaller`, `compiler.cacheMaxBytes`, `compiler.admissionWaitSeconds`, `compiler.requestTimeoutSeconds`, `compiler.buildTimeoutSeconds` | `2`, `1536`, `64`, `8`, `2`, `4`, `67108864`, `5`, `60`, `110` | The compiler processes, see [The compiler processes][semantic-admin-compiler]. |
| `handleTtlSeconds` | `3600` | Seconds a Flight ticket or prepared statement stays valid. |
| `cache.maxBytes`, `cache.ttlSeconds`, `cache.entryMaxBytes`, `cache.dataVersionSeconds` | `268435456`, `300`, `8388608`, `30` | The [result cache][semantic-result-cache-admin]. |
| `arrowMemoryLimitBytes` | `null` | Arrow buffers a replica's queries hold at once; null is half the JVM heap. |
| `signingKey.existingSecret` | `null` | The Secret with the handle signing key; null has a hook Job create it, see [The signing key][semantic-connect-admin-signing-key]. |
| `ttlSecondsAfterFinished` | `null` | Seconds the signing key's hook Job is kept after it finishes; null is the global Job TTL. |
| `externalLoadBalancer.*` | `enabled: false` | The Flight SQL load balancer, off unless enabled: `enabled`, `class`, `annotations`, `managed`, `nodePort`, `nodeSelector`, `hostname`. |
| `networkPolicy.enabled` | `true` | The gateway's NetworkPolicy, which limits the gateway's traffic and who reaches each of its ports. Keep it on, on a CNI that enforces NetworkPolicies. |
| `image.registry`, `image.repository`, `image.tag`, `image.pullPolicy` | `null`, `hopsworks/semantic-gateway`, `null`, `null` | The gateway image; the tag defaults to the chart's version. |
| `nodeSelector`, `tolerations`, `topologySpreadConstraint` | empty | Scheduling; the global values apply when empty. |

A query holds its slot until it ends.
An Arrow Flight SQL client that cancels a statement's stream, or disconnects, cancels the statement's query on Trino at once, and the query history records it `CANCELLED`; a REST query whose client disconnected stops at the gateway's next write of its answer.
REST runs on 64 threads per replica, with up to 64 more requests waiting, and the internal port on 4 and 4: a request past both is answered 503 `SEMANTIC_LAYER_BUSY` at once, and counted in `semantic_gateway_requests_total{route="overflow"}`.

Under `hopsworks.semanticLayer`:

| Value | Default | Meaning |
| --- | --- | --- |
| `ingress.annotations` | HTTPS backend, 360 second read and send timeouts | Annotations of the Ingress for `/semantic-layer/`. Keep the read timeout at least `semantic-gateway.queryTimeoutSeconds` plus 30. |

## The compiler processes { #semantic-admin-compiler }

The gateway compiles with [MetricFlow v2](https://github.com/dbt-labs/metricflow/tree/v2), a Python library, which it runs as `compiler.processes` child processes in the gateway container, 2 by default: no second container and no other Service.

- The image holds the compiler in a Python virtual environment at `/srv/hops/semantic-compiler`, and the gateway starts `/srv/hops/semantic-compiler/bin/hopsworks-semantic-compiler` once per process when it starts.
- Each process listens on loopback only, and holds no credential: it compiles, and the gateway runs the SQL on Trino.
- It runs as the container's user, with the container's file system, the mounted TLS material and signing key included, and needs no writable home, so it runs under arbitrary user ids, as on OpenShift.
- Each build the gateway serves is loaded into one process, which its build id picks, and every request on that build goes there; a compile of a semantic project goes to the process its Hopsworks project's name picks.
  Each process keeps the `compiler.maxBundles` builds it used most recently.
- In each process, compiles of statements, searches, object lookups and catalogs run on `compiler.threads`; builds, loads of a build and a build's first catalog, which infers every type, run on `compiler.heavyThreads`, so heavy work never takes the threads of compiles.
- A request that finds no thread of its kind free within `compiler.admissionWaitSeconds` is refused, and the gateway answers it with 503 `SEMANTIC_LAYER_BUSY`, which clients retry; the process is not restarted for it, and the pod stays ready.
- One user has at most `compiler.maxPerCaller` requests to the compiler processes in flight on a replica, so one user cannot take every compile thread; a further request waits up to `compiler.admissionWaitSeconds` for one of them to end, then gets 503 `SEMANTIC_LAYER_BUSY`, whose message names the setting.
- The gateway keeps the processes' answers, compiled statements, saved queries, typed catalogs and the schemas a statement names, in a compile cache of `compiler.cacheMaxBytes` on the heap, so a statement compiled once on a build is not compiled again for any caller of that build.
  An answer is dropped when its process restarts or drops its build; a cached answer takes no compile thread and does not count against `compiler.maxPerCaller`.
- The compiler stops a compile after 15 seconds and refuses the statement, see [Limits][semantic-query-limits], and ends a build 10 seconds before `compiler.buildTimeoutSeconds`, as `INVALID` with a `BUILD_TOO_LARGE` issue, see [Validation rules][semantic-validation-rules].
- The gateway restarts a process when it exits, with a backoff, and when a request on it runs past `compiler.requestTimeoutSeconds` or `compiler.buildTimeoutSeconds`, which the limits above keep compiles and builds from reaching.
  Only that process restarts: the other processes keep their builds loaded and go on answering.
  A restart takes a few seconds, while the JVM keeps running and the requests on the restarting process's builds are answered 503 `SEMANTIC_LAYER_UNAVAILABLE`.

Each Hopsworks instance runs at most two background compiles at once, those the [staleness check][semantic-builds-triggers] starts; a check that finds no room compiles at a later check.
A background compile that ends `FAILED` is not run again for the same files for a minute, the pause doubling with each failure up to 30 minutes; a compile a member asks for, or a change of the files, ends the pause.

| `semantic-gateway` value | Environment | Default | Meaning |
| --- | --- | --- | --- |
| `compiler.processes` | `COMPILER_PROCESSES` | `2` | Compiler processes, from 1 to 16. Each has the threads, heavy threads and loaded builds below of its own, and an even share of `compiler.memoryLimitMb`. |
| `compiler.memoryLimitMb` | `COMPILER_MEMORY_LIMIT_MB` | `1536` | Address space, in MiB, the compiler processes may reserve together, split evenly between them: 768 MiB each by default, and at least 512 each. A process at its share drops the builds it has loaded, and loads each again when a query needs it. It counts against the container's memory limit, see [Memory][semantic-admin-memory]. |
| `compiler.maxBundles` | `COMPILER_MAX_BUNDLES` | `64` | Builds each process keeps loaded at once. Past it the least recently used build is dropped, and loaded again when a query needs it. |
| `compiler.threads` | `COMPILER_THREADS` | `8` | Compiles of statements, searches, object lookups and typed catalogs each process runs at once. |
| `compiler.heavyThreads` | `COMPILER_HEAVY_THREADS` | `2` | Builds, loads of a build and first catalogs of a build each process runs at once. |
| `compiler.maxPerCaller` | `COMPILER_MAX_PER_CALLER` | `4` | Requests to the compiler processes one user may have in flight on a replica: compiles, catalogs, saved query listings, searches and object lookups. A further request waits up to `compiler.admissionWaitSeconds` for one of them to end, then gets 503 `SEMANTIC_LAYER_BUSY`. At least 1. |
| `compiler.cacheMaxBytes` | `COMPILE_CACHE_MAX_BYTES` | `67108864` | Bytes of heap the compile cache takes, each answer counted at 10 times its size as text; 0 keeps none. It counts against the heap, see [Memory][semantic-admin-memory]. |
| `compiler.admissionWaitSeconds` | `COMPILER_ADMISSION_WAIT_SECONDS` | `5` | Seconds a request waits for a thread of its kind, or for a place under `compiler.maxPerCaller`, before it is refused with 503 `SEMANTIC_LAYER_BUSY`. From 1 to 118, and less than `compiler.buildTimeoutSeconds`. |
| `compiler.requestTimeoutSeconds` | `COMPILER_REQUEST_TIMEOUT_SECONDS` | `60` | Seconds the gateway waits for a process to compile a statement or answer a catalog, search or object lookup. On overrun the request fails with 504 and the gateway restarts that process. At least `compiler.admissionWaitSeconds` plus 20: the wait for a thread, the 15 seconds a compile may run, and 5 seconds for the answer. |
| `compiler.buildTimeoutSeconds` | `COMPILER_BUILD_TIMEOUT_SECONDS` | `110` | Seconds a build of a semantic project may take, and a request may wait for its build to load. The compiler ends a build 10 seconds before it; past it the build is `FAILED` and the gateway restarts the process that ran it. From 11 to 119, below the 120 seconds Hopsworks waits for a compile, a catalog or the saved queries. |

The gateway refuses to start, and the chart to render, with compiler values that break these rules, and the message names them.

The gateway's probes read the `metrics` port, 18445, over plain HTTP:

| Probe | Path | Answers |
| --- | --- | --- |
| Liveness | `/health` | 200 while the JVM runs, whatever the compiler processes do, so a compiler restart never restarts the container. |
| Readiness | `/ready` | 200 once every compiler process listens, a second or two after the gateway starts, and 503 while one starts or restarts. The probe starts 5 seconds after the container, runs every 10 seconds and fails the pod after 3 failures in a row, so a restart of a process of a few seconds keeps the pod in the Service's endpoints, while the requests on that process's builds answer 503 `SEMANTIC_LAYER_UNAVAILABLE`, and only a process that stays down takes the pod out. A busy compiler keeps the pod ready. |

The gateway logs each restart of a compiler process with its number and reason, such as `restarting semantic layer compiler 1: ...`, and the processes' own output with the prefix `compiler:`, so `kubectl -n hopsworks logs deployment/semantic-gateway` shows why a pod is not ready or a request answered 503.

## Memory { #semantic-admin-memory }

The defaults add up as follows, per replica:

| Part | Size | Set by |
| --- | --- | --- |
| Container memory limit | 5632 MiB | `resources.limits.memory` |
| JVM heap | 2028 MiB, 36% of the limit | `-XX:MaxRAMPercentage=36` in `jvmOptions` |
| Arrow buffers of the queries in flight, outside the heap | 1014 MiB, half the heap | `arrowMemoryLimitBytes` |
| The compiler processes | 1536 MiB, 768 MiB each | `compiler.memoryLimitMb`, split between `compiler.processes` |
| The JVM's own memory: classes, threads, buffers | The rest of the limit, about 1054 MiB | |
| Container memory request | 3200 MiB | `resources.requests.memory` |

The heap holds the result cache, 256 MiB (`cache.maxBytes`), the query history waiting to be sent, 64 MiB, the compile cache, 64 MiB (`compiler.cacheMaxBytes`), and a JSON or CSV answer in each query slot (`maxJsonBytes`, `queryConcurrency`), counted at 4 times its size as text, since its rows take several times that on the heap: 256 + 64 + 64 + 16 × 16 MiB × 4 = 1,408 MiB at the defaults, which fits the heap.
The gateway checks this sum against its heap when it starts, and refuses to start with a message that names the values when the sum is larger.

The memory request is what a replica holds between query peaks: the whole heap, which the JVM grows to under load and seldom gives back, 512 MiB of the JVM's own memory, and 324 MiB for each compiler process, the peak of one measured while four builds of 500 datasets ran in it at once: 2028 + 512 + 2 × 324 = 3188 MiB at the defaults.
The Arrow buffers and the rest of the compiler processes' address space are taken under load only, within the limit.

The compiler's memory grows with the definitions of the builds it keeps loaded.
For many or large semantic projects, whose queries wait while builds are loaded again, raise `compiler.memoryLimitMb`, and `resources.limits.memory` with it.
The heap, a share of the limit, grows with the limit, so raise `resources.requests.memory` by 36% of what the limit grows, and by 324 MiB for each compiler process added.
Each process needs at least 512 MiB of `compiler.memoryLimitMb`: with more processes, raise it to at least 512 × `compiler.processes`.
The heap, the Arrow buffers, half the heap, and the compiler processes must fit the limit with 512 MiB to spare for the JVM's own memory: with the default limit, `-XX:MaxRAMPercentage=50` leaves too little.
With the other defaults, set a memory limit of at least 4608 MiB.
With the default memory limit, `maxJsonBytes` fits up to about 25 MiB; a larger value needs a larger limit.

The chart refuses to render values that break either sum, or that leave a compiler process less than 512 MiB, with a message that names the values and the sizes: raise `resources.limits.memory`, or lower `cache.maxBytes`, `compiler.cacheMaxBytes`, `maxJsonBytes`, `queryConcurrency`, `compiler.memoryLimitMb`, `compiler.processes` or the heap's share in `jvmOptions`.
It reads the heap from the last `-Xmx` in `jvmOptions`, else the last `-XX:MaxRAMPercentage`, else the JVM's default of 25% of the limit, and the memory limit as bytes or a number with `Ki`, `Mi`, `Gi`, `Ti`, `k`, `M`, `G` or `T`.
A gateway whose heap runs out exits, and Kubernetes restarts the pod.

## Time limits and shutdown { #semantic-admin-time-limits }

| Value | Default | Meaning |
| --- | --- | --- |
| `httpRequestTimeoutSeconds` | `120` | Seconds a REST client has to send its request, from its first byte through the TLS handshake to the end of the body. A slower client loses its connection. |
| `httpResponseTimeoutSeconds` | `null` | Seconds an answer may take, from the end of the request to the last byte sent, the query included. Null is twice `queryTimeoutSeconds` plus the 30 seconds a query waits for a slot, plus 240: 900 at the defaults. The gateway refuses to start with a value below `queryTimeoutSeconds` plus 30. |
| `shutdownGraceSeconds` | `45` | Seconds the requests in flight get to finish when the pod is stopped. |

When a pod is stopped, as in a rolling update or a scale-down, it keeps serving for 5 seconds while it leaves the Service's endpoints; then the gateway stops accepting connections and Arrow Flight SQL calls, lets the requests in flight finish for `shutdownGraceSeconds`, sends the query history it holds for up to 10 seconds, and exits.
A request still running then loses its connection, and a client sends it again to reach another replica.
The chart sets the pod's `terminationGracePeriodSeconds` to `shutdownGraceSeconds` plus 30, which covers all three.
A gateway that cannot open one of its ports when it starts exits, so a pod that runs is serving on every port.

## Cluster variables { #semantic-admin-variables }

Set as `hopsworks.variables.<variable>` in the Helm values.
The chart writes them on every install and upgrade, so a change made on the [Cluster Configuration][cluster-configuration] page lasts only until the next `helm upgrade`:

| Variable | Default | Meaning |
| --- | --- | --- |
| `semantic_layer_enabled` | `"true"` | The backend and UI side; `true` while `global._hopsworks.semanticLayer.enabled`, `false` otherwise. Set it alone only for a gateway that runs elsewhere. |
| `semantic_layer_gateway_internal_url` | `""` | Where Payara sends compile requests; empty is the gateway's internal port in the release namespace. |
| `semantic_layer_gateway_cluster_url` | `""` | The gateway's public port for callers inside the cluster; empty is the `semantic-gateway` Service in the release namespace. |
| `superset_semantic_enabled` | `"true"` | The members' semantic connections in Superset and dashboards of metrics. |
| `semantic_layer_staleness_check_seconds` | `"30"` | How often, at most, a query checks whether a semantic project's files or feature groups changed, and compiles it. |
| `semantic_layer_builds_retained` | `"20"` | Builds kept per semantic project. |
| `max_metrics_per_build` | `"6000"` | The most metrics, saved queries and exports one build may define together, see [Metrics per build][semantic-admin-max-metrics]. |
| `semantic_gateway_flight_port` | `"18446"` | The Flight SQL port the connection details carry. |
| `loadbalancer_external_domain_semantic_gateway` | `null` | The Flight SQL load balancer's name in the connection details; set it to `semantic-gateway.externalLoadBalancer.hostname`. |
| `semantic_query_strip_details_after_days` | `"7"` | Days after which a record loses its request, SQL and error. |
| `semantic_query_cleaner_batch_size` | `"1000"` | Records the hourly cleaner strips per statement. |
| `semantic_layer_history_grace_seconds` | `"1200"` | Seconds after an app's [member token][semantic-apps-token] expired during which the gateway still records that member's query in the query history, from 0 to 86400: the gateway records a query once it has ended, which can be after its five-minute token expired. Unless 0, it must be at least the gateway's `httpResponseTimeoutSeconds` plus 100, 1000 at the defaults, or the chart refuses to render: raise it with `queryTimeoutSeconds` above 400 or `httpResponseTimeoutSeconds` above 1100. 0 turns it off, and a query that outlives its token is not recorded. |

### Metrics per build { #semantic-admin-max-metrics }

Hopsworks records a build's metrics, saved queries and exports in one RonDB transaction when the build finishes, with up to 5 operations for each of them and 2 more.
RonDB refuses a transaction of more operations than its `MaxDMLOperationsPerTransaction`, 32768 by default, so `max_metrics_per_build` bounds what one build defines: at its default, 6000, a build takes at most 5 × 6000 + 2 = 30002 operations.
A build past it ends `INVALID` with a single `TOO_MANY_METRICS` error that names the counts and the limit, see [Validation rules][semantic-validation-rules].

To allow larger builds, raise both in one `helm upgrade`, with `MaxDMLOperationsPerTransaction` at least 5 × `max_metrics_per_build` + 2:

```yaml
hopsworks:
  variables:
    max_metrics_per_build: "12000"

rondb:
  rondb:
    rondbConfig:
      MaxDMLOperationsPerTransaction: 60002
```

The chart refuses to render a `max_metrics_per_build` that does not fit, with a message that names both values, the largest variable that fits and the RonDB limit the variable needs.
Changing `MaxDMLOperationsPerTransaction` restarts the RonDB data nodes, and it cannot exceed `rondb.rondb.rondbConfig.MaxNoOfConcurrentOperations`, 65536 by default.

## Query history storage { #semantic-admin-history-storage }

The [query history][semantic-query-history] is the table `hopsworks.semantic_query`, in RonDB's disk tablespace `ts_1`, so the history takes little DataMemory.
Its keys, its indexed columns and the start time stay in memory; the request, the SQL and the error are on disk.
Disk columns have a fixed width, so each record reserves about 13,000 bytes of `ts_1`, and the default 16 GiB tablespace holds about 1.3 million records, or about 160,000 on a cluster installed before 5.3.1 with 2 GiB, next to the other tables that store columns on disk, such as feature groups with disk columns.

A record expires 30 days after its query started, by a time to live in the table's definition: RonDB stops returning it, and purges it.
At about 80,000 records per GiB, the history alone needs more than the default 16 GiB on a cluster that runs more than 40,000 queries a day, or more than 2 GiB at 5,000 a day: [grow `ts_1`][rondb-disk-storage-grow], or shorten the time to live.
Every query is recorded, those answered from the result cache included, so count each chart refresh of a Superset dashboard.

Change the time to live, in seconds, such as 14 days:

```sql
ALTER TABLE hopsworks.semantic_query COMMENT = 'NDB_TABLE=TTL=1209600@started';
```

When `ts_1` has no free extent, the history records that do not fit are lost, and the gateway counts them in `semantic_query_records_dropped_total`; queries keep running.
The `LowDiskDataFileExtents` alert fires when less than 20% of `ts_1` has been free for 5 minutes; [RonDB disk storage][rondb-disk-storage-watch] shows where to check the free space.

## Monitoring { #semantic-admin-monitoring }

The gateway's metrics port reports, among others:

| Metric | Meaning |
| --- | --- |
| `semantic_gateway_requests_total{route,status}` | HTTP requests on the public and internal ports by route and status; `route="overflow"` counts those refused with 503 because every thread was taken. |
| `semantic_gateway_requests_in_flight{class}`, `semantic_gateway_requests_waiting{class}` | Requests running and waiting: `compile`, the callers' requests to the compiler processes; `build`, builds and loads of a build, running only; `query`, queries holding or waiting for a query slot. |
| `semantic_gateway_compiler_up{process}` | 1 while compiler process `process`, from `0`, listens, else 0. |
| `semantic_gateway_compiler_restarts_total{process,reason}` | Ends of a compiler process other than by the gateway's shutdown: `timeout`, a request ran too long; `memory`, it ran out of address space; `exit`, it exited by itself; `start`, it did not start. |
| `semantic_gateway_compiler_request_seconds{route}` | A histogram of the requests to the compiler processes, answered or not, by route: `build`, `load`, `compile`, `catalog`, `saved_queries`, `search`, `objects`, `schemas` and `health`. |
| `semantic_gateway_compiler_busy_total{reason}` | Requests refused with 503 `SEMANTIC_LAYER_BUSY`: `compiler`, no thread within `compiler.admissionWaitSeconds`; `caller`, past `compiler.maxPerCaller`. |
| `semantic_gateway_compiler_bundle_loads_total{outcome}` | Loads of a build into a compiler process: `loaded`, `refused` for a build the compiler does not read, or `failed`. |
| `semantic_gateway_compiler_bundle_reloads_total` | Loads of a build into a compiler process that had loaded it before, since its last start, and dropped it: a steady rise means `compiler.maxBundles` or `compiler.memoryLimitMb` is too small for the builds in use. |
| `semantic_gateway_compile_cache_hits_total`, `semantic_gateway_compile_cache_misses_total`, `semantic_gateway_compile_cache_evictions_total`, `semantic_gateway_compile_cache_bytes` | The compile cache: answers it gave, answers the compiler gave, answers dropped for room, and the bytes it holds as counted against `compiler.cacheMaxBytes`. |
| `semantic_gateway_flight_requests_total{method,outcome}`, `semantic_gateway_flight_request_seconds{method}` | Arrow Flight SQL calls by method, such as `get_flight_info` or `do_get`, and gRPC status, such as `ok`, `cancelled` or `unavailable`, and a histogram of their duration. |
| `semantic_gateway_cache_hits_total`, `semantic_gateway_cache_misses_total` | Queries answered from the result cache, and cacheable queries that ran on Trino. |
| `semantic_query_records_sent_total` | Query history records sent to Hopsworks. |
| `semantic_query_records_dropped_total{reason}` | History records lost: `full`, `oversized`, `credential`, `failed` or `rejected`. |

The [result cache][semantic-result-cache-admin] lists its other metrics.

Where the semantic gateway is installed, the chart's Prometheus loads these alerts (group `SemanticGateway`):

| Alert | Severity | Fires when |
| --- | --- | --- |
| `SemanticGatewayCompilerRestarting` | warning | A compiler process restarted more than twice in 15 minutes; its builds are loaded again, and the gateway's log names the cause. |
| `SemanticGatewayCompilerDown` | critical | A compiler process has not listened for 5 minutes; the queries of its builds fail and the pod is not ready. |
| `SemanticGatewayCompilerBusy` | warning | Requests have been refused with 503 `SEMANTIC_LAYER_BUSY` for 15 minutes; `reason="compiler"` asks for more replicas or `compiler.processes`, `reason="caller"` for one caller's load to be found in the gateway's log. |
