---
description: User guide for how to use vector similarity search in Hopsworks
---

## Introduction

Vector similarity search (also called similarity search) is a technique enabling the retrieval of similar items based on their vector embeddings or representations.
Its applications range across various domains, from recommendation systems to image similarity and beyond.
In Hopsworks, vector similarity search is enabled by extending an online feature group with approximate nearest neighbor search capabilities through a vector database, such as Opensearch.
This guide provides a detailed walkthrough on how to leverage Hopsworks for vector similarity search.

## Extending Feature Groups with Similarity Search

In Hopsworks, each vector embedding in a feature group is stored in an index within the backing vector database.
By default, vector embeddings are stored in the default index for the project (created for every project in Hopsworks), but you have the option to create a new index for a feature group if needed.
Creating a separate index per feature group is particularly useful for large volumes of data, ensuring that when a feature group is deleted, its associated index is also removed.
For feature groups that use the default project index, the index will only be removed when the project is deleted - not when the feature group is deleted.
The index will store all the vector embeddings defined in that feature group, if you have more than one vector embedding in the feature group.

In the following example, we explicitly define an index for the feature group:

```aidl
from hsfs import embedding

# Specify optionally the index in the vector database
emb = embedding.EmbeddingIndex(index_name="news_fg")
```

Then, add one or more embedding features to the index.
Name and dimension of the embedding features are required for identifying which features should be indexed for k-nearest neighbor (KNN) search.
In this example, we get the dimension of the embedding by taking the length of the value of the `embedding_heading` column in the first row of the dataframe `df`.
Optionally, you can specify the similarity function among `l2_norm`, `cosine`, and `dot_product`.
Refer to [`EmbeddingIndex.add_embedding`][hsfs.embedding.EmbeddingIndex.add_embedding] for the full list of arguments.

```aidl
# Add embedding feature to the index
emb.add_embedding("embedding_heading", len(df["embedding_heading"][0]))
```

Next, you create a feature group with the `embedding_index` and ingest data to the feature group.
When the `embedding_index` is provided, the vector database is used as online feature store.
That is, all the features in the feature group are stored **exclusively** in the vector database.
The advantage of storing all features in the vector database is that it enables similarity search, and push-down filtering for all feature values.

```aidl
# Create a feature group with the embedding index
news_fg = fs.get_or_create_feature_group(
    name=f"news_fg",
    embedding_index=emb, # Provide the embedding index created
    primary_key=["news_id"],
    version=version,
    online_enabled=True
)

# Write a DataFrame to the feature group, including the offline store and the ANN index (in the Vector Database)
news_fg.insert(df)
```

## Similarity Search for Feature Groups using Vector Embeddings

You provide a vector embedding as a parameter to the search query using [`FeatureGroup.find_neighbors`][hsfs.feature_group.FeatureGroup.find_neighbors], and it returns the rows in the online feature group that have vector embedding values most similar to the provided vector embedding.

It is also possible to filter rows by specifying a filter on any of the features in the feature group.
The filter is pushed down to the vector database to improve query performance.

In the first code snippet below, `find_neighbor`s returns 3 rows in `news_fg` that have the closest `news_description` values to the provided `news_description`.
In the second code snippet below, we only return news articles with a `newstype` of `sports`.

```aidl
# Search neighbor embedding with k=3
news_fg.find_neighbors(model.encode(news_description), k=3)

# Filter and search
news_fg.find_neighbors(model.encode(news_description), k=3, filter=news_fg.newstype == "sports")
```

With the Python client of Hopsworks 5.3 or later, `==`, `!=`, `isin` and `like` on a string feature compare the feature's whole value.
`==`, `!=` and `isin` match the value exactly, including its case.
`like` matches a part of the value, in the same case, in which `*` stands for any characters and `?` for any one character.
A filter cannot compare a string feature with `None`.
A string feature that the index holds only as words is compared by its words instead: `==` matches every row whose value holds the filter's words next to each other in that order, in any case.
That is the case for a string feature that a feature group was created with before Hopsworks 5.3; a string feature appended to a feature group later usually has its whole value in the index already, and needs nothing.
Writing the rows into a new version of the feature group, created with Hopsworks 5.3 or later, makes such a feature compare whole values.
A value longer than 256 characters is not kept whole, in a new version either, and is always compared by its words.
A filter whose `isin` lists hold more than 256 values in all compares those rows by single words for its longest lists, and the search warns when it does.

To analyze feature values at specific points in time, you can utilize time travel functionality:

```aidl
# Time travel and read from the offline feature store
news_fg.as_of(time_in_past).read()
```

## Querying Similar Embeddings with Additional features

You can also use similarity search for vector embedding features in feature views.
In the code snippet below, we create a feature view by selecting features from the earlier `news_fg` and a new feature group `view_fg`.
If you include a feature group with vector embedding features in a feature view, **whether or not the vector embedding features are selected**, you can call `find_neighbors` on the feature view, and it will return rows containing all the feature values in the feature view.
In the example below, a list of `heading` and `view_cnt` will be returned for the news articles which are closet to provided `news_description`.

```aidl
view_fg = fs.get_or_create_feature_group(
    name="view_fg",
    primary_key=["news_id"],
    version=version,
    online_enabled=True
)

fv = fs.get_or_create_feature_view(
    "news_view", version=version,
    query=news_fg.select(["heading"]).join(view_fg.select(["view_cnt"]))
)

fv.find_neighbors(model.encode(news_description), k=5)
```

Note that you can use similarity search from the feature view **only if** the feature group which you are querying with `find_neighbors` has **all** the primary keys of the other feature groups.
In the example above, you are querying against the feature group `news_fg` which has the vector embedding features, and it has the feature "news_id" which is the primary key of the feature group `view_fg`.
But if `page_fg` is used as illustrated below, `find_neighbors` will fail to return any features because primary key `page_id` does not exist in `news_fg`.

--8<-- "user_guides/fs/vector_similarity_search/find-neighbors.html"

It is also possible to get back feature vector by providing the primary keys, but it is not recommended as explained in the next section.
The client fetches feature vector from the vector store and the online store for `news_fg` and `view_fg` respectively.

```aidl
fv.get_feature_vector({"news_id": 1})
```

## Performance considerations for Feature Groups with Embeddings

### Choose Features for Vector Store

While it is possible to update feature value in vector store, updating feature value in online store is more efficient.
If you have features which are frequently being updated and do not require for filtering, consider storing them separately in a different feature group.
As shown in the previous example, `view_cnt` is updated frequently and stored separately.
You can then get all the required features by using feature view.

### Choose the Appropriate Online Feature Stores

There are 2 types of online feature stores in Hopsworks: online store (RonDB) and vector store (Opensearch).
Online store is designed for retrieving feature vectors efficiently with low latency.
Vector store is designed for finding similar embedding efficiently.
If similarity search is not required, using online store is recommended for low latency retrieval of feature values including embedding.

### Use New Index per Feature Group

Create a new index per feature group to optimize retrieval performance.

### Tune the Index for Recall, Memory and Scale

The vector database builds an HNSW graph for each embedding feature.
The defaults suit most indexes up to a few million vectors, so change them only for a measured problem: low recall, slow searches, or an index that does not fit in memory.
These options are fixed once the feature group is created, because the vector database builds the graph when it indexes each row.

!!! note "Requires Hopsworks 5.3"
    The index options below, including `data_type`, need a Hopsworks 5.3 backend.
    Against an older backend, creating the feature group fails before anything is created, rather than building an index with the defaults that could not be changed afterwards.

```aidl
embedding_index = embedding.EmbeddingIndex(index_name="news_index", num_shards=3)
embedding_index.add_embedding(
    "news_description",
    1024,
    m=32,                 # links per vector: higher recall, more memory, slower ingestion
    ef_construction=256,  # graph quality: slower ingestion
    ef_search=200,        # candidates per search, unless the search passes its own
    compression_level="2x",  # vectors kept as 16-bit floats: half the vector storage
)
```

| Option | Use it when | Cost |
| --- | --- | --- |
| `m` | Recall is low, especially for embeddings of more than about 512 dimensions | More memory, slower ingestion and slower searches |
| `ef_construction` | Recall stays low even with a higher `ef_search` | Slower ingestion |
| `ef_search` | Most searches need more recall than the default of 100 | Slower searches |
| `engine="lucene"` | Small indexes, or searches whose filter leaves few rows | Fewer compression levels, and `ef_search` only per search |
| `compression_level="2x"` | The index uses too much memory | Halves the memory of the vectors, not of the graph's links; no recall loss on the workload measured below |
| `mode="on_disk"` | The index does not fit in memory: vectors are compressed 32 times in memory and rescored from disk | Slightly lower recall, which a higher `ef_search` per search recovers |
| `data_type="byte"` or `"binary"` | The model's embeddings are already quantized to integers or bits | Integer arrays only; no `mode` or `compression_level` |
| `num_shards`, `num_replicas` | An index of its own, with `index_name`, holding tens of millions of vectors | More vector database resources |

As a guide, on 250,000 768-dimensional embeddings with OpenSearch 3.8, the defaults found 99.5% of the true 10 nearest neighbors.
`mode="on_disk"` found 98% at the default `ef_search` and 99% with `ef_search=200`, with searches faster than in memory, and the vector database used 1.3 GB less memory.
`m=32, ef_construction=256` found 99.9%, with up to 40% slower ingestion and 30 to 50% slower searches.
`compression_level="2x"` found the same 99.5% and cut the index's k-NN memory from 769 MB to 402 MB.
That is nearly half only because the 768-dimensional vectors take most of that memory: the links between them stay as large, so with fewer dimensions or a higher `m` the saving is smaller.
Measure on your own embeddings before you change a default, with an exact search as the reference, as shown below.

Shards and replicas cannot be set on the project's default index, which every feature group without an `index_name` shares.
Which compression levels an engine takes depends on the vector database version, and a feature group with a combination it refuses is not created.

#### Byte and Binary Embeddings

Embeddings a model already quantized are stored as integers instead of floats, with `data_type`:

```aidl
quantized_index = embedding.EmbeddingIndex()

# int8 embeddings: integers from -128 to 127, a quarter of the memory of floats
quantized_index.add_embedding("news_int8", 1024, data_type="byte")

# 256-bit binary codes, packed 8 bits to each of 32 integers, compared by the number of differing bits
quantized_index.add_embedding(
    "news_code",
    256,
    similarity_function_type=embedding.SimilarityFunctionType.HAMMING,
    data_type="binary",
)

news_quantized_fg = fs.get_or_create_feature_group(
    name="news_quantized_fg",
    embedding_index=quantized_index,
    primary_key=["news_id"],
    version=1,
    online_enabled=True,
)
# news_id, news_int8 (1024 integers per row) and news_code (32 integers per row)
news_quantized_fg.insert(quantized_df)

news_quantized_fg.find_neighbors(query_int8, col="news_int8", k=10)
news_quantized_fg.find_neighbors(query_code, col="news_code", k=10)
```

The feature of a `byte` or `binary` embedding is an array of integers from -128 to 127, and so is the vector `find_neighbors` searches with.
A `binary` embedding's `dimension` is its number of bits, a multiple of 8, so its arrays hold `dimension / 8` integers; it needs the `HAMMING` similarity function, and the score `find_neighbors` returns for it is the number of differing bits.
Neither type takes `mode` or `compression_level`, a `byte` embedding under `COSINE` needs `engine="lucene"`, and OpenSearch runs no `max_distance` or `min_score` search on a `binary` embedding unless `exact=True`.
On OpenSearch 2.19, an approximate `max_distance` or `min_score` search of a `byte` embedding fails with a server error; OpenSearch 3, which Hopsworks 5.3 ships, runs it.
On 2.19, bound an exact search instead:

```aidl
news_quantized_fg.find_neighbors(query_int8, col="news_int8", k=100, exact=True, max_distance=50)
```

### Tune Each Search

[`find_neighbors`][hsfs.feature_group.FeatureGroup.find_neighbors] on a feature group or a feature view takes options for a single search:

```aidl
query_embedding = model.encode(news_description)

# More recall for this search, at more latency
news_fg.find_neighbors(query_embedding, k=10, ef_search=400)

# Every row within a distance, or above a score, at most k of them: an exact search finds them all
news_fg.find_neighbors(query_embedding, k=100, exact=True, max_distance=0.3)
news_fg.find_neighbors(query_embedding, k=100, exact=True, min_score=0.8)

# Faster, on news_fg's index of uncompressed vectors: the approximate search can miss some of those rows
news_fg.find_neighbors(query_embedding, k=100, max_distance=0.3)

# Rescore 3 times k candidates of a compressed embedding feature
news_fg.find_neighbors(query_embedding, k=10, oversample_factor=3.0)

# The true nearest rows: scores every row that passes the filter
news_fg.find_neighbors(query_embedding, k=10, exact=True, filter=news_fg.newstype == "sports")

# The share of the true nearest rows that the approximate search finds, over the same rows, by primary key
key = [feature.name for feature in news_fg.features].index("news_id")
sports = news_fg.newstype == "sports"
exact = {row[key] for _, row in news_fg.find_neighbors(query_embedding, k=10, filter=sports, exact=True)}
approximate = {row[key] for _, row in news_fg.find_neighbors(query_embedding, k=10, filter=sports)}
recall = len(approximate & exact) / len(exact) if exact else None  # None: no row to find
```

`max_distance` is the vector database's distance: the squared L2 distance for `L2`, one minus the cosine similarity for `COSINE`, and the negated dot product for `DOT_PRODUCT`.
`rescore` and `oversample_factor` apply to the `k` nearest, so they cannot be combined with `max_distance` or `min_score`.
The vector database runs an approximate `max_distance` or `min_score` search only on vectors compressed at most `2x`, so on an `on_disk` feature or one with a higher `compression_level`, bound an exact search instead.
Keep rescoring on for `on_disk` features: without it, about 70% of the true nearest neighbors are found.
The score `find_neighbors` returns is `1 / score - 1` of the vector database's score, so smaller is nearer; a row opposite to the query under `COSINE` scores `inf`.
An exact search returns the true nearest neighbors, so comparing its results with those of the approximate search measures recall.
It needs every shard of the index, and raises an error rather than answer from part of it.
It is also the faster search when the filter leaves only a few thousand rows.
Raise `ef_search` first when recall is low, and recreate the feature group with a higher `m` or `ef_construction` only if that is not enough.

## Next steps

Explore the [news search example](https://github.com/logicalclocks/hopsworks-tutorials/blob/master/api_examples/vector_similarity_search/1_feature_group_embeddings_api.ipynb), demonstrating how to use Hopsworks for implementing a news search application using natural language in the application.
Additionally, you can see the application of querying similar embeddings with additional features in this [news rank example](https://github.com/logicalclocks/hopsworks-tutorials/blob/master/api_examples/vector_similarity_search/2_feature_view_embeddings_api.ipynb).
