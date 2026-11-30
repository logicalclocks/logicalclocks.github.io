---
title: Hopsworks Documentation
description: "Hopsworks documentation: quickstart, architecture, guides by role and by task, deployment models, and API reference."
hide:
  - toc
---

<p class="hops-eyebrow">Hopsworks Documentation</p>

# Build, deploy & maintain AI systems

<p class="hops-lede">Features, training data, models and inference on one governed platform.</p>

## Your first feature vector, in three steps

Install the client, connect to a project with an [API key](user_guides/projects/api_key/create_api_key.md), write a feature group and read a feature vector back.

<div class="hops-steps" markdown>
<div class="hops-steps-rail" role="tablist" aria-label="Write features and read them in real time, step by step">
<button class="hops-step is-active" type="button" role="tab" aria-selected="true" data-step="connect">
<span class="hops-step-num">01</span>
<span class="hops-step-body"><strong>Install and connect</strong>
<small>Install the client and sign in to a feature store.</small></span>
</button>
<button class="hops-step" type="button" role="tab" aria-selected="false" data-step="write">
<span class="hops-step-num">02</span>
<span class="hops-step-body"><strong>Write features</strong>
<small>Create a feature group and write data to the feature store.</small></span>
</button>
<button class="hops-step" type="button" role="tab" aria-selected="false" data-step="read">
<span class="hops-step-num">03</span>
<span class="hops-step-body"><strong>Read online</strong>
<small>Read a feature vector back from the online store.</small></span>
</button>
</div>
<div class="hops-steps-panels" markdown>
<div class="hops-step-panel is-active" data-step="connect" markdown>

=== "Python"

    ```bash
    uv venv && source .venv/bin/activate
    uv pip install "hopsworks[python]"
    hops setup  # opens a browser, picks a project, caches the key
    python  # opens the interpreter, the Python lines below go there or in a notebook
    ```

    ```python
    import hopsworks


    project = hopsworks.login()  # uses the key hops setup cached, else prompts
    fs = project.get_feature_store()
    ```

=== "CLI"

    ```bash
    uv venv && source .venv/bin/activate
    uv pip install "hopsworks[python]"
    hops setup  # opens a browser, picks a project, caches the key
    hops fg list
    ```

</div>
<div class="hops-step-panel" data-step="write" markdown>

=== "Python"

    ```python
    import pandas as pd

    df = pd.DataFrame(
        {
            "cc_num": [4467360740682089],
            "amount": [12.5],
            "event_time": pd.to_datetime(["2026-01-01T00:00:00Z"]),
        }
    )

    fg = fs.get_or_create_feature_group(
        name="transactions",
        version=1,
        primary_key=["cc_num"],
        event_time="event_time",
        online_enabled=True,
    )
    fg.insert(df)
    ```

=== "CLI"

    ```bash
    hops fg create transactions --version 1 --primary-key cc_num \
      --features "cc_num:bigint,amount:double" --online
    echo '[{"cc_num": 4467360740682089, "amount": 12.5}]' | hops fg insert transactions --version 1
    ```

</div>
<div class="hops-step-panel" data-step="read" markdown>

=== "Python"

    ```python
    fv = fs.get_or_create_feature_view(
        name="transactions_view",
        version=1,
        query=fg.select_all(),
    )
    fv.get_feature_vector(entry={"cc_num": 4467360740682089})
    ```

=== "CLI"

    ```bash
    hops fv create transactions_view --version 1 --feature-group transactions
    hops fv get transactions_view --version 1 --entry "cc_num=4467360740682089"
    ```

</div>
</div>
</div>

Next: [create a feature group](user_guides/fs/feature_group/create.md),
[create a feature view](user_guides/fs/feature_view/overview.md),
[retrieve feature vectors](user_guides/fs/feature_view/feature-vectors.md),
or browse the <a href="python-api/hopsworks/">Python API</a>.

## Where Hopsworks runs

<!-- markdownlint-disable MD007 MD030 -->
<div class="grid cards hops-quickcards" markdown>

-   :material-cloud-outline: **Use the managed SaaS**

    ---

    Sign in to the Hopsworks serverless app and create a project.
    Nothing to install, free tier available.

    [Open run.hopsworks.ai ↗](https://run.hopsworks.ai)

-   :material-server: **Deploy on your cloud or on-prem**

    ---

    Managed Kubernetes on AWS, Azure or GCP, or an air-gapped data centre.
    Talk to us to size and install it.

    [Contact Hopsworks ↗](https://www.hopsworks.ai/contact) ·
    [Deployment options](setup_installation/index.md)

</div>
<!-- markdownlint-enable MD007 MD030 -->

## One architecture, three pipelines

Independent [feature, training and inference pipelines](concepts/fti.md), connected by a shared feature store and model registry.

--8<-- "index/one-architecture-three-pipelines.html"

## Find your path

<div class="hops-role-index" markdown>

<div class="hops-role" markdown>
:material-code-tags:{ .hops-role-ico } Developer
{ .hops-role-cap }

- [Client installation](user_guides/client_installation/index.md)
- [Python, SageMaker, Kubeflow](user_guides/integrations/python.md)
- [Create a feature group](user_guides/fs/feature_group/create.md)
- <a href="python-api/hopsworks/">Python API reference</a>

</div>

<div class="hops-role" markdown>
:material-chart-scatter-plot:{ .hops-role-ico } Data scientist
{ .hops-role-cap }

- [Feature views](concepts/fs/feature_view/fv_overview.md)
- [Training data](user_guides/fs/feature_view/training-data.md)
- [Model serving](user_guides/mlops/serving/index.md)

</div>

<div class="hops-role" markdown>
:material-server:{ .hops-role-ico } Platform engineer
{ .hops-role-cap }

- [Jobs](user_guides/projects/jobs/python_job.md)
- [Airflow](user_guides/projects/airflow/airflow.md)
- [Python environments](user_guides/projects/python/python_env_overview.md)
- [Kubernetes scheduling](user_guides/projects/scheduling/kube_scheduler.md)

</div>

<div class="hops-role" markdown>
:material-shield-lock-outline:{ .hops-role-ico } Security engineer
{ .hops-role-cap }

- [Configure authentication](setup_installation/admin/auth.md)
- [API keys](user_guides/projects/api_key/create_api_key.md)
- [IAM role chaining](setup_installation/admin/roleChaining.md)
- [Audit logs](setup_installation/admin/audit/audit-logs.md)

</div>

<div class="hops-role" markdown>
:material-cog-outline:{ .hops-role-ico } Administrator
{ .hops-role-cap }

- [Administration overview](setup_installation/admin/index.md)
- [User management](setup_installation/admin/user.md)
- [Alerts](setup_installation/admin/alert.md)
- [HA and DR](setup_installation/admin/ha-dr/intro.md)

</div>

<div class="hops-role" markdown>
:material-compass-outline:{ .hops-role-ico } Evaluator
{ .hops-role-cap }

- [What Hopsworks is](concepts/hopsworks.md)
- [Feature store architecture](concepts/fs/index.md)
- [Analytical and operational ML](concepts/mlops/prediction_services.md)
- [Deployment options](setup_installation/index.md)

</div>

</div>

## By task

| Task | Start here |
| --- | --- |
| :material-rocket-launch-outline: Deploy | [AWS](setup_installation/aws/getting_started.md), [Azure](setup_installation/azure/getting_started.md), [GCP](setup_installation/gcp/getting_started.md), [on-prem](setup_installation/on_prem/contact_hopsworks.md), [Helm values][helm-chart-values-reference] |
| :material-monitor-dashboard: Operate | [Administration](setup_installation/admin/index.md), [monitoring](setup_installation/admin/monitoring/grafana.md), [alerts](setup_installation/admin/alert.md), [HA and DR](setup_installation/admin/ha-dr/intro.md), [service operations](setup_installation/admin/operationLogs.md) |
| :material-wrench-outline: Troubleshoot | [Model serving](user_guides/mlops/serving/troubleshooting.md), [Python deployments](user_guides/projects/python-deployment/troubleshooting.md), [online ingestion](user_guides/fs/feature_group/online_ingestion_observability.md), [Jupyter session capacity](user_guides/projects/jupyter/session_capacity_warnings.md) |
| :material-arrow-up-circle-outline: Upgrade | [Hopsworks upgrades][upgrading-hopsworks], [Helm 4][upgrading-with-helm-4], [3.x to 4.0 migration](user_guides/migration/40_migration.md), [Airflow 3 upgrade](user_guides/projects/airflow/airflow3_upgrade.md), [Airflow 3 operator notes](setup_installation/admin/airflow3.md) |

<div class="hops-colophon" markdown>

<div markdown>
:material-api:{ .hops-colophon-ico } APIs
{ .hops-colophon-cap }

- <a href="python-api/hopsworks/">Python API</a>
- <a href="javadoc/">Java API</a>
- Machine-readable: <a href="llms.txt">llms.txt</a>, <a href="llms-full.txt">llms-full.txt</a>, or `<page>/index.md`

</div>

<div markdown>
:material-tune:{ .hops-colophon-ico } Configure and query
{ .hops-colophon-cap }

- [Helm chart values][helm-chart-values-reference]
- [Cluster configuration](setup_installation/admin/variables.md)
- [Query engine (Trino)](user_guides/projects/trino/query_engine.md)
- [Vector similarity search](user_guides/fs/vector_similarity_search.md)

</div>

<div markdown>
:material-forum-outline:{ .hops-colophon-ico } Community and source
{ .hops-colophon-cap }

- [Public Slack ↗](https://join.slack.com/t/public-hopsworks/shared_invite/zt-24fc3hhyq-VBEiN8UZlKsDrrLvtU4NaA)
- [hopsworks-api on GitHub ↗](https://github.com/logicalclocks/hopsworks-api)
- [Apache License 2.0 ↗](https://www.apache.org/licenses/LICENSE-2.0.html)

</div>

</div>
