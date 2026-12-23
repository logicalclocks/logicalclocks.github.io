---
description: How a Python app queries the semantic layer as the project member who sends each request, with semantic_access, the X-Hopsworks-User-Token header and SemanticProject.for_member of the Python client.
---

# Query from an App { #semantic-apps }

An app answers many members, and runs as the member who started it.
A query an app sends with its own login therefore reads what that member may read, whoever asks.
An app created with `semantic_access` gets a short-lived token for the member behind each request, and sends its semantic layer calls with it, so each member gets the rows they may read themselves, under their own Trino access.

## Create the app { #semantic-apps-create }

=== "Python"

    ```python
    import hopsworks


    project = hopsworks.login()
    app = project.get_app_api().create_app(
        "revenue-app",
        app_path="Resources/apps/revenue/app.py",
        app_kind="FLASK",
        semantic_access=True,
    )
    app.run()
    ```

=== "CLI"

    ```bash
    hops app create revenue-app --app-kind FLASK --path Resources/apps/revenue/app.py --semantic-access --start
    ```

=== "REST"

    The app's job configuration takes `"semanticAccess": true`, `false` by default.

The app's `semantic_access` property says whether the app has it, see [Apps][apps].
The app then queries the semantic layer as each member who opens it, with that member's token, and the member's [query history][semantic-query-history] holds those queries.

Since the app reads as every member who opens it, Data owners decide what it runs:

- Only a Data owner of the project can turn semantic access on, when creating the app or changing its configuration; anyone else gets 403 with error code `130112`.
- While semantic access is on, only a Data owner can change the code the app runs: its app path, entrypoint, git repository or branch, app kind, environment or environment variables, or turn on its git auto-redeploy.
  Anyone else gets 403 with error code `130113`, and can turn semantic access off first, which a Data owner then turns on again.
  Other changes, such as the app's resources, are open to every member who may edit the app.
- Keep the app's files in a dataset that only Data owners write, with the permission `EDITABLE_BY_OWNERS`, since the app runs what its files hold.
- A library installed into the app's Python environment also changes what the app runs, whoever installs it: give the app an environment of its own, and check what is installed in it before turning semantic access on.
- The factories whose system has such an app, the ontology factory and the analytics semantic layer factory, `analytics-semantic`, and their clones, build for a Data owner only: `hops factory run`, and **Create** in the Factory, which runs it, refuse anyone else before asking anything, with a message that names the factory and the project.

!!! warning "Streamlit apps get no token"

    The proxy adds the token to HTTP requests, and not to the handshake of a WebSocket, whose headers are the only ones a Streamlit script sees.
    Use a Flask, Node.js or custom app, which reads the header of each HTTP request.

## The member token { #semantic-apps-token }

For each request a project member sends to the app through the Hopsworks proxy, the proxy adds the header `X-Hopsworks-User-Token`, and drops any value a client sent under that name.

| Property | Value |
| --- | --- |
| Form | A JWT, sent as `X-Hopsworks-User-Token: <jwt>` |
| Audience | `semantic` |
| Subject | The member who sent the request |
| Claims | `project`, the Hopsworks project's id, and `python_app`, `<project>/<app>` |
| Valid for | 5 minutes, and not renewable: a request carries a new one |
| Accepted by | The semantic gateway only, for the semantic projects of the token's project |

The token works only through the semantic gateway, which the Python client's semantic layer calls and the gateway's [REST API][semantic-query-rest] go to.
An app that sends it to the Hopsworks REST API, under `/hopsworks-api/`, is refused, so the app does everything else, such as listing semantic projects or reading a feature group, with its own login.

A request through a public link carries no token, since it has no member, and neither does one of a Hopsworks administrator who is not a member of the project: the app refuses it, or answers without the semantic layer.

## Query as the member { #semantic-apps-query }

Bind the semantic project to the member of each request with `for_member(token)`.
The object it returns sends every call, `catalog`, `list_metrics`, `list_saved_queries`, `search`, `get_objects`, `sql`, `query` and `execute`, with `Authorization: Bearer <token>` in place of the app's login.
`for_member` raises `ValueError` for an empty or missing token.
Bind the token as the request arrives and drop the bound object with the request, since a token is valid for five minutes.

```python
import hopsworks
from flask import Flask, request


app = Flask(__name__)
project = hopsworks.login()
shop = project.get_semantic_layer_api().get_project("shop")


@app.get("/revenue")
def revenue():
    token = request.headers.get("X-Hopsworks-User-Token")
    if not token:
        return {"error": "Open the app as a member of the project."}, 401
    rows = shop.for_member(token).query(
        "SELECT customer.country AS country, AGG(revenue) AS revenue "
        "FROM orders GROUP BY 1",
        dataframe_type="python",
    )
    return {"rows": rows}
```

- The app logs in as itself, which reads the semantic project; only the calls that answer a member go through `for_member`.
  The same calls of the semantic project take the token as `as_member` one at a time, and run as the app's login without it.
- A token the gateway refuses raises `SemanticLayerException`, and the client does not retry the call with the app's login: an expired or invalid token answers 401, and a token for another project than the semantic project's, or of a member whose role does not allow _SQL queries: Run SQL_, such as an Observer, answers 403 with `SEMANTIC_LAYER_FORBIDDEN`.
- The [query history][semantic-query-history] records the member as the user of each query, and the [result cache][semantic-result-cache] keeps each member's results apart.

An app in another language sends the token to the gateway's [REST API][semantic-query-rest] as `Authorization: Bearer <token>`.

!!! api "API reference"

    - <code class="doc-symbol doc-symbol-class"></code> [`AppApi`][hopsworks_common.core.app_api.AppApi]
        - <code class="doc-symbol doc-symbol-method"></code> [`create_app`][hopsworks_common.core.app_api.AppApi.create_app]
    - <code class="doc-symbol doc-symbol-class"></code> [`SemanticProject`][hopsworks_common.semantic_layer.SemanticProject]
        - <code class="doc-symbol doc-symbol-method"></code> [`for_member`][hopsworks_common.semantic_layer.SemanticProject.for_member]
    - <code class="doc-symbol doc-symbol-class"></code> [`MemberSemanticProject`][hopsworks_common.semantic_layer.MemberSemanticProject]
        - <code class="doc-symbol doc-symbol-method"></code> [`query`][hopsworks_common.semantic_layer.MemberSemanticProject.query]

    <a class="hops-api-cta" href="../../../../python-api/hopsworks/">Browse the full Python API :material-arrow-right:</a>
