---
description: Documentation on how to configure and execute a Python job on Hopsworks.
---

# How To Run A Python Job

## Introduction

This guide will describe how to configure a job to execute a python script inside the cluster.

All members of a project in Hopsworks can launch the following types of applications through a project's Jobs service:

- Python
- Apache Spark
- Ray

Launching a job of any type is very similar process, what mostly differs between job types is
the various configuration parameters each job type comes with.
Hopsworks support scheduling jobs to run on a regular basis,
e.g backfilling a Feature Group by running your feature engineering pipeline nightly.
Scheduling can be done both through the UI and the python API,
checkout [our Scheduling guide](schedule_job.md).

## UI

### Step 1: Jobs overview

The image below shows the Jobs overview page in Hopsworks and is accessed by clicking `Jobs` in the sidebar.

<p align="center">
  <figure>
    <img src="../../../../assets/images/guides/jobs/jobs_overview.png" alt="Jobs overview">
    <figcaption>Jobs overview</figcaption>
  </figure>
</p>

### Step 2: Create new job dialog

Click `New Job` and the following dialog will appear.

<p align="center">
  <figure>
    <img src="../../../../assets/images/guides/jobs/create_new_job.png" alt="Create new job dialog">
    <figcaption>Create new job dialog</figcaption>
  </figure>
</p>

### Step 3: Set the job type

The `Type` radio offers `PYTHON`, `SPARK` and `AGENT TASK`, and `RAY` when Ray is enabled; `PYTHON` is selected by default.
Leave it on `PYTHON` to configure a Python job.

### Step 4: Set the script

Next step is to select the python script to run.
Select `From project` if the file is already in Hopsworks, `Upload new file` to pick one from your computer, or `Create new file` to write one in an editor.
The figure below uses `From project`.
By default, the job name is the same as the file name, but you can customize it as shown.

<p align="center">
  <figure>
    <img src="../../../../assets/images/guides/jobs/upload_job_py_file.gif" alt="Configure program">
    <figcaption>Configure program</figcaption>
  </figure>
</p>

### Step 5 (optional): Set the Python script arguments

In the job settings, you can specify arguments for your Python script.
Remember to handle the arguments inside your Python script.

<p align="center">
  <figure>
    <img src="../../../../assets/images/guides/jobs/job_notebook_args.png" alt="Configure Python script arguments">
    <figcaption>Configure Python script arguments</figcaption>
  </figure>
</p>

### Step 6 (optional): Additional configuration

Click `Advanced options` in the dialog to open the full job configuration page.
There you can also set the following configuration settings for a `PYTHON` job.

- `Environment`: The python environment to use: a feature engineering or model training environment, or `python-agent-pipeline` or a clone of it ([Python environments](../python/python_env_overview.md))
- `Container memory`: The amount of memory in MB to be allocated to the Python script
- `Container cores`: The number of cores to be allocated for the Python script
- `Container disk`: Local disk limit of the Python script's container, in GB, for example for files under `/tmp`.
  Empty means no limit; a job that writes more is evicted and the execution fails.
  Files under `/hopsfs` don't count, though the mount keeps a file on the node's local disk while it is open for writing.
- `Additional files`: List of files that will be locally accessible in the working directory of the application.
  Only recommended to use if project datasets are not mounted under `/hopsfs`.
  You can always modify the arguments in the job settings.
- `Environment variables`: Custom `KEY=VALUE` pairs that are set on the container for every
  execution of this job. Read them in your Python code with `os.environ["MY_KEY"]`. See
  [Environment variables](#environment-variables) below.
- `HopsFS mount`: Memory (MB), cores and namenode connections of the container that serves `/hopsfs`.
  Prefilled with the cluster defaults; raise them for large datasets or many concurrent reads and writes on `/hopsfs`.
  The mount's memory and cores count towards the project's resource quota, if it has one.

<p align="center">
  <figure>
    <img src="../../../../assets/images/guides/jobs/configure_py.png" alt="Additional configuration">
    <figcaption>Additional configuration</figcaption>
  </figure>
</p>

### Step 7: (Kueue enabled) Select a Queue

If the cluster is installed with Kueue enabled, you will need to select a queue in which the job should run.
Select it in the `Kubernetes scheduling constraints` card of the full job configuration page.

![Default queue for job](../../../assets/images/guides/project/scheduler/job_queue.png)

### Step 8: Execute the job

Now click the `Run` button to start the execution of the job.
Then open the `Executions` tab to see the list of all executions.

Once the execution is finished, click on `Logs` to see the logs for the execution.
While the execution runs, `Monitor` on its row shows the execution's Kubernetes pod and its events.
A `Monitor` dialog that is open when the execution ends keeps the final status, so the pod of a failed run can still be read.
For an execution that was re-run, the logs open on the latest attempt, and a selector switches to an earlier one; `execution.download_logs(attempt=...)` downloads an earlier attempt's logs.

<p align="center">
  <figure>
    <img src="../../../../assets/images/guides/jobs/start_job_py.gif" alt="Start job execution">
    <figcaption>Start job execution</figcaption>
  </figure>
</p>

## Code

### Step 1: Upload the Python script

This snippet assumes the python script is in the current working directory and named `script.py`.

It will upload the python script to the `Resources` dataset in your project.

```python
import hopsworks


project = hopsworks.login()

dataset_api = project.get_dataset_api()

uploaded_file_path = dataset_api.upload("script.py", "Resources")
```

### Step 2: Create Python job

In this snippet we get the `JobsApi` object to get the default job configuration for a `PYTHON` job, set the python script and override the environment to run in, and finally create the `Job` object.

```python
jobs_api = project.get_job_api()

py_job_config = jobs_api.get_configuration("PYTHON")

# Set the application file
py_job_config["appPath"] = uploaded_file_path

# Override the python job environment
py_job_config["environmentName"] = "python-feature-pipeline"

job = jobs_api.create_job("py_job", py_job_config)
```

### Step 3: Execute the job

In this snippet we execute the job synchronously, that is wait until it reaches a terminal state, and then download and print the logs.

```python
# Run the job
execution = job.run(await_termination=True)

# Download logs
out, err = execution.download_logs()

f_out = open(out, "r")
print(f_out.read())

f_err = open(err, "r")
print(f_err.read())
```

## Configuration

The following table describes the job configuration parameters for a PYTHON job.

`conf = jobs_api.get_configuration("PYTHON")`

| Field | Type | Description | Default |
| --- | --- | --- | --- |
| <nobr>`conf['type']`</nobr> | string | Type of the job configuration | `"pythonJobConfiguration"` |
| <nobr>`conf['appPath']`</nobr> | string | Project relative path to script (e.g., `Resources/foo.py`) | `null` |
| <nobr>`conf['defaultArgs']`</nobr> | string | Arguments to pass to the script. Will be overridden if arguments are passed explicitly via `Job.run(args="...")` | `null` |
| <nobr>`conf['environmentName']`</nobr> | string | Name of the project Python environment to use | `"pandas-training-pipeline"` |
| <nobr>`conf['resourceConfig']['cores']`</nobr> | float | Number of CPU cores to be allocated | `1.0` |
| <nobr>`conf['resourceConfig']['memory']`</nobr> | int | Number of MBs to be allocated | `2048` |
| <nobr>`conf['resourceConfig']['gpus']`</nobr> | int | Number of GPUs to be allocated | `0` |
| <nobr>`conf['resourceConfig']['diskGb']`</nobr> | int | Local disk limit of the container in GB, `1` to `16384`; not set means no limit | `null` |
| <nobr>`conf['logRedirection']`</nobr> | boolean | Whether logs are redirected | `true` |
| <nobr>`conf['jobType']`</nobr> | string | Type of job | `"PYTHON"` |
| <nobr>`conf['files']`</nobr> | string | Comma-separated string of HDFS path(s) to files to be made available to the application. Example: `hdfs:///Project/<project>/Resources/file1.py,...` | `null` |
| <nobr>`conf['hopsfsMountConfig']`</nobr> | dict | Resources of the `/hopsfs` mount container, each key optional and defaulting to the cluster's: `memory` (int, limit in MB, `512` to `1048576`), `cores` (float, request, `0.001` to `64` and at most the cluster's mount CPU limit) and `namenodeConnections` (int, `1` to `32`). `get_configuration` returns it only when the project default sets it, so assign the whole dict: `conf['hopsfsMountConfig'] = {"memory": 4096}` | `null` |

## Accessing project data

!!! notice "Recommended approach if `/hopsfs` is mounted"
    If your Hopsworks installation is configured to mount the project datasets under `/hopsfs`, which it is in most cases, then please refer to this section instead of the `Additional files` property to reference file resources.

### Absolute paths

The project datasets are mounted under `/hopsfs`, so you can access `data.csv` from the `Resources` dataset using `/hopsfs/Resources/data.csv` in your script.
Shared datasets are accessible at `/hopsfs/shared-datasets/<source-project>/<dataset-name>` if HopsFS is mounted.
The shared datasets directory is also available through the `SHARED_DATASETS_DIR` environment variable.

### Relative paths

The script's working directory is the folder it is located in.
For example, if it is located in the `Resources` dataset, and you have a file named `data.csv` in that dataset, you simply access it using `data.csv`.
Also, if you write a local file, for example `output.txt`, it will be saved in the `Resources` dataset.

## Environment variables

User-defined environment variables can be attached to a Python job under the *Environment variables* panel of the advanced options page.
Each entry is a `KEY=VALUE` pair that is set on the container for every execution of the job.

!!! info "Account-level variables also apply"
    Variables defined under [Account settings → Environment variables][account-level-environment-variables] are also injected into this job.
    A value set on the job overrides the account-level value with the same name for this job only.

```python
# inside your Python job script
import os


api_key = os.environ["MY_API_KEY"]
region = os.environ.get("AWS_REGION", "us-east-1")
print(f"Using {api_key[:4]}*** in {region}")
```

Backfill runs, and scheduled runs of a job with the [time window turned on][turn-the-window-on-for-a-job], also receive `HOPS_START_TIME` and `HOPS_END_TIME` describing the data interval they should process, and the scheduled runs also `HOPS_LOGICAL_DATE`.
In such a run, `fg.read()` on a feature group with an event time returns only the rows whose event time falls in that interval, and `fg.read(all_rows=True)` ignores the interval.
See [Scheduling][logical-time-and-data-intervals] and [Batch feature pipelines][batch-feature-pipelines].

!!! warning "Reserved names"
    Names starting with `HOPS_` are reserved by the scheduler.
    Setting them in the *Environment variables* panel overrides the scheduler value for every execution.
    The UI shows a warning callout when you do this.

!!! api "API reference"

    - <code class="doc-symbol doc-symbol-method"></code> [`Project.get_job_api`][hopsworks_common.project.Project.get_job_api]
    - <code class="doc-symbol doc-symbol-class"></code> [`JobsApi`][hopsworks.core.job_api.JobsApi]
        - <code class="doc-symbol doc-symbol-method"></code> [`get_configuration`][hopsworks.core.job_api.JobsApi.get_configuration]
        - <code class="doc-symbol doc-symbol-method"></code> [`create_job`][hopsworks.core.job_api.JobsApi.create_job]
    - <code class="doc-symbol doc-symbol-class"></code> [`Job`][hopsworks_common.job.Job]
        - <code class="doc-symbol doc-symbol-method"></code> [`run`][hopsworks_common.job.Job.run]
    - <code class="doc-symbol doc-symbol-class"></code> [`Execution`][hopsworks_common.execution.Execution]
        - <code class="doc-symbol doc-symbol-method"></code> [`download_logs`][hopsworks_common.execution.Execution.download_logs]
    - <code class="doc-symbol doc-symbol-method"></code> [`DatasetApi.upload`][hopsworks_common.core.dataset_api.DatasetApi.upload]

    <a class="hops-api-cta" href="../../../../python-api/hopsworks/">Browse the full Python API :material-arrow-right:</a>
