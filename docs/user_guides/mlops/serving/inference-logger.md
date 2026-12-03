# How To Configure Inference Logging

## Introduction

Once a model is deployed and starts making predictions as inference requests arrive, logging model inputs and predictions becomes essential to monitor the health of the model and take action if the model's performance degrades over time.

Hopsworks supports logging both inference requests and predictions as events to a Kafka topic for analysis.

!!! warning "Inference logging is not supported for vLLM and Triton deployments."
    The logger parses JSON bodies only, and Triton requests can carry binary tensors or arrive over gRPC.
    Feature logging is not supported for Triton deployments either, because it runs through the same logger.

!!! info "Inference logger vs. feature logging"
    The inference logger described here stores model inputs and predictions from inference requests and responses into a Kafka topic, for later consumption and analysis.
    It is separate from [feature logging](../../fs/feature_view/feature_logging.md), which supports more fine-grained logging of inference logs and features and powers [feature monitoring](../../fs/feature_monitoring/index.md) and [model monitoring](../model_monitoring/index.md).

!!! info "Logging modes"
    Three logging modes are available:

    | Mode         | Logger Mode | Description                 |
    | ------------ | ----------- | --------------------------- |
    | ALL          | `all`       | Log both inputs and outputs |
    | PREDICTIONS  | `response`  | Log model outputs only      |
    | MODEL_INPUTS | `request`   | Log model inputs only       |

!!! note "Kafka topic requirements"
    The Kafka topic must use the `inferenceschema` subject. Schema v4+ is required for KServe topics.

## Web UI

The deployment forms do not configure inference logging: set it with the Python library, as shown below.
The `Configuration` section of a deployment's overview page shows whether inference logging is on.

## Code

### Step 1: Connect to Hopsworks

=== "Python"

  ```python
  import hopsworks


  project = hopsworks.login()

  # get Hopsworks Model Registry handle
  mr = project.get_model_registry()

  # get Hopsworks Model Serving handle
  ms = project.get_model_serving()
  ```

### Step 2: Define an inference logger

=== "Python"

  ```python
  from hsml.inference_logger import InferenceLogger
  from hsml.kafka_topic import KafkaTopic


  new_topic = KafkaTopic(
      name="CREATE",
      # optional
      num_partitions=1,
      num_replicas=1,
  )

  my_logger = InferenceLogger(kafka_topic=new_topic, mode="ALL")
  ```

!!! notice "Use dict for simpler code"
    Similarly, you can create the same logger with:

    ```python
    my_logger = InferenceLogger(kafka_topic={"name": "CREATE"}, mode="ALL")
    ```

### Step 3: Create a deployment with the inference logger

=== "Python"

  ```python
  my_model = mr.get_model("my_model", version=1)

  my_model.deploy(inference_logger=my_logger)
  ```

!!! api "API reference"

    - <code class="doc-symbol doc-symbol-class"></code> [`InferenceLogger`][hsml.inference_logger.InferenceLogger]
    - <code class="doc-symbol doc-symbol-method"></code> [`Model.deploy`][hsml.model.Model.deploy]

    <a class="hops-api-cta" href="../../../../python-api/hopsworks/">Browse the full Python API :material-arrow-right:</a>

## Topic schema

Model inputs and predictions are logged in separate events, sharing the same `requestId` field.

!!! example "Kafka topic schema"

    ``` json
    {
        "fields": [
            { "name": "servingId", "type": "int" },
            { "name": "modelName", "type": "string" },
            { "name": "modelVersion", "type": "int" },
            { "name": "requestTimestamp", "type": "long" },
            { "name": "responseHttpCode", "type": "int" },
            { "name": "inferenceId", "type": "string" },
            { "name": "messageType", "type": "string" },
            { "name": "payload", "type": "string" }
        ],
        "name": "inferencelog",
        "type": "record"
    }
    ```
