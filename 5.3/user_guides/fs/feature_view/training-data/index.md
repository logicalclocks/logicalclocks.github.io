# Training data

Training data can be created from the feature view and used by different ML libraries for training different models.

You can read [training data concepts](../../../concepts/fs/feature_view/offline_api.md) for more details.
To see a full example of how to create training data, you can read [this notebook](https://github.com/logicalclocks/hopsworks-tutorials/blob/master/batch-ai-systems/fraud_batch/2_fraud_batch_training_pipeline.ipynb).

<!-- markdownlint-disable-next-line MD042 -->
[](){ #arrowflight-server-with-duckdb }
Python clients read and create in-memory training data through the ArrowFlight Server with DuckDB, which Hopsworks enables by default.
For small and moderately sized datasets (what fits in a pandas DataFrame) it avoids the start-up cost of a Spark job.
Larger datasets can be materialised to files.

## Creation

It can be created as in-memory DataFrames or materialised as `tfrecords`, `parquet`, `csv`, or `tsv` files to HopsFS or in all other locations, for example, S3, GCS.
A `parquet` training dataset, the default format, is written by the ArrowFlight Server with DuckDB when it goes to the default location and has no splits or transformation functions; set `write_options={"use_spark": True}` to write it with Spark instead.
Any other training dataset is written by a `PySparkJob`, and `create_training_data` waits for that job to finish by default.
However, you can run the job asynchronously by passing `write_options={"wait_for_job": False}`.
You can monitor the job status in the [jobs overview UI](../../projects/jobs/pyspark_job.md#step-1-jobs-overview).

```python
# create a training dataset as dataframe
feature_df, label_df = feature_view.training_data(
    description="transactions fraud batch training dataset",
)

# materialise a training dataset
version, job = feature_view.create_training_data(
    description="transactions fraud batch training dataset",
    data_format="csv",
    write_options={"wait_for_job": False},
)  # By default, it is materialised to HopsFS
print(job.id)  # get the job's id and view the job status in the UI
```

!!! note "Growing a training dataset over time"
    A materialized training dataset version cannot be appended to or modified in place.
    To retrain on new data, create a new training dataset version.
    If you need training data to keep growing, for example with a daily batch for a time-series model, do that computation once in a [derived feature group][assign-parents-to-a-feature-group] that is kept up to date as new data arrives, then create a new training dataset version from it whenever you need updated data.

### Extra filters {#training-data-extra-filters}

Sometimes data scientists need to train different models using subsets of a dataset.
For example, there can be different models for different countries, seasons, and different groups.
One way is to create different feature views for training different models.
Another way is to add extra filters on top of the feature view when creating training data.

In the [transaction fraud example](https://github.com/logicalclocks/hopsworks-tutorials/blob/master/batch-ai-systems/fraud_batch/1_fraud_batch_feature_pipeline.ipynb), there are different transaction categories, for example: "Health/Beauty", "Restaurant/Cafeteria", "Holliday/Travel" etc.
Examples below show how to create training data for different transaction categories.

```python
# Create a training dataset for Health/Beauty
df_health = feature_view.training_data(
    description="transactions fraud batch training dataset for Health/Beauty",
    extra_filter=trans_fg.category == "Health/Beauty",
)
# Create a training dataset for Restaurant/Cafeteria and Holliday/Travel
df_restaurant_travel = feature_view.training_data(
    description="transactions fraud batch training dataset for Restaurant/Cafeteria and Holliday/Travel",
    extra_filter=trans_fg.category == "Restaurant/Cafeteria"
    and trans_fg.category == "Holliday/Travel",
)
```

### Lookback window for PIT joins {#training-data-lookback}

When training data is materialised from a Feature View that joins multiple Feature Groups, the PIT join scans every historical partition of the root and every joined Feature Group.
The `lookback` argument caps how far back the join is allowed to consider rows from the root and each joined Feature Group, so the engine can prune partitions before reading any files.
Apply the same window uniformly with `FeatureGroupLookback`, or use `Lookback` for per-Feature-Group control; the argument shape mirrors the one accepted by `get_batch_data` (see [the batch-data lookback section][batch-data-lookback]).

```python
import datetime

from hsfs.constructor.lookback import FeatureGroupLookback


version, job = feature_view.create_training_data(
    start_time=datetime.date(2026, 5, 10),
    end_time=datetime.date(2026, 5, 17),
    description="fraud batch training data, weekly partition pruning",
    lookback=FeatureGroupLookback(
        key="PARTITION_KEY",
        start=datetime.date(2026, 5, 10),
        end=datetime.date(2026, 5, 17),
    ),
)
```

Equivalent dict form (no `FeatureGroupLookback` import, but `datetime` is still required for the bound values):

```python
import datetime


version, job = feature_view.create_training_data(
    start_time=datetime.date(2026, 5, 10),
    end_time=datetime.date(2026, 5, 17),
    description="fraud batch training data, weekly partition pruning",
    lookback={
        "key": "PARTITION_KEY",
        "start": datetime.date(2026, 5, 10),
        "end": datetime.date(2026, 5, 17),
    },
)
```

For different lookbacks per joined Feature Group, pass a `Lookback`. See the [per-feature-group lookback section][batch-data-lookback] of the batch-data guide for the full shape.

The resolved window is persisted with the training dataset, so re-reading the same training dataset version reconstructs the same per-join predicate.
The same parameter is accepted by `create_train_test_split` and `create_train_validation_test_split`.

### Train/Validation/Test Splits

In most cases, ML practitioners want to slice a dataset into multiple splits, most commonly train-test splits or train-validation-test splits, so that they can train and test their models.
Feature view provides a sklearn-like API for this purpose, so it is very easy to create a training dataset with different splits.

Create a training dataset (as in-memory DataFrames) or materialise a training dataset with train and test splits.

```python
# create a training dataset
X_train, X_test, y_train, y_test = feature_view.train_test_split(test_size=0.2)

# materialise a training dataset
version, job = feature_view.create_train_test_split(
    test_size=0.2,
    description="transactions fraud batch training dataset",
    data_format="csv",
)
```

Create a training dataset (as in-memory DataFrames) or materialise a training dataset with train, validation, and test splits.

```python
# create a training dataset as DataFrame
X_train, X_val, X_test, y_train, y_val, y_test = (
    feature_view.train_validation_test_split(
        validation_size=0.3, test_size=0.2
    )
)

# materialise a training dataset
version, job = feature_view.create_train_validation_test_split(
    validation_size=0.3,
    test_size=0.2,
    description="transactions fraud batch training dataset",
    data_format="csv",
)
```

## Read Training Data

Once you have created a training dataset, all its metadata are saved in Hopsworks.
This enables you to reproduce exactly the same dataset at a later point in time.
This holds for training data as both DataFrames or files.
That is, you can delete the training data files (for example, to reduce storage costs), but still reproduce the training data files later on if you need to.

```python
# get a training dataset
feature_df, label_df = feature_view.get_training_data(
    training_dataset_version=1
)

# get a training dataset with train and test splits
X_train, X_test, y_train, y_test = feature_view.get_train_test_split(
    training_dataset_version=1
)

# get a training dataset with train, validation and test splits
X_train, X_val, X_test, y_train, y_val, y_test = (
    feature_view.get_train_validation_test_split(training_dataset_version=1)
)
```

## Passing Context Variables to Transformation Functions

Once you have [defined a transformation function using a context variable](../transformation_functions.md#passing-context-variables-to-transformation-function), you can pass the required context variables using the `transformation_context` parameter when generating IN-MEMORY training data or materializing a training dataset.

!!! note
    Passing context variables for materializing a training dataset is only supported in the PySpark Kernel.

!!! example "Passing context variables while creating training data."
    === "Python"

        ```python
        # Passing context variable to IN-MEMORY Training Dataset.
        X_train, X_test, y_train, y_test = feature_view.get_train_test_split(
            training_dataset_version=1,
            primary_key=True,
            event_time=True,
            transformation_context={"context_parameter": 10},
        )

        # Passing context variable to Materialized Training Dataset.
        version, job = feature_view.get_train_test_split(
            training_dataset_version=1,
            primary_key=True,
            event_time=True,
            transformation_context={"context_parameter": 10},
        )
        ```

## Read training data with primary key(s) and event time

For certain use cases, e.g., time series models, the input data needs to be sorted according to the primary key(s) and event time combination.
Primary key(s) and event time are not usually included in the feature view query as they are not features used for training.
To retrieve the primary key(s) and/or event time when retrieving training data, you need to set the parameters `primary_key=True` and/or `event_time=True`.

```python
# get a training dataset
X_train, X_test, y_train, y_test = feature_view.get_train_test_split(
    training_dataset_version=1,
    primary_key=True,
    event_time=True,
)
```

!!! note
    All primary and event time columns of all the feature groups included in the feature view will be returned.
    If they have the same names across feature groups and the join prefix was not provided then reading operation will fail with ambiguous column exception.
    Make sure to define the join prefix if primary key and event time columns have the same names across feature groups.

    To use primary key(s) and event time column with materialized training datasets it needs to be created with `primary_key=True` and/or `with_event_time=True`.

## Reproducible training data {#reproducible-training-data}

When a training dataset version is created, Hopsworks records the snapshot of every feature group it reads: the Delta version, Iceberg snapshot or Hudi instant of the feature group's latest commit.
Every later read of that version opens those snapshots, on the engines and storage listed below.
This covers re-reading training data created as DataFrames, the job that writes training data files, and recreating files after `purge_training_data`.
Reading training data files that still exist reads the files themselves.
Rows ingested after the version was created, even with event times inside its window, and rows updated or deleted since, do not change it.
The event-time window, extra filters and splits apply as before.

```python
# created on day 9
X, y = feature_view.training_data(
    start_time="2026-01-01", end_time="2026-01-11"
)

# measurements for days 4 to 9 arrive late, on day 10

# re-reading version 1 leaves them out
X, y = feature_view.get_training_data(training_dataset_version=1)
```

Random splits are assigned from a seeded hash of each row's features and labels, so a re-read puts the same rows in the same split.
Pass `seed` to choose the seed; without one, Hopsworks generates a seed and stores it with the version.
pandas, Polars and Spark compute the same hash, so the split is the same on the Python and Spark engines, for every DataFrame type and across library upgrades.
Each row's hash falls in the range of one split, so split sizes follow the proportions approximately, as with Spark's `randomSplit`, and rows with the same features and labels land in the same split.
A re-read applies the transformation statistics stored with the version instead of fitting them again.

```python
X_train, X_test, y_train, y_test = feature_view.train_test_split(
    test_size=0.2, seed=42
)
```

Each training dataset lists the snapshots it read, and says when it cannot be re-created exactly:

```python
for td in feature_view.get_training_datasets():
    print(td.version, td.reproducible, td.not_reproducible_reasons)
    print(td.feature_group_commits)
```

A version cannot be re-created exactly when it:

- was created before Hopsworks recorded feature group snapshots, or by an older client;
- reads a Delta or Iceberg feature group whose latest commit was written before the upgrade that added snapshot recording, or by an older client, since such a commit has no table version to open; write to the feature group once with a client of this Hopsworks version before creating the version;
- reads an external feature group, which keeps no commits;
- was created from a `spine_df`, which is not stored.

Batch inference reads the latest data, also after `init_batch_scoring(training_dataset_version=...)`.

### When the history has been removed

Hopsworks does not stop table maintenance from removing history that a training dataset version reads: Delta `delta_vacuum` and log cleanup, Hudi cleaning and archival, and Iceberg snapshot expiry.
Compaction changes no rows, so on its own it does not cost a version its history.
When `delta_optimize` rewrote the files of a recorded Delta version and `delta_vacuum` then deleted them, or an Iceberg compaction was followed by snapshot expiry, the version is read from the rewritten files.
This holds for a new version too, which records the feature group's latest commit and not the compaction after it.
It needs the table to still show that nothing but compaction came after the recorded snapshot:

- no write, schema change or table property change in between;
- for Delta, the log entries from the recorded version to the compaction, which log cleanup removes once a later checkpoint covers them and they are older than the log retention;
- for Delta, a compaction that rewrote no file carrying a deletion vector, and at most 256 log entries of maintenance to follow;
- for Iceberg, every compaction snapshot from the recorded one on, which a later snapshot expiry can remove.

Reading a version whose snapshot cannot be read fails with `hopsworks.client.exceptions.MissingSnapshotError`, which names the snapshot:

```text
Training dataset version 1 of feature view air_quality version 1 cannot be re-created exactly. Feature group sensors version 1 no longer has the snapshot it was read at (Delta version 3, committed 2026-01-09 08:00:00 UTC). Its history was removed by vacuum, log cleanup or snapshot expiry. Create a new training dataset version to read the current data.
```

For a feature group on S3 or GCS, the Query Service reports a deleted data file as a failed read of that file instead.

### Engines and storage

The Spark engine opens the recorded snapshots of Delta, Iceberg and Hudi feature groups.
The Python engine reads them through the Hopsworks Query Service, which opens:

- Delta and Iceberg snapshots on HopsFS, S3 and GCS;
- a Hudi feature group only at its latest commit, since after Hudi cleaning the Query Service cannot tell which files an older commit read.

When the Query Service cannot open a recorded snapshot, such as an older Hudi commit or an Iceberg feature group in an AWS Glue catalog, the read fails with an error that says so, rather than returning newer data.
Use the Spark engine to re-create those versions.

## Deletion

To clean up unused training data, you can delete all training data or for a particular version.
Note that all metadata of training data and materialised files stored in HopsFS will be deleted and cannot be recreated anymore.

```python
# delete a training data version
feature_view.delete_training_dataset(training_dataset_version=1)

# delete all training datasets
feature_view.delete_all_training_datasets()
```

It is also possible to keep the metadata and delete only the materialised files.
Then you can recreate the deleted files by just specifying a version, and you get back the exact same dataset again, as long as the feature group snapshots it read still exist (see [Reproducible training data](#reproducible-training-data)).
This is useful when you are running out of storage.

```python
# delete files of a training data version
feature_view.purge_training_data(training_dataset_version=1)

# delete files of all training datasets
feature_view.purge_all_training_data()
```

To recreate a training dataset:

```python
feature_view.recreate_training_dataset(training_dataset_version=1)
```

## Tags

Similar to feature view, You can attach, get, and remove tags.
You can learn more in [Tags Guide](../tags/tags.md).

```python
# attach
feature_view.add_training_dataset_tag(
    training_dataset_version=1, name="tag_schema", value={"key": "value"}
)

# get
feature_view.get_training_dataset_tag(
    training_dataset_version=1, name="tag_schema"
)

# remove
feature_view.delete_training_dataset_tag(
    training_dataset_version=1, name="tag_schema"
)
```

## Next

Once you have created a training dataset and trained your model, you can deploy your model in a "batch"  or "online" setting.
Next, you can learn how to create [batch data](./batch-data.md) and get [feature vectors](./feature-vectors.md).
