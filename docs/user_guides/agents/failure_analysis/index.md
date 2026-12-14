---
description: Turning feedback into fixes - a model triaging each verdict into a proposal, recurring failures grouped into clusters, promotion into a regression suite, and the calibration that says whether to trust any of it.
---

# From Feedback To A Regression Suite

## Introduction

Feedback arrives as prose about one turn.
A regression suite needs a question, an expectation and a check.
Failure analysis is the step between: a job reads the verdicts nobody has triaged yet and drafts a structured proposal for each one, so a reviewer decides rather than writes.

The model drafts and the reviewer decides, in that order.
The calibration numbers at the end of this page are how you find out whether the drafting is worth reading.

This guide follows on from [Feedback On What An Agent Answered][feedback-on-what-an-agent-answered].

## Running the analysis

The analysis runs on its own job, one per deployment.

```python
import hopsworks


project = hopsworks.login()
evals = project.get_agent_serving()
agent = evals.get_agent("support_agent")

job = evals.jobs.ensure_review_job(agent.id)
evals.jobs.update_review_job(
    job.name,
    provider="openai",
    budget_calls=25,
)

run = evals.runs.wait(evals.jobs.analyse(job), timeout_s=900)
```

Like a monitor, the analysis continues from where it last stopped, so each verdict is triaged once.

It also starts on its own when the deployment's evaluation job asks for it, which it does by default.
When an execution's last run finishes, the analysis runs if a suite found a new failure or a regression, or if a monitor failed a conversation it graded.
The same failures again start nothing, and since an analysis reads only the verdicts given after its previous run, an hourly monitor that keeps failing on the same kind of turn does not pay for the same triage twice.
`budget_calls` caps how many model calls one run may spend; what the budget does not reach waits for the next run rather than being skipped.

A judge is needed, and any OpenAI-compatible endpoint will do, including one you host yourself.
Point it at your own model server with `provider="custom"` and a `base_url`, which needs no credential when the endpoint wants none.

With `provider="hopsworks"` the judge is the project's [LLM Gateway][llm-gateway], called with the job's own API key, so no provider key, address or model name is needed.
The model is the project's default unless `llm` picks another of the project's models, as for any [workload][llm-workloads-choose]:

```python
evals.jobs.update_review_job(
    job.name,
    provider="hopsworks",
    llm={"source": "EXTERNAL", "id": "anthropic/claude-sonnet-5-5"},
)
```

`{"source": "DEFAULT"}` puts the job back on the project's default.
The evaluation job takes the same provider as `judge_provider="hopsworks"`, with the same `llm`, and the analysis it starts follows it.
A review job on the gateway takes no `model`, `base_url`, `api_key_env` or `headers`; a save with any of them is refused.

An evaluator that names its own judge can use `provider: hopsworks` too, and pick its own model as `llm`.
The job's environment then needs a `hopsworks[agents]` that knows the provider, whatever the job's own judge is: a run with such a check is refused at start on an older one.
For example:

```python
check(
    "llm_judge",
    "answers correctly",
    provider="hopsworks",
    llm={"source": "SHARED", "id": "platform/llama"},
)
```

`agents.evaluators.judge_models("hopsworks")` lists the models the gateway can route for chat now, as `"<source>:<id>"` strings, which `llm` also accepts.
A deployment shared by another project is called at its owner's endpoint, while the project's own and external models are called at the project's own endpoint.
Without `llm`, the evaluator grades with the job's model.
An evaluator that names neither a provider nor a model grades with the evaluation job's judge, whichever provider that is; the evaluator editor shows it as "The job's judge".
A provider is read without regard to case or surrounding spaces, so `" OpenAI "` is `openai`, and one that is only spaces names no provider.
A provider that is not a string, such as `["openai"]`, is refused when the evaluator is saved.
If the gateway stops routing a picked model, for example a stopped deployment or a withdrawn grant, that check is skipped with the reason; it is not graded with another model.

The same applies to `pairwise`, `tool_arguments_judge` and `tool_result_used` checks.
Only running models are offered and routed, and a run is told where to call only the models its checks pick; an execution that runs several suites and monitors at once is told about the models any of them pick.

A job on the gateway needs a `hopsworks` package in its environment that knows the `hopsworks` provider.
With an older one, the run fails at the start and says to upgrade, so an older runner cannot grade with another provider instead.
Each launch of a job on the gateway brings the job's launcher script in the project up to date, which is what makes that check; a job whose app path points to another script does not start.
An analysis run whose job settings cannot be read fails with the reason; it does not fall back to another provider.
A run whose provider was changed after it was queued also fails: run the analysis again.
Saving the job through the jobs API (`Job.save()`) is held to the same rules as the evaluation and analysis settings: only the job's creator or a Data Owner can save it, the gateway must be available to move a judge onto it, and an evaluation's failure analysis moves to its new judge.
The analysis job is a job of its own: a save of the evaluation that changes where its judge is called, from the evaluation settings or through the jobs API, is refused when you are neither the analysis job's creator nor a Data Owner.
A save that leaves the judge as it is leaves the analysis job's judge untouched, so a model picked for the analysis alone is kept; size the analysis job in its own settings.
The analysis budget set in the evaluation settings is applied on its own, without touching the analysis job's judge.
If the analysis job could not be moved to the evaluation's new judge, the save reports the error; save the evaluation again to finish the move.
From their settings pages, any member with write access to jobs can change the evaluation job and the analysis job, except its environment and where the judge is called: the environment, the provider, the base URL, the key variable, the headers and the gateway model are set only by the job's creator or a Data Owner, because the job runs as its creator, with its creator's key and the code of that environment.
The jobs API (`Job.save()`) saves the whole job, so there only the creator or a Data Owner can save it.
A run started through the jobs API (`Job.run()`) grades with the gateway when the job was saved on it, whatever arguments the run was started with.

## What a proposal contains

```python
proposals = agent.triage(agent.all_feedback(verdict="negative"))

for proposal in proposals:
    print(proposal.category, proposal.failure_summary)
    print(proposal.proposed_rubric, proposal.proposed_expected_tool_behavior)
    print(proposal.correction_status, proposal.needs_human, proposal.confidence)
```

Each proposal turns one verdict into the parts a task is built from.

| Field | What it is |
| --- | --- |
| `category` | The failure kind, from the judge's own list: `wrong_answer`, `incomplete`, `hallucinated`, `wrong_tool`, `refused`, `unsafe`, `other`. It overlaps the Feedback tab's list rather than matching it |
| `failure_summary` | What went wrong, in one line |
| `failure_signature` | A normalised phrase used to group this with the same failure elsewhere |
| `proposed_rubric` | What a judge should grade a future answer against |
| `proposed_expected_tool_behavior` | Which tools should have been called, and how |
| `correction_status` | Whether the reviewer's correction is usable as an expectation, or too thin to be |
| `needs_human` | The model's own statement that this one should not be automated |

`correction_status` is worth reading before anything else.
A reviewer's correction is often a comment rather than an answer, and a task built from "this is wrong" tests nothing.

## Recurring failures become clusters

Forty complaints about one bug should be one item of work.
Proposals sharing a failure signature are grouped, and each cluster carries a representative trace: the one a reviewer should open.

```python
for cluster in agent.clusters():
    print(cluster.label, cluster.size, cluster.representative_trace_id)

agent.rename_cluster(cluster, "Order lookup skipped for numeric queries")
```

A cluster can be dismissed when it is not a bug, with a reason that stays on the record: `working_as_intended`, `duplicate_of`, `cannot_reproduce` or `out_of_scope`.
Dismissing is reversible, and a dismissed cluster stops competing for attention without its evidence being deleted.

## Promoting a failure into a suite

Promotion turns the failure into a task, and the task runs on every later evaluation.

A promoted task is not in a suite yet.
It lands `PENDING_REDACTION`: a production turn copied into a suite outlives the trace it came from, so a named person confirms they have read it before it can join anything.

```python
suite = evals.suites.create("order-regressions")

task = agent.promote_cluster(cluster)
evals.tasks.confirm_redaction(task)
evals.tasks.add_to_suite(task, suite)
```

The question comes from the representative trace and the expectation from the reviewer's correction, so the new task asks exactly what the user asked and expects what the reviewer said should have happened.
Every member of the cluster is marked as covered by that task, which is what stops the same failure being promoted twice.

A single trace can be promoted on its own, and it has to be told what was asked.
The platform stores the turns it is given rather than going back to the transcript, so a promotion without `question=` produces a task with no input, which the redaction gate then refuses to confirm.
Pass the turns as a list to keep a multi-turn conversation, because a failure that only appears on the third turn cannot be reproduced by asking the third question alone.

```python
task = evals.tasks.promote(
    agent.id,
    trace_id,
    question="where is my order 1142?",
    category="wrong_tool",
)
```

Promoting into the deployment's standing regression suite is one call, which confirms the redaction and joins in the same step, attributed to whoever made the call:

```python
evals.tasks.add_to_regressions(task)
```

A published suite cannot change, so this opens a draft version of the standing suite and adds the task to it.
The draft is published when the suite next runs:

```python
run = evals.jobs.run_regressions(agent.id)
```

## Calibration

A model proposing categories is only useful if its proposals survive contact with a reviewer.
Every decision is recorded for exactly that reason.

```python
agent.decide_triage(proposal, "accepted")
agent.decide_triage(proposal, "edited", category="wrong_tool")
agent.decide_triage(proposal, "rejected")

print(agent.calibration())
```

`accepted`, `edited` and `rejected` are the three decisions, and the difference between what was proposed and what was decided is the calibration data.
A high acceptance rate is what justifies letting the analysis queue work automatically; a low one means the proposals are drafts for a person and nothing more.

This is also why a rejected proposal is kept rather than deleted.
An analysis whose mistakes disappear cannot be measured.

!!! warning "Analysis is not a verdict"
    A proposal never closes a trace and never marks feedback as handled on its own.
    Nothing a model produced here becomes a test case until a person promotes it.

!!! api "API reference"

    - <code class="doc-symbol doc-symbol-method"></code> [`Project.get_agent_serving`][hopsworks_common.project.Project.get_agent_serving]

    <a class="hops-api-cta" href="../../../../python-api/hopsworks/">Browse the full Python API :material-arrow-right:</a>
