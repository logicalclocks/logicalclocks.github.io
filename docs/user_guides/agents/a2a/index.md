---
description: "How an agent deployment speaks A2A, the Agent2Agent protocol, so other agents and A2A clients can discover it and delegate work to it: the Agent Card, messages and tasks, streaming, artifacts, questions for a person, where tasks are kept, who may see them, push notifications, the signed card, the agent's own hostname, the public card, gRPC, the agent directory, and calling one from Python."
---

# A2A on Hopsworks

## Introduction

The [chat contract][the-chat-contract] is how a person, through the chat panel or the Python client, talks to an agent.
A2A, the [Agent2Agent protocol](https://a2a-protocol.org), is how another agent talks to it.
An agent written in Google ADK, LangGraph, the Microsoft Agent Framework or anything with an A2A client resolves the agent's Agent Card, sends it a message, and receives a task that moves through a lifecycle, streams its progress, and carries named artifacts.

Every agent built on `AgentApp` speaks A2A 1.0 with nothing to add to the handler.
The same deployment answers the chat panel over the chat contract and other agents over A2A, on the same URL and with the same credential.
Only an agent on an image with this SDK serves a card; an agent on an older image answers the chat contract only, and its deployment page shows no A2A section.

## What is served

| Route | Purpose |
| --- | --- |
| `GET /.well-known/agent-card.json` | The Agent Card: name, skills, media types, security schemes and the interface URLs |
| `POST /a2a` | The JSON-RPC binding: `SendMessage`, `SendStreamingMessage`, `GetTask`, `ListTasks`, `CancelTask`, `SubscribeToTask` |
| `/a2a/rest/...` | The HTTP+JSON binding of the same operations, for example `POST /a2a/rest/message:send` and `GET /a2a/rest/tasks/{id}` |
| `GET /a2a/artifacts/{task}/{digest}` | A [large part][a2a-large-artifacts] of a task, for whoever may read the task |
| gRPC, `<host>:443` | The [gRPC binding][a2a-grpc] of the same operations, on the agent's [hostname][a2a-agent-hostnames] |
| `POST /a2a/notifications` | Where an agent this one [called][a2a-calling-another-agent] posts that a task changed |

The routes sit under the deployment's URL, behind the same gateway as the chat routes, so an A2A client authenticates exactly as the chat panel does: `Authorization: ApiKey <serving api key>` or a bearer session token.
The card says so in its security schemes.

A client of your own must send the header `A2A-Version: 1.0` on every request, as the official clients do.
A request without it is taken for the 0.3 protocol and refused.

## The Agent Card

The card is built from the fields you already give `AgentApp`.
Its skills are the ones you declare, or one `chat` skill derived from the name, the description and the suggested prompts.
Its media types come from the modalities, listed one by one because the agent's own input validator checks each inbound part's type by exact membership against the card.

```python
from hopsworks_agents.protocol import AgentApp, AgentSkill


agent_app = AgentApp(
    name="Churn analyst",
    description="Answers questions about customer churn from the feature store",
    suggested_prompts=["Which segments churned most last quarter?"],
    skills=[
        AgentSkill(
            id="churn-report",
            name="Churn report",
            description="Monthly churn by segment as text and a CSV",
            tags=["churn", "analytics"],
            output_modes=["text/plain", "text/csv"],
        )
    ],
)
```

`input_media_types=` and `output_media_types=` replace the derived lists when an agent takes more or less than its modalities say.
`a2a=False` removes the card and the routes.

The interface URLs in the card are the deployment's public URL, which Hopsworks sets on the pod: the agent's [hostname][a2a-agent-hostnames] when it has one, the path form otherwise.
An agent run locally derives them from each request instead.
The card also carries the 0.3 `url`, `preferredTransport` and `protocolVersion` fields, so a client of the previous protocol version can discover the agent.

## A message becomes a turn, a turn becomes a task

An A2A message reaches your handler as the same `ChatRequest` a chat turn does.

- `contextId` is the conversation: memory, the subject index and the trace all key on it.
- `text` parts are the text; `raw` parts become image, audio or file content by media type; `data` parts land in `request.context`; `url` parts reach the handler as `request.urls`, untouched, unless the author set `AgentApp(fetch_urls=[...])` for their host.
- `metadata.hopsworks` on the message carries `subject`, `context` and `metadata`, the same three things the chat contract carries.

The turn's answer is a task.
The reply text is always the artifact named `response`, streamed chunk by chunk when the agent has a stream handler, and the task's final status message carries the answer with `metadata.hopsworks` holding the trace id, the citations, the usage and the subject.
A step reported with `ctx.emit_event` goes out as a working status with the step under `metadata.hopsworks.step`.
A refusal raised as `AgentError` fails the task with the agent's code under `metadata.hopsworks.status`; content the agent does not take is refused before any task exists.

### Artifacts

Named outputs beyond the reply are artifacts, returned whole or streamed while the handler works.

```python
from hopsworks_agents.protocol import AgentResponse, Artifact, TextContent


@agent_app.chat
async def chat(request, ctx):
    await ctx.emit_artifact("log", TextContent(text="fetching segments..."))
    summary, csv_b64 = await churn_report(request.text)
    return AgentResponse.text(
        summary,
        artifacts=[Artifact(name="churn.csv", media_type="text/csv", data=csv_b64)],
    )
```

The first chunk of an artifact creates it; a later chunk appends to it only when sent with `append=True`, otherwise it replaces it, and `last=True` closes the artifact.
Artifacts whose media type the caller did not accept are left out, and their names are listed under `metadata.hopsworks.dropped_artifacts` on the final status.

#### Large artifacts { #a2a-large-artifacts }

A stored task keeps small parts inline and large ones beside the database.
A `raw` part larger than 256 KiB is written to the deployment's artifact storage when its task is saved.
The stored task then carries a `url` part in its place, pointing at `/a2a/artifacts/...` under the deployment's URL, with the size and the SHA-256 digest of the bytes under `metadata.hopsworks`.
The 2 MiB cap applies to everything a task holds, as stored: its artifacts, its history, its status and its metadata.
When a task is larger, its largest remaining parts are stored the same way, large text and `data` parts included.
When it still does not fit, its oldest history messages are dropped first, then the content of its largest parts is omitted and replaced by a line that gives the size, and then any metadata other than `metadata.hopsworks`.
The task's `metadata.hopsworks` then says `truncated: true`, with the counts in `dropped_history_messages` and `omitted_parts`.
A task that still does not fit is stored without its artifacts and history, with a status message that says so.
An administrator can change both limits, see [cluster settings][a2a-cluster-settings].

A streaming caller receives the bytes inline in the events.
A caller that reads the task afterwards receives the URL, and fetches it with the credential it reads the task with:

```python
from a2a.types import GetTaskRequest


async def download(client, http, task_id):
    task = await client.get_task(GetTaskRequest(id=task_id))
    files = {}
    for artifact in task.artifacts:
        for part in artifact.parts:
            if part.WhichOneof("content") == "url":
                response = await http.get(part.url)
                response.raise_for_status()
                files[artifact.name] = response.content
    return files
```

Here `client` and `http` are the A2A client and the `httpx` client of the [Python example](#calling-an-agent-over-a2a-from-python) below.

### Questions for a person { #a2a-questions-for-a-person }

`ctx.interrupt` pauses the task as `INPUT_REQUIRED`, or as `AUTH_REQUIRED` when every open question was asked with `reason="auth_required"`.
The questions ride in a `data` part of the status message, and the answer comes back as a message on the same task: a `data` part naming the question, `{"<interrupt id>": <payload>}`, or plain text when one question is open.
An answer that names a question the task did not ask, or leaves one open, is refused as an invalid-params error and the task stays paused.
A question that expired, or whose record is gone, fails the task, with `interrupt_expired` or `nothing_to_resume` under `metadata.hopsworks.status`.
A record is gone when the conversation was erased, or when the agent keeps its memory or its tasks in the process and the pod restarted.
An agent with [memory turned on from the deployment][agent-memory] keeps its open questions in the project's database, so a paused task is answered on any replica, and after a restart.
A task that is running the action a person approved cannot be cancelled: `CancelTask` is refused and the task finishes.

Do not put a credential in a message: every message is kept in the task's history.
An `auth_required` question describes what is needed in its `metadata`, and the answer is a reference the handler resolves itself, such as the name of a project secret.

### Several tasks on one context

A client may open a second task on a context while the first runs.
Each turn reads the conversation as it was when the turn first read it, and the store keeps every turn's rows together, in the order the turns started.
An agent that wants one task at a time per context sets `AgentApp(a2a=A2AConfig(serialize_context=True))`, with `from hopsworks_agents.protocol.a2a import A2AConfig`, and the next task waits as `SUBMITTED` until the running one ends or pauses.
`serialize_context` orders the tasks of one replica: two replicas may still each run a task on the same context.

## Where tasks are kept { #a2a-task-store }

On a deployment, tasks are kept in the project's online database, in tables Hopsworks creates when the deployment is created or started.
The tables are readable by the deployment's own database user and by the project's Data Owners.
Any replica reads, lists, cancels, answers or follows (`SubscribeToTask`) a task, whichever replica ran it, and a task outlives the pod that ran it.
A deployment with several instances needs no setting for this.
Finished tasks are deleted after a retention period, 30 days by default, see [cluster settings][a2a-cluster-settings].
The large parts a task kept beside the database, under `Resources/agents/a2a/` in the project, are deleted with it.

An agent can choose to keep its tasks in the process instead:

```python
from hopsworks_agents.protocol import AgentApp
from hopsworks_agents.protocol.a2a import A2AConfig


agent_app = AgentApp(name="Churn analyst", a2a=A2AConfig(task_store="memory"))
```

Tasks are then per replica and gone with the pod, so `GetTask`, `ListTasks`, `CancelTask`, `SubscribeToTask` and an answer to a question must reach the replica that ran the task.
Run such an agent with one instance.
`A2AConfig(max_tasks=..., max_task_bytes=...)` is the budget of the in-memory store: finished and paused tasks count, and the oldest are dropped first.

The in-memory store is only used when the author chose it.
A deployment that cannot reach a database, and whose author did not choose memory, serves no card and no A2A routes.
Its manifest then says `a2a: {enabled: false, reason: "no_database"}`, or `no_database_driver` when the image lacks the `agents-memory` extra of the `hopsworks` package.
A project without an online feature store has no such database.

A local run keeps tasks in the process.
Set `HOPSWORKS_AGENT_A2A_DATABASE_URL` to an async SQLAlchemy URL, for example `sqlite+aiosqlite:///tasks.db`, to run locally with the database store.

The manifest says which store is in use, as `task_store: "database"` or `task_store: "memory"` under `capabilities.custom.hopsworks.a2a`.

## Who may see a task { #a2a-who-may-see-a-task }

By default every holder of the deployment's credential sees every task of the deployment, the same way the conversation routes work, see [Agent Memory][agent-memory].

An agent built with `memory_routes=False` is **private**:

```python
from hopsworks_agents.protocol import AgentApp


agent_app = AgentApp(name="Support agent", memory_routes=False)
```

In a private agent a task, a conversation, its memory, its open questions and its push notification configs belong to the caller.
The caller is the principal the gateway verified from the request's credential and passed to the agent in the `x-hopsworks-principal` header.
This holds over A2A and over the chat routes alike.
Private mode separates the callers of the agent's API; the tasks stay in the project's online database, as [above][a2a-task-store].

- Another caller's task is answered as `TaskNotFoundError`, for `GetTask` and `CancelTask`, and `ListTasks` lists only the caller's own.
- A new task by another caller on the same `contextId` starts an empty conversation.
- The handler and the wire still see the plain ids; the caller is added where tasks and memory are stored.

Behind the gateway a private agent refuses a request that names no caller, with HTTP `401` and the code `principal_required`.
A local run has no gateway and treats every caller as `anonymous`.

The principal is the credential's owner, so callers that share one credential are one caller.
An application that calls the agent with one key on behalf of many people keeps those people apart itself.

The manifest says `private: true` for such an agent.

## A task whose replica is lost { #a2a-lost-tasks }

A running task holds a lease in the database, which its replica renews with a heartbeat every 10 seconds.
The heartbeat also carries a cancel to the replica that runs the task: `CancelTask` may reach any replica, and the handler stops within one interval, with `ctx.cancelled` set.

When a replica stops renewing a lease for 30 seconds, a surviving replica takes the lease, or Hopsworks does when no replica is left.
The task then ends as `FAILED`, with this under `metadata.hopsworks` on its final status:

```json
{"status": "executor_lost", "outcome": "unknown", "retryable": true}
```

`outcome: unknown` means that nothing is known about how far the handler got.
The caller decides whether to send the message again.

A deployment that is stopped, restarted or scaled down ends its tasks in order instead.
The replica takes no new work and gives every accepted task a drain window, 10 minutes by default, to finish.
A task still running at the end of the window ends as `FAILED` with `status: "executor_shutdown"` and `retryable: true`.

A task sent with `returnImmediately` keeps running after the caller disconnected, so nothing but its replica holds it.
Keep at least one instance running for an agent with long detached tasks, rather than letting the deployment scale to zero while they run.

An agent whose handler is safe to run twice can have a lost task run again instead of failed:

```python
from hopsworks_agents.protocol import AgentApp
from hopsworks_agents.protocol.a2a import A2AConfig


agent_app = AgentApp(
    name="Churn analyst",
    a2a=A2AConfig(idempotent=True, retry_lost_tasks=1),
)
```

A surviving replica then runs the task again from the start, up to `retry_lost_tasks` times, with `attempt` counted in the task's metadata.
The task stays `WORKING` until it ends or the retries run out.
Hopsworks applies the same limit when it finds the lost task first: it hands the task back to the deployment's replicas, and fails it as `executor_lost` only when no replica takes it within 90 seconds.
`retry_lost_tasks` needs `idempotent=True`, and such an agent needs at least one replica left to run the task again.

## Push notifications

A caller that does not want to hold a stream open or poll registers a webhook, and the task's events are posted to it.
The webhook is registered with the message, as `configuration.taskPushNotificationConfig`, or later with the protocol's push notification config operations.

```python
import uuid

from a2a.types import (
    Message,
    Part,
    Role,
    SendMessageConfiguration,
    SendMessageRequest,
    TaskPushNotificationConfig,
)

request = SendMessageRequest(
    message=Message(
        message_id=str(uuid.uuid4()),
        role=Role.ROLE_USER,
        parts=[Part(text="Build the quarterly churn report")],
    ),
    configuration=SendMessageConfiguration(
        return_immediately=True,
        task_push_notification_config=TaskPushNotificationConfig(
            url="https://hooks.example.com/a2a/notifications",
            token=notification_token,
            authentication={"scheme": "Bearer", "credentials": receiver_token},
        ),
    ),
)
```

Each notification is an HTTP `POST` of one event of the task, as JSON, for example `{"statusUpdate": {"taskId": "...", "contextId": "...", "status": {...}}}`.

| Header | Value |
| --- | --- |
| `X-A2A-Notification-Token` | The `token` of the config, when one was given |
| `Authorization` | `<scheme> <credentials>` from the config's `authentication`, when one was given |

The push config is stored encrypted, with a key per deployment.
A deployment serves push notifications only when Hopsworks gave it its encryption key.
Otherwise its card says `pushNotifications: false` and its manifest says `push_notifications: false`.

### Where a webhook may be { #a2a-webhook-hosts }

The URL is checked when the webhook is registered and again when a notification is sent.
A URL that is not allowed is refused at registration as an invalid-params error (`-32602`).

- The URL must be HTTPS.
- A host with a public address is allowed.
- A host with a private address is allowed only when an administrator listed the host or its network.
  Another agent's hostname is allowed at the private address the wildcard record of the agent domain points at, which is the gateway; a name in that domain with a record of its own elsewhere is refused.
- Loopback, link-local, multicast and cloud metadata addresses are never allowed.
- When an administrator set a list of allowed hosts, only those hosts are allowed.

Both lists are [cluster settings][a2a-cluster-settings].
The cluster's own inference gateway is always listed, so one agent deployment can notify another when the gateway is served over HTTPS.
For that, give the push config a callback key of the receiving deployment as its credential, `{"scheme": "ApiKey", "credentials": "<callback key>"}`.
A callback key is issued by `POST /hopsworks-api/api/project/{projectId}/serving/{servingId}/agents/callback-key`, which answers `{"key": "...", "expiresAt": "..."}`.
The key opens only `POST /a2a/notifications` of that deployment, and expires after the task retention period.
It works on both inference gateways, Istio and [Envoy Gateway][envoy-gateway], and on the deployment's [hostname][a2a-agent-hostnames] as `POST https://<host>/a2a/notifications`, that exact path and nothing below it.
Redirects are not followed.

### Delivery

Delivery is queued, so a slow receiver does not hold the task's own stream.
A notification times out after 10 seconds.
It is tried again three times, after 1, 4 and 16 seconds, on a connection error or a `5xx` answer.
It is not tried again on a redirect or a `4xx` answer.

Events before the last one are best effort, and may be dropped when the receiver is slower than the task.
The terminal event is owed until it was delivered: when the replica could not deliver it, Hopsworks does.
A receiver may therefore see the same event twice.
Write the receiver to tolerate duplicates, and to read the task with `GetTask` for its current state rather than rebuild it from notifications.

## The extended card, and the signature { #a2a-extended-card }

`GetExtendedAgentCard` returns the card with what the agent's manifest knows, for a caller that authenticated.
The memory tiers, the conversation and feedback endpoints, tool events and the graph are under the `agent` parameter of the [Hopsworks extension](#the-hopsworks-extension).
The public card sets `capabilities.extendedAgentCard`, and does not carry the `agent` parameter.

On a deployment the card served at the deployment's public URL carries a signature.
Hopsworks signs the card when the deployment starts, with a key the cluster holds, and only signs a card whose interface URLs are the deployment's own.
The cluster publishes the matching public keys as a JSON Web Key Set at `https://<hopsworks>/hopsworks-api/api/agents/jwks.json`, which needs no credential.
The signature is ES256, and the previous key stays listed after a rotation.
The signature's protected header names the project, the deployment and the serving id the card was signed for, as `hw_project`, `hw_deployment` and `hw_serving_id`.
The manifest says whether the card is signed, as `signed: true` or `signed: false`; a card built for a local run is not signed.

A client verifies the card with the official SDK and [PyJWT](https://pyjwt.readthedocs.io), reading the keys from the address of the cluster it trusts:

```python
import httpx
from a2a.client import A2ACardResolver
from a2a.utils.signing import create_signature_verifier
from jwt import PyJWKClient

base = "https://<inference-lb>/v1/<project-namespace>/<deployment>"
headers = {"Authorization": f"ApiKey {serving_key}"}
keys = PyJWKClient("https://<hopsworks>/hopsworks-api/api/agents/jwks.json")


def key_for(kid, jku):
    return keys.get_signing_key(kid)


verify = create_signature_verifier(key_for, ["ES256"])


async def verified_card():
    async with httpx.AsyncClient(headers=headers) as http:
        resolver = A2ACardResolver(http, base)
        return await resolver.get_agent_card(signature_verifier=verify)
```

`get_agent_card` raises when the card carries no signature that verifies against the cluster's keys.

## The agent's hostname { #a2a-agent-hostnames }

A2A discovery expects an agent at the root of a host: a client given `https://advisor.example.com` reads the card at `https://advisor.example.com/.well-known/agent-card.json`.
When an administrator configures a domain for agents, every agent deployment gets a hostname of its own under it, and serves A2A at the root of that hostname.

| What | Where |
| --- | --- |
| The Agent Card | `https://<host>/.well-known/agent-card.json` |
| JSON-RPC | `https://<host>/a2a` |
| HTTP+JSON | `https://<host>/a2a/rest/...` |
| gRPC | `<host>:443` |
| A callback key's notifications | `POST https://<host>/a2a/notifications` |

The hostname is `<label>.<domain>`, where the label comes from a template the administrator sets, `{deployment}-{servingId}` by default.
For deployment `churn_analyst` with serving id 42 under `agents.example.com`, that is `churn-analyst-42.agents.example.com`.
The label is lower-cased, every character other than a letter, a digit or `-` becomes `-`, and a label longer than 63 characters is shortened before the serving id, which it keeps.
A deployment deleted and created again under the same name gets a new serving id, and so a new hostname: a client holding the old hostname does not reach the new deployment.

The hostname takes the same credential as every other route, `Authorization: ApiKey <serving api key>` or a bearer session token, and is checked by the gateway the same way.
The path form, `https://<inference-lb>/v1/<project-namespace>/<deployment>/...`, keeps working next to it.
The card names the hostname's URLs, and its [signature][a2a-extended-card] covers them.
Without a certificate configured, the hostnames are served over HTTP on port 80, and the URLs start with `http://`.

A deployment that scales to zero when idle is woken by an HTTP request to its hostname on a cluster whose inference gateway is [Envoy Gateway][envoy-gateway].
On a cluster still on Istio, a request to the hostname goes straight to the agent and does not wake it, and neither does a [gRPC][a2a-grpc] call on either gateway.
Keep at least one instance running for an agent that is called on its hostname or over gRPC: set `min_instances` to 1 or more in its scaling configuration.

The deployment page shows the hostname and the gRPC endpoint in its *A2A* section.
The manifest says the same under `capabilities.custom.hopsworks.a2a`: `hostname`, `grpc` and `public_card`.
A deployment without a hostname keeps the path form, and the manifest says why under `hostname_off`.

| `hostname_off` | Why |
| --- | --- |
| `no_domain` | The administrator configured no domain for agents |
| `knative_mode` | The deployment runs in Knative mode on a cluster whose inference gateway is [Envoy Gateway][envoy-gateway], where Knative-mode deployments stay on Istio; on Istio a Knative-mode deployment has a hostname, without gRPC |
| `not_set` | The agent runs locally, or on a Hopsworks version without agent hostnames |

The administrator's side is in [cluster settings][a2a-helm-values].

## The public Agent Card { #a2a-public-card }

By default the card needs a credential, like every other route.
A deployment can make its card public, so that other agents and A2A clients can discover it without one:

```python
import hopsworks


project = hopsworks.login()
agents = project.get_agent_serving()

agent = agents.deploy_agent(
    "churn_analyst.py",
    name="churn_analyst",
    environment="churn_analyst",
    public_card=True,
)
```

In the deployment form the same switch is *Public Agent Card*, and in the terminal `hops agent create ... --public-card`.
A redeploy that leaves `public_card` out keeps the deployment's setting, and a running deployment applies a change when it restarts.

Two conditions make the card public:

- The administrator allows public cards, see [cluster settings][a2a-helm-values].
  When the cluster does not allow them, `public_card=True` is refused with HTTP `400` and error code `240100`, and the switch in the form is disabled with a hint.
- The deployment has a [hostname][a2a-agent-hostnames]: the public card is served only there.

An anonymous caller then gets exactly one thing, `GET https://<host>/.well-known/agent-card.json`, which answers with the public card, the same card an authenticated caller reads, with its signature.
The [extended card][a2a-extended-card], the tasks, the chat routes and the path form still need a credential.
A [private agent][a2a-who-may-see-a-task] stays private: its card is public, and every other request still needs a caller.
Do not put anything in the card's name, description or skills that you would not publish.

## gRPC { #a2a-grpc }

A deployment with a hostname also serves the A2A gRPC binding at `<host>:443`, with TLS, or `<host>:80` in plain text without a certificate configured.
The card lists it as a `GRPC` interface after the HTTP ones, so a client that prefers gRPC picks it from the card.

Two gRPC services are served:

- `lf.a2a.v1.A2AService`, A2A 1.0.
- `a2a.v1.A2AService`, A2A 0.3, for clients of the previous protocol version.

The same handler answers both, and the HTTP bindings, so a task sent over gRPC is read, followed and cancelled over JSON-RPC and the other way round.
The credential travels as gRPC metadata, `authorization: ApiKey <serving api key>`.
A call without one is refused by the gateway, and a [private agent][a2a-who-may-see-a-task] reads its caller from the gateway as it does over HTTP.

gRPC is served only for deployments in Standard mode: a Knative-mode deployment gets no gRPC binding, and its manifest says `grpc: false`.
The administrator can turn gRPC off for the cluster, see [cluster settings][a2a-helm-values].
The agent image includes `grpcio`; an agent whose environment lacks it serves the HTTP bindings only, and its card names no gRPC interface.

With the official Python SDK, installed with `pip install "a2a-sdk[grpc]"`:

```python
import uuid

import grpc
import httpx
from a2a.client import A2ACardResolver, ClientCallContext, ClientConfig, ClientFactory
from a2a.types import Message, Part, Role, SendMessageRequest
from a2a.utils.constants import TransportProtocol

base = "https://<host>"
metadata = {"authorization": f"ApiKey {serving_key}"}


def secure_channel(url):
    return grpc.aio.secure_channel(url, grpc.ssl_channel_credentials())


async def ask_over_grpc():
    async with httpx.AsyncClient(headers=metadata) as http:
        card = await A2ACardResolver(http, base).get_agent_card()
    config = ClientConfig(
        grpc_channel_factory=secure_channel,
        supported_protocol_bindings=[TransportProtocol.GRPC],
        streaming=False,
    )
    client = ClientFactory(config).create(card)
    context = ClientCallContext(service_parameters=metadata)
    request = SendMessageRequest(
        message=Message(
            message_id=str(uuid.uuid4()),
            role=Role.ROLE_USER,
            parts=[Part(text="Which segments churned most last quarter?")],
        )
    )
    async for event in client.send_message(request, context=context):
        print(event.task.status.state)
    await client.close()
```

`service_parameters` go out as gRPC metadata on every call of the client.
`grpc.ssl_channel_credentials()` trusts the system's certificate authorities; pass `root_certificates=` when the agent domain's certificate is issued by your own.

## The agent directory { #a2a-agent-directory }

Every project lists its agents and their cards, for a person in the UI and for an agent that looks for another one.
In the UI it is under the project's settings, *Agents*: each agent deployment with its status, its URL or hostname, and a summary of its card, which is its description, its skills, its bindings and whether it is signed.

The same list is served by `GET /hopsworks-api/api/project/{projectId}/agents/cards`, to the project's Data Owners and Data Scientists, with a bearer session token or an API key with the `SERVING` scope:

```json
{
  "items": [
    {
      "servingId": 42,
      "name": "churn_analyst",
      "status": "Running",
      "url": "https://churn-analyst-42.agents.example.com",
      "hostname": "churn-analyst-42.agents.example.com",
      "publicCard": true,
      "card": {"name": "Churn analyst", "supportedInterfaces": ["..."]},
      "error": null
    }
  ]
}
```

- `url` is where other agents reach the deployment: its hostname, or the path form when it has none, in which case `hostname` is `null`.
- `card` is the public card the running agent serves, which Hopsworks reads from the agent inside the cluster and keeps for 60 seconds.
- `card` is `null` for an agent that is not running or did not answer in time, and `error` then says why in a few words, for example `not running`.

The directory lists the project's agents to its members whether or not their cards are public.

## Cluster settings { #a2a-cluster-settings }

An administrator sets these variables on the [Cluster Configuration][cluster-configuration] page.
A deployment reads them when it starts, so restart a running deployment to apply a change.
Hopsworks reads the reaper interval when it starts.

| Variable | Default | Meaning |
| --- | --- | --- |
| `agent_deployment_push_internal_allow` | empty | Comma-separated host names and networks (CIDR) with private addresses that agents may post notifications to, and fetch `url` parts from. The inference gateway's addresses are always included. |
| `agent_deployment_push_allowed_hosts` | empty | Comma-separated host names. When set, a webhook is accepted only on one of these hosts. Empty means any host the rules above allow. |
| `agent_deployment_artifact_inline_bytes` | `262144` | The size in bytes above which a `raw` part of a task is stored beside the database and served by URL. |
| `agent_deployment_task_max_bytes` | `2097152` | The most a stored task holds inline, in bytes, all parts together. |
| `agent_deployment_task_retention_days` | `30` | How many days a finished task is kept, with its events and its push notification configs. |
| `agent_deployment_task_reaper_interval_ms` | `15000` | How often, in milliseconds, Hopsworks ends the tasks whose lease nobody renews and delivers the terminal notifications a replica could not. |

### Agent hostnames, public cards and gRPC { #a2a-helm-values }

The [agent hostnames][a2a-agent-hostnames], the [public card][a2a-public-card] and [gRPC][a2a-grpc] are configured in the Helm values of the Hopsworks chart, which set the matching variables on every upgrade.

```yaml
global:
  _hopsworks:
    agents:
      hostnames:
        domain: agents.example.com
        template: "{deployment}-{servingId}"
        tls:
          secretName: agents-wildcard-tls
          issuerRef:
            name: letsencrypt-dns
            kind: ClusterIssuer
hopsworks:
  agents:
    publicCards:
      allowed: true
    grpc:
      enabled: true
```

| Value | Variable | Default | Meaning |
| --- | --- | --- | --- |
| `global._hopsworks.agents.hostnames.domain` | `agent_hostname_domain` | empty | The parent domain of the agent hostnames, without a scheme or a wildcard. Empty turns agent hostnames off. |
| `global._hopsworks.agents.hostnames.template` | `agent_hostname_template` | `{deployment}-{servingId}` | The hostname's label, with the placeholders `{deployment}`, `{servingId}`, `{namespace}` and `{project}`. |
| `global._hopsworks.agents.hostnames.tls.secretName` | `agent_hostname_scheme` | empty | A Secret in the Hopsworks namespace with a certificate for `*.<domain>`. Set, the hostnames are served over HTTPS on port 443; empty, over HTTP on port 80. |
| `global._hopsworks.agents.hostnames.tls.issuerRef` | | empty | A cert-manager issuer, `{name, kind}`. Set, the chart requests the wildcard certificate from it and stores it in `secretName`, which must then be set too. |
| `hopsworks.agents.publicCards.allowed` | `agent_public_cards_allowed` | `false` | Whether a deployment may make its card public. |
| `hopsworks.agents.grpc.enabled` | `agent_grpc_enabled` | `true` | Whether Standard-mode agent deployments with a hostname serve gRPC. |

A deployment's hostname, routes, environment and ports are set when it starts or is updated, so restart running agent deployments after a change of these values or of the Envoy Gateway switch.
Until then a running deployment keeps what it started with.
Keep `{servingId}` in the template: without it, a deployment deleted and created again under the same name gets the hostname of the old one.

The cluster needs two things the chart does not create:

- **A wildcard DNS record**, `*.<domain>`, pointing at the external address of the gateway that serves inference.
  Use a domain kept for the agents, with no other records in it.
  With [Envoy Gateway][envoy-gateway] on, that is the Envoy Gateway's own Service, which you expose with `kserve.envoyGateway.service.type` set to `LoadBalancer` or `NodePort`, see *Expose the Gateway directly* under [Cluster requirements][envoy-gateway-requirements].
  Through Istio's forward to Envoy Gateway, the hostnames are reachable over HTTP only, unless Istio's own certificate covers `*.<domain>`.
  With Envoy Gateway off, the record points at the Istio ingress gateway.
- **A certificate for `*.<domain>`**, in the Secret `tls.secretName`.
  A wildcard certificate needs a DNS-01 solver or a CA issuer in cert-manager, because the HTTP-01 challenge cannot issue one.

With Envoy Gateway on, the chart adds a listener for `*.<domain>` to the Gateway, `agents-https` on port 443, or `agents-http` on port 80 without a certificate.
With it off, the same server is added to the Istio ingress gateway; Hopsworks 5.4 removes Istio, so plan the DNS record for Envoy Gateway.

## Calling an agent over A2A from Python

Any A2A client works.
With the official Python SDK, against the same URL and credential the chat panel uses:

```python
import uuid

import httpx
from a2a.client import A2ACardResolver, ClientConfig, ClientFactory
from a2a.types import Message, Part, Role, SendMessageRequest

base = "https://<inference-lb>/v1/<project-namespace>/<deployment>"
headers = {"Authorization": f"ApiKey {serving_key}"}


async def ask():
    async with httpx.AsyncClient(headers=headers) as http:
        card = await A2ACardResolver(http, base).get_agent_card()
        config = ClientConfig(httpx_client=http, streaming=False)
        client = ClientFactory(config).create(card)
        request = SendMessageRequest(
            message=Message(
                message_id=str(uuid.uuid4()),
                role=Role.ROLE_USER,
                parts=[Part(text="Which segments churned most last quarter?")],
            )
        )
        async for event in client.send_message(request):
            print(event.task.status.state)
```

The base URL is the one the deployment page shows under *A2A*, `https://<host>` for a deployment with a [hostname][a2a-agent-hostnames], and the key is an [API key][how-to-create-an-api-key] with the `SERVING` scope.
For the gRPC binding, see [gRPC][a2a-grpc].

## Calling another agent from an agent { #a2a-calling-another-agent }

An agent uses another agent the way it uses any tool: it names it, asks it something, and gets the answer.
`remote_agent` takes the name of an agent deployment in the same project, or the URL of any A2A agent.

```python
from hopsworks_agents.protocol import AgentApp, remote_agent


agent_app = AgentApp(name="concierge")
pricing = remote_agent("pricing-assistant")


@agent_app.chat
async def chat(request, ctx):
    quote = await pricing.ask(f"Price this order: {request.text}")
    return f"Here is the quote: {quote}"
```

A name is looked up in the project's [agent directory][a2a-agent-directory], and the agent is called through the gateway with the calling deployment's own key, so a name works only inside an agent deployment.
A URL, for an agent in another project, another cluster or another product, is called with the headers you give and nothing else:

```python
partner = remote_agent(
    "https://agents.partner.example.com/quotes",
    headers={"Authorization": f"Bearer {partner_token}"},
)
```

The deployment's key is never sent to a URL you wrote.
The headers go to the address you named and nowhere else: not to another address the agent's card names, and not to the issuer whose keys its card is signed with.
For an agent that serves its card at one host and its API at another, list the other host in `credential_hosts=["api.partner.example.com"]`.
Nothing is contacted until the first call, so `remote_agent(...)` can sit at the top of the file.

| Call | What it does |
| --- | --- |
| `await agent.ask(text)` | Asks, waits for the remote task to complete, and returns the text of its reply |
| `await agent.ask_task(text)` | The same, returning the completed A2A task with its artifacts |
| `agent.as_tool(framework)` | `ask` as a tool a model can call |
| `agent.stream(text)` | The remote task's events as they come: `task`, `status`, `delta`, `artifact`, `message` |
| `await agent.send(message)` | One `SendMessage`, answered as the protocol answers it; nothing is recorded or waited for |
| `get_task`, `list_tasks`, `cancel`, `subscribe` | The rest of the A2A client operations |
| `await agent.card()`, `extended_card()`, `signature()` | The remote Agent Card, and whether its [signature][a2a-extended-card] verifies |

The extended card is read when you ask for it.
Calls are made on the interfaces of the public card, which is the one whose signature is checked; the extended card does not replace it.

### As a tool for the model

```python
tools = [
    pricing.as_tool(
        "langgraph",
        description="Quote a price for an order. Give the items and quantities.",
    ),
    *agent_app.memory_tools("langgraph"),
]
```

`as_tool` takes `langgraph`, `llamaindex`, `openai_agents`, `claude_agents`, or `plain` for a bare coroutine function.
The tool takes the request in words and returns the remote agent's answer.
Write the `description` yourself: it is what the model decides by, and the default only names the agent.
When the remote agent fails, the tool returns a sentence saying so, for the model to act on, instead of raising.

The tool is `ask` made for a model, and differs from it in two ways.

A model words and orders its calls anew each time the turn runs, so a call cannot always be told from its words or its place:

- A call that repeats an earlier request word for word follows that request's [recorded task](#a-turn-that-runs-again-asks-once), in whatever order the model makes its calls.
- Any other call, while requests of an earlier run are still open, could be one of them reworded or a new one, and the tool does not guess, even when there is only one to choose from.
  It sends nothing and tells the model what was asked before, each request under a short name (`r1`, `r2`).
  The model calls again with the tool's second argument, `earlier`, set to the name of the request it repeats, or to `new` for a different one.

The tool never hands a request the answer to another on its own judgment.
The cost is one more tool call whenever the model rewords a request on a run that resumes the turn.

Most frameworks turn an exception raised in a tool into a message for the model, so the tool does not raise when the remote agent [asks a question](#the-remote-agents-questions): it tells the model the person is being asked, and the turn pauses with that question once the handler returns.

### A turn that runs again asks once

A handler can run more than once for one turn.
[`ctx.interrupt`][a2a-questions-for-a-person] replays it from the start when the person answers, and a [lost task][a2a-lost-tasks] of an agent declared idempotent is run again.
Each run would open another task on the remote agent, and a remote agent that books, pays or writes would do so again.

So `ask`, `ask_task` and the tool record each call under the turn, before the message is sent, and add the remote task's id as soon as the remote agent gives it.
A later run of the same turn finds the record and follows the task that already exists.

- A call is the earlier call that sent the same message, wherever it stood among the turn's calls to that agent.
  A turn that asks the same things in another order, or with a new call put in ahead of them, gets each its own answer and sends nothing again.
- A call that sends a message no earlier call sent is a new call, and opens a new task.
  It takes no earlier call's place, and nothing is cancelled: an earlier task that no call repeats is left as it is.
- So a message must be the same on every run for its call to be recognised.
  When it cannot be, because a model words it or it carries a time, name the call with `key=`: a named call is the same call whatever it says, and follows the task it first opened.
- The records are kept in the project's online database when the agent's [tasks are][a2a-task-store], so any replica finds them, and in the process otherwise.
  The manifest's `a2a.delegations` says which.
- They are kept for as long as the turn can run again: until the task's final state is stored over A2A, and for as long as a question the turn asked can still be answered.
  After that they are removed.

The remote task's id is recorded before the handler sees the answer.
A record that cannot be written is written once more, and then the call fails with `delegation_unrecorded` rather than go on with a task no later run could find.

A run can be lost after the remote agent took the message and before its task id was recorded.
The next run then lists the remote agent's tasks of that conversation, reads each in full, and takes the one whose history holds the message.

- When no task holds the message and the remote agent is a Hopsworks agent, which opens a task for every message it takes, the message never arrived: it is sent again under the same message id.
- For any other agent, no task proves nothing, since it may have answered with a message and kept no task.
  Nothing is sent: the call raises `remote_outcome_unknown`, as it does when the agent does not list its tasks or keeps them without their messages.
  The handler decides whether to ask again under another `key=`.

An agent that answers with a message instead of a task leaves nothing to read the answer from again, so the answer itself is kept in the record, and a later run of the turn returns it without asking.

Two calls under the same `key=` are one call: the second waits for the first and returns its outcome, whether they are made at once or one after the other.

`stream` and `send` record nothing: use them where a second task is harmless.
A `send` that waits for the task to end, and a `stream` from an agent that does not stream, are one request the agent answers only at the end: it is given as long as a call may take (`delegation_timeout`), or the `timeout=` the agent was made with.

A wait ends at once on an answer that trying again would not change (the task is gone, the caller is refused) and raises that error, instead of reading until the time runs out.

### The remote agent's questions

When the remote task pauses on a question (`INPUT_REQUIRED` or `AUTH_REQUIRED`), the calling agent's own turn pauses with that question, so the person answers it in whichever client they are using, the chat panel included.
The run that resumes the turn passes the answer on to the remote task and returns the remote agent's final answer.

The answer to a request for credentials is a reference to them, never the credentials.
The reference (`credential_ref`, the name of a project secret) is passed on only to an agent found by name in the project, which can read it; for any other agent it is removed from the answer and stays in the project.
When a remote task asks for input and for credentials at once, each answer is held to what its own question asked for.

Outside a turn there is nobody to ask, and the call raises `RemoteAgentError` with the code `remote_input_required` and the paused task.

### Waiting for a long task

A remote agent that streams is followed over its stream.
Otherwise its task is read again after 5 seconds, then 10, and up to every 60, until it ends.

When both agents can, the remote one is also asked to post to the calling agent's `/a2a/notifications` when the task changes, with a token for that task and, on a deployment, a key that opens only that route of that deployment.
A notification only cuts the wait short: the calling agent reads the task for the truth, so a notification that is late, duplicated, lost or refused changes nothing but the delay.

`A2AConfig(delegation_timeout=...)`, an hour by default, bounds the whole call: finding the agent and reading its card, settling what an earlier run left, the message, and the wait, whichever way the task is followed.
A stream that stays open does not outlast it.
A call that runs out of time raises `delegation_timeout` and leaves the remote task running, so a later run of the turn finds it.

### Errors

A call that does not produce an answer raises `RemoteAgentError`, and a handler that lets it through ends its own turn with the same error.

| Code | Meaning |
| --- | --- |
| `remote_agent_not_found` | The project has no agent deployment of that name, a name was used outside a deployment, or the agent's address answered 404 |
| `remote_agent_unreachable` | The card or the agent could not be reached; worth retrying |
| `remote_agent_refused` | The agent answered 401 or 403: the caller may not, and trying again changes nothing |
| `remote_task_not_found` | The agent has no such task for this caller |
| `remote_request_invalid` | The message's id or context id is longer than a call is recorded with (255 characters); nothing was sent |
| `remote_task_unrecordable` | The agent named its task with an id longer than a call is recorded with (512 characters) |
| `delegation_unrecorded` | The remote task was opened and its record could not be written; worth retrying |
| `remote_card_refused` | The card's signature does not match, no trusted issuer signed it and one was required, or it names an interface the agent must not call |
| `remote_task_failed`, `remote_task_canceled`, `remote_task_rejected` | The remote task ended without an answer; the message is the remote agent's |
| `remote_input_required` | The remote agent asked a question outside a turn |
| `remote_outcome_unknown` | A run was lost while a message was being sent, and whether the remote agent took it cannot be established |
| `delegation_timeout` | The remote task did not end in time |

### Trust

A card signed by the cluster is verified against the cluster's [published keys][a2a-extended-card].
The signature names the cluster's public address; a deployment is told that address by the platform and reads the keys from inside the cluster, so the check does not depend on the public address being reachable from a pod.
An issuer's keys are always fetched with a client that carries no credentials, also when you pass your own `httpx_client`.
`trusted_issuers=[...]` adds the JWKS URLs of other issuers, and `require_signed=True` refuses an agent whose card no trusted issuer signed.
A signature of a trusted issuer that does not match the card is always refused.

A card says where its agent is called.
An interface at the address you named is taken as given.
One anywhere else is held to the same rule as a [webhook][a2a-webhook-hosts], so a card cannot send the calling agent's requests into the cluster, and it is connected to at the address that was checked.
It is called only by an agent that has no credentials to send: with `headers`, or with the deployment's key, an interface outside the named address and outside `credential_hosts` is left out, and a card that names no other interface is refused.

Over gRPC the channel uses TLS, except to an agent whose hostname is served over plain HTTP, where the platform serves gRPC without TLS on the same port.
`await agent.close()` closes the HTTP client and the gRPC channels the agent opened.

### One trace

Every call carries the calling turn's trace context.
The remote agent's turn runs in the same trace, as a child of the calling one.
Each deployment stores its own spans: the remote turn is stored as the root of the remote deployment's part of the trace, with the calling span's id in the span attribute `hopsworks.remote_parent_span_id`, so the two parts are joined by the trace id and that attribute.

The turn's subject is passed to a remote agent that declares the Hopsworks extension, beside whatever metadata the message already carries.

### An evaluation that reaches another agent

A trial of an [evaluation run](../evaluation/index.md) that makes the agent call another agent of the project is the same trial there.

The remote agent cannot tell which deployment a request comes from, and does not take the request's word for it.
Before the call, the calling deployment asks Hopsworks for a delegation: a statement signed with the cluster's key that names the calling deployment, the agent it calls and the run, good for ten minutes.
Hopsworks gives it only to the deployment itself, on the key its pods were started with; a project member's key or token is refused.
The delegation travels with the evaluation baggage.
The remote agent verifies its signature, that it is addressed to itself and is for this run, and then checks with Hopsworks that the run is live and targets the deployment the delegation names.

- A remote agent declared with `eval_per_request=True` runs the turn as a trial: its tools see `ctx.evaluation` and skip what they would otherwise write.
- Any other remote agent serves the turn as usual, and its trace is labelled as the trial's rather than as customer traffic.
- Without a delegation that verifies, a run that targets another deployment is refused by the first kind and labels nothing on the second, as before.

A delegation is for one call: the remote agent does not pass it on, so an agent two calls away from the one under evaluation treats the run as unverified.
An agent called by URL is given no delegation.

## What a trace of an A2A turn holds { #a2a-tracing }

A turn that arrives over A2A is traced like a turn from the chat panel: the turn's span, with the model calls and the tools under it.
When the request carries a trace context, as a call from another Hopsworks agent does, the turn continues that trace.

The `a2a-sdk` package can also trace itself.
It wraps its internal methods in spans of their own, dozens for one message, each named after the method it wraps.
In an agent built on `AgentApp` that instrumentation is off: those spans bury the agent's own in a trace, and they are most of what a traced A2A agent would otherwise store.

To turn it on, when you are debugging the protocol layer itself, set the environment variable `OTEL_INSTRUMENTATION_A2A_SDK_ENABLED=true` on the deployment.

!!! note

    The `a2a-sdk` reads the variable once, when it is first imported.
    A program that imports `a2a` before it imports `hopsworks_agents.protocol` keeps the package's own default, which is on.

## What this release covers

The manifest describes the agent's A2A face under `capabilities.custom.hopsworks.a2a`: the bindings, `task_store`, `private`, `push_notifications`, `extended_card`, `signed`, `serialize_context`, `retry_lost_tasks`, `grpc`, `hostname`, `public_card`, `delegations`, `delegation_timeout` and, without a hostname, `hostname_off`.
It says `a2a: {enabled: false, reason: "sdk_missing"}` when the `a2a-sdk` package is not installed, and `reason: "no_database"` when the deployment has [no database for its tasks][a2a-task-store].

!!! note "Not yet available"

    - Completing an OAuth authorization that an agent asked for with `AUTH_REQUIRED` through a Hopsworks callback.
    - Tooling to rotate the card signing key.

## The Hopsworks extension

The card declares one extension, `https://hopsworks.ai/a2a/extensions/hopsworks/v1`, which is not required: it only names what `metadata.hopsworks` carries, and a client that never asks for it gets a conforming response.
Its `params` on the card are the keys below, with the same one-line descriptions.

| Key | Direction | What it carries |
| --- | --- | --- |
| `subject` | In, on the message | Who the agent is talking to, for its memory |
| `context` | In, on the message | Anything the handler should see with the request |
| `metadata` | In, on the message | Free-form metadata for the handler |
| `trace_id` | Out | The turn's trace, for feedback and evaluation |
| `citations` | Out, on the final status | The sources the reply cites |
| `usage` | Out, on the final status | Token counts |
| `step` | Out, on a working status | A step the agent reported |
| `tool_call` | Out, on a working status | A tool call the agent made |
| `interrupts` | Out, on an input- or auth-required status | The questions asked |
| `status` | Out, on a failed status | The agent's error code |
| `retryable` | Out, on a failed status | Whether a retry is worth it |

!!! api "API reference"

    - <code class="doc-symbol doc-symbol-method"></code> [`Project.get_agent_serving`][hopsworks_common.project.Project.get_agent_serving]
    - <code class="doc-symbol doc-symbol-docs"></code> [A2A protocol specification](https://a2a-protocol.org/latest/specification/)

    <a class="hops-api-cta" href="../../../../python-api/hopsworks/">Browse the full Python API :material-arrow-right:</a>
