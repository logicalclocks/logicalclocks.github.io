# Transformation Functions

In AI systems, [transformation functions](https://www.hopsworks.ai/dictionary/transformation) transform data to create features, the inputs to machine learning models (in both training and inference).
The [taxonomy of data transformations](../../concepts/mlops/data_transformations.md) introduces three types of data transformation prevalent in all AI systems.
Hopsworks offers simple Python APIs to define custom transformation functions.
These can be used along with [feature groups](./feature_group/index.md) and [feature views](./feature_view/overview.md) to create [on-demand transformations](./feature_group/on_demand_transformations.md) and [model-dependent transformations](./feature_view/model-dependent-transformations.md), producing modular AI pipelines that are skew-free.

## Custom Transformation Function Creation

User-defined transformation functions can be created in Hopsworks using the [`@udf`][hsfs.hopsworks_udf.udf] decorator.
These functions can be implemented as Python UDFs, Pandas UDFs or Arrow UDFs (User-Defined Functions).

Hopsworks offers four execution modes to control the execution of transformation functions during training dataset creation, batch inference, and online inference.
By default, Hopsworks executes transformation functions as Python UDFs for [feature vector retrieval](feature_view/feature-vectors.md) in online inference pipelines and as Pandas UDFs for both [batch data retrieval](feature_view/batch-data.md) in batch inference pipelines and [training dataset creation](feature_view/training-data.md) in training pipelines.
Python UDFs are optimized for smaller data volumes, while Pandas UDFs provide better performance on larger datasets.
This execution mode provides the optimal balance based on the data size across training dataset generations, batch inference, and online inference.
Additionally, Hopsworks allows you to explicitly set the execution mode for a transformation function to `python`, `pandas` or `arrow`, forcing the transformation function to always run as the UDF specified.

A Pandas UDF in Hopsworks accepts one or more Pandas Series as input and can return either one or more Series or a Pandas DataFrame.
An Arrow UDF accepts one or more [PyArrow arrays](https://arrow.apache.org/docs/python/generated/pyarrow.Array.html) and returns one or more arrays, see [Arrow Mode](#arrow-mode).
In PySpark applications, Hopsworks executes Pandas UDFs with PySpark's [`pandas_udf`](https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/api/pyspark.sql.functions.pandas_udf.html) and Arrow UDFs with its [`arrow_udf`](https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/api/pyspark.sql.functions.arrow_udf.html), so the transformation functions scale to large datasets.

!!! warning "Java/Scala support"

    Hopsworks supports transformations functions in Python (Python UDFs, Pandas UDFs, Arrow UDFs).
    Transformations functions can also be executed in Python-based DataFrame frameworks (PySpark, Pandas).
    There is currently no support for transformation functions in SQL or Java-based feature pipelines.

Transformation functions created in Hopsworks can be directly attached to feature views or feature groups or stored in the feature store for later retrieval.
These functions can be part of a library [installed](../../user_guides/projects/python/python_install.md) in Hopsworks or be defined in a [Jupyter notebook](../../user_guides/projects/jupyter/python_notebook.md) running a Python kernel or added when starting a Jupyter notebook or [Hopsworks job](../../user_guides/projects/jobs/spark_job.md).

!!! warning "PySpark Kernels"

    Definition transformation function within a Jupyter notebook is only supported in Python Kernel.
    In a PySpark Kernel transformation function have to defined as modules or added when starting a Jupyter notebook.

The `@udf` decorator in Hopsworks creates a metadata class called [`HopsworksUdf`][hsfs.hopsworks_udf.HopsworksUdf].
This class manages the necessary operations to execute the transformation function.

The decorator accepts three parameters:

- **`return_type`** (required): Specifies the data type(s) of the features returned by the transformation function.
  It can be a single Python type if the function returns one transformed feature, or a list of Python types if it returns multiple transformed features.
  The supported Python types that be used with the `return_type` argument are provided in the table below:

  | Supported Python Types |
  | :--------------------: |
  |          str           |
  |          int           |
  |         float          |
  |          bool          |
  |   datetime.datetime    |
  |     datetime.date      |
  |     datetime.time      |

  `datetime.time` is not supported in `arrow` mode.

- **`drop`** (optional): Identifies input arguments to exclude from the output after transformations are applied.
  By default, all inputs are retained in the output.
  Further details on this argument can be found [below](#dropping-input-features).

- **`mode`** (optional): Determines the execution mode of the transformation function.
  The argument accepts four values: `default`, `python`, `pandas`, or `arrow`.
  By default, the `mode` is set to `default`. Further details on this argument can be found [below](#specifying-execution-modes).

Hopsworks supports four types of transformation functions across all execution modes:

1. One-to-one: Transforms one feature into one transformed feature.
2. One-to-many: Transforms one feature into multiple transformed features.
3. Many-to-one: Transforms multiple features into one transformed feature.
4. Many-to-many: Transforms multiple features into multiple transformed features.

### One-to-one transformations

To create a one-to-one transformation function, the Hopsworks `@udf` decorator must be provided with the `return_type` as a single Python type.
The transformation function should take one argument as input and return one transformed feature: a value, a Pandas Series or an Arrow array, depending on the execution mode.

!!! example "Creation of a one-to-one transformation function in Hopsworks."
    === "Python"

        ```python
        from hopsworks import udf


        @udf(return_type=int)
        def add_one(feature):
            return feature + 1
        ```

### Many-to-one transformations

The creation of many-to-one transformation functions is similar to that of a one-to-one transformation function, the only difference being that the transformation function accepts multiple features as input.

!!! example "Creation of a many-to-one transformation function in Hopsworks."
    === "Python"

        ```python
        from hopsworks import udf


        @udf(return_type=int)
        def add_features(feature1, feature2, feature3):
            return feature1 + feature2 + feature3
        ```

### One-to-many transformations

To create a one-to-many transformation function, the Hopsworks `@udf` decorator must be provided with the `return_type` as a list of Python types, and the transformation function should take one argument as input and return multiple features as a tuple.
A Pandas UDF can also return them as a Pandas DataFrame, and an Arrow UDF as a `pyarrow.StructArray`.
The return types provided to the decorator must match the types of the returned features, in order.

!!! example "Creation of a one-to-many transformation function in Hopsworks."
    === "Python"

        ```python
        from hopsworks import udf


        @udf(return_type=[int, int])
        def add_one_and_two(feature1):
            return feature1 + 1, feature1 + 2
        ```

### Many-to-many transformations

The creation of a many-to-many transformation function is similar to that of a one-to-many transformation function, the only difference being that the transformation function accepts multiple features as input.

!!! example "Creation of a many-to-many transformation function in Hopsworks."
    === "Python"

        ```python
        from hopsworks import udf


        @udf(return_type=[int, int, int])
        def add_one_multiple(feature1, feature2, feature3):
            return feature1 + 1, feature2 + 1, feature3 + 1
        ```

### Specifying execution modes

The `mode` parameter of the `@udf` decorator can be used to specify the execution mode of the transformation function.
It accepts four possible values: `default`, `python`, `pandas` and `arrow`.

| Mode | Training data and batch inference | Online inference | Use it for |
| --- | --- | --- | --- |
| `default` | Pandas UDF | Python UDF | arithmetic that works on both a value and a Series |
| `python` | Python UDF | Python UDF | logic on one row that cannot be vectorized |
| `pandas` | Pandas UDF | Pandas UDF | logic that needs the Pandas API |
| `arrow` | Arrow UDF | Arrow UDF | logic that [`pyarrow.compute`](https://arrow.apache.org/docs/python/compute.html) functions can express |

In online inference, a Python UDF is the fastest for one feature vector and a Pandas UDF the slowest, with an Arrow UDF in between.
For a batch of feature vectors, an Arrow UDF is the fastest for most functions, see [Transformation Functions Performance Tuning](#transformation-functions-performance-tuning).
For training data and batch inference in PySpark, a Python UDF is the slowest, since Spark calls it once per row and an Arrow or Pandas UDF once per batch of rows, and an Arrow UDF written with `pyarrow.compute` functions is the fastest.

Each mode is explained in more detail below.

#### Default Mode

This execution mode assumes that the transformation function can be executed as either a Pandas UDF or a Python UDF.
It serves as the default mode used when the `mode` parameter is not specified.
In this mode, the transformation function is executed as a Pandas UDF during training and in the batch inference pipeline, while it operates as a Python UDF during online inference.

!!! example "Creating a many to many transformations function using the default execution mode"
    === "Python"

        ```python
        from hopsworks import udf


        # "default" mode is used if the parameter `mode` is not explicitly set.
        @udf(return_type=[int, int, int])
        def add_one_multiple(feature1, feature2, feature3):
            return feature1 + 1, feature2 + 1, feature3 + 1


        @udf(return_type=[int, int, int], mode="default")
        def add_two_multiple(feature1, feature2, feature3):
            return feature1 + 2, feature2 + 2, feature3 + 2
        ```

#### Python Mode

The transformation function can be configured to always execute as a Python UDF by setting the `mode` parameter of the `@udf` decorator to `python`.

!!! example "Creating a many to many transformation function as a Python UDF"
    === "Python"

        ```python
        from hopsworks import udf


        @udf(return_type=[int, int, int], mode="python")
        def add_one_multiple(feature1, feature2, feature3):
            return feature1 + 1, feature2 + 1, feature3 + 1
        ```

A missing value is `None` in online inference, in PySpark and with Polars DataFrames.
In training or batch data read into pandas, a missing number is NaN and the other values of an integer column with missing values are floats, so test for a missing value with `pandas.isna`.

#### Pandas Mode

The transformation function can be configured to always execute as a Pandas UDF by setting the `mode` parameter of the `@udf` decorator to `pandas`.

!!! example "Creating a many to many transformations function as a Pandas UDF"
    === "Python"

        ```python
        import pandas as pd
        from hopsworks import udf


        # A Pandas UDF returning a Pandas DataFrame
        @udf(return_type=[int, int, int], mode="pandas")
        def add_one_multiple(feature1, feature2, feature3):
            return pd.DataFrame(
                {
                    "add_one_feature1": feature1 + 1,
                    "add_one_feature2": feature2 + 1,
                    "add_one_feature3": feature3 + 1,
                }
            )


        # A Pandas UDF returning multiple Pandas Series
        @udf(return_type=[int, int, int], mode="pandas")
        def add_two_multiple(feature1, feature2, feature3):
            return feature1 + 2, feature2 + 2, feature3 + 2
        ```

#### Arrow Mode

The transformation function can be configured to always execute as an Arrow UDF by setting the `mode` parameter of the `@udf` decorator to `arrow`.
It receives a `pyarrow.Array` for each argument, also for a single feature vector, and returns an array of the same length for each transformed feature.

!!! example "Creating transformation functions as Arrow UDFs"
    === "Python"

        ```python
        import pyarrow.compute as pc
        from hopsworks import udf


        @udf(return_type=float, mode="arrow")
        def amount_ratio(amount, balance):
            return pc.divide(amount, pc.add(balance, 1.0))


        # An Arrow UDF returning multiple arrays
        @udf(return_type=[float, str], drop=["country"], mode="arrow")
        def amount_and_country(amount, country):
            return pc.abs(amount), pc.utf8_upper(country)
        ```

- **Each row on its own.**
  The result for a row must depend on that row only.
  The array holds a batch of rows in PySpark, the whole DataFrame in Python, and the requested feature vectors in online inference, so a function that uses `pc.mean` of its input returns different values in each.
  Use [training dataset statistics](#training-dataset-statistics) instead.
- **Missing values are null.**
  NaN is passed to the function as null, and NaN in the result is stored as null.
  Most `pyarrow.compute` functions return null for null, but `pc.max_element_wise` and `pc.min_element_wise` skip it unless `skip_nulls=False` is passed, and a comparison with null is null, so replace it with `pc.fill_null` before using the result as a condition.
  A `None` operand, such as a statistic that has no value because the feature is empty in the training data, makes the whole result null.
  In online inference, a missing `float` is returned as NaN and a missing value of any other type as `None`.
  A Python UDF that reads an integer or boolean output of an Arrow UDF gets a missing value as `pandas.NA` in the Python engine and as `None` online and in PySpark, so test it with `pandas.isna`.
- **Input types.**
  An array has the Arrow type of its feature, for example `int64` for `bigint`, in training data, batch data and online inference alike.
  A value that does not fit that type, such as `1.5` in a `bigint` feature, raises an exception that names the function and the feature.
  In training or batch data read into pandas, a `bigint` column with missing values holds floats, so an integer above 2^53 in it has lost precision before any transformation function runs.
  Strings are `large_string` when the data comes from a Polars DataFrame and `string` otherwise; `pyarrow.compute` functions accept both.
  A timestamp is wall-clock time in UTC, in microseconds and without a time zone, as `timestamp[us]`, also in PySpark, which passes it with the time zone UTC, so compare it with timestamps without a time zone.
  A `struct` has the field names of its feature type, and a value with a field that the type lacks raises an exception.
  A `map` is a `pyarrow.MapArray` of the declared key and value types.
  A [request parameter](feature_group/on_demand_transformations.md#computing-on-demand-features) has the type of the value in the request, so cast it when the type matters: `pc.cast(budget, pa.float64())`.
  One that is `None` in every feature vector of a call has the Arrow type `null`, which the cast also replaces.
- **Result types.**
  The result is cast to the declared `return_type`.
  A value that does not fit, such as `1.5` for `int`, raises an exception that names the function and the output.
  A timestamp is cut to microseconds and gets the time zone of the Python process, as in the other modes: one without a time zone keeps its wall-clock time, and one with a time zone is moved to UTC first.
- **Imports.**
  `pa` and `pc` are always available in the function as `pyarrow` and `pyarrow.compute`.

Arrow UDFs need Hopsworks 5.4, PySpark 4.1 in PySpark applications, and `pyarrow`, which the environments of Hopsworks include.
A client older than 5.4 cannot load a feature view or feature group that has one.

### Dropping input features

The `drop` parameter of the `@udf` decorator is used to drop specific columns in the input DataFrame after transformation. If any argument of the transformation function is passed to the `drop` parameter, then the column mapped to the argument is dropped after the transformation functions are applied.
In the example below, the columns mapped to the arguments `feature1` and `feature3` are dropped after the application of all transformation functions.

!!! example "Specify arguments to drop after transformation"
    === "Python"

        ```python
        from hopsworks import udf


        @udf(return_type=[int, int, int], drop=["feature1", "feature3"])
        def add_one_multiple(feature1, feature2, feature3):
            return feature1 + 1, feature2 + 1, feature3 + 1
        ```

In a [chain][chained-transformation-functions], an argument can be mapped to the output of another transformation function, and dropping it removes that output.
Training data, its schema, feature vectors and batch data then have the same columns, in the same order: the features that remain, followed by the outputs in the order the functions run.

A transformation function whose output has the name of one of its inputs replaces that input.
In a feature view, the output stays also when the function drops the input.

### Specifying output features names for transformation functions

The [`TransformationFunction.alias`][hsfs.transformation_function.TransformationFunction.alias] function of a transformation function allows the specification of names of transformed features generated by the transformation function.
Each name must be uniques and should be at-most 63 characters long.
If no name is provided via the `alias` function, Hopsworks generates default output feature names when [on-demand](./feature_group/on_demand_transformations.md) or [model-dependent](./feature_view/model-dependent-transformations.md) transformation functions are created.

!!! example "Specifying output column names for transformation functions."
    === "Python"

        ```python
        from hopsworks import udf


        @udf(return_type=[int, int, int], drop=["feature1", "feature3"])
        def add_one_multiple(feature1, feature2, feature3):
            return feature1 + 1, feature2 + 1, feature3 + 1


        # Specifying output feature names of the transformation function.
        add_one_multiple.alias(
            "transformed_feature1", "transformed_feature2", "transformed_feature3"
        )
        ```

### Training dataset statistics

A keyword argument `statistics` can be defined in the transformation function if it requires training dataset statistics for any of its arguments.
The `statistics` argument must be assigned an instance of the class [`TransformationStatistics`][hsfs.transformation_statistics.TransformationStatistics] as the default value.
The `TransformationStatistics` instance must be initialized using the names of the arguments requiring statistics.

!!! warning "Transformation Statistics"

    The statistics provided to the transformation function is the statistics computed using [the train set](https://www.hopsworks.ai/dictionary/train-training-set).
    Training dataset statistics are not available for on-demand transformations.

The `TransformationStatistics` instance contains separate objects with the same name as the arguments used to initialize it.
These objects encapsulate statistics related to the argument as instances of the class [`FeatureTransformationStatistics`][hsfs.transformation_statistics.FeatureTransformationStatistics].
Upon instantiation, instances of `FeatureTransformationStatistics` contain `None` values and are updated with the required statistics after the creation of a training dataset.

!!! example "Creation of a transformation function in Hopsworks that uses training dataset statistics"
    === "Python"

        ```python
        from hopsworks import udf
        from hsfs.transformation_statistics import TransformationStatistics


        stats = TransformationStatistics("argument1", "argument2", "argument3")


        @udf(int)
        def add_features(argument1, argument2, argument3, statistics=stats):
            return (
                argument1
                + argument2
                + argument3
                + statistics.argument1.mean
                + statistics.argument2.mean
                + statistics.argument3.mean
            )
        ```

### Passing context variables to transformation function

The `context` keyword argument can be defined in a transformation function to access shared context variables.
These variables contain common data used across transformation functions.
A transformation function must not change them: each function runs over all rows before the next one starts, so a change made for one row would reach the others.
By including the context argument, you can pass the necessary data as a dictionary into the into the `context` argument of the transformation function during [training dataset creation](feature_view/training-data.md#passing-context-variables-to-transformation-functions) or [feature vector retrieval](feature_view/feature-vectors.md#passing-context-variables-to-transformation-functions) or [batch data retrieval](feature_view/batch-data.md#passing-context-variables-to-transformation-functions).

!!! example "Creation of a transformation function in Hopsworks that accepts context variables"
    === "Python"

        ```python
        from hopsworks import udf


        @udf(int)
        def add_features(argument1, context):
            return argument1 + context["value_to_add"]
        ```

## Saving to the Feature Store

To save a transformation function to the feature store, use the function `create_transformation_function`. It creates a [`TransformationFunction`][hsfs.transformation_function.TransformationFunction] object which can then be saved by calling the save function.
The save function will throw an error if another transformation function with the same name and version is already saved in the feature store.

!!! example "Register transformation function `add_one` in the Hopsworks feature store"
    === "Python"

        ```python
        plus_one_meta = fs.create_transformation_function(
            transformation_function=add_one, version=1
        )
        plus_one_meta.save()
        ```

## Retrieval from the Feature Store

To retrieve all transformation functions from the feature store, use the function `get_transformation_functions`, which returns the list of `TransformationFunction` objects.

A specific transformation function can be retrieved using its `name` and `version` with the function `get_transformation_function`.
If only the `name` is provided, then the version will default to 1.

!!! example "Retrieving transformation functions from the feature store"
    === "Python"

        ```python
        # get all transformation functions
        fs.get_transformation_functions()

        # get transformation function by name. This will default to version 1
        plus_one_fn = fs.get_transformation_function(name="plus_one")

        # get transformation function by name and version.
        plus_one_fn = fs.get_transformation_function(name="plus_one", version=2)
        ```

## Using transformation functions

Transformation functions can be used by attaching it to a feature view to [create model-dependent transformations](./feature_view/model-dependent-transformations.md) or attached to feature groups to [create on-demand transformations](./feature_group/on_demand_transformations.md)

## Chained Transformation Functions

Transformation functions can be chained: the output column of one transformation function can serve as the input to another.
Hopsworks resolves the execution order automatically using a topological sort of the resulting DAG, so dependencies always run before their consumers.
Chaining works for both on-demand transformations attached to a feature group and model-dependent transformations attached to a feature view.

!!! example "Chained model-dependent transformations on a feature view"
    === "Python"

        ```python
        from hopsworks import udf


        @udf(int)
        def add_one(col):
            return col + 1


        @udf(int)
        def add(a, b):
            return a + b


        fv = fs.create_feature_view(
            name="chained_mdts_fv",
            query=fg.select_all(),
            transformation_functions=[
                add_one("data1").alias("data1_plus_one"),
                add_one("data2").alias("data2_plus_one"),
                add("data1_plus_one", "data2_plus_one").alias("sum_plus_two"),
            ],
            version=1,
        )
        ```

The same DAG drives offline training data generation and online feature vector retrieval, so chains apply uniformly across both paths.
Statistics-based transformations participate in chains too: a transformation that requires statistics on another transformation's output is fit on that intermediate output, as described in [model-dependent transformations][chaining-model-dependent-transformations].

Chaining also works across the two transformation types without additional setup: an on-demand transformation's output column becomes a feature in its feature group, which a feature view can consume and feed into a model-dependent transformation.

A configuration with no valid execution order is rejected: a duplicate output column or a cycle between transformation functions raises an error naming the offending functions, which can be fixed by renaming outputs with `.alias()`.

### Visualizing the execution DAG

The execution DAG is shown in the Hopsworks UI on the feature view and feature group overview pages under "Transformation execution DAG."
The same graph can be rendered from the SDK with `visualize_transformations()`, available on both feature views and feature groups.
It renders as a Mermaid flowchart in Jupyter and as text elsewhere.

!!! example "Visualizing transformation DAGs"
    === "Python"

        ```python
        # Render both the model-dependent and on-demand DAGs.
        fv.visualize_transformations()

        # Render only the model-dependent DAG, top-to-bottom layout.
        fv.visualize_transformations(kind="model_dependent", orient="TB")

        # Render the on-demand DAG of a feature group.
        fg.visualize_transformations()
        ```

### Transformation Functions Performance Tuning

Transformation functions execute sequentially unless the `n_processes` argument requests worker processes.
The argument is accepted by the feature view and feature group entry points that execute transformations, such as `get_feature_vector`, `get_feature_vectors`, `get_batch_data`, `training_data`, and `transform`.
Parallelism is strictly opt-in because whether the worker-pool overhead pays off depends on the cost of your transformation functions.

In online inference, `get_feature_vectors`, `transform` and `compute_on_demand_features` apply the transformation functions to all feature vectors of the call at once.
An Arrow UDF is called once with an array of all of them, and a Python UDF once for each.
Each transformation function runs over all feature vectors before the next one starts, as it does over all rows of training data.
Request parameters that have different types in different feature vectors, such as `3` and `2.5`, give an Arrow UDF one call for each type.
If a Pandas UDF is attached to the feature view, or to the on-demand features it selects, the feature vectors are transformed one at a time instead.

With more than one worker process, independent transformation functions in the DAG run concurrently, while a chained sequence always runs in dependency order. On the Spark engine `n_processes` is ignored because the whole DAG is pushed down to Spark, which distributes the work itself. For batch and offline calls such as `get_feature_vectors`, `get_batch_data`, and `training_data` with CPU-heavy functions benefit from `n_processes >= 2`, for vectorized Pandas UDFs on small inputs, sequential execution is at least as fast because the pool overhead dominates.

For online serving, spawning the worker pool during the first request would add the pool startup cost to that request's latency. Passing `n_processes` to `init_serving` or `init_batch_scoring` pre-spawns the pool at initialization time and makes that value the default for subsequent retrieval calls; an explicit `n_processes` on an individual call still takes precedence.

!!! example "Pre-spawning the worker pool for online serving"
    === "Python"

        ```python
        fv.init_serving(training_dataset_version=1, n_processes=2)

        # Served using the pool of two workers spawned at init time.
        vector = fv.get_feature_vector(entry={"id": 1})
        ```

The worker pool start method defaults to `fork` on Linux and `spawn` on macOS and Windows. Set the `HOPSWORKS_TF_POOL_START_METHOD` environment variable to `fork`, `forkserver`, or `spawn` to override it.
