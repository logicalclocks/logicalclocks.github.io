# Model Dependent Transformation Functions

[Model-dependent transformations](https://www.hopsworks.ai/dictionary/model-dependent-transformations) transform feature data for a specific model.
Feature encoding is one example of such a transformations.
Feature encoding is parameterized by statistics from the training dataset, and, as such, many model-dependent transformations require the training dataset statistics as a parameter.
Hopsworks enhances the robustness of AI pipelines by preventing [training-inference skew](https://www.hopsworks.ai/dictionary/training-inference-skew) by ensuring that the same model-dependent transformations and statistical parameters are used during both training dataset generation and online inference.

Additionally, Hopsworks offers built-in model-dependent transformation functions, which can be easily imported and declaratively applied to features in a feature view:

- Scaling: `min_max_scaler`, `standard_scaler`, `robust_scaler`, `log_transform`, `quantile_transformer`, `rank_normalizer`, and `winsorize`, which clips outliers.
- Encoding: `label_encoder` and `one_hot_encoder`.
- Binning: `equal_width_binner`, `equal_frequency_binner`, `quantile_binner`, and `top_k_categorical_binner`.
- Imputation: `impute_mean`, `impute_median`, `impute_constant`, `impute_mode`, and `impute_category`.

From Hopsworks 5.4 the built-in functions run in [`arrow` mode](../transformation_functions.md#arrow-mode).
Imported from `hopsworks.hsfs.builtin_transformations`, they always do.
Retrieved with `get_transformation_function`, they do in a feature store created on 5.4 or later, while one created before keeps the versions it stored when it was created.

## Model Dependent Transformation Function Creation

Hopsworks allows you to create a model-dependent transformation function by attaching a [transformation function](../transformation_functions.md) to a feature view.
The attached transformation function can be a simple function that takes one feature as input and outputs the transformed feature data.
For example, in the case of min-max scaling a numerical feature, you will have a number as input parameter to the transformation function and a number as output.
However, in the case of one-hot encoding a categorical variable, you will have a string as input and an array of 1s and 0s and output.
You can also have transformation functions that take multiple features as input and produce one or more values as output.
That is, transformation functions can be one-to-one, one-to-many, many-to-one, or many-to-many.

Each model-dependent transformation function can map specific features to its arguments by explicitly providing their names as arguments to the transformation function.
If no feature names are provided, the transformation function will default to using features from the feature view that match the name of the transformation function's argument.

Hopsworks by default generates default names of transformed features output by a model-dependent transformation function.
The generated names follows a naming convention structured as `functionName_features_outputColumnNumber` if the transformation function outputs multiple columns and `functionName_features` if the transformation function outputs one column.
For instance, for the function named `add_one_multiple` that outputs multiple columns in the example given below, produces output columns that would be labeled as  `add_one_multiple_feature1_feature2_feature3_0`,  `add_one_multiple_feature1_feature2_feature3_1`  and   `add_one_multiple_feature1_feature2_feature3_2`.
The function named `add_two` that outputs a single column in the example given below, produces a single output column names as `add_two_feature`.
Additionally, Hopsworks also allows users to specify custom names for transformed feature using the [`alias`](../transformation_functions.md#specifying-output-features-names-for-transformation-functions) function.

!!! example "Creating model-dependent transformation functions"
    === "Python"

        ```python
        # Defining a many to many transformation function.
        @udf(return_type=[int, int, int], drop=["feature1", "feature3"])
        def add_one_multiple(feature1, feature2, feature3):
            return pd.DataFrame(
                {
                    "add_one_feature1": feature1 + 1,
                    "add_one_feature2": feature2 + 1,
                    "add_one_feature3": feature3 + 1,
                }
            )


        # Defining a one to one transformation function.
        @udf(return_type=int)
        def add_two(feature):
            return feature + 2


        # Creating model-dependent transformations by attaching transformation functions to feature views.
        feature_view = fs.create_feature_view(
            name="transactions_view",
            query=query,
            labels=["fraud_label"],
            transformation_functions=[add_two, add_one_multiple],
        )
        ```

A model-dependent transformation can be an Arrow UDF and use training dataset statistics:

!!! example "Creating a model-dependent transformation from an Arrow UDF"
    === "Python"

        ```python
        import pyarrow.compute as pc
        from hopsworks import udf
        from hsfs.transformation_statistics import TransformationStatistics


        amount_statistics = TransformationStatistics("amount")


        @udf(return_type=float, drop=["amount"], mode="arrow")
        def centre(amount, statistics=amount_statistics):
            return pc.divide(
                pc.subtract(amount, statistics.amount.mean), statistics.amount.std_dev
            )


        feature_view = fs.create_feature_view(
            name="transactions_view",
            query=query,
            labels=["fraud_label"],
            transformation_functions=[centre("amount")],
        )
        ```

### Specifying input features

The features to be used by a model-dependent transformation function can be specified by providing the feature names (from the feature view / feature group) as input to the transformation functions.

!!! example "Specifying input features to be passed to a model-dependent transformation function"
    === "Python"

        ```python
        feature_view = fs.create_feature_view(
            name="transactions_view",
            query=query,
            labels=["fraud_label"],
            transformation_functions=[
                add_two("feature_1"),
                add_two("feature_2"),
                add_one_multiple("feature_5", "feature_6", "feature_7"),
            ],
        )
        ```

### Using built-in transformations

Built-in transformation functions are attached in the same way.
The only difference is that they can either be retrieved from the Hopsworks or imported from the `hopsworks` module.

!!! example "Creating model-dependent transformation using built-in transformation functions retrieved from Hopsworks"
    === "Python"

        ```python
        min_max_scaler = fs.get_transformation_function(name="min_max_scaler")
        standard_scaler = fs.get_transformation_function(name="standard_scaler")
        robust_scaler = fs.get_transformation_function(name="robust_scaler")
        label_encoder = fs.get_transformation_function(name="label_encoder")

        feature_view = fs.create_feature_view(
            name="transactions_view",
            query=query,
            labels=["fraud_label"],
            transformation_functions=[
                label_encoder("category"),
                robust_scaler("amount"),
                min_max_scaler("loc_delta"),
                standard_scaler("age_at_transaction"),
            ],
        )
        ```

To attach built-in transformation functions from the `hopsworks` module they can be directly imported into the code from `hopsworks.hsfs.builtin_transformations`.

!!! example "Creating model-dependent transformation using built-in transformation functions imported from hopsworks"
    === "Python"

        ```python
        from hopsworks.hsfs.builtin_transformations import (
            label_encoder,
            min_max_scaler,
            robust_scaler,
            standard_scaler,
        )

        feature_view = fs.create_feature_view(
            name="transactions_view",
            query=query,
            labels=["fraud_label"],
            transformation_functions=[
                label_encoder("category"),
                robust_scaler("amount"),
                min_max_scaler("loc_delta"),
                standard_scaler("age_at_transaction"),
            ],
        )
        ```

## Using Model Dependent Transformations

Model-dependent transformations attached to a feature view are automatically applied when you [create training data](./training-data.md#creation), [read training data](./training-data.md#read-training-data), [read batch inference data](./batch-data.md#creation-with-transformation), or [get feature vectors](./feature-vectors.md#retrieval-with-transformation).
The generated data includes untransformed features, on-demand features, if any, and the transformed features.
The transformed features are organized by their output column names in alphabetical order and are positioned after the untransformed and on-demand features.

Model-dependent transformation functions can also be manually applied to a feature vector using the `transform` function.

!!! example "Manually applying model-dependent transformations during online inference"
    === "Python"

        ```python
        # Initialize the feature view with the correct training dataset version used for model-dependent transformations
        fv.init_serving(training_dataset_version)

        # Get untransformed feature Vector
        feature_vector = fv.get_feature_vector(
            serving_keys={"index": 10}, transform=False, return_type="pandas"
        )

        # Apply Model Dependent transformations
        encoded_feature_vector = fv.transform(feature_vector)
        ```

### Retrieving untransformed feature vector and batch inference data

The `get_feature_vector`, `get_feature_vectors`, and `get_batch_data` methods can return untransformed feature vectors and batch data without applying model-dependent transformations while still including on-demand features.
To achieve this, set the `transform` parameter to False.

!!! example "Returning untransformed feature vectors and batch data."
    === "Python"

        ```python
        # Fetching untransformed feature vector.
        untransformed_feature_vector = feature_view.get_feature_vector(
            serving_keys={"id": 1}, transform=False
        )

        # Fetching untransformed feature vectors.
        untransformed_feature_vectors = feature_view.get_feature_vectors(
            serving_keys=[{"id": 1}, {"id": 2}], transform=False
        )

        # Fetching untransformed batch data.
        untransformed_batch_data = feature_view.get_batch_data(transform=False)
        ```

## Chaining Model-Dependent Transformations

A model-dependent transformation (MDT) can consume another MDT's output as its input.
The DAG is resolved automatically at execution time, so producers always run before consumers.

!!! example "Chaining two increments and a sum"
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
            name="chained_mdt_fv",
            query=fg.select_all(),
            transformation_functions=[
                add_one("data1").alias("data1_plus_one"),
                add_one("data2").alias("data2_plus_one"),
                add("data1_plus_one", "data2_plus_one").alias("sum_plus_two"),
            ],
            version=1,
        )
        ```

### Statistics over chained transformations

Statistics-based transformations participate in chains like any other transformation.
A transformation that requires statistics on another transformation's output, such as a min-max scaler applied to an imputed column, is fit on that intermediate output rather than on the raw feature.
During training dataset creation the statistics are computed in dependency order on the train split, each transformation executes exactly once, and the fitted statistics are persisted so that online serving applies the same values.

See [Transformation Functions Performance Tuning][transformation-functions-performance-tuning] for `n_processes` semantics on chained DAGs.
