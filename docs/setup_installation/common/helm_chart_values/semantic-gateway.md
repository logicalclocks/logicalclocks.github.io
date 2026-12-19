# Semantic gateway values { #helm-values-semantic-gateway }

Values under `semantic-gateway` configure the service that compiles semantic projects and MetricFlow SQL with its MetricFlow compiler process, runs the queries on Trino, and serves the REST and Arrow Flight SQL APIs.

The gateway runs the compiler as a child process in its own container, see [The compiler process][semantic-admin-compiler]:

| Value | Default | Meaning |
| --- | --- | --- |
| `compiler.memoryLimitMb` | `1536` | Memory of the compiler, in MiB. |
| `compiler.maxBundles` | `64` | Builds the compiler keeps loaded. |
| `compiler.threads` | `8` | Requests the compiler handles at once. |
| `compiler.requestTimeoutSeconds` | `60` | Seconds to compile a statement or answer a lookup. |
| `compiler.buildTimeoutSeconds` | `110` | Seconds to build a semantic project. |

A pod is ready while the compiler answers, at `/ready` on the metrics port.
`resources.limits.memory` holds the JVM heap, 36% of it by default (`jvmOptions`), the Arrow buffers, half the heap (`arrowMemoryLimitBytes`), the compiler's own limit, and the rest for the JVM itself, so change them together, see [Memory][semantic-admin-memory].

<!-- BEGIN GENERATED VALUES -->

_The values table is generated from the Hopsworks Helm chart during the documentation build._

<!-- END GENERATED VALUES -->
