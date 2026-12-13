---
description: The semantic layer tools of the Hopsworks MCP server and of agent deployments, and the hops-semantic skill for coding agents.
---

# Semantic Layer Agent Tools { #semantic-agent-tools }

The Hopsworks MCP server gives an agent tools to discover the metrics and saved queries of a project's semantic projects, query them, compile their definitions, and build Superset dashboards of them.
The discovery and query tools have the names of the semantic layer tools of the dbt MCP server.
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
| `list_metrics` | READ | `semantic_project`, `tag` (optional) | CSV of the metrics: name, type, label, description and tags. `tag` keeps the metrics that set that tag schema. |
| `list_saved_queries` | READ | `semantic_project` | CSV of the [saved queries][semantic-saved-queries-agent]: name, label, description, metrics and group-bys. |
| `list_exports` | READ | `semantic_project` | CSV of the [exports][semantic-exports-list]: name, saved query, feature group, version, schedule (empty for an export run on demand only), lookback, enabled, last status, last run, last rows and last message. |
| `list_query_history` | READ | `semantic_project`, then `limit`, 20 by default, `status` and `user` (optional) | CSV of the [query history][semantic-query-history], newest first: started at, user, surface, status, duration, rows, cache outcome, error, request and execution id. A Data Owner's server reads every member's records, and `user` picks one member's. |
| `get_dimensions` | READ | `semantic_project`, `metrics` | CSV of the dimensions the metrics can be grouped by: name, type, grains and entity path. |
| `get_entities` | READ | `semantic_project`, `metrics` (optional) | CSV of the entities. |
| `get_dimension_values` | READ | `semantic_project`, `dimension`, `metrics` and `limit` (optional) | CSV of the distinct values of a dimension. |
| `query_metrics` | READ | `semantic_project`, `metrics`, then `group_by`, `where`, `order_by` and `limit` (optional) | CSV of the rows, 100 rows unless `limit` says otherwise. |
| `query_saved_query` | READ | `semantic_project`, `name`, then `group_by`, `where` and `limit` (optional) | CSV of the rows of a saved query; `group_by` and `limit` replace its own, `where` adds to its filters. 100 rows unless `limit` says otherwise. |
| `get_metrics_compiled_sql` | READ | The arguments of `query_metrics` | The SQL the query compiles to. |
| `get_semantic_project_tags` | READ | `semantic_project` | The semantic project's tags, name and value. |
| `validate_semantic_project` | READ | `semantic_project` | The status the definitions would compile to, `VALID` or `INVALID`, and their issues; no build is made. |
| `compile_semantic_project` | WRITE | `semantic_project` | The build id, its status and its issues. |
| `create_dashboard_from_metrics` | WRITE | `semantic_project`, `metrics`, then `group_by` and `title` (optional) | The id, title and URL of a Superset dashboard of the metrics, see [Dashboards in Superset][semantic-superset-create-agent]. |

Group-bys and filters take the forms of [Query metrics][semantic-query-metrics]: `customer__country`, `metric_time__month` and `{{ Dimension('order__status') }} = 'completed'`.
The CSV of `query_metrics` and `query_saved_query` is capped in length, so a large result needs a `limit` or a filter.
A metric that needs `metric_time`, such as a cumulative metric with a window, needs it in `group_by`, see [Metric types][semantic-metric-types-requirements].

`validate_semantic_project` checks the definitions as they are in HopsFS, as a compile would, and stores nothing: the build that answers queries stays the one it was.
`compile_semantic_project` makes them a build: files that have not changed return their existing build.
In `FOLLOW` mode the resulting `VALID` build answers queries at once, which undoes a promote of an older build; in `PINNED` mode only promoted builds are served, see [Serving modes][semantic-overview-serving-modes].

## In an agent deployment { #semantic-agent-tools-deployment }

An [agent deployment][how-to-run-an-agent-deployment] answers metric questions with `semantic_tools`, which returns the read-only tools in the tool type of the agent's framework:

```python
from hopsworks_agents.protocol import semantic_tools

agent = create_react_agent(llm, [*my_tools, *semantic_tools("langgraph", "sales")])
```

| Argument | Value |
| --- | --- |
| `framework` | `langgraph`, `llamaindex`, `openai_agents`, `claude_agents`, or `plain` for Python functions. `plain` is the default. |
| `semantic_project` | The semantic project the tools answer from. With it, the tools take no `semantic_project` argument, so the model neither sees nor chooses the name. Without it, every tool takes the name and `list_semantic_projects` is added. |
| `include` | The names of the tools to return; all of them by default. |

The tools are `list_metrics`, `list_saved_queries`, `get_dimensions`, `get_entities`, `get_dimension_values`, `query_metrics`, `query_saved_query` and `get_metrics_compiled_sql`, with the arguments and the CSV answers of the [table above][semantic-agent-tools-list].
The tools that compile definitions, read the query history, list exports or create dashboards are not among them.

A tool never raises into the agent's loop.
When the semantic layer is off, the semantic project has no valid build, the query is refused or the agent is not allowed, the tool's answer is a sentence saying so, which the model can act on.

After the rows of an answer, a blank line and then lines that start with `Note:` say what to know about them:

- The result reached the [row cap][semantic-query-limits], so there may be more rows than these. A result that exactly fills the cap is reported the same way, so this is not proof that rows are missing.
- An older build answered, because the newest definitions have not compiled.
- The answer was cut at 50,000 characters, so rows are missing.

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
| `hopsworks.semantic.served_from` | The [export][semantic-exports-serving] the rows were read from, when they were not computed. |

## Coding agents { #semantic-agent-tools-skill }

A coding agent that runs the `hops` CLI uses the `hops-semantic` skill: authoring semantic YAML over feature groups, with every metric type, the time spine and saved queries, compiling, testing metrics, and querying them with `hops semantic`.
The `hops-semantic-views` skill scopes a semantic project to one business domain and keeps it small enough for an agent to read whole.
`hops skills list` lists both, and the [project terminal][terminal] has Claude Code and Codex preinstalled with `hops` connected.

## Size a semantic project for agents { #semantic-agent-tools-size }

Keep each semantic project under 100k tokens, so that it does not swamp an agent's context window.
Count the semantic YAML under its root path and the four lists an agent reads before it queries: metrics, dimensions, entities and saved queries.
YAML and CSV of snake_case names run at about 3 characters per token, so 100k tokens is about 300,000 characters.
The tools above cut each list at 50,000 characters and say so on a last line, so a list longer than that hides the metrics or dimensions past the cut.

```bash
hops semantic show sales                                   # the root path; a terminal mounts /Projects/<project>/<dir> at /hopsfs/<dir>
grep -rlE --include='*.yml' '^(semantic_models|metrics|saved_queries):' /hopsfs/Resources/semantic/sales | xargs -r cat | wc -c
for list in metrics dimensions entities saved-queries; do hops semantic $list sales --json | wc -c; done
```

To stay under it, give each business domain its own semantic project with only the feature groups its questions need, leave out dimensions nobody groups or filters by, and add saved queries for the most-asked questions.
Two semantic projects can model the same feature group, so splitting a large project by domain loses no data.
The [Hopsworks CLI][hopsworks-cli] guide covers installing the skills into a repository with `hops skills install`.
