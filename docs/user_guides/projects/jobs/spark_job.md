---
description: Documentation on how to configure and execute a Spark (Scala) job on Hopsworks.
---

# How To Run A Spark Job

## Introduction

This guide will describe how to configure a job to execute a spark program inside the cluster.

All members of a project in Hopsworks can launch the following types of applications through a project's Jobs service:

- Python
- Apache Spark
- Ray

Launching a job of any type is very similar process, what mostly differs between job types is
the various configuration parameters each job type comes with.
Hopsworks support scheduling to run jobs on a regular basis,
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
Select `SPARK` to configure a Spark job.

### Step 4: Set the jar

Next step is to select the program to run.
Select `From project` if the file is already in Hopsworks, `Upload new file` to pick one from your computer, or `Create new file` to write one in an editor.
The figure below uses `From project`.
After that set the name for the job.
By default, the job name is the same as the file name, but you can customize it here.

<p align="center">
  <figure>
    <img src="../../../../assets/images/guides/jobs/upload_job_spark_file.gif" alt="Configure program">
    <figcaption>Configure program</figcaption>
  </figure>
</p>

### Step 5: Set the main class

Next step is to set the main class for the application.
Then specify [advanced configuration](#step-7-optional-advanced-configuration) or click `Create job` to create the job.

<p align="center">
  <figure>
    <img src="../../../../assets/images/guides/jobs/spark_main_class.gif" alt="Set the main class">
    <figcaption>Set the main class</figcaption>
  </figure>
</p>

### Step 6 (optional): Set the Spark script arguments

In the job settings, you can specify arguments for your Spark script.
Remember to handle the arguments inside your Spark script.

<p align="center">
  <figure>
    <img src="../../../../assets/images/guides/jobs/job_spark_args.png" alt="Configure Spark script arguments">
    <figcaption>Configure Spark script arguments</figcaption>
  </figure>
</p>

### Step 7 (optional): Advanced configuration

Resource allocation for the Spark driver and executors can be configured, also the number of executors and whether dynamic execution should be enabled.

- `Environment`: The environment to use, must be based on `spark-feature-pipeline`

- `Driver memory`: Number of MBs to allocate for the Spark driver

- `Driver virtual cores`: Number of cores to allocate for the Spark driver

- `Driver overhead factor`: Fraction of the driver memory that Spark adds to the driver pod as non-heap headroom.
  Prefilled with 0.40.
  Clear the field to let Spark decide, which for a jar job is 0.10.

- `Driver disk`: Local disk limit of the Spark driver, in GB.
  Empty means no limit; a driver that writes more is evicted and the job fails.

- `Executor memory`: Number of MBs to allocate for each Spark executor

- `Executor virtual cores`: Number of cores to allocate for each Spark executor

- `Executor overhead factor`: Fraction of the executor memory that Spark adds to each executor pod as non-heap headroom.
  Prefilled with 0.40.
  Clear the field to let Spark decide, which for a jar job is 0.10.
  Raise it when executors are OOMKilled.

- `Executor disk`: Local disk limit of each Spark executor, in GB.
  Empty means no limit; an executor that writes more is evicted.

- `Dynamic/Static`: Run the Spark application in static or dynamic allocation mode (see [spark docs](https://spark.apache.org/docs/latest/configuration.html#dynamic-allocation) for details).
  On a cluster that schedules jobs with Kueue, only static is allowed: a job with dynamic allocation is refused, and new jobs default to static ([Spark jobs and Kueue](../scheduling/kueue_details.md#spark-jobs)).

<p align="center">
  <figure>
    <img src="../../../../assets/images/guides/jobs/spark_resource_and_compute.png" alt="Resource configuration for the Spark job">
    <figcaption>Resource configuration for the Spark job</figcaption>
  </figure>
</p>

Additional files or dependencies required for the Spark job can be configured.

- `Additional archives`: List of archives to be extracted into the working directory of each executor.

- `Additional jars`: List of jars to be placed in the working directory of each executor.

- `Additional python dependencies`: List of python files and archives to be placed on each executor and added to PATH.

- `Additional files`: List of files to be placed in the working directory of each executor.

<p align="center">
  <figure>
    <img src="../../../../assets/images/guides/jupyter/spark_additional_files.png" alt="File configuration for the Spark job">
    <figcaption>File configuration for the Spark job</figcaption>
  </figure>
</p>

Line-separates [properties](https://spark.apache.org/docs/3.1.1/configuration.html) to be set for the Spark application.
For example, changing the configuration variables for the Kryo Serializer or setting environment variables for the driver, you can set the properties as shown below.

<p align="center">
  <figure>
    <img src="../../../../assets/images/guides/jupyter/spark_properties.png" alt="File configuration for the Spark job">
    <figcaption>Additional Spark configuration</figcaption>
  </figure>
</p>

### Step 8: (Kueue enabled) Select a Queue

If the cluster is installed with Kueue enabled, you can select a queue in which the job should run.
Select it in the `Kubernetes scheduling constraints` card of the full job configuration page; without one, the job runs in the project's default queue.
Under Kueue a Spark job runs with a fixed number of executors, see [Spark jobs and Kueue](../scheduling/kueue_details.md#spark-jobs).

![Default queue for job](../../../assets/images/guides/project/scheduler/job_queue.png)

### Step 9: Execute the job

Now click the `Run` button to start the execution of the job, and then click on `Executions` to see the list of all executions.

<p align="center">
  <figure>
    <img src="../../../../assets/images/guides/jobs/start_job_spark.gif" alt="Start job execution">
    <figcaption>Start job execution</figcaption>
  </figure>
</p>

### Step 10: Application logs

Each execution row of a Spark job carries `Spark UI`, `Metrics`, `Monitor`, `Logs` and `Live Logs`.
While the execution is running, click `Spark UI` to open the Spark UI in a separate tab, or `Live Logs` to follow the logs as they are produced.
While the execution runs, `Monitor` shows the execution's Kubernetes pods and their events.
A `Monitor` dialog that is open when the execution ends keeps the final status, so the pods of a failed run can still be read.

Once the execution is finished, you can click on `Logs` to see the full logs for execution.

<p align="center">
  <figure>
    <img src="../../../../assets/images/guides/jobs/spark_logs.png" alt="Access Spark logs">
    <figcaption>Access Spark logs</figcaption>
  </figure>
</p>

## Code

### Step 1: Upload the Spark jar

This snippet assumes the Spark program is in the current working directory and named `sparkpi.jar`.

It will upload the jar to the `Resources` dataset in your project.

```python
import hopsworks


project = hopsworks.login()

dataset_api = project.get_dataset_api()

uploaded_file_path = dataset_api.upload("sparkpi.jar", "Resources")
```

### Step 2: Create Spark job

In this snippet we get the `JobsApi` object to get the default job configuration for a `SPARK` job, set the python script to run and create the `Job` object.

```python
jobs_api = project.get_job_api()

spark_config = jobs_api.get_configuration("SPARK")

spark_config["appPath"] = uploaded_file_path
spark_config["mainClass"] = "org.apache.spark.examples.SparkPi"

job = jobs_api.create_job("pyspark_job", spark_config)
```

### Step 3: Execute the job

In this snippet we execute the job synchronously, that is wait until it reaches a terminal state, and then download and print the logs.

```python
execution = job.run(await_termination=True)

out, err = execution.download_logs()

f_out = open(out, "r")
print(f_out.read())

f_err = open(err, "r")
print(f_err.read())
```

## Configuration

The following table describes the job configuration parameters for a SPARK job.

`conf = jobs_api.get_configuration("SPARK")`

| Field | Type | Description | Default |
| --- | --- | --- | --- |
| <nobr>`conf['type']`</nobr> | string | Type of the job configuration | `"sparkJobConfiguration"` |
| <nobr>`conf['appPath']`</nobr> | string | Project path to spark program (e.g., `Resources/foo.jar`) | `null` |
| <nobr>`conf['mainClass']`</nobr> | string | Name of the main class to run (e.g., `org.company.Main`) | `null` |
| <nobr>`conf['defaultArgs']`</nobr> | string | Arguments to pass to the program. Will be overridden if arguments are passed explicitly via `Job.run(args="...")` | `null` |
| <nobr>`conf['environmentName']`</nobr> | string | Name of the project spark environment to use | `"spark-feature-pipeline"` |
| <nobr>`conf['spark.driver.cores']`</nobr> | float | Number of CPU cores allocated for the driver | `1.0` |
| <nobr>`conf['spark.driver.memory']`</nobr> | int | Memory allocated for the driver (in MB) | `2048` |
| <nobr>`conf['spark.executor.instances']`</nobr> | int | Number of executor instances | `1` |
| <nobr>`conf['spark.executor.cores']`</nobr> | float | Number of CPU cores per executor | `1.0` |
| <nobr>`conf['spark.executor.memory']`</nobr> | int | Memory allocated per executor (in MB) | `4096` |
| <nobr>`conf['spark.driver.memoryOverheadFactor']`</nobr> | float | Fraction of the driver memory added to the driver pod as non-heap overhead. `null` keeps Spark's default: 0.10 for Spark jobs, 0.40 for PySpark | `null` |
| <nobr>`conf['spark.executor.memoryOverheadFactor']`</nobr> | float | Fraction of the executor memory added to each executor pod as non-heap overhead. `null` keeps Spark's default: 0.10 for Spark jobs, 0.40 for PySpark | `null` |
| <nobr>`conf['driverDiskGb']`</nobr> | int | Local disk limit of the driver in GB, `1` to `16384`; not set means no limit | `null` |
| <nobr>`conf['executorDiskGb']`</nobr> | int | Local disk limit of each executor in GB, `1` to `16384`; not set means no limit | `null` |
| <nobr>`conf['spark.dynamicAllocation.enabled']`</nobr> | boolean | Enable dynamic allocation of executors. Must be `false` on a cluster with Kueue | `true`, `false` with Kueue |
| <nobr>`conf['spark.dynamicAllocation.minExecutors']`</nobr> | int | Minimum number of executors with dynamic allocation | `1` |
| <nobr>`conf['spark.dynamicAllocation.maxExecutors']`</nobr> | int | Maximum number of executors with dynamic allocation | `2` |
| <nobr>`conf['spark.dynamicAllocation.initialExecutors']`</nobr> | int | Initial number of executors with dynamic allocation | `1` |
| <nobr>`conf['spark.blacklist.enabled']`</nobr> | boolean | Whether executor/node blacklisting is enabled | `false` |
| <nobr>`conf['files']`</nobr> | string | Comma-separated string of HDFS path(s) to files to be made available to the application. Example: `hdfs:///Project/<project_name>/Resources/file1.py,...` | `null` |
| <nobr>`conf['pyFiles']`</nobr> | string | Comma-separated string of HDFS path(s) to Python modules to be made available to the application. Example: `hdfs:///Project/<project_name>/Resources/file1.py,...` | `null` |
| <nobr>`conf['jars']`</nobr> | string | Comma-separated string of HDFS path(s) to jars to be included in CLASSPATH. Example: `hdfs:///Project/<project_name>/Resources/app.jar,...` | `null` |
| <nobr>`conf['archives']`</nobr> | string | Comma-separated string of HDFS path(s) to archives to be made available to the application. Example: `hdfs:///Project/<project_name>/Resources/archive.zip,...` | `null` |
| <nobr>`conf['properties']`</nobr> | string | A new line separated (`\n`) list of properties to pass to the Spark application. The properties should be in the format `name=value` | `null` |

## Accessing project data

### Read directly from the filesystem (recommended)

To read a dataset in your project using Spark, use the full filesystem path where the data is stored.
For example, to read a CSV file named `data.csv` located in the `Resources` dataset of a project called `my_project`:

```java
Dataset<Row> df = spark.read()
    .option("header", "true")       // CSV has header
    .option("inferSchema", "true")  // Infer data types
    .csv("/Projects/my_project/Resources/data.csv");

df.show();
```

### Additional files

Different file types can be attached to the spark job and made available in the `/srv/hops/artifacts` folder when the Spark job is started.
This configuration is mainly useful when you need to add additional configuration such as jars that needs to be added to the CLASSPATH.

When reading data in your Spark job it is recommended to use the Spark read API as previously demonstrated, since this reads from the filesystem directly, whereas `Additional files` configuration options will download the files in its entirety and is not a scalable option.

## Environment variables

User-defined environment variables can be attached to a Spark job under the
*Environment variables* panel of the advanced configuration. Each entry is a
`KEY=VALUE` pair that is set on the Spark driver container for every execution
of the job.

!!! info "Account-level variables also apply"
    Variables defined under [Account settings → Environment variables][account-level-environment-variables] are also injected into the Spark driver and executors.
    A value set on the job overrides the account-level value with the same name for this job only.

```python
import os

from pyspark.sql import SparkSession


spark = SparkSession.builder.getOrCreate()
bucket = os.environ["MY_S3_BUCKET"]
df = spark.read.parquet(f"s3a://{bucket}/events/")
df.printSchema()
```

Backfill runs, and scheduled runs of a job with the [time window turned on][turn-the-window-on-for-a-job], also receive `HOPS_START_TIME` and `HOPS_END_TIME` describing the data interval the run should process, and the scheduled runs also `HOPS_LOGICAL_DATE`.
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
