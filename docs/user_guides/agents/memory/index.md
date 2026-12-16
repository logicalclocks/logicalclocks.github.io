---
description: How an agent deployment remembers - the four tiers, configuring them from the deployment or in code, reading them in a handler, what a user can see and erase, and where the access boundary is.
---

# Agent Memory

## Introduction

A conversational agent is only as useful as what it remembers.
Hopsworks keeps a deployment's memory server-side, so an agent gets history, a rolling summary, durable facts and search over past conversations without running a database of its own.

Memory is one store with four tiers, each switched on independently.

| Tier | Holds | Read it with |
| --- | --- | --- |
| Working memory | The turns of this conversation the agent sees verbatim | `ctx.history` |
| Short-term memory | The rest of this conversation, compacted into a rolling summary rather than dropped | `ctx.summary` |
| Semantic memory | Facts the agent decided to keep about a person, across conversations | `ctx.recall`, `ctx.state()` |
| Episodic memory | What was said in that person's earlier conversations | the `search` tool, or `ctx.memory.search(query, subject=ctx.subject)` |

Two terms that look alike are not the same thing.
*Semantic memory* is the facts an agent stores, while *semantic search* is one way episodic memory retrieves past turns.

This guide assumes an agent that speaks the chat contract, see [the chat contract][the-chat-contract].

## Turning memory on

### By default

An agent built on `AgentApp` has memory without anyone turning it on.
When `deploy_agent` is called without `memory=` on an agent that has no stored policy, it gives the deployment one with every tier on: working memory, semantic memory, and episodic memory with semantic search.

Short-term memory is folded by the model provider the agent already uses, so no second key is needed:

- `openai_agents` agents fold with OpenAI, and `claude_agents` agents with Anthropic.
- `claude_agents` agents that keep their session on HopsFS (`ctx.claude_session()`, see [Claude Agent SDK sessions][claude-agent-sdk-sessions]) get no summarizer, since the session carries the conversation.
- Other agents fold with OpenAI or Anthropic when their source imports exactly one of them.
- Otherwise no summarizer is set and the turns stay verbatim.

A summarizer is never guessed when the source sends its model calls elsewhere: a client given its own `base_url`, Azure, Bedrock, Vertex or LiteLLM, client arguments unpacked from a variable, or a module that cannot be read.
A summary carries the conversation, so it goes only where the agent's own calls go; name the summarizer in the policy for such an agent, as shown below.
An agent deployed from Git is not read, so it gets the default only when `chat_config="hopsworks"` is passed, and without a summarizer.

A stored policy is kept when the agent is deployed again, a switched-off one included.

```python
import hopsworks


project = hopsworks.login()
ms = project.get_model_serving()

# replace the stored policy with the default
ms.deploy_agent(entry="my_agent.py", name="support_agent", memory=True)

# deploy without memory
ms.deploy_agent(entry="my_agent.py", name="support_agent", memory=False)
```

`hops agent create` has no option for the memory policy, since its `--memory` is the memory limit of the pod in MB; use the Python SDK or the deployment form to change it.

### From the deployment

A deployment carries a memory policy, set in its form and injected into the agent as `AGENT_MEMORY_CONFIG`.
Nothing is written in the agent for this.

```python
import hopsworks


project = hopsworks.login()
ms = project.get_model_serving()

deployment = ms.deploy_agent(
    entry="my_agent.py",
    name="support_agent",
    environment="support_agent",
    memory={
        "enabled": True,
        "summarize": {"provider": "openai"},
        "long_term": True,
        "search": {"enabled": True},
        "max_messages": 20,
    },
)
```

A policy switches on every tier it does not mention, so `{"enabled": True}` gives semantic and episodic memory as well as the conversation itself.
Set `"long_term": False` to leave semantic memory out.
The summarizer is the exception: there is nothing to fold with until a provider is named.

`"search": {"enabled": False}` turns off *semantic* search: there is no vector store and nothing is embedded.
Episodic memory stays readable, because `search` falls back to a keyword query over the stored turns and the model-facing `search` tool still calls it.
To keep earlier conversations out of an answer altogether, leave the `search` tool out of the agent's tools.

A policy that cannot be honoured in full degrades to the part that can be, and says so in the deployment log, rather than refusing to start.

To fold with a model behind an endpoint of your own, or with an LLM served in the same project, name it:

```python
from hsml.deployment_memory_config import DeploymentMemoryConfig

ms.deploy_agent(
    entry="my_agent.py",
    name="support_agent",
    memory=DeploymentMemoryConfig(
        summarize={
            "provider": "openai",
            "base_url": "http://vllm.default:8000/v1",
            "model": "llama-3.1-8b",
        },
    ),
)

# or an LLM deployed in this project, which needs no key
ms.deploy_agent(
    entry="my_agent.py",
    name="support_agent",
    memory=DeploymentMemoryConfig(
        summarize={"provider": "hopsworks", "deployment": "my-llm"}
    ),
)

# or the agent's own model on the project's LLM gateway, which needs no key either
ms.deploy_agent(
    entry="my_agent.py",
    name="support_agent",
    llm={"source": "EXTERNAL", "id": "openai/gpt-5.4"},
    memory=DeploymentMemoryConfig(summarize={"provider": "gateway"}),
)
```

The `gateway` provider folds with the model the project's LLM gateway gives the deployment: the one picked with `llm`, or the project default model.
The agent pod calls the gateway with its own serving key, so the policy holds no address or key.
A `model` in the policy names another model the same gateway routes; without it the agent's own model folds.

### In code

An agent can configure its own store instead, which is what you want when the agent is developed outside Hopsworks or needs an option the policy has no field for, such as a custom embedder or vector store.
Prefer the deployment's policy otherwise: it is the one switch the form, `memory=True` and `memory=False` act on.

```python
from hopsworks_agents.protocol import AgentApp, ManagedMemoryService, openai_summarizer


agent_app = AgentApp(
    name="Support agent",
    memory=ManagedMemoryService(
        summarize=openai_summarizer(),
        long_term=True,
    ),
)
```

**Code wins.** The deployment's policy is applied only when the agent passed no `memory=` of its own, and an explicit `memory=None` stays off however the deployment is configured.
So an agent that builds its own store keeps recording after `deploy_agent(memory=False)`; pass `memory=None` to `AgentApp` to make it stateless.
The manifest reports which it was under `capabilities.custom.hopsworks.memory.source`, as `code` or `deployment`.

Inside a deployment `ManagedMemoryService()` needs no arguments: the project database URL comes from the platform-injected environment and the table names are derived from the deployment id.
Outside one, pass any SQLAlchemy URL and install the extra, `pip install 'hopsworks[agents-memory]'`.

!!! warning "Do not keep two sources of truth"
    A framework that persists conversation state itself, such as a LangGraph checkpointer or a LlamaIndex chat store, usually keeps it in the process, which a restart or a scale to zero loses.
    Read the conversation from `ctx.history` instead and give the framework no thread id it holds history for, or the model reads every turn twice.
    If you keep the framework's own store, deploy with `memory=False`: two stores holding the same history diverge, and the one the model reads is the one that decides what the agent knows.
    A Claude Agent SDK session kept with `ctx.claude_session()` is the exception: keep memory on, since without it every turn gets a new session, and put `ctx.history` in the prompt only when `session.resumed` is false (see [Claude Agent SDK sessions](#claude-agent-sdk-sessions)).

## Reading memory in a handler

The platform records turns whether or not the agent reads them.
Switching memory on cannot make an agent use it, so these lines stay yours to write.

```python
@agent_app.chat
async def chat(request, ctx):
    system = MY_PROMPT + ctx.system_context()
    messages = ctx.history + [{"role": "user", "content": request.text}]
    answer = await my_agent.ainvoke(messages, system=system)
    return answer
```

`ctx.system_context()` assembles the rolling summary and this person's stored facts into a block for your system prompt.
It returns an empty string when there is nothing yet, so it is safe to concatenate unconditionally.
The SDK builds it every turn but never places it, because where context belongs is a property of your prompt.

!!! danger "`ctx.history` is not the whole conversation once summarizing is on"
    It is the turns since the last fold.
    Everything older lives in `ctx.summary`, so passing `ctx.history` alone silently drops the compacted part of the conversation.
    Use `ctx.system_context()`, or read both.

In an `async def` handler the memory accessors have awaitable forms, `await ctx.ahistory()`, `await ctx.arecall(...)`, `await ctx.aremember(...)` and `await ctx.aforget(...)`, which keep the event loop free while the store is read.

### Claude Agent SDK sessions

An agent on the Claude Agent SDK keeps the conversation in its own session, which the Claude CLI writes as a transcript on the pod's disk.
A restart, a scale to zero or a new revision would lose it, so `ctx.claude_session()` keeps it on HopsFS instead, in `Resources/agent_sessions/<deployment id>/`, one folder per conversation, readable by the deployment's owner alone.
It puts the latest transcript back before the turn, where the CLI looks for it, and the SDK copies it to HopsFS when the turn ends, failed turns included.
A save that fails is logged and the turn still answers.
The pod keeps the turn and saves it with the next one; a restart before then loses it from the session, though not from managed memory.

```python
import asyncio

from claude_agent_sdk import AssistantMessage, ClaudeAgentOptions, TextBlock, query


def with_history(history, text):
    """This turn's message after the turns before it, for a session that lost them."""
    lines = [f"{turn['role']}: {turn['content']}" for turn in history if turn.get("content")]
    if not lines:
        return text
    return "Conversation so far:\n" + "\n".join(lines) + f"\n\nuser: {text}"


@agent_app.stream
async def stream(request, ctx):
    session = await asyncio.to_thread(ctx.claude_session)
    options = ClaudeAgentOptions(
        **session.options,
        system_prompt=MY_PROMPT + await ctx.asystem_context(),
        tools=[],
    )
    prompt = request.text
    if not session.resumed:
        prompt = with_history(await ctx.ahistory(), request.text)
    async for message in query(prompt=prompt, options=options):
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, TextBlock):
                    yield block.text
```

The `hops-agent-deployment` skill's `references/claude-agent-sdk-memory.md` has the whole agent, with the memory tools.

Pass the options only to the `query()` that answers the user: a nested run, such as an analyst the coordinator calls as a tool, is not the conversation.
`session.resumed` is false on a first turn and when a transcript was lost, and only then does the history go in the prompt, because a resumed session already holds the earlier turns.
Managed memory still records every turn, for the Memory tab and as that fallback.
The fallback is the history window rather than every turn: `ctx.history` holds at most `max_messages` messages, and an agent on a kept session has no summarizer by default, so a lost or expired session goes on from the most recent turns only, while the Memory tab still shows them all.
In an agent that serves no memory routes (`memory_routes=False`, see [Where the access boundary is](#where-the-access-boundary-is)) the session belongs to the caller as well as the conversation: the same conversation continued under another caller starts a new session.

The transcript follows the conversation's memory:

- Deleting the conversation clears its managed memory first and then deletes the transcript, and a turn running at the time cannot bring it back.
  When the transcript cannot be removed the delete answers a retryable `500` with the code `session_erase_failed`, so check the response and send the delete again.
- The deployment's message retention applies to it, counted from the oldest message the session holds: an expired session is dropped, and the conversation goes on from `ctx.history`.
  A running deployment erases expired sessions hourly; a stopped one does when it starts.
  Each save also stores when the session expires, so a deployment redeployed without memory still lets its sessions go.
  Deleting the deployment removes its folder under `Resources/agent_sessions/`, sessions included.
- With memory off, every turn runs in a new session that is kept nowhere, so the agent stays stateless.

Turns of one conversation answered by different replicas one after another are all kept, because each replica takes the latest transcript before its turn.
Two replicas answering the same conversation at the same moment save one of the two turns only: the other is missing from the session, though not from managed memory.
On one replica, a turn that arrives while another turn of the same conversation is still answering is refused with a retryable `409` and the code `conversation_busy`, since two CLI processes on one transcript would interleave.
A stored transcript that cannot be read fails the turn with a retryable `503` and the code `session_unavailable`, rather than answering without the conversation.
Both refusals are HTTP statuses on `/v1/chat`; on `/v1/run`, whose stream has already started, they arrive as a `RUN_ERROR` event carrying the status and `retryable` in its metadata.

## Durable facts and their scope

Three scopes decide who a fact belongs to.

```python
ctx.remember("preferred_language", "Swedish")        # the person, across conversations
ctx.remember("cart_id", cart.id, scope="session")    # this conversation only
ctx.recall("cart_id", scope="session")               # one key, None when absent
ctx.forget("cart_id", scope="session")               # one key, or the scope with no key
```

The owner is the point.
`user` scope is keyed by the subject and `session` scope by the conversation, so state written under the wrong one is never read back and never reports an error.

`app` scope is agent-wide and **cannot be written from a turn**.
It is injected into every person's context, so one conversation writing it is how a prompt injection reaches everybody.
Operators write it out of band instead.

A fact written by the agent is recorded as the agent's: cut to the store's cap, given an expiry, and listed as agent-written in the person's own audit view, with a reference to the turn it came from.

### Letting the agent decide what to remember

With long-term memory on, the SDK ships `remember`, `recall`, `forget` and `search` as tools the agent's own model calls when it judges something worth keeping.
There is no extraction model in the SDK guessing on its behalf.

```python
from hopsworks_agents.protocol import memory_tools

agent = create_react_agent(llm, [*my_tools, *memory_tools("langgraph")])
```

The same helper exists for `llamaindex`, `openai_agents`, `claude_agents`, and `plain` functions.
They are registered by you rather than appended to your tool list automatically, because reaching into an arbitrary framework's tools behind your back would be worse than asking.

## Who the memory belongs to

Long-term memory is keyed by the `subject` on the request.
A turn that names nobody falls back to the conversation, so memory degrades to per-conversation durability rather than failing.

An agent that learns who it is talking to mid-conversation can bind the memory to that person with `ctx.rebind_subject(...)`, which restamps the turn so the question and the answer are filed under one person.
From the next turn on, the conversation is already bound and the subject is read back from the store.

!!! warning "A subject is a claim, not a credential"
    The ingress authenticates a project-wide serving key, not a person, so the agent cannot verify a subject.
    It is fine between project members and is not a security boundary.
    An agent that acts on an identity should verify the claim itself before calling `ctx.rebind_subject(...)`.

## What a person can see and erase

With memory configured, the deployment serves routes over its own memory, which is what the chat panel's memory view calls.

| Route | Answers |
| --- | --- |
| `GET /v1/conversations` | Every conversation this deployment holds, with its subject, message count and last activity |
| `GET /v1/conversations/{id}/messages` | The human-facing transcript, including turns that have been folded into the summary |
| `DELETE /v1/conversations/{id}` | Erase a conversation and its session-scoped state |
| `DELETE /v1/conversations/{id}/summary` | Drop the rolling summary and keep the conversation |
| `GET /v1/subjects/{subject}/state` | Every durable fact held about a person, with its provenance and expiry |
| `DELETE /v1/subjects/{subject}/state` | Erase one fact, or everything held about that person |

The transcript route is deliberately not what the model sees.
Once turns are folded they leave `ctx.history` but stay in the transcript, with `summarized_through` marking where the two diverge, so a person reading their own conversation is not shown a gap the agent created for its own convenience.

A summary is written by a model out of what a user typed and then lands in every later system prompt, so a user who talks an agent into a false summary has put it somewhere that outlives the turn.
Deleting it brings the folded turns back and the next fold writes a fresh one.

Erasing a conversation leaves durable facts about the person alone, because starting a new chat must not erase what the agent knows about you.

### Reading memory from Python

The Python client reads the same memory without going through the agent, from the feature groups it is kept in, and searches earlier conversations by similarity:

```python
import hopsworks


agents = hopsworks.login().get_agent_serving()
agent = agents.get_agent("support_agent")

# the conversations the agent stored, most recently active first
for conversation in agent.memory_conversations(subject="dana@example.com"):
    print(conversation["conversation_id"], conversation["message_count"])

# one of them as stored: messages, the rolling summary, and whose it is
stored = agent.memory_transcript(conversation["conversation_id"])
print(stored["subject"], stored["summary"])

# what the agent remembers about a person
for fact in agent.memory_facts("dana@example.com"):
    print(fact["key"], fact["value"], fact["updated_at"])

# earlier messages nearest in meaning to a question
for hit in agent.memory_search("what do they eat?", subject="dana@example.com", k=5):
    print(hit["score"], hit["role"], hit["content"])
```

None of them needs the agent running.
`memory_conversations`, `memory_transcript` and `memory_facts` read the project's memory feature groups, `agent_memory_messages`, `agent_memory_conversations` and `agent_memory_facts`, filtered to this deployment, and apply the rules the agent applies: a conversation is filed under the latest person it was bound to, and expired facts are left out.
So what an agent remembered can still be read after it is stopped.
They differ from `agent.conversation(session_id)`, which rebuilds what was said from the traces and exists whether or not the agent keeps memory.

With semantic search on, every message the agent ingests is also embedded into the deployment's own feature group, `agent_memory_<deployment id>`, and `memory_search` runs a similarity search over it with the same subject and conversation filters the agent's own `search` tool uses.

The query has to be embedded by the model that embedded the messages, otherwise the distances mean nothing.
That model is recorded in the feature group's description, and by default `memory_search` loads it as a sentence-transformers model, which needs `sentence-transformers` installed where you run it.
For any other model, pass `embedder=`, a callable from text to a vector; when it carries a `model_id` that differs from the recorded one, the search is refused rather than answered with unrelated neighbours.
An agent without semantic search has no memory feature group, and the search returns nothing; it never creates one.

Deleting the agent deletes its memory and drops its embedding feature group, see [Agent Data][agent-data].

### Where the access boundary is

The boundary is **the project's agents**.
These routes sit behind the same ingress as chat, and the credential that opens them is a serving key scoped to the project.
Anyone holding it can list the conversations, read any transcript, and delete any conversation or any subject's facts.
A caller entitled to talk to the agent is entitled to its memory.

There is no narrower key: a second serving key is another project-scoped key and opens the same routes.
If a client should not have that reach, such as a browser or a public end-user app holding the key, either put your own service in front of the agent and let it authenticate its own users, or stop serving the routes.

```python
agent_app = AgentApp(name="Support agent", memory_routes=False)
```

The agent still remembers; it no longer answers questions about what it remembers.
The chat panel's memory view and a client's "new session" call go with them, so leave the routes on for an agent whose callers are your own team.

Above that line nothing crosses.
Every statement is filtered by deployment and the embedding feature group is per deployment, so neither another project nor another agent in the same project is reachable, whatever a caller sends.

## Retention

Memory is bounded by default so it does not grow without end.

| Setting | Default | What it bounds |
| --- | --- | --- |
| `max_messages` | 50 | How many of a conversation's messages the agent is handed on a turn |
| `summarize_after_messages` | 20 | When older turns are folded into the summary |
| `keep_recent_messages` | 10 | How many turns a fold leaves verbatim |
| `message_retention_days` | Kept | How long a recorded conversation is kept |
| `state_ttl_days` | 90 | How long an agent-written fact lives unless it is confirmed |
| `max_state_value_chars` | 4096 | The size of one durable value |

Summarizing runs after the reply has streamed and is awaited before the request returns, so it costs request duration every Nth turn and never time to first token.

## Summarizers

A summarizer is any callable taking the previous summary and the turns to fold and returning the new summary, sync or async.
Four are shipped.

```python
from hopsworks_agents.protocol import (
    anthropic_summarizer,
    gateway_summarizer,
    hopsworks_summarizer,
    openai_summarizer,
)


summarize = openai_summarizer()  # OPENAI_API_KEY, or a Hopsworks secret
summarize = anthropic_summarizer()
summarize = hopsworks_summarizer("my-llm")  # an LLM deployed in this project
summarize = gateway_summarizer()  # the workload's model on the project's LLM gateway
```

`openai_summarizer` also speaks to anything with the same chat-completions shape through `base_url`, such as a vLLM or Ollama instance in the cluster, a LiteLLM proxy, or Azure.
`hopsworks_summarizer` needs no key at all: it reaches an LLM deployment in the project through the inference gateway with the credential the agent pod already holds.
`gateway_summarizer` needs none either: it calls the project's LLM gateway with that credential, for the model Hopsworks gave the workload.

!!! api "API reference"

    - <code class="doc-symbol doc-symbol-method"></code> [`ModelServing.deploy_agent`][hsml.model_serving.ModelServing.deploy_agent]
    - <code class="doc-symbol doc-symbol-class"></code> [`DeploymentMemoryConfig`][hsml.deployment_memory_config.DeploymentMemoryConfig]

    <a class="hops-api-cta" href="../../../../python-api/hopsworks/">Browse the full Python API :material-arrow-right:</a>
