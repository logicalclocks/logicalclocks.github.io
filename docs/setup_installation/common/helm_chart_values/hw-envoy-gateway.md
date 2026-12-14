# Envoy Gateway values { #helm-values-hw-envoy-gateway }

Values under `hw-envoy-gateway` configure the Envoy Gateway controller, the Gateway API front door of Standard-mode model deployments, and the hook that applies its CustomResourceDefinitions.
The subchart is installed with KServe (`hopsworks.variables.kube_kserve_installed`) and renders while `global._hopsworks.envoyGateway.enabled` is true (on by default); the Gateway itself, its policies and its Service are configured under `kserve.envoyGateway` in [KServe values][helm-values-kserve].
See [Envoy Gateway][envoy-gateway] for what the chart installs and what the cluster needs.
The LLM Gateway's controller ships in the same subchart, and its values, under `hw-envoy-gateway.aiGateway`, are listed in [LLM Gateway values][helm-values-hw-envoy-ai-gateway].

<!-- BEGIN GENERATED VALUES -->

_The values table is generated from the Hopsworks Helm chart during the documentation build._

<!-- END GENERATED VALUES -->
