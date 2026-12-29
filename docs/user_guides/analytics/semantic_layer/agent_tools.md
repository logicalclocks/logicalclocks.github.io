---
description: The semantic layer tools of the Hopsworks MCP server and of agent deployments, and the hops-semantic skill for coding agents.
---

# Semantic Layer Agent Tools { #semantic-agent-tools }

The Hopsworks MCP server gives an agent tools to find the tables, metrics and saved queries of a project's semantic projects, query them with MetricFlow SQL, compile their definitions, and build Superset dashboards of them.
`list_exports` lists the feature groups that saved queries keep filled, which an agent can then read like any feature group.
An agent you deploy on Hopsworks gets the discovery and query tools from the agent SDK instead, with no MCP server to run, see [In an agent deployment][semantic-agent-tools-deployment].

## Run the MCP server { #semantic-agent-tools-server }

The server ships with the Hopsworks Python library, in the `mcp` extra:

```bash
pip install "hopsworks[python,mcp]"
hopsworks-mcp --transport stdio --hopsworks_host my.hopsworks.ai --project demo \
  --api_key_file ~/.hopsworks/api_key
```

Without `--transport stdio`, the server listens over HTTP on `127.0.0.1:8000`; `--host` and `--port` change the address, and a non-loopback address needs `--auth-token`.
The tools act on the project the server is logged in to, from the start options or the `login` tool.
The API key needs the `FEATURESTORE` and `TRINO` scopes for the semantic layer tools, since their queries run as the key's user, see [Who a query runs as][semantic-overview-identity].

## Tools { #semantic-agent-tools-list }

| Tool | Tag | Arguments | Returns |
| --- | --- | --- | --- |
| `list_semantic_projects` | READ | | Each semantic project's name, root path, mode, serving build, and whether it is stale. |
| `list_metrics` | READ | `semantic_project`, `tag` (optional) | CSV of the metrics: table, metric, label, description, datatype, expr and tags. `tag` keeps the metrics that set every named tag schema. |
| `get_semantic_catalog` | READ | `semantic_project`, `table` (optional) | CSV of the fields of the tables: table, type, field, kind, datatype, target and description; what a statement can name. |
| `search_semantic_layer` | READ | `semantic_project`, `query`, then `types`, `limit` (10) and `offset` (optional) | CSV of the matching definitions and pages: id, type, label, description, parent and score. |
| `get_semantic_objects` | READ | `semantic_project`, `ids` | JSON of each id's definition, or null. |
| `list_saved_queries` | READ | `semantic_project` | CSV of the [saved queries][semantic-saved-queries-agent]: name, label, description, columns and sql. |
| `query_semantic_layer` | READ | `semantic_project`, `sql`, then `limit` (optional, 100) | CSV of the rows of one MetricFlow SQL statement. |
| `run_saved_query` | READ | `semantic_project`, `name`, then `limit` (optional, 100) | CSV of the rows of a saved query. |
| `get_compiled_sql` | READ | `semantic_project`, `sql` | The Trino SQL the statement compiles to, without running it. |
| `list_exports` | READ | `semantic_project` | CSV of the [exports][semantic-exports-list]: name, feature group, version, schedule (empty for an export run on demand only), lookback, enabled, last status, last run, last rows and last message. |
| `list_query_history` | READ | `semantic_project`, then `limit`, 20 by default, `status` and `user` (optional) | CSV of the [query history][semantic-query-history], newest first. A Data owner's server reads every member's records, and `user` picks one member's. |
| `get_semantic_project_tags` | READ | `semantic_project` | The semantic project's tags, name and value. |
| `validate_semantic_project` | READ | `semantic_project` | The status the definitions would compile to, `VALID` or `INVALID`, and their issues; no build is made. |
| `compile_semantic_project` | WRITE | `semantic_project` | The build id, its status and its issues. |
| `create_dashboard_from_metrics` | WRITE | `semantic_project`, `table`, `metrics`, then `group_by`, `time_column` and `title` (optional) | The id, title and URL of a Superset dashboard of the table's metrics, see [Dashboards in Superset][semantic-superset-create-agent]. |

A statement takes the forms of [MetricFlow SQL][semantic-query-sql]: `SELECT customer.country, AGG(revenue) FROM orders GROUP BY 1`.
An agent finds what to name with `get_semantic_catalog`, `search_semantic_layer` and `get_semantic_objects`, checks a statement with `get_compiled_sql`, and runs it with `query_semantic_layer`.
The CSV of `query_semantic_layer` and `run_saved_query` holds the first `limit` rows, which the gateway cuts the result at, and is capped in length, so a large result needs a `LIMIT` or a `WHERE` in the statement.
A `limit` below 1 is refused before the query runs.

`validate_semantic_project` checks the definitions as they are in HopsFS, as a compile would, and stores nothing: the build that answers queries stays the one it was.
`compile_semantic_project` makes them a build: files that have not changed return their existing build.
In `FOLLOW` mode the resulting `VALID` build answers queries at once, which undoes a promote of an older build; in `PINNED` mode only promoted builds are served, see [Serving modes][semantic-overview-serving-modes].

## In an agent deployment { #semantic-agent-tools-deployment }

An [agent deployment][how-to-run-an-agent-deployment] answers metric questions with `semantic_tools`, which returns the read-only tools in the tool type of the agent's framework:

```python
from hopsworks_agents.protocol import semantic_tools

agent = create_react_agent(llm, [*my_tools, *semantic_tools("langgraph", "shop")])
```

| Argument | Value |
| --- | --- |
| `framework` | `langgraph`, `llamaindex`, `openai_agents`, `claude_agents`, or `plain` for Python functions. `plain` is the default. |
| `semantic_project` | The semantic project the tools answer from. With it, the tools take no `semantic_project` argument, so the model neither sees nor chooses the name. Without it, every tool takes the name and `list_semantic_projects` is added. |
| `include` | The names of the tools to return; all of them by default. |

The tools are `list_metrics`, `get_semantic_catalog`, `search_semantic_layer`, `get_semantic_objects`, `list_saved_queries`, `query_semantic_layer`, `run_saved_query` and `get_compiled_sql`, with the arguments and the answers of the [table above][semantic-agent-tools-list].
The tools that compile definitions, read the query history, list exports or create dashboards are not among them.

A tool never raises into the agent's loop.
When the semantic layer is off, the semantic project has no valid build, the query is refused or the agent is not allowed, the tool's answer is a sentence saying so, which the model can act on.

After the rows of an answer, a blank line and then lines that start with `Note:` say what to know about them:

- The result filled the `limit`, so the query may have more rows than these.
- The result reached the [row cap][semantic-query-limits], so there may be more rows than these.
- An older build answered, because the newest definitions have not compiled.
- The answer was cut at 50,000 characters, so rows are missing.

A result that exactly fills the `limit` or the row cap gets the same note, so neither of the first two is proof that rows are missing.

An agent that parses an answer as CSV itself splits the notes off first:

```python
from hopsworks_agents.protocol.semantic import split_notes

rows, notes = split_notes(answer)
```

A row is never a blank line, so a value that itself starts with `Note:` stays a row.

### Who the agent queries as { #semantic-agent-tools-deployment-identity }

The agent queries as the member who last started or updated the deployment, on that member's Trino user, see [Who a query runs as][semantic-overview-identity].
Every person who talks to the agent gets answers computed with that member's access, whatever their own.
An update, a rollback or a Git sync by another member starts the new pods with that member's key, so from then on the agent queries as them.
Deploy and update an agent only as a member who may read only what every one of its callers may see, and bind it to a semantic project scoped to that.

The pods of an agent deployment get an API key of their own for this, with the `TRINO` scope.
The key of a model deployment or a Python endpoint does not have the scope, and a deployment's key is never given it:

- A deployment updated into an agent gets the agent's key for its new pods. The pods it replaces keep the key they had, also when the update is rejected.
- A deployment updated out of an agent gets a key without the scope for its new pods, and the agent's key is deleted once the rollout is complete: when its last pod is gone and no revision that can still start a pod uses it. Revisions kept only as history do not keep it.
- An agent that was running before the upgrade that added the tools gets its key the next time it is started or updated.

### In a trace { #semantic-agent-tools-deployment-trace }

With [tracing][how-to-run-an-agent-deployment] on, every query a tool runs is a span of its own, `semantic_layer.query`, under the span of the turn or of the tool call.
It tells you where a number in an answer came from:

| Attribute | Value |
| --- | --- |
| `hopsworks.semantic.project` | The semantic project. |
| `hopsworks.semantic.sql` | The SQL the query compiled to. |
| `hopsworks.semantic.build_id` | The build that answered. |
| `hopsworks.semantic.stale` | Whether an older build answered. |
| `hopsworks.semantic.truncated` | Whether the result reached the row cap, so there may be more rows. A result that exactly fills the cap is `true` as well, so `true` is not proof that rows are missing. |
| `hopsworks.semantic.cache` | The outcome of the [result cache][semantic-result-cache]. |

## Coding agents { #semantic-agent-tools-skill }

A coding agent that runs the `hops` CLI uses the `hops-semantic` skill: writing `knowledge:` YAML over feature groups, calculations, relationships, constellations and saved queries, compiling, testing metrics, and querying them with MetricFlow SQL through `hops semantic`.
The `hops-semantic-views` skill scopes a semantic project to one business domain and keeps it small enough for an agent to read whole.
`hops skills list` lists both, and the [project terminal][terminal] has Claude Code and Codex preinstalled with `hops` connected.

## Size a semantic project for agents { #semantic-agent-tools-size }

Keep each semantic project under 100k tokens, so that it does not swamp an agent's context window.
Count the definitions under its root path and the lists an agent reads before it queries: the catalog, the metrics and the saved queries.
YAML and CSV of snake_case names run at about 3 characters per token, so 100k tokens is about 300,000 characters.
The tools above cut each list at 50,000 characters and say so on a last line, so a list longer than that hides the fields past the cut; `search_semantic_layer` and `get_semantic_catalog` with a `table` read a part of a larger project.

```bash
hops semantic show shop                                    # the root path; a terminal mounts /Projects/<project>/<dir> at /hopsfs/<dir>
grep -rlE --include='*.yml' '^knowledge:' /hopsfs/Resources/semantic/shop | xargs -r cat | wc -c
for list in catalog metrics saved-queries; do hops semantic $list shop --json | wc -c; done
```

To stay under it, give each business domain its own semantic project with only the feature groups its questions need, leave out calculations nobody reads, and add saved queries and [pages][semantic-define-pages] for the most-asked questions.
Two semantic projects can model the same feature group, so splitting a large project by domain loses no data.
The [Hopsworks CLI][hopsworks-cli] guide covers installing the skills into a repository with `hops skills install`.
