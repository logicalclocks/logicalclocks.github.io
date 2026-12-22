# Semantic gateway values { #helm-values-semantic-gateway }

Values under `semantic-gateway` configure the service that compiles semantic projects and MetricFlow SQL with its MetricFlow compiler process, runs the queries on Trino, and serves the REST and Arrow Flight SQL APIs.

The gateway runs the compiler as a child process in its own container, see [The compiler process][semantic-admin-compiler]:

| Value | Default | Meaning |
| --- | --- | --- |
| `compiler.memoryLimitMb` | `1536` | Memory of the compiler, in MiB. |
| `compiler.maxBundles` | `64` | Builds the compiler keeps loaded. |
| `compiler.threads` | `8` | Compiles and lookups the compiler runs at once. |
| `compiler.heavyThreads` | `2` | Builds and loads of a build the compiler runs at once. |
| `compiler.admissionWaitSeconds` | `5` | Seconds a request waits for a thread before it is refused with 503 `SEMANTIC_LAYER_BUSY`. |
| `compiler.requestTimeoutSeconds` | `60` | Seconds the gateway waits for a compile or a lookup; at least `compiler.admissionWaitSeconds` plus 20. |
| `compiler.buildTimeoutSeconds` | `110` | Seconds a build of a semantic project may take, from 11 to 119; the compiler ends a build 10 seconds before it. |

A pod is ready once the compiler listens, at `/ready` on the metrics port, and stays ready through a restart of the compiler of a few seconds.
`resources.limits.memory` holds the JVM heap, 36% of it by default (`jvmOptions`), the Arrow buffers, half the heap (`arrowMemoryLimitBytes`), the compiler's own limit, and at least 512 MiB for the JVM itself, so change them together; the chart refuses to render values that do not fit, see [Memory][semantic-admin-memory].

<!-- BEGIN GENERATED VALUES -->

_The values table is generated from the Hopsworks Helm chart during the documentation build._

<!-- END GENERATED VALUES -->
