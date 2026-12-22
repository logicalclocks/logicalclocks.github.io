---
description: How to register a semantic project, compile it into builds, read its errors, choose FOLLOW or PINNED, promote a build, and test metrics in CI.
---

# Compile and Builds { #semantic-compile-builds }

A semantic project compiles its definitions into builds, and queries are answered from its current build.
This page registers the definitions from [Write definitions][semantic-define-metrics] as the semantic project `shop`, and compiles them.

## Register a semantic project { #semantic-builds-register }

=== "CLI"

    ```bash
    hops semantic create shop --path Resources/semantic/shop
    ```

    ```text
    Created semantic project shop (id=7) on /Projects/shop/Resources/semantic/shop; its first compile runs in the background. Follow it with `hops semantic builds shop`.
    ```

=== "Python"

    ```python
    import hopsworks


    project = hopsworks.login()
    sl = project.get_semantic_layer_api()
    shop = sl.create_project("shop", "Resources/semantic/shop")
    ```

`--path` is relative to the project root; a `/hopsfs/...` path from a terminal and an absolute `/Projects/<project>/...` path work too.
`--mode` sets the deployment mode, `FOLLOW` by default.
When the root path is inside a Hopsworks git repository, the semantic project records that repository.

In the UI, open **Semantic Layer** in the project sidebar and click **New semantic project**.
The dialog asks for the **Name**, the **Git repository** or the **Root path** of the definitions, and the **Deployment mode**.

Registering starts the first compile in the background.

## When a compile runs { #semantic-builds-triggers }

| Trigger | When |
| --- | --- |
| Explicit | `hops semantic compile`, `SemanticProject.compile()`, or **Compile** on the semantic project's page. |
| Hopsworks git | A clone, pull, checkout, reset or file checkout through Hopsworks git, in the UI or the REST API, on the repository that holds the root path. |
| Staleness check | When a data owner or data scientist reads the catalog of the semantic project or queries it, Hopsworks checks, at most once every 30 seconds, whether the files, the feature groups the project can read and their features, or the compiler's version changed since the last build, and compiles them in the background. |
| Settings | Registering a semantic project, and changing its root path. |

The staleness check finds the edits that Hopsworks git does not see: files changed in Jupyter, in a terminal, in the file browser, or pulled with `git` in a terminal.
Compile explicitly to see the result of an edit at once.
The `semantic_layer_staleness_check_seconds` cluster setting changes the interval.

Each Hopsworks instance runs at most two background compiles at once; a check that finds no room compiles at a later check.
A background compile that ends `FAILED` is not run again for the same files for a minute, then for two, the pause doubling up to 30 minutes; an explicit compile, or a change of the files, ends the pause.

## Compile and read the issues { #semantic-builds-compile }

=== "CLI"

    ```bash
    hops semantic compile shop --wait
    ```

    ```text
    Build 1: VALID (0 errors, 0 warnings)
    ```

=== "Python"

    ```python
    import hopsworks


    project = hopsworks.login()
    shop = project.get_semantic_layer_api().get_project("shop")
    build = shop.compile()
    print(build.id, build.status)
    ```

Without `--wait`, the CLI starts the compile and returns.
`SemanticProject.compile()` waits for the build by default, for up to ten minutes; `compile(wait=False)` returns the build in status `COMPILING`.
The summary line ends with `at commit <sha>` when the build was read from a Hopsworks git repository.

An `INVALID` build lists its issues, one row per issue under the columns `LEVEL`, `RULE`, `LOCATION`, `ELEMENT` and `MESSAGE`.
`LOCATION` is `file:line`, with the file relative to the root path; an issue of a whole file has no line, and one of the whole semantic project reads `-`.
`ELEMENT` names the definition, such as `dataset:orders`, `calculation:orders.revenue`, `relationship:customers.region`, `metric:sales.paid` or `saved_query:revenue_by_country`.
[Validation rules][semantic-validation-rules] lists every `RULE` and what it reports.
For example, `expr: SUM(amont)` on the `revenue` calculation, a feature `orders` does not have, compiles to:

```text
Build 2: INVALID (1 errors, 0 warnings)
```

The issue is an `EXPR` error at `models/shop.yml:15`, the line of the calculation, on the element `calculation:orders.revenue`, with the message ``` `amont` is not a feature of delta.shop_featurestore.orders_1, nor a calculation or relationship of the dataset ```.

In Python, a compile that ends `INVALID` or `FAILED` raises `SemanticBuildException`, whose `issues` carry the same fields:

```python
import hopsworks
from hopsworks.client.exceptions import SemanticBuildException


project = hopsworks.login()
shop = project.get_semantic_layer_api().get_project("shop")
try:
    shop.compile()
except SemanticBuildException as err:
    for issue in err.issues:
        print(issue.level, issue.rule, issue.file, issue.line, issue.element)
        print(issue.message)
```

A `WARNING` does not make a build invalid.
A metric that divides whole numbers, which drops the fraction, is an `INTEGER_DIVISION` warning, see [Ratios][semantic-complex-ratios].
A build that could not check every definition within 60 seconds, or sooner when it keeps time for its saved queries, says so in a `CHECK_BUDGET` warning, and a mistake in the unchecked ones shows when a query reads them.

A build has 100 seconds, 10 seconds less than the semantic gateway's build timeout, `compiler.buildTimeoutSeconds`: one that runs longer stops, and is `INVALID` with a single `BUILD_TOO_LARGE` error that names the step it reached.
Split such a semantic project into smaller ones, or remove definitions or saved queries.
A build that defines more metrics, saved queries and exports together than the cluster allows, 6,000 by default, is `INVALID` with a single `TOO_MANY_METRICS` error that names each count and the limit: split the semantic project, or ask an administrator to raise `max_metrics_per_build`, see [Metrics per build][semantic-admin-max-metrics].
The saved queries and calculations of a build are held to the statement limits of a query, see [Limits][semantic-query-limits].

A `FAILED` compile could not run, for example because the definition files could not be read or the semantic gateway did not answer.
Its build has one `COMPILE_FAILED` error whose message says what stopped it.
When the compile stopped without recording why, for example because its Hopsworks instance restarted, the message says so.
Read that issue, with `hops semantic build` or **View issues**, before compiling again, which retries the build.

## Builds and the current build { #semantic-builds-list }

```bash
hops semantic builds shop       # newest first; * marks the build that answers queries
hops semantic build shop 2      # one build with its issues
hops semantic show shop         # settings, current and latest build, and whether queries are stale
```

The **Builds** card on the semantic project's page lists the same builds, marks the current one **Serving**, and opens a build's issues with **View issues**.

An `INVALID` build never becomes current, so a broken edit does not break queries: they keep the last valid build.
While the newest build is `INVALID`, `FAILED` or still compiling, the answers are stale:

- `hops semantic show` reports `build <id> (stale: the newest compile is invalid or running)`;
- the Python client logs `Semantic project 'shop' answered from build 1, which is older than its newest compile: that compile is invalid or still running.`;
- the UI shows **Not the newest definitions** over the catalog and the query results.

The gateway keeps each caller's view of a semantic project for up to a minute, so a newly current build can take that long to answer queries.

## FOLLOW, PINNED and promote { #semantic-builds-modes }

In `FOLLOW` mode, each new valid build becomes current.
In `PINNED` mode, the current build changes only on a promote.

```bash
hops semantic update shop --mode PINNED
hops semantic compile shop --wait
hops semantic promote shop 3
```

```text
Build 3 now answers queries on shop.
```

```python
import hopsworks


project = hopsworks.login()
shop = project.get_semantic_layer_api().get_project("shop")
shop.update(deployment_mode="PINNED")
shop.promote(3)
```

Only a `VALID` build can be promoted.
A promote also works in `FOLLOW` mode, to roll back to an older valid build until the next valid compile.
On the **Builds** card, **Promote** does the same.

## Test metrics in CI { #semantic-builds-ci }

```bash
hops semantic compile shop --fail-on-error
hops semantic test shop
```

`compile --fail-on-error`, the same flag as `--wait`, waits for the build and exits 1 when it is `INVALID` or `FAILED`.
`test` compiles, then runs every metric once on Trino, compiles every saved query to its SQL without running it, and exits 1 when anything fails.
The metrics of one table run together, as `SELECT AGG(<metric>), ... FROM <table>`, so its feature groups are read once; when that statement fails, they run one by one, and the table names each one that fails and why:

```text
Build 1: VALID (0 errors, 0 warnings)
NAME                    KIND         STATUS  DETAIL
----------------------  -----------  ------  ------
orders.revenue          metric       PASS
orders.order_count      metric       PASS
orders.avg_order_value  metric       PASS
orders.running_revenue  metric       PASS
payments.paid_total     metric       PASS
sales.paid              metric       PASS
sales.revenue           metric       PASS
sales.unpaid            metric       PASS
revenue_by_country      saved query  PASS
8 of 8 metrics ran, 1 of 1 saved queries compiled
```

Running each metric catches what only the query engine sees, such as a feature group the caller cannot read.
Each metric reads its whole feature groups, so pass `--metric`, such as `--metric orders.revenue,sales.paid`, to test a subset on large data; saved queries are then not compiled.
The metrics run ungrouped, except that a [window metric][semantic-complex-windows], such as `orders.running_revenue`, runs grouped by the column it orders by.

`test` runs the metrics on the build it just compiled, so it exits 1 when that build does not answer queries: in `PINNED` mode before the build is promoted.
`test --no-compile` tests the current build instead.

## Change or delete a semantic project { #semantic-builds-update }

```bash
hops semantic update shop --path Resources/semantic/shop_v2
hops semantic delete shop
```

A new root path compiles again in the background.
`delete` asks for confirmation unless given `--yes`, deletes the builds and leaves the definition files in place.

## The owner of a semantic project { #semantic-builds-owner }

A semantic project has an owner: the member its [export][semantic-exports-owner] jobs run as.
The member who registers a semantic project is its first owner, and stays recorded as its creator.
The owner runs nothing else: a query runs as the member who sends it, see [How a query runs][semantic-overview-query-path].

The owner is a Data owner of the project whose project role allows _Semantic layer: Run exports_.
While the owner is not, or has left the project, the exports have no jobs and their status is `OWNER_NOT_DATA_OWNER`, until a Data owner transfers the semantic project.

### Transfer ownership { #semantic-builds-owner-transfer }

A Data owner whose project role allows _Semantic layer: Run exports_ hands a semantic project to a Data owner of the project whose role allows it too.
The current owner is not asked, so a semantic project whose owner has left can be handed over too.
Hopsworks recreates the export jobs as the new owner at once, with their schedules.

=== "UI"

    Open the semantic project's overview.
    **Owner** shows the owner, next to **Creator**, with **Transfer ownership**, which Data owners see.
    Pick the **New owner** among the Data owners of the project and click **Transfer ownership**.
    The **Exports** card offers **Transfer ownership** too, while an export's status is `OWNER_NOT_DATA_OWNER`.

=== "CLI"

    ```bash
    hops semantic transfer-ownership shop carol@example.com
    ```

    ```text
    Hand semantic project shop over from meb10000 to carol@example.com? Its export jobs will run as carol@example.com. [y/N]: y
    Semantic project shop is now owned by meb10002.
    ```

    `--yes` skips the question, and `--json` prints the semantic project.
    `hops semantic show shop` prints the owner on its `owner` row.

=== "Python"

    ```python
    import hopsworks


    project = hopsworks.login()
    shop = project.get_semantic_layer_api().get_project("shop")
    shop.transfer_ownership("carol@example.com")
    print(shop.owner, shop.creator)
    ```

    ```text
    meb10002 meb10000
    ```

=== "REST"

    ```bash
    curl -X PUT -H "Authorization: ApiKey $HOPSWORKS_API_KEY" \
      -H "Content-Type: application/json" -d '{"email": "carol@example.com"}' \
      "https://hopsworks.example.com/hopsworks-api/api/project/119/semantic/projects/7/owner"
    ```

    The answer is the semantic project, whose `owner` is the new owner's user name.

A refused transfer changes nothing:

| Error | Status | Meaning |
| --- | --- | --- |
| `SEMANTIC_LAYER_ILLEGAL_ARGUMENT` | 400 | The new owner is not a Data owner of the project whose role allows _Semantic layer: Run exports_. |
| `PROJECT_ROLE_FORBIDDEN` | 403 | The caller is not a Data owner of the project. A custom role that removes _Semantic layer: Run exports_ is refused with a message that names the permission. |

### When the owner leaves the project { #semantic-builds-owner-removal }

Removing a member from the project hands the semantic projects they own over in the same request:

1. to the Data owner named to take over the member's files, `new_file_owner` in Python or the choice in the UI's remove dialog, when that Data owner may own them;
2. otherwise to the Data owner who removes the member, when they may.

When neither may, the removal is refused and nothing changes, with 409 `MEMBER_OWNS_SEMANTIC_PROJECTS` and a message that names the semantic projects:

```text
bob@example.com owns semantic project shop of project shop. Transfer it to a data owner whose project role allows Semantic layer: Run exports first, or name such a data owner as newFileOwner.
```

Transfer them first, or pick another Data owner to take the member's files.
A member who leaves the project themselves goes through the same check, so a member who owns semantic projects names a Data owner to take their files, or transfers the semantic projects before leaving.
A removal by a group mapping, or by an administrator from the cluster's project administration, is never refused: the longest-serving Data owner who may own them takes the semantic projects, or nobody does, and the exports show `OWNER_NOT_DATA_OWNER` until a Data owner transfers them.

!!! api "API reference"

    - <code class="doc-symbol doc-symbol-method"></code> [`Project.get_semantic_layer_api`][hopsworks_common.project.Project.get_semantic_layer_api]
    - <code class="doc-symbol doc-symbol-class"></code> [`SemanticLayerApi`][hopsworks_common.core.semantic_layer_api.SemanticLayerApi]
        - <code class="doc-symbol doc-symbol-method"></code> [`create_project`][hopsworks_common.core.semantic_layer_api.SemanticLayerApi.create_project]
        - <code class="doc-symbol doc-symbol-method"></code> [`get_project`][hopsworks_common.core.semantic_layer_api.SemanticLayerApi.get_project]
    - <code class="doc-symbol doc-symbol-class"></code> [`SemanticProject`][hopsworks_common.semantic_layer.SemanticProject]
        - <code class="doc-symbol doc-symbol-method"></code> [`compile`][hopsworks_common.semantic_layer.SemanticProject.compile]
        - <code class="doc-symbol doc-symbol-method"></code> [`get_builds`][hopsworks_common.semantic_layer.SemanticProject.get_builds]
        - <code class="doc-symbol doc-symbol-method"></code> [`get_build`][hopsworks_common.semantic_layer.SemanticProject.get_build]
        - <code class="doc-symbol doc-symbol-method"></code> [`promote`][hopsworks_common.semantic_layer.SemanticProject.promote]
        - <code class="doc-symbol doc-symbol-method"></code> [`update`][hopsworks_common.semantic_layer.SemanticProject.update]
        - <code class="doc-symbol doc-symbol-method"></code> [`transfer_ownership`][hopsworks_common.semantic_layer.SemanticProject.transfer_ownership]
    - <code class="doc-symbol doc-symbol-class"></code> [`SemanticBuild`][hopsworks_common.semantic_layer.SemanticBuild]
    - <code class="doc-symbol doc-symbol-class"></code> [`SemanticIssue`][hopsworks_common.semantic_layer.SemanticIssue]

    <a class="hops-api-cta" href="../../../../python-api/hopsworks/">Browse the full Python API :material-arrow-right:</a>
