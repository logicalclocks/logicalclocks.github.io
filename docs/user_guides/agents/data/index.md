---
description: "Where an agent deployment's traces, memory and evaluation results are kept: the feature groups Hopsworks creates for them, the names it reserves, and what deleting an agent deletes and when."
---

# Agent Data

## Introduction

An agent deployment's traces, memory, feedback and evaluation results are rows in feature groups that Hopsworks creates in the project's feature store.
Hopsworks keeps them apart from the project's own feature groups: they are listed as logs and traces, they are left out of the feature store's metrics, their names are reserved, and a deleted agent's rows are deleted from them.

## The feature groups Hopsworks creates

Each one is created the first time a deployment of the project needs it, and is shared by every deployment of the project.
A row carries the id of the deployment it belongs to, or of the evaluation run it belongs to.

| Feature groups | Hold | Written when |
| --- | --- | --- |
| `otel_spans`, `otel_span_attributes`, `otel_events`, `otel_event_attributes` | Traces | A deployment has tracing on, see [Agent Deployments][how-to-run-an-agent-deployment] |
| `otel_trace_metrics`, `otel_llm_metrics`, `otel_tool_metrics` | The windows the dashboards plot | A deployment has tracing on |
| `agent_memory_messages`, `agent_memory_conversations`, `agent_memory_facts`, `agent_conversation_subjects` | Conversations, summaries, facts, and who a conversation belongs to | An agent has memory on, see [Agent Memory][agent-memory] |
| `agent_memory_<deployment id>` | The embeddings of one agent's messages | That agent has semantic search on |
| `agent_trace_feedback`, `agent_feedback_triage`, `agent_feedback_clusters` | Feedback on traces and what the review made of it | Feedback is given or reviewed |
| `agent_eval_trials`, `agent_eval_evaluator_results`, `agent_eval_run_metrics` | The results of evaluation runs | A suite or a monitor runs |
| `serving_traces` | Sampled request traces of model and feature view deployments | A model or feature view deployment has transformation tracing on, see [Transformation Tracing][how-to-trace-feature-view-transformations-in-a-deployment] |

The rows of the four trace feature groups expire in the online feature store, see [how long traces are kept][how-long-traces-are-kept].
The other agent feature groups keep their rows until their agent is deleted.

`agent_memory_<deployment id>` is the only one that belongs to a single deployment: the agent creates it itself on its first write.
`serving_traces` is not agent data: no agent writes it, and its rows expire on their own and are deleted with their deployment.
It is listed here because it is hidden, reserved and left out of the metrics like the rest.

## In the feature group list

The feature group list hides these feature groups, together with the logging feature groups of feature views.
Turn on **show logs/traces** above the list to see them.
The choice is kept per browser.

When a project has nothing but these feature groups, the list says so and offers a **Show logs/traces** button, so an empty list is not mistaken for an empty feature store.

Through the REST API, a feature group in the list carries `platformManaged: true` when it is one of these.
The Python API returns them like any other feature group:

```python
import hopsworks


project = hopsworks.login()
fs = project.get_feature_store()

spans = fs.get_feature_group("otel_spans", version=1)
rows = spans.select(["trace_id", "deployment_id"]).read(online=True)
```

Read them, and leave the writing to Hopsworks: the agent pages and the cleanup below both assume the rows are the ones the platform wrote.

## In the feature store metrics

The feature store metrics describe the features a project engineered, so these feature groups are not counted in them.
They add nothing to the number of feature groups, the number of features, the adoption rate, the feature usage, or the online and offline sizes.

After an upgrade to a version with this behaviour, a project that had tracing or agents shows lower numbers than before.
Nothing was removed: the difference is what these feature groups contributed.
The offline size is the exception: it keeps what these feature groups added before the upgrade, and leaves out only what they add after it.

## Reserved names

Hopsworks finds these feature groups by name and treats what it finds as its own, so you cannot create a feature group under one of the names in the table above.
The request is refused with a `400` whose message says the name is reserved, whatever the version, and so is a files ingestion that would create one.

`agent_memory_<number>` is accepted only when the number is the id of an agent deployed in the project, because that is the request the agent itself makes.

A name that only resembles one, such as `otel_spans_archive` or `my_agent_memory`, is yours to use.

A feature group you created under one of these names before they were reserved keeps working, but Hopsworks now treats it as its own: it is hidden in the list, left out of the metrics, rows whose `deployment_id` is a deleted agent's are deleted from it, and you cannot create a new version of it.
Copy your data into a feature group of another name before you delete an agent.

## What deleting an agent deletes

Deleting an agent deployment deletes its data with it.
A deployment id is never used again, so rows left behind would belong to nothing and could not be reached from any agent page.

| Deleted | From |
| --- | --- |
| Its traces and their metric windows | The `otel_` feature groups |
| Its conversations, summaries, facts and pending questions | The memory feature groups, and the table of pending questions next to them |
| Its embeddings | `agent_memory_<deployment id>`, which is dropped |
| Feedback on its traces, and the review of that feedback | The feedback feature groups |
| Its evaluation runs, their results and the files their trials returned | The evaluation feature groups and the project's files |
| Its chat app | See [Share an agent through a chat app][share-an-agent-through-a-chat-app] |

Every other deployment's rows stay where they are.

Export what you want to keep before you delete the agent.
Stopping an agent deletes nothing.

### When it is deleted

The delete does not happen in one step, because an agent finishing a turn still writes on its way out.

1. The delete request removes the deployment, and starts on its memory.
2. Once the deployment's replicas have terminated, usually within a few minutes, its rows are deleted from the online feature store.
   From then on the agent's data is gone from the UI and from online reads.
3. At the first nightly run at least a day after the delete, its rows are deleted from the offline feature store.
   The wait is there so that rows still on their way to the offline store have arrived when the offline copy is cleaned.

Hopsworks checks every night for anything a step left behind, for example after a restart, and finishes it.

!!! note "Rows that arrive offline late"
    A row that reaches the offline feature store after that run is not removed.
    This can only happen when offline materialization is more than a day behind.

### The offline cleanup job

The offline rows are deleted by a job named `agent_offline_cleanup`, which Hopsworks creates in the project and runs as the project's owner.
It appears in the project's job list with its executions and logs, and its log names how many rows it deleted for each deployment from each feature group.

- Leave the job as it is.
  Hopsworks writes its configuration again each time it starts it, and does not run a job of that name whose script it did not write.
- Do not create a job of your own named `agent_offline_cleanup`, and rename one the project already has.
  Hopsworks will neither overwrite nor run it, and each night it is in the way counts as one of the five tries below.
- A run that fails or cannot start is tried again on the following nights, five times in all.
  After that the offline rows stay until a cluster administrator has the cleanup tried again, so look at the job's log when an execution fails.

### Agents deleted before an upgrade

Earlier versions kept an agent's traces, feedback and evaluation results when the agent was deleted.
After an upgrade, Hopsworks looks through each project once for rows of deployments that no longer exist and deletes them the same way.
Hopsworks searches about 20 projects a night, so a cluster with 200 projects takes about ten nights, and what it finds is deleted on the nights after.
