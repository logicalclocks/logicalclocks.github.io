---
description: Call the project's LLM from jobs, notebooks, apps and deployments through the LLM Gateway, with the project default model or a model chosen per workload.
---

# LLMs in workloads { #llm-workloads }

On a cluster where the [LLM Gateway][llm-gateway] is enabled, the code of a project's jobs, notebooks, apps and deployments can call an LLM without any configuration.
Hopsworks gives it the address of the project's LLM Gateway, the model to call, and an API key.
By default the model is the project's default model, which a cluster administrator sets, as described under [Default models][llm-gateway-default-model].

## Environment variables { #llm-workloads-variables }

| Variable | Value |
| --- | --- |
| `HOPSWORKS_LLM_OPENAI_BASE_URL` | The base URL of the OpenAI-compatible API, `<inference endpoint>/v1/<project>/v1` |
| `HOPSWORKS_LLM_ANTHROPIC_BASE_URL` | The base URL of the Anthropic Messages API, `<inference endpoint>/v1/<project>/v1/anthropic` |
| `HOPSWORKS_LLM_MODEL` | The model to pass in each request: `default` for the project default model, or the model chosen for the workload |
| `SERVING_API_KEY` | The API key to authenticate with |

The base URLs use the cluster's internal inference endpoint, so they work from code running in the cluster.
A model of a deployment that another project shares is called on the owning project's URL, with the deployment's name as the model.

These workloads get the variables:

- Python jobs, and Spark jobs on the driver and the executors.
- Ray jobs.
- Python apps.
- Jupyter, including its Spark and Ray sessions.
- Deployments, apart from vLLM ones: the predictor, and the transformer, which gets the predictor's model.

Docker jobs do not get them.
No workload gets them while the LLM Gateway is not published on the cluster or is turned off for the project, so code can check for `HOPSWORKS_LLM_OPENAI_BASE_URL` to tell whether an LLM is available.
The variables are set after any of the workload's own, so they replace a variable of the same name, and a job run that sets one of the three `HOPSWORKS_LLM_*` names is refused with error code `130063`.

## Call the LLM { #llm-workloads-call }

`get_workload_llm_client()` reads the variables and returns an OpenAI client for the LLM Gateway and the model to call:

```python
import hopsworks


project = hopsworks.login()
llm_client, model = project.get_model_serving().get_workload_llm_client()
response = llm_client.chat.completions.create(
    model=model,
    messages=[{"role": "user", "content": "Summarize the last run in one sentence."}],
)
print(response.choices[0].message.content)
```

It needs the `openai` package, which the `python` extra of the `hopsworks` package installs.
It raises a `ModelServingException` when the variables are not set, or when the workload follows the project default model and the project has none or cannot reach it.

Any OpenAI or Anthropic client works with the variables too, for a model that serves the API:

```python
import os

import anthropic


client = anthropic.Anthropic(
    base_url=os.environ["HOPSWORKS_LLM_ANTHROPIC_BASE_URL"],
    auth_token=os.environ["SERVING_API_KEY"],
)
message = client.messages.create(
    model=os.environ["HOPSWORKS_LLM_MODEL"],
    max_tokens=512,
    messages=[{"role": "user", "content": "Hello"}],
)
```

A call to `default` while the project has no default model, or while its default model cannot be reached, such as a stopped deployment, answers `404` with the error code `model_not_found` and a message that says which.

## Choose the model of a workload { #llm-workloads-choose }

A workload follows the project default model unless another model is chosen for it.
In the UI, the *LLM model* field has a *Project default* checkbox, and clearing it enables the list of the models the project can call for chat:

- In the Python, Spark and Ray job forms.
- In the Python, Spark and Ray configurations of Jupyter.
- In the app dialog.
- When creating or editing a deployment, apart from a vLLM one.

The list holds the project's vLLM deployments that the LLM Gateway serves, the deployments other projects share with it, and the models of the external providers it has access to, as `ModelServing.get_llm_models()` lists them.
`get_llm_models()` also says whether the project has a default model, whether it comes from the cluster default, and whether it can be reached.

In the Python API, a job, app or Jupyter configuration takes the choice under the `llm` key, and a deployment's predictor under `llm`:

```python
import hopsworks


project = hopsworks.login()
ms = project.get_model_serving()

jobs_api = project.get_job_api()
config = jobs_api.get_configuration("PYTHON")
config["appPath"] = "Resources/summarize.py"
config["llm"] = {"source": "PROJECT", "id": "llama"}
job = jobs_api.create_job("summarize", config)

deployment = ms.get_deployment("fraud_explainer")
deployment.predictor.llm = {"source": "EXTERNAL", "id": "openai/gpt-5"}
deployment.save()
```

The `source` is `PROJECT` for a deployment of the project, with the deployment's name as `id`, `SHARED` for one another project shares, with `<owning project>/<deployment>`, and `EXTERNAL` for a model of an external provider, with `<provider>/<model>`.
Leave `llm` out to follow the project default model.
A deployment keeps its choice when it is saved without one, and goes back to the project default with `{"source": "DEFAULT"}`.

A choice is checked when a workload is created and whenever it changes: one the project cannot call for chat is refused with error code `240105`, and so is any choice for a Docker job.
A choice that stops being valid later, such as a model whose access is revoked, is kept, and calls to it fail until it is changed.

!!! api "API reference"

    - <code class="doc-symbol doc-symbol-class"></code> [`ModelServing`][hsml.model_serving.ModelServing]
        - <code class="doc-symbol doc-symbol-method"></code> [`get_workload_llm_client`][hsml.model_serving.ModelServing.get_workload_llm_client]
        - <code class="doc-symbol doc-symbol-method"></code> [`get_llm_models`][hsml.model_serving.ModelServing.get_llm_models]
    - <code class="doc-symbol doc-symbol-class"></code> [`Predictor`][hsml.predictor.Predictor]
        - <code class="doc-symbol doc-symbol-attribute"></code> [`llm`][hsml.predictor.Predictor.llm]
    - <code class="doc-symbol doc-symbol-method"></code> [`JobApi.create_job`][hopsworks_common.core.job_api.JobApi.create_job]

    <a class="hops-api-cta" href="../../../../python-api/hopsworks/">Browse the full Python API :material-arrow-right:</a>
