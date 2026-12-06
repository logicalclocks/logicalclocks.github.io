# Python Environments

## Introduction

Hopsworks postulates that building ML systems following the FTI pipeline architecture is best practice.
This architecture consists of three independently developed and operated ML pipelines:

- Feature Pipeline: takes as input raw data that it transforms into features (and labels)
- Training Pipeline: takes as input features (and labels) and outputs a trained model
- Inference Pipeline: takes new feature data and a trained model and makes predictions.

In order to facilitate the development of these pipelines Hopsworks bundles several python environments containing necessary dependencies.
Each environment can also be customized further by installing additional dependencies from PyPi, Wheel files, GitHub repos or applying custom Dockerfiles on top.

### Step 1: Go to environments page

Under the `Compute` section you can find `Environment`.

### Step 2: List available environments

The page is titled `Prebuilt and Custom Container Images` and lists the environments in three columns.
Environments listed under `FEATURE ENGINEERING` correspond to environments you would use in a feature pipeline, `MODEL TRAINING` maps to environments used in a training pipeline, and `INFERENCE / AGENTS / APPS` are what you would use in inference pipelines, agents and applications.

<p align="center">
  <figure>
    <img src="../../../../assets/images/guides/python/environment_overview.png" alt="Bundled python environments">
    <figcaption>Bundled python environments</figcaption>
  </figure>
</p>

!!! note "Python version"
    The python version used in all the environments is 3.13.

### Feature engineering

The `FEATURE ENGINEERING` environments can be used in [Jupyter notebooks](../jupyter/python_notebook.md), a [Python job](../jobs/python_job.md) or a [PySpark job](../jobs/pyspark_job.md).

- `agent-job` an AI agent runtime bundling Claude Code and OpenAI Codex, meant to be cloned and extended with your own libraries
- `dlthub-ingestion-pipeline` for ingesting data from data sources into feature groups
- `python-feature-pipeline` for writing feature pipelines using Python, with Pandas and Polars
- `spark-feature-pipeline` for writing feature pipelines using PySpark
- `dbt-pipeline` extends `python-feature-pipeline` with dbt and the Trino and DuckDB adapters, for
  transformations written as dbt models

### Model training

The `MODEL TRAINING` environments can be used in [Jupyter notebooks](../jupyter/python_notebook.md) or a [Python job](../jobs/python_job.md).

- `torch-training-pipeline` to train PyTorch models, and to fine-tune LLMs on one host with LoRA and QLoRA, using TRL, PEFT, Unsloth or DeepSpeed
- `pandas-training-pipeline` to train XGBoost, Catboost and Sklearn models

The Ray environments are used in [Ray notebooks](../jupyter/ray_notebook.md) and [Ray jobs](../jobs/ray_job.md), and exist only on a cluster with Ray enabled.

- `ray-training-pipeline` to run Ray Train, Tune and Data workloads
- `ray-torch-training-pipeline` to train PyTorch models across several nodes with Ray Train
- `rl-post-training` for reinforcement learning post-training of LLMs with SkyRL, training with FSDP and generating rollouts with vLLM; it also needs the Helm value `hopsworks.variables.fine_tuning_enabled`, which is `true` unless an administrator set it to `false`

### Inference, agents and apps

The `INFERENCE / AGENTS / APPS` environments can be used in a deployment using a custom predictor script, and for agents and applications.
`python-agent-pipeline` and its clones also run a [Python job](../jobs/python_job.md), such as an agent evaluation or the jobs of an ontology system; the other environments of this column run no Python job.

- `tensorflow-inference-pipeline` to load and serve TensorFlow models
- `torch-inference-pipeline` to load and serve PyTorch models
- `pandas-inference-pipeline` to load and serve XGBoost, Catboost and Sklearn models
- `python-agent-pipeline` to build Python agents, bundling FastAPI, LangChain and LangGraph, Deep Agents, LlamaIndex, the OpenAI Agents SDK, the Claude Agent SDK and its predecessor the Claude Code SDK, the Tavily search client, OpenTelemetry, CPU PyTorch with sentence-transformers, and `poppler-utils`, whose `pdftotext` reads a PDF's text from the shell
- `python-app-pipeline` to build interactive applications with Streamlit
- `minimal-inference-pipeline` to install your own custom framework, contains a minimal set of dependencies

A TensorFlow Serving deployment runs its transformer in `tensorflow-inference-pipeline` unless the deployment names another environment.
A cluster installed with the Helm value `hopsworks.variables.tensorflow_inference_enabled` set to `false` has no `tensorflow-inference-pipeline`, which keeps 3.65 GB of image layers out of its registry.
On such a cluster a deployment that would run in it is refused, because its image is not in the registry, so name another environment for the transformer, such as `pandas-inference-pipeline`.

## Next steps

In this guide you learned how to find the bundled python environments and where they can be used.
Now you can test out the environment in a [Jupyter notebook](../jupyter/python_notebook.md).
