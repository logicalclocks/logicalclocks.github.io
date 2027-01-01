# Feature Vectors

The Hopsworks Platform integrates real-time capabilities with its Online Store.
Based on [RonDB](https://www.rondb.com/), your feature vectors are served at scale at in-memory latency (~1-10ms).
Checkout [the benchmarks results](https://www.hopsworks.ai/post/feature-store-benchmark-comparison-hopsworks-and-feast#images-2) and [the benchmark code](https://github.com/featurestoreorg/featurestore-benchmarks).
The same Feature View which was used to create training datasets can be used to retrieve feature vectors for real-time predictions.
This allows you to serve the same features to your model in training and serving, ensuring consistency and reducing boilerplate.
Whether you are either inside the Hopsworks platform, a model serving platform, or in an external environment, such as your application server.

Below is a practical guide on how to use the Online Store Python and Java Client.
The aim is to get you started quickly by providing code snippets which illustrate various use cases and functionalities of the clients.
If you need to get more familiar with the concept of feature vectors, you can read this [short introduction](../../../concepts/fs/feature_view/online_api.md) first.

## Retrieval

You can get back feature vectors from either python or java client by providing the primary key value(s) for the feature view.
The Java client raises an error for a feature view with [collected](./query.md#collect-recent-rows) or [aggregated](./query.md#aggregate-rows-by-entity) features, which only the Python client can read.
Filters on regular point-read features are not applied when feature vectors are returned.
Filters attached to a collected or aggregated query node are applied before collecting or aggregating its rows.
If you need to retrieve a complete value of feature vectors without missing values, the required `entry` are [FeatureView.primary_keys][hsfs.feature_view.FeatureView.primary_keys].
Alternative, you can provide the primary key of the feature groups as the key of the entry.
It is also possible to provide a subset of the entry, which will be discussed [below](#partial-feature-retrieval).

=== "Python"

    ```python
    # get a single vector
    feature_view.get_feature_vector(entry={"pk1": 1, "pk2": 2})

    # get multiple vectors
    feature_view.get_feature_vectors(
        entry=[{"pk1": 1, "pk2": 2}, {"pk1": 3, "pk2": 4}, {"pk1": 5, "pk2": 6}]
    )
    ```

=== "Java"

    ```java
    // get a single vector
    Map<String, Object> entry1 = Maps.newHashMap();
    entry1.put("pk1", 1);
    entry1.put("pk2", 2);
    featureView.getFeatureVector(entry1);

    // get multiple vectors
    Map<String, Object> entry2 = Maps.newHashMap();
    entry2.put("pk1", 3);
    entry2.put("pk2", 4);
    featureView.getFeatureVectors(Lists.newArrayList(entry1, entry2));
    ```

### Retrieve collected rows

A query that uses `collect` contributes one array-of-struct feature to the returned feature vector.
The feature is named `<feature_group_name>_collect`, with any join prefix applied to avoid name collisions.
Entity-key features remain scalar, and the collected ordering feature is included inside each struct.

```python
vector = feature_view.get_feature_vector(
    serving_keys={"user_id": 7},
    return_type="pandas",
)
transactions = vector["transactions_collect"].iloc[0]

most_recent_amount = transactions[0]["amount"]
most_recent_event_time = transactions[0]["event_time"]
```

The array contains at most the N rows configured by the feature-view query.
It is ordered newest first unless the query used `ascending=True`.
An entity with no matching history returns an empty collected array, the value its rows have in training data.

Use `scan_vectors` when you need the collected source rows as a table instead of one folded feature.

```python
recent_rows = feature_view.scan_vectors(
    serving_keys={"user_id": 7},
    limit=10,
    return_type="pandas",
)
```

The optional `limit` must be a positive integer and can narrow, but cannot widen, the N configured by `collect`.
Set `return_type` to `"list"`, `"pandas"`, or `"polars"`.
The columns have the names of the source features, without a join prefix.

#### Recent rows with the joined features

`scan_vectors` also reads a feature view that does not use `collect`.
It then returns one feature vector per row of the root feature group, newest first by event time, with the features of the joined feature groups.
The REST client reads the rows and the joined features in one request to the `feature_store_scan` endpoint of the RonDB REST server.

```python
feature_view.init_serving(init_rest_client=True)

recent_vectors = feature_view.scan_vectors(
    serving_keys={"card_id": 7},
    limit=100,
    force_rest_client=True,
)
```

The vectors are not transformed and contain no on-demand features.
A joined row that does not exist leaves its features empty.

Reading a feature view this way requires:

- RonDB 26.10 and the REST client.
- A `limit`, which the REST server caps at 10000 by default.
- A root feature group whose primary key ends in its event time, after the entity key columns.
- An ordered online index on that primary key, which a feature group with TTL enabled has by default and any other gets with `OnlineConfig(primary_key_index_type="ORDERED")` when it is created.
- Every joined feature group joined on the entity key.
- No filters, aggregations or embedding features in the feature view.

!!! api "API reference"

    - <code class="doc-symbol doc-symbol-method"></code> [`FeatureView.get_feature_vector`][hsfs.feature_view.FeatureView.get_feature_vector]
    - <code class="doc-symbol doc-symbol-method"></code> [`FeatureView.scan_vectors`][hsfs.feature_view.FeatureView.scan_vectors]

    <a class="hops-api-cta" href="../../../../python-api/hopsworks/">Browse the full Python API :material-arrow-right:</a>

### Retrieve aggregate features

A query that uses `aggregate` returns one scalar feature for each configured feature and aggregation function.

```python
vector = feature_view.get_feature_vector(
    serving_keys={"user_id": 7},
    return_type="pandas",
)

amount_sum = vector["amount_sum"].iloc[0]
amount_average = vector["amount_avg"].iloc[0]
transaction_count = vector["count"].iloc[0]
```

An entity with no rows in the aggregation window returns zero for count features and missing values for the other functions, in single and batch reads alike.

The SQL and REST online clients compute the aggregation in the online store.
With the REST client, batch retrieval groups entities into bounded requests when the serving key contains one feature.
Composite serving keys use per-entry requests when the online query cannot safely group them.

!!! api "API reference"

    - <code class="doc-symbol doc-symbol-method"></code> [`FeatureView.get_feature_vector`][hsfs.feature_view.FeatureView.get_feature_vector]
    - <code class="doc-symbol doc-symbol-method"></code> [`FeatureView.get_feature_vectors`][hsfs.feature_view.FeatureView.get_feature_vectors]

    <a class="hops-api-cta" href="../../../../python-api/hopsworks/">Browse the full Python API :material-arrow-right:</a>

### Required entry

Starting from python client v3.4, you can specify different values for the primary key of the same name which exists in multiple feature groups but are not joint by the same name.
The table below summarises the value of `primary_keys` in different settings.
Considering that you are joining 2 feature groups, namely, `left_fg` and `right_fg`, the feature groups have different primary keys, and features (`feature_*`) in each setting.
Also, the 2 feature groups are [joint][hsfs.constructor.query.Query.join] on different *join conditions* and *prefix* as `left_fg.join(right_fg, <join conditions>, prefix=<prefix>)`.

For java client, and python client before v3.4, the `primary_keys` are the set of primary key of all the feature groups in the query.
Python client is backward compatible.
It means that the `primary_keys` used before v3.4 can be applied to python client of later versions as well.

The serving keys follow four rules, one per branch of the flow below:

- A `left_fg` primary key is always a serving key, under its own name.
- A `right_fg` primary key that the join matches to a `left_fg` primary key is covered by that key.
- A `right_fg` primary key the join does not match becomes a serving key under its own name, if that name is still free.
- If the name is already taken, the serving key is the join prefix plus the name, or `fgId_<id>_<i>_` plus the name when the join has no prefix.

`<id>` is `right_fg.id` and `<i>` is the position of the feature group in the join, 1 for the first join.

=== "As a flow"

    --8<-- "user_guides/fs/feature_view/feature-vectors/serving-keys.html"

=== "As a table"

    `id = user_id` stands for `left_on=["id"], right_on=["user_id"]`, and `id = id` for `on=["id"]`.

    | `left_fg` keys | `right_fg` keys | join | prefix | serving keys |
    | --- | --- | --- | --- | --- |
    | id | id | `id = id` |  | id |
    | id1 | id2 | `id1 = id2` |  | id1 |
    | id1, id2 | id1 | `id1 = id1` |  | id1, id2 |
    | id, user_id | id | `user_id = id` |  | id, user_id |
    | id1 | id1, id2 | `id1 = id1` |  | id1, id2 |
    | id | id, user_id | `id = user_id` | `right_` | id, `right_id` |
    | id | id, user_id | `id = user_id` |  | id, `fgId_<id>_<i>_id` |
    | id | id | `id = feature_1` | `right_` | id, `right_id` |
    | id | id | `id = feature_1` |  | id, `fgId_<id>_<i>_id` |
    | id | id | `feature_1 = id` | `right_` | id, `right_id` |
    | id | id | `feature_1 = id` |  | id, `fgId_<id>_<i>_id` |
    | user, year | user, year | `user = user` | `right_` | user, year, `right_year` |
    | user, year | user, year | `user = user` |  | user, year, `fgId_<id>_<i>_year` |

For example, joining two feature groups that both have `id` as primary key on `left_on=["id"], right_on=["user_id"]` with `prefix="right_"` gives the serving keys `id` and `right_id`:

```python
query = left_fg.select_all().join(
    right_fg.select_all(), left_on=["id"], right_on=["user_id"], prefix="right_"
)
feature_view = fs.create_feature_view(name="fv", query=query)
feature_view.get_feature_vector({"id": 42, "right_id": 7})
```

### Missing Primary Key Entries

It can happen that some of the primary key entries are not available in some or all of the feature groups used by a feature view.

Take the above example assuming the feature view consists of two joined feature groups, first one with primary key column `pk1`, the second feature group with primary key column `pk2`.

=== "Python"

    ```python
    # get a single vector
    feature_view.get_feature_vector(entry={"pk1": 1, "pk2": 2})
    ```

=== "Java"

    ```java
    // get a single vector
    Map<String, Object> entry1 = Maps.newHashMap();
    entry1.put("pk1", 1);
    entry1.put("pk2", 2);
    featureView.getFeatureVector(entry1);
    ```

This call will raise an exception if `pk1 = 1` OR `pk2 = 2` can't be found but also if `pk1 = 1` AND `pk2 = 2` can't be found, meaning, it will not return a partial or empty feature vector.

When retrieving a batch of vectors, the behaviour is slightly different.

=== "Python"

    ```python
    # get multiple vectors
    feature_view.get_feature_vectors(
        entry=[{"pk1": 1, "pk2": 2}, {"pk1": 3, "pk2": 4}, {"pk1": 5, "pk2": 6}]
    )
    ```

=== "Java"

    ```java
    // get multiple vectors
    Map<String, Object> entry2 = Maps.newHashMap();
    entry2.put("pk1", 3);
    entry2.put("pk2", 4);
    Map<String, Object> entry3 = Maps.newHashMap();
    entry3.put("pk1", 5);
    entry3.put("pk2", 6);
    featureView.getFeatureVectors(Lists.newArrayList(entry1, entry2, entry3));
    ```

This call will raise an exception if for example for the third entry `pk1 = 5` OR `pk2 = 6` can't be found, however, it will simply not return a vector for this entry if `pk1 = 5` AND `pk2 = 6`
can't be found.
That means, `get_feature_vectors` will never return partial feature vector, but will omit empty feature vectors.

If you are aware of missing features, you can use the [*passed features*](#passed-features) or [Partial feature retrieval](#partial-feature-retrieval) functionality, described down below.

### Partial feature retrieval

If your model can handle missing value or if you want to impute the missing value, you can get back feature vectors with partial values using python client starting from version 3.4 (Note that this does not apply to java client.).
In the example below, let's say you join 2 feature groups by `fg1.join(fg2, left_on=["pk1"], right_on=["pk2"])`, required keys of the `entry` are `pk1` and `pk2`.
If `pk2` is not provided, this returns feature values from the first feature group and null values from the second feature group when using the option `allow_missing=True`, otherwise it raises exception.

=== "Python"

    ```python
    # get a single vector with
    feature_view.get_feature_vector(entry={"pk1": 1}, allow_missing=True)

    # get multiple vectors
    feature_view.get_feature_vectors(
        entry=[
            {"pk1": 1},
            {"pk1": 3},
        ],
        allow_missing=True,
    )
    ```

!!! attention "Behavior change for supplied and null keys in Python client 5.2"
    The Python client now returns each serving key you pass in the entry in its slot of the vector, when the key is a feature of the vector and the lookup did not return it.
    With `allow_missing=True`, an entry whose key matches no row returns `[99, None]` where it returned `[None, None]`, and the SQL client returns the key of a spine group instead of `None`.
    A null key value is now treated as an omitted key by the REST client, which used to fail with HTTP 400.
    Code that reads a null key slot as "no matching row" should check the other features instead.
    With `allow_missing=False`, a missing feature still raises an exception.

### Retrieval with transformation

If you have specified transformation functions when creating a feature view, you receive transformed feature vectors.
If your transformation functions require statistics of training dataset, you must also provide the training data version. `init_serving` will then fetch the statistics and initialize the functions with the required statistics.
Then you can follow the above examples and retrieve the feature vectors.
Please note that transformed feature vectors can only be returned in the python client but not in the java client.

=== "Python"

    ```python
    feature_view.init_serving(training_dataset_version=1)
    ```

## Passed features

If some of the features values are only known at prediction time and cannot be computed and cached in the online feature store, you can provide those values as `passed_features` option.
The `get_feature_vector` method is going to use the passed values to construct the final feature vector to submit to the model.

You can use the `passed_features` parameter to overwrite individual features being retrieved from the online feature store.
The feature view will apply the necessary transformations to the passed features as it does for the feature data retrieved from the online feature store.

Please note that passed features is only available in the python client but not in the java client.

=== "Python"

    ```python
    # get a single vector
    feature_view.get_feature_vector(
        entry={"pk1": 1, "pk2": 2}, passed_features={"feature_a": "value_a"}
    )

    # get multiple vectors
    feature_view.get_feature_vectors(
        entry=[{"pk1": 1, "pk2": 2}, {"pk1": 3, "pk2": 4}, {"pk1": 5, "pk2": 6}],
        passed_features=[
            {"feature_a": "value_a1"},
            {"feature_a": "value_a2"},
            {"feature_a": "value_a3"},
        ],
    )
    ```

You can also use the parameter to provide values for all the features which are part of a specific feature group and used in the feature view.
In this second case, you do not have to provide the primary key value for that feature group as no data needs to be retrieved from the online feature store.

=== "Python"

    ```python
    # get a single vector, replace values from an entire feature group
    # note how in this example you don't have to provide the value of
    # pk2, but you need to provide the features coming from that feature group
    # in this case feature_b and feature_c

    feature_view.get_feature_vector(
        entry={"pk1": 1},
        passed_features={
            "feature_a": "value_a",
            "feature_b": "value_b",
            "feature_c": "value_c",
        },
    )
    ```

## Retrieving untransformed feature vectors

By default, the `get_feature_vector` and `get_feature_vectors` functions return transformed feature vectors, which has model-dependent transformations applied and includes on-demand features.

However, you can retrieve the untransformed feature vectors without applying model-dependent transformations while still including on-demand features by setting the `transform` parameter to False.

!!! example "Returning untransformed feature vectors"
    === "Python"

        ```python
        # Fetching untransformed feature vector.
        untransformed_feature_vector = feature_view.get_feature_vector(
            entry={"id": 1}, transform=False
        )

        # Fetching untransformed feature vectors.
        untransformed_feature_vectors = feature_view.get_feature_vectors(
            entry=[{"id": 1}, {"id": 2}], transform=False
        )
        ```

## Retrieving feature vector without on-demand features

The `get_feature_vector` and `get_feature_vectors` methods can also return untransformed feature vectors without on-demand features by disabling model-dependent transformations and excluding on-demand features.
To achieve this, set the  parameters `transform` and `on_demand_features` to `False`.

!!! example "Returning untransformed feature vectors"
    === "Python"

        ```python
        untransformed_feature_vector = feature_view.get_feature_vector(
            entry={"id": 1}, transform=False, on_demand_features=False
        )
        untransformed_feature_vectors = feature_view.get_feature_vectors(
            entry=[{"id": 1}, {"id": 2}], transform=False, on_demand_features=False
        )
        ```

## Passing Context Variables to Transformation Functions

After [defining a transformation function using a context variable](../transformation_functions.md#passing-context-variables-to-transformation-function), you can pass the required context variables using the `transformation_context` parameter when fetching the feature vectors.

!!! example "Passing context variables while fetching batch data."
    === "Python"

        ```python
        # Passing context variable to IN-MEMORY Training Dataset.
        batch_data = feature_view.get_feature_vectors(
            entry=[{"pk1": 1}], transformation_context={"context_parameter": 10}
        )
        ```

## Retrieving feature vectors without blocking

`get_feature_vector` and `get_feature_vectors` block the calling thread for the whole round trip to the online store.
Inside a serving deployment, or anywhere else that runs an event loop, that stops every other request while the lookup is in flight.
`get_feature_vector_async` and `get_feature_vectors_async` take the same arguments and return the same values, awaited instead.

```python
vector = await my_feature_view.get_feature_vector_async(entry={"pk1": 1, "pk2": 2})

vectors = await my_feature_view.get_feature_vectors_async(
    entry=[{"pk1": 1, "pk2": 2}, {"pk1": 3, "pk2": 4}]
)
```

The statements are awaited on the caller's own event loop, against a connection pool belonging to that loop, so several lookups are in flight at once.
On a measured deployment this raised throughput from 218 to 270 requests per second and cut p99 latency by 72 percent.

The awaited path applies to the SQL client.
A deployment reading through the REST client falls back to the blocking call, since there is nothing there to overlap.

Each event loop gets its own connection pool, and that pool is released when its loop is collected.
A process that creates a loop per lookup, for example by calling `asyncio.run` in a loop, therefore does not accumulate connections that way.

The default predictor a deployment gets from `model.deploy()` or `feature_view.deploy()` already awaits its lookup.

## Choose the right Client

The Online Store can be accessed via the **Python** or **Java** client allowing you to use your language of choice to connect to the Online Store.
Additionally, the Python client provides two different implementations to fetch data: **SQL** or **REST**.
The SQL client is the default implementation.
It requires a direct SQL connection to your RonDB cluster and uses python asyncio to offer high performance even when your Feature View rows involve querying multiple different tables.
The REST client is an alternative implementation connecting to [RonDB Feature Vector Server](./feature-server.md).
Perfect if you want to avoid exposing ports of your database cluster directly to clients.
This implementation is available as of Hopsworks 3.7.
Collected, aggregated and supported nested-join features are read with RonSQL queries that run in RonDB, which requires RonDB 26.10.
Snowflake feature views can use the REST client when every nested hop joins the complete primary key on columns of the same type, all nested joins use the same join type (all inner or all left), and the subtree stays within one feature store.
Use the SQL client for:

- Right or full nested joins, subtrees mixing inner and left joins, and cross-feature-store nested joins.
- Collected or aggregated feature groups with a filter on a string feature.
- The `min` or `max` of a string feature.
- Collected, aggregated or nested features that were added to their feature group with a default value.
- Collected, aggregated or nested features whose name, including the join prefix, is longer than 64 characters.

Initialise the client by calling the `init_serving` method on the Feature View object before starting to fetch feature vectors.
This will initialise the chosen client, test the connection, and initialise the transformation functions registered with the Feature View.
Note to use the REST client in the Hopsworks Cluster python environment you will need to provide an API key explicitly as JWT authentication is not yet supported.
More configuration options can be found in the [API documentation][hsfs.feature_view.FeatureView.init_serving].

=== "Python"

```python
# initialize the SQL client to fetch feature vectors from the Online Store
my_feature_view.init_serving()

# or use the REST client
my_feature_view.init_serving(
    init_rest_client=True,
    config_rest_client={
        "api_key": "your_api_key",
    },
)
```

Once the client is initialised, you can start fetching feature vector(s) via the Feature View methods: `get_feature_vector(s)`.
You can initialise both clients for a given Feature View and switch between them by using the force flags in the get_feature_vector(s) methods.

=== "Python"

```python
# initialize both clients and set the default to REST
my_feature_view.init_serving(
    init_rest_client=True,
    init_sql_client=True,
    config_rest_client={
        "api_key": "your_api_key",
    },
    default_client="rest",
)

# this will fetch a feature vector via REST
try:
    my_feature_view.get_feature_vector(
        entry={"pk1": 1, "pk2": 2},
    )
except TimeoutException:
    # if the REST client times out, the SQL client will be used
    my_feature_view.get_feature_vector(
        entry={"pk1": 1, "pk2": 2}, force_sql=True
    )
```

## Feature Server

In addition to Python/Java clients, from Hopsworks 3.3, a new [feature server](./feature-server.md) implemented in Go is introduced.
With this new API, single or batch feature vectors can be retrieved in any programming language.
Note that you can connect to the Feature Vector Server via any REST client.
However registered transformation function will not be applied to values in the JSON response and values stored in Feature Groups which contain embeddings will be missing.
