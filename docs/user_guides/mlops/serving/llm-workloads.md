---
description: Call an LLM from jobs, notebooks, apps and deployments with no setup, through the project's LLM Gateway, and choose which model each workload uses.
---

# LLMs in workloads { #llm-workloads }

Jobs, notebooks, apps and deployments can call an LLM with no setup.
Hopsworks connects them to the project's [LLM Gateway][llm-gateway] and tells them which model to use.
Unless you pick one, that is the project's default model, which a Data Owner or a cluster administrator chooses.

--8<-- "user_guides/mlops/serving/llm-workloads/workload-to-model.html"

## Call the LLM { #llm-workloads-call }

`get_workload_llm_client()` gives you an OpenAI client that already points at the project's LLM Gateway, and the model to call:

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

The same code runs as it is in a job, a notebook, an app or a deployment.
It needs the `openai` package, which `hopsworks[python]` installs.

### Use your own client { #llm-workloads-clients }

Hopsworks passes the connection details to your code as environment variables, so any OpenAI or Anthropic client works too:

=== "OpenAI"

    ```python
    import os

    from openai import OpenAI


    client = OpenAI(
        base_url=os.environ["HOPSWORKS_LLM_OPENAI_BASE_URL"],
        api_key=os.environ["SERVING_API_KEY"],
    )
    response = client.chat.completions.create(
        model=os.environ["HOPSWORKS_LLM_MODEL"],
        messages=[{"role": "user", "content": "Hello"}],
    )
    ```

=== "Anthropic"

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

| Variable | What it holds |
| --- | --- |
| `HOPSWORKS_LLM_OPENAI_BASE_URL` | The address of the project's LLM Gateway, for OpenAI clients |
| `HOPSWORKS_LLM_ANTHROPIC_BASE_URL` | The same address, for Anthropic clients |
| `HOPSWORKS_LLM_MODEL` | The model to call: `default`, or the model chosen for the workload |
| `SERVING_API_KEY` | The API key of the workload |

Python, Spark and Ray jobs, Jupyter, Python apps and deployments get these variables.
So do agent tasks, agent evaluation jobs and failure analysis jobs.
An evaluation or an analysis can grade with the gateway, as described in [Failure analysis](../../agents/failure_analysis/index.md).
An agent task that runs Claude Code and has a model chosen for it runs Claude Code on that model through the gateway, with the task's own API key.
The chosen model must call tools and have a context window of at least 32768 tokens, the same check as in the terminal, and Claude Code's context and output budget follows that window.
The model takes precedence over the user's own Claude login and over the provider settings in their Claude `settings.json`, which the task does not use.
A task whose model cannot be honoured does not start, and says why: for example when the gateway is off for the project, or the model has stopped.
A task whose environment was built from an agent-job image older than this support is refused for the same reason, because that image would let your Claude settings choose the provider. Rebuild the environment from the current image.
Other coding agents keep their own login and model.
vLLM deployments and Docker jobs don't.
None are set while the LLM Gateway is turned off for the cluster or the project.
Their presence doesn't mean the model answers, since the project's default model may be missing or stopped.
For a workload that uses the default, `get_workload_llm_client()` checks it for you, and `get_llm_models()["default_routable"]` tells you whether `default` answers now.

!!! note "The variables can't be overridden"

    Hopsworks sets them last, so they always point at the project's LLM Gateway, and a job run that tries to set one of the `HOPSWORKS_LLM_*` variables is refused.

## Choose a model for a workload { #llm-workloads-choose }

A workload uses the project's default model unless you choose another one.
You can choose from the models the project can chat with: its own vLLM deployments, deployments other projects share with it, and models of external providers it has access to.

=== "UI"

    The *LLM model* field is in the job forms, the Jupyter configuration, the app dialog and the deployment forms.
    Clear *Project default* and pick the model from the list.

=== "Python"

    ```python
    import hopsworks


    project = hopsworks.login()
    ms = project.get_model_serving()

    # The models the project can use, and its default model
    print(ms.get_llm_models())

    # A job
    jobs_api = project.get_job_api()
    config = jobs_api.get_configuration("PYTHON")
    config["appPath"] = "Resources/summarize.py"
    config["llm"] = {"source": "PROJECT", "id": "llama"}
    jobs_api.create_job("summarize", config)

    # A deployment
    deployment = ms.get_deployment("fraud_explainer")
    deployment.predictor.llm = {"source": "EXTERNAL", "id": "openai/gpt-5"}
    deployment.save()
    ```

    The `source` says where the model comes from:

    | `source` | `id` |
    | --- | --- |
    | `PROJECT` | A deployment of the project, `<deployment>` |
    | `SHARED` | A deployment another project shares, `<project>/<deployment>` |
    | `EXTERNAL` | A model of an external provider, `<provider>/<model>` |

    Leave `llm` out to use the project's default model.
    A deployment keeps its choice until you set `{"source": "DEFAULT"}`.

Hopsworks checks the choice when you save the workload, and refuses a model the project can't use.
If the project loses the model later, for example because its access is revoked, calls fail until you choose another model.

## When the LLM is not available { #llm-workloads-troubleshooting }

| What you see | What it means | What to do |
| --- | --- | --- |
| `get_workload_llm_client()` says the variables are not set | The LLM Gateway is off for the cluster or the project | Ask a Data Owner to turn it on for the project, or a cluster administrator for the cluster |
| "No LLM is configured for this project" | The project has no default model | Choose a model for the workload, or ask a Data Owner of the project to set its [default model][llm-gateway-project-default] in *Project settings* > *LLM Gateway*. A cluster administrator can also set a [cluster default][llm-gateway-cluster-default] |
| "The default LLM of this project is unavailable" | The default model is a deployment that is stopped | Ask the deployment's owner to start it, or a Data Owner of your project to choose another default |

!!! api "API reference"

    - <code class="doc-symbol doc-symbol-class"></code> [`ModelServing`][hsml.model_serving.ModelServing]
        - <code class="doc-symbol doc-symbol-method"></code> [`get_workload_llm_client`][hsml.model_serving.ModelServing.get_workload_llm_client]
        - <code class="doc-symbol doc-symbol-method"></code> [`get_llm_models`][hsml.model_serving.ModelServing.get_llm_models]
    - <code class="doc-symbol doc-symbol-class"></code> [`Predictor`][hsml.predictor.Predictor]
        - <code class="doc-symbol doc-symbol-attribute"></code> [`llm`][hsml.predictor.Predictor.llm]
    - <code class="doc-symbol doc-symbol-method"></code> [`JobApi.create_job`][hopsworks_common.core.job_api.JobApi.create_job]

    <a class="hops-api-cta" href="../../../../python-api/hopsworks/">Browse the full Python API :material-arrow-right:</a>
