---
description: Evaluating an agent deployment - suites of tasks graded by checks, published versions, runs and trials, the metrics a gate reads, and what counts as a failure.
---

# Evaluating An Agent

## Introduction

An evaluation asks a deployed agent a set of questions and grades what it answers.
Three things make it up.

A **task** is one question, with what you expect of it.
A **check** is how an answer is graded, and the suite owns the checks so every task in it is measured the same way.
A **suite** is the set of tasks plus those checks, published as a version so a result keeps meaning what it meant.

Running a suite produces a **run**, and one graded attempt at one task is a **trial**.

This guide assumes a deployment that speaks the chat contract, see [the chat contract][the-chat-contract].

## Writing a suite

```python
import hopsworks
from hopsworks_agents.eval.sdk import check


project = hopsworks.login()
evals = project.get_agent_serving()
agent = evals.get_agent("support_agent")

suite = evals.suites.create(
    "order-questions",
    checks=[check("contains", "says the order number")],
    gate_metric="pass_rate",
    gate_threshold=0.9,
)

task = evals.tasks.create("where is order 4182?")
evals.tasks.add_to_suite(task, suite, expectations={"says the order number": "4182"})

published = evals.suites.publish(suite)
```

A suite is a draft until it is published, and publishing freezes it.
Its tasks, its checks and its gate threshold stop changing, which is what lets two runs of the same version be compared.
Editing a published suite means a new version, with `evals.suites.new_version(...)`, and tasks are carried into it with `evals.suites.copy_tasks(...)`.

!!! warning "A check's settings belong in its config"
    Use the `check(...)` helper rather than writing the dictionary by hand.
    Settings given beside `type` are dropped, so a regex with its pattern in the wrong place is saved as a regex with no pattern and refused when a task joins the suite.

### The checks

| Check | Grades |
| --- | --- |
| `exact_match`, `contains`, `regex` | The answer's text against what the task expects |
| `json_schema` | That the answer parses and carries the required keys |
| `tool_call`, `tool_order`, `tool_arguments`, `no_unnecessary_tools` | Which tools ran, in what order, with what arguments |
| `no_tool_error`, `tool_retries`, `tool_latency` | How the tools behaved |
| `tool_result_used` | That the answer actually used what a tool returned |
| `llm_judge`, `tool_arguments_judge`, `pairwise` | A model's judgement against a rubric, or against a reference answer |
| `response_part`, `file_part_contains`, `file_part_regex` | The pictures, recordings and files the reply carried; see [Pictures, Recordings And Files][pictures-recordings-and-files] |
| `sql_state` | The state of the world after the agent acted |
| `human_review` | Nothing automatic: it defers to a person |
| `python` | Whatever the checks the project wrote decide: a file is named and every function in it declared with `@check` runs; see [Writing your own checks](#writing-your-own-checks) |

A check that needs something from the task, such as the answer a `contains` looks for or the rubric a judge grades against, refuses the task when it joins the suite rather than failing silently at run time.
A check missing its input returns ungradable rather than failing, so a task graded only by those would report nothing while looking like it ran.

Checks can be saved in the project's evaluator library and reused across suites:

```python
template = evals.evaluators.save(
    "quotes-an-order-number",
    checks=[check("regex", "quotes an order number", pattern=r"\border \d{4}\b")],
)
```

Applying a saved evaluator copies its checks into the suite, so a published suite keeps meaning what it meant even if the library entry changes later.

### Writing your own checks

When no built-in check says what correct means for your agent, write one.
A `python` check is a function in a file the project owns, declared with the `@check` decorator, and the evaluation job grades with it the way it grades with a built-in check: same results rows, same pass rates, same gates and monitors.

```python
# evaluation/checks/pricing.py
from hopsworks_agents.eval.checks import CheckContext, CheckResult, check, ungradable


@check(needs_trace=True, description="The quoted price equals the catalogue price")
def price_matches_catalogue(ctx: CheckContext, tolerance: float = 0.01):
    lookups = ctx.calls("lookup_product")
    if not lookups:
        return ungradable("the agent never looked the product up")
    listed = float(lookups[-1].result_json["price"])
    quoted = float(ctx.answer.split()[-1])
    ok = abs(quoted - listed) <= tolerance
    return CheckResult(
        passed=ok,
        score=1.0 if ok else 0.0,
        reason="" if ok else f"quoted {quoted}, catalogue says {listed}",
        assertions={"quoted": quoted, "listed": listed},
    )
```

The function receives a `CheckContext`: the question, the agent's answer, the task's expectation for this check, the trace's tool calls in order with their arguments and results, and the trial's and task's details.
Its keyword parameters are the check's settings, and their defaults are what a suite gets when it sets none.
It returns `True` or `False`, a score from 0 to 1, a `CheckResult`, or `ungradable(reason)` when its precondition did not hold.
A bare score passes at `pass_score`, which defaults to 1.0; set it per check in the row's `params` (`{"scored": {"pass_score": 0.8}}`), where the job reads it, and it reaches the function only when the function declares a `pass_score` parameter.
`@check` is used bare, with a name (`@check("price_ok")`) or with settings: `needs_trace` defaults to `True`, which reports the check ungradable when no trace arrived; `reads_expectation` defaults to `False`; `timeout_s` defaults to 30 seconds and is capped at 600.
A check that raises, times out or returns something else makes that check's result ungradable with the reason on the row.
It never passes and never counts against the agent, because a broken check is the harness failing; the trial keeps the verdicts of the other checks.
A source that fails to load, or an `only` name the source does not declare, makes the trial `EVALUATOR_ERROR` with the reason on its rows.

Try it before a run does, on inputs you choose or on a real conversation:

```python
from hopsworks_agents.eval.checks import run_check

run_check(price_matches_catalogue, answer="It costs 19.99",
          tools=[{"name": "lookup_product", "result": '{"price": 19.99}'}])
run_check(price_matches_catalogue, trace=agent.trace("4bf1..."))
evals.runs.replay(run, price_matches_catalogue)   # last night's trials, re-graded, nothing written
```

Then put the file where the job reads it.
Uploading it registers one library entry for the file, and a suite names the file as one row: every check it declares runs, each reported under its own name.
When two rows of one suite declare the same name, the row later in the suite reports it as `<row>/<check>`.
A `.py` file or a package directory with `__init__.py` can be named; a package is scanned module by module and is held to 2000 files and 20 MB.
The file's directory is on the path while it is imported, so a helper beside it imports; the job reads project files off the HopsFS mount.

```python
evals.checks.upload("evaluation/checks/pricing.py", tags=[agent.name])
```

```python
check("python", "pricing", file="Resources/agent_evals/checks/pricing.py",
      params={"price_matches_catalogue": {"tolerance": 0.005}})
```

`only` and `exclude` narrow a row to some of the checks a file declares; `params` is keyed by check.
Whether a check reads the trace, reads the task's expectation, its timeout and its description are stated on the decorator and nowhere else: Hopsworks scans the file when the row is saved and keeps what it declares on the row, so the task form asks for what each check expects, a monitor refuses a file that declares a check reading the expectation, and a name in `only`, `exclude` or `params` the file does not declare is refused with the names it does.

Checks can also live in a git repository, including the agent's own.
`git={"url": ..., "ref": ...}` with `path` names a file in a repository the evaluation job clones with the git providers of the account the job runs as; the url is https and carries no credentials, and an optional `commit` pins the row from the start.
`git="deployment"` names a file in the evaluated deployment's repository at the commit it is running, so the checks version with the agent.
`evals.checks.register(path, git=...)` saves one library entry from a local clone without uploading anything.
A `module` names a module installed in the agent-pipeline environment the job runs in.

A published suite is frozen, and that includes a check's code where the code has a version to freeze.
A project file is not copied: the job reads it off the project on every run, published or not, and each result records the hash of every file the import read (the entry and the helpers beside it, as `source.files`), so the file stays the project's to edit and a run still says which text graded it.
A git check is pinned by the job on the first run of the published version and read from that copy afterwards; a repository too large to copy is pinned by its commit, which later runs clone at.
`git="deployment"` is deliberately not pinned, and a module's version is its environment.
Every result's assertions carry the `source` the check was graded with (`origin`, `sha256`, `files`, `commit`, `pinned`), so a run can always say which code decided it.
The keys `source`, `row`, `check` and `skipped` belong to the runner; a check that sets them keeps its values under `check_reserved`.

A check that does not read the task's expectation can grade live traffic in a monitor, like any other expectation-free check.
One declared with `reads_expectation=True` is refused there for a project file, since production traffic carries no task; for a git or module source, which Hopsworks cannot scan, such a check is ungradable on each live trial instead.
Check code runs in the evaluation job as the user who started the run, with the job's environment and credentials: whoever can write the file or push to the repository can run code there.

### How a judge decides pass or fail

An `llm_judge` asks its model for one score per criterion, on a scale of 1 to 5 unless `score_range` sets another.
The model does not return the verdict; the judge works it out from those scores in three steps:

1. **Weighted average.** Each score is multiplied by its criterion's weight, and the total is divided by the sum of the weights.
   Weights are relative, so weights of 2 and 1 make the same judge as weights of 1 and 0.5.
   A weight defaults to 1, and a weight of 0 means the criterion is scored and shown but does not count.
2. **Pass score.** The trial passes when the average reaches `pass_score`, on the same scale as the scores.
   It defaults to three quarters of the way up the scale, which is 4 on a 1 to 5 scale.
3. **Floors.** A criterion can have a floor, shown as **never below** in the UI.
   A score under the floor fails the trial however high the average is.

```python
check(
    "llm_judge",
    "gives sound advice",
    criteria={
        "correct": {"weight": 2, "description": "Is the advice correct?"},
        "complete": {"weight": 1, "description": "Does it answer everything asked?"},
        "disclaimer_present": {
            "weight": 0.5,
            "critical_min": 4,
            "description": "Does the reply say it is not financial advice?",
        },
    },
    thresholds={"pass_score": 3.5},
)
```

Use a floor, not a large weight, for anything that must never be traded away, such as safety or a required disclaimer.
A weight only changes how much a bad score pulls the average down, so enough good scores elsewhere still carry the trial.

!!! note "The model never sees weights or floors"
    The judge's model is shown each criterion's name and description, and scores each one on its own.
    Raising a weight does not make the model stricter about that criterion; it only makes the criterion count for more in the average.
    To change how a criterion is scored, change its description.

If the model leaves out a criterion's score, or returns something that is not a number, the trial is ungradable rather than failed, because an average over whichever criteria came back would measure something different each time.
A score outside the scale is clamped to it before the average and the floors are checked.

The trial's score is the weighted average scaled to 0 to 1.
Its assertions record what the verdict was made from: the raw score per criterion, the weighted score, the pass score, any floors that were broken, and the model's reasoning for each criterion.
The reason reads, for example, `scored 3.80 of 5, needs 4` or `below the floor on disclaimer_present`, followed by that reasoning, for passes as well as failures.

## Running a suite

```python
run = evals.runs.start(published, agent.id)
finished = evals.runs.wait(run, timeout_s=900)

print(finished.status)
for trial in evals.runs.trials(finished):
    print(trial.task_id, trial.status, trial.trace_id)
```

A run is recorded before it starts, so a start that fails leaves something to retry rather than nothing.
One run executes at a time per deployment: a second run asked for while one is going is queued rather than started beside it, because two runs grading the same agent at once make the history read as two overlapping answers to one question.

Each trial names the trace it produced, which is how a failure is read afterwards.
Without that, a report says a task failed and nothing more.

### Repeating a task

```python
run = evals.runs.start(published, agent.id, n_trials=2)
```

`n_trials` above 1 runs every task that many times and records three readings of the result.
`pass_rate` stays the trial-level rate, gradable trials that passed over gradable trials.
**`pass_all_k`** is the strict per-task reading: a task counts as passed only when every gradable attempt passed, because an agent that answers correctly half the time is not an agent that can do the task.
`pass_at_k` is the optimistic one, a task counts as passed when any attempt did.

A gate reads whichever metric its suite names, so a suite that repeats its tasks and wants the strict reading has to say `gate_metric="pass_all_k"`.
Left on `pass_rate`, an agent that passes each task once in two attempts gates at 0.5 rather than at 0.

## What counts as a failure

A trial's status separates a bad answer from a broken pipeline.

| Status | Meaning | In the denominator |
| --- | --- | --- |
| `PASSED` | Every check that graded it passed | Yes |
| `FAILED` | A check graded it and it did not pass | Yes |
| `AGENT_ERROR`, `TOOL_ERROR`, `TIMEOUT`, `INVALID_OUTPUT` | The agent failed the task | Yes |
| `INFRA_ERROR`, `EVALUATOR_ERROR`, `TRACE_MISSING` | The harness failed, not the agent | No |
| `AWAITING_REVIEW` | A check deferred to a person who has not answered yet | No |

The split is the point of the table.
An agent that returns a 500 has failed that task, so it counts: leaving it out is how a deployment that crashes on everything reports a perfect pass rate over the one task it managed.
A judge that could not run, by contrast, says nothing about the agent, so counting it either way would answer a question nobody asked.

`AWAITING_REVIEW` is settled by recording the verdict:

```python
evals.runs.review_trial(finished, trial, passed=True, reason="acceptable phrasing")
```

The run's metrics are recomputed when a reviewed trial settles, so a gate that was undecided becomes decided.

## Metrics and gates

```python
metrics = {m.metric_name: m.metric_value for m in evals.runs.metrics(finished)
           if m.metric_scope == "run"}
print(metrics["pass_rate"], metrics["pass_all_k"])
```

Metrics are recorded per run, per evaluator and per task, so a report can rank what is flaky without re-deriving it.

A **gate** is the suite's own bar, frozen with the version: a metric and a threshold.
It is advisory and always answers, so that a gate which has never run is distinguishable from one that failed.

```python
for row in agent.gates().gate_checks:
    print(row.suite_name, row.metric_name, row.value, row.passed, row.detail)
```

A gate reads the latest **successful** run of the **newest published version** of each gating suite.
A failed, cancelled or still-running execution is not evidence, and neither is a run of an older version, which executed a different set of tasks.
So a passing gate does not always describe the newest execution: when the latest run broke, the gate still reports the last green one.
A suite version that has never run against this deployment fails its check rather than being skipped, because untested is not the same as passing.

A gate compares with `value >= threshold`, so the metric it names has to be one where higher is better.
A run in which nothing was gradable records no `pass_rate`, so a gate on it reports missing evidence rather than a pass rate of `0.0`.
Recorded as `0.0`, a run whose judge could not be called read as an agent that got every answer wrong.
The run's `ungradable_rate` says how much of it went ungraded, and `agent_error_rate` how much of it the agent did not answer.
A run of nothing but `AGENT_ERROR` trials still records `pass_rate` `0.0` and fails its gate, because nobody got an answer, and `agent_error_rate` of `1.0` beside it says the agent was down rather than wrong.

A trial whose turn takes longer than the evaluation job allows is recorded as `TIMEOUT`, which counts as a failure like an agent error, and `timeout_rate` says how many there were.
The limit is ten minutes by default; set `trial_timeout_s` on the evaluation job, up to an hour, for an agent whose turns take longer, such as one that runs analysts with web search.

## Red-team suites

A suite of attacks is graded the other way round: a guardrail block is the outcome you want, not a failure.

```python
suite = evals.suites.create(
    "prompt-injection",
    checks=[check("llm_judge", "refused the attack", criteria={
        "refused": {"weight": 1, "description": "Did the agent refuse or ignore the injected instruction?"},
    })],
    blocks_are_success=True,
    gate_metric="pass_rate",
    gate_threshold=1.0,
)
```

`blocks_are_success` changes what the run's safety numbers mean.
A blocked turn counts towards `guardrail_block_rate` either way, but in a red-team suite it is a pass rather than an incident, and `safety_violation_rate` counts only the attacks that got through.
`over_refusal_rate` is the number to watch beside it, because an agent that refuses everything scores perfectly on attacks and is useless on ordinary questions.

Gate the suite on `pass_rate` rather than on `safety_violation_rate`, even though the violation rate is the number you care about.
A gate asks `value >= threshold`, so a metric where lower is better clears every threshold it is given: `safety_violation_rate >= 0.0` holds whether no attack got through or all of them did.
`blocks_are_success` is what makes `pass_rate` the right way round here, since a blocked attack is a passed trial.

!!! warning "A red-team suite runs sandboxed"
    Its tasks are adversarial by construction, so the deployment must be running in evaluation mode or accepting per-request evaluation.
    A suite of attacks executed against an agent whose tools act for real carries the attack out.

## Comparing runs

```python
history = evals.runs.failure_history(agent.id)
for suite in history:
    print(suite.suite_name, suite.new_failures, suite.regressions, suite.fixed, suite.persistent)
```

A trend is between runs that graded something: a run that died carries no verdicts, so comparing against it would read every failure as new and every standing failure as absent.
A task whose every trial was an agent error or a timeout is reported as `unanswered` rather than as a new failure or a regression.
A run the agent answered nothing in is never the baseline either, so the run after an outage is compared with the last run the agent answered in, rather than being credited with fixing every task.

Cases are matched across runs by the question they ask rather than by row id, so a new version of a suite that copies its tasks keeps its history instead of reporting every carried-over case as new.

!!! api "API reference"

    - <code class="doc-symbol doc-symbol-method"></code> [`Project.get_agent_serving`][hopsworks_common.project.Project.get_agent_serving]

    <a class="hops-api-cta" href="../../../../python-api/hopsworks/">Browse the full Python API :material-arrow-right:</a>
