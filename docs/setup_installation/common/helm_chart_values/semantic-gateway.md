# Semantic gateway values { #helm-values-semantic-gateway }

Values under `semantic-gateway` configure the service that compiles semantic projects and MetricFlow SQL with its MetricFlow compiler processes, runs the queries on Trino, and serves the REST and Arrow Flight SQL APIs.

The gateway runs the compiler as child processes in its own container, see [The compiler processes][semantic-admin-compiler]:

| Value | Default | Meaning |
| --- | --- | --- |
| `compiler.processes` | `2` | Compiler processes, from 1 to 16; each build is loaded in one of them, and an overrun restarts only its own. |
| `compiler.memoryLimitMb` | `1536` | Memory of the compiler processes together, in MiB, split evenly between them; at least 512 each. |
| `compiler.maxBundles` | `64` | Builds each process keeps loaded. |
| `compiler.threads` | `8` | Compiles and lookups each process runs at once. |
| `compiler.heavyThreads` | `2` | Builds and loads of a build each process runs at once. |
| `compiler.maxPerCaller` | `4` | Requests to the compiler processes one user may have in flight on a replica. |
| `compiler.cacheMaxBytes` | `67108864` | Bytes of compile answers each replica keeps on its heap; 0 keeps none. |
| `compiler.admissionWaitSeconds` | `5` | Seconds a request waits for a thread, or under `compiler.maxPerCaller`, before it is refused with 503 `SEMANTIC_LAYER_BUSY`. |
| `compiler.requestTimeoutSeconds` | `60` | Seconds the gateway waits for a compile or a lookup; at least `compiler.admissionWaitSeconds` plus 20. |
| `compiler.buildTimeoutSeconds` | `110` | Seconds a build of a semantic project may take, from 11 to 119; the compiler ends a build 10 seconds before it. |

A pod is ready once every compiler process listens, at `/ready` on the metrics port, and stays ready through a restart of a process of a few seconds.
`resources.limits.memory` holds the JVM heap, 36% of it by default (`jvmOptions`), the Arrow buffers, half the heap (`arrowMemoryLimitBytes`), the compiler processes' own limit, and at least 512 MiB for the JVM itself, so change them together; the chart refuses to render values that do not fit, see [Memory][semantic-admin-memory].
`resources.requests.memory`, 3200Mi, is below the limit: raise it by 36% of what the limit grows, and by 324 MiB for each compiler process added.

<!-- BEGIN GENERATED VALUES -->

_The values table is generated from the Hopsworks Helm chart during the documentation build._

<!-- END GENERATED VALUES -->
