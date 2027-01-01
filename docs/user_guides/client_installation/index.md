---
description: Documentation on how to install the Hopsworks Python and Java library.
---
# Client Installation Guide

## Hopsworks Python library

The Hopsworks Python client library is required to connect to Hopsworks from your local machine or any other Python environment such as Google Colab or AWS Sagemaker.
Execute the following command to install the Hopsworks client library in your Python environment:

!!! note "Virtual environment"
    It is recommended to use a virtual python environment instead of the system environment used by your operating system, in order to avoid any side effects regarding interfering dependencies.

!!! attention "Windows/Conda Installation"

    On Windows systems you might need to install twofish manually before installing hopsworks, if you don't have the Microsoft Visual C++ Build Tools installed.
    In that case, it is recommended to use a conda environment and run the following commands:

    ```bash
    conda install twofish
    pip install hopsworks[python]
    ```

=== "uv"

    ```bash
    uv venv && source .venv/bin/activate
    uv pip install "hopsworks[python]"
    ```

=== "pip"

    ```bash
    python3 -m venv .venv && source .venv/bin/activate
    pip install "hopsworks[python]"
    ```

Supported versions of Python: 3.11, 3.12, 3.13, 3.14 ([PyPI ↗](https://pypi.org/project/hopsworks/))

### Profiles

The Hopsworks library has several profiles that bring additional dependencies and enable additional functionalities:

| Profile Name | Description |
| --- | --- |
| No Profile | This is the base installation. Supports interacting with the feature store metadata, model registry and deployments. It also supports reading and writing from the feature store from PySpark environments. |
| `python` | This profile enables reading and writing from/to the feature store from a Python environment |
| `great-expectations` | Installs [Great Expectations](https://greatexpectations.io/) and enables data validation on feature pipelines. Supports 0.18.12 and 1.17.1; 1.17.1 is recommended |
| `polars` | This profile installs the [Polars](https://pola.rs/) library and enables reading and writing Polars DataFrames |

You can install all the above profiles with the following command:

```bash
uv pip install "hopsworks[python,great-expectations,polars]"
```

## Skills and instructions for coding agents

The Hopsworks Python library ships a set of skills for coding agents: Claude Code, Codex, GitHub Copilot, OpenCode, pi and Hermes Agent.
Inside a Hopsworks terminal they are available to every agent automatically.
On your own machine, two commands make them available in the repository you are working in.

### Authenticate and write the agent instructions

```bash
uv pip install "hopsworks[python]"
cd <your-repository>
hops setup --host https://<your-cluster>
```

Without `--host`, `hops setup` asks for the host and proposes `https://eu-west.cloud.hopsworks.ai`, the Hopsworks serverless endpoint; press Enter to accept it or type the address of your cluster.
`hops setup` opens a browser page where you choose a project, creates an API key for it, and stores the key in `~/.hops.toml`.
It then writes the following files into the current directory:

| Path | Purpose |
| --- | --- |
| `AGENTS.md` | Instructions for the agent: the project you are connected to, where the `hopsworks` library is installed on this machine, and how to use the `hops` CLI and the skills. |
| `.claude/skills/hops/SKILL.md` | A reference for the `hops` CLI. |
| `.claude/commands/hops.md` | The `/hops` slash command for Claude Code: a fast menu to explore data, build or edit a Superset dashboard (`/hops dashboard`) or a Python app (`/hops app`), and show status. It runs on Haiku; the building is done by the agents below. |
| `.claude/commands/hops-ml.md` | The `/hops-ml` slash command: an ML system interview inside Claude Code, on Haiku, recorded in `system.yaml` as you answer. |
| `.claude/commands/hops-build.md` | The `/hops-build` slash command: completes the specification the interview recorded and builds the ML system to a pull request, on your session's model. |
| `.claude/agents/hops-dashboard-builder.md` | The Claude Code sub-agent `/hops` runs to build, edit or delete a dashboard. |
| `.claude/agents/hops-app-builder.md` | The Claude Code sub-agent `/hops` runs to build, edit or delete an app and fix it until it serves. |
| `.claude/agents/hops-train-agent.md` | The Claude Code sub-agent `/hops-build` runs to train a model until it meets its target. |
| `.claude/agents/hops-infer-agent.md` | The Claude Code sub-agent `/hops-build` runs to build inference until it meets its SLA. |
| `.claude/settings.local.json` | Allows `Bash(hops *)`, so Claude Code can run the CLI without asking before each command. |

`AGENTS.md` is read by Claude Code, Codex, GitHub Copilot, OpenCode, pi and Hermes Agent.
The files under `.claude/` are read by Claude Code only.
Running `hops setup` again in a directory that already has these files updates the files you have not edited and leaves the ones you have edited unchanged.
A file an earlier version wrote and this one no longer ships, such as `.claude/agents/hops-fti.md`, is removed when you have not edited it and reported otherwise.
Pass `--no-scaffold` to authenticate without writing any files.

### Add the Hopsworks skills

```bash
hops skills install
```

`hops skills install` copies the Hopsworks skills into `.claude/skills/`, one directory per skill, which is where Claude Code discovers them.
For another agent, pass `--agent`, which can be repeated:

```bash
hops skills install --agent codex
hops skills install --agent copilot
hops skills install --agent opencode
hops skills install --agent pi
hops skills install --agent hermes
```

The skills are written to `.codex/skills/` for Codex, `.opencode/skills/` for OpenCode, where the path is also registered in `opencode.json`, and `.agents/skills/` for GitHub Copilot, pi and Hermes Agent, which share that directory.
pi asks whether to trust the repository the first time it starts there, and loads the skills once you do.
Hermes Agent loads a repository's skills only in a git repository you have trusted, so run `hermes skills trust <your-repository>` once after installing them.
An agent loads only the name and description of each skill when it starts and reads a skill in full when a task calls for it, so adding all of them costs a few kilobytes of context rather than the size of the skills themselves.

Running `hops skills install` again after upgrading the `hopsworks` library updates the skills you have not edited, keeps the skills you have edited, and removes skills that the new version no longer ships.
Pass `--force` to overwrite edited skills as well.

To read the skills without adding them to a repository:

```bash
hops skills list
hops skills show hops-fg
```

### Build an ML system

```bash
hops factory run ml-batch        # or ml-realtime, ml-streaming, ml-agent
```

The Factory and every `hops factory` command are available only on a cluster whose `factory_enabled` variable is `true`; elsewhere the commands stop with `The Factory is not enabled for this Hopsworks cluster.`
The Factory builds in the Terminal, so it also needs the Terminal enabled: the Helm chart sets `factory_enabled` only when `terminal.enabled` is true, and the menu hides the Factory while the Terminal is off. On a cluster where `factory_enabled` is not `true`, the Factory and ML system REST endpoints answer `403` with error code `150115`.
`hops factory run <factory>` asks the factory's questions in the terminal, section by section, with the factory's defaults: for `ml-batch` the system's name, what it should predict, its cadence and run time, its data (feature groups in the project, synthetic data described in a sentence, and files), how its predictions are used, and its monitoring.
`--answers answers.json` takes the answers from a file instead, as the **Factory** page writes it, and `--preset <id>` starts from one of the factory's examples (`churn-example`, `recs-example`, `fraud-example`, `debitcard-example`, `gis-example`, `helpdesk-example` or `run-example`, as `hops factory get <factory>` lists them under `presets`).
`ml-streaming` builds a real-time system whose batch features are dbt models run in Trino on a schedule and whose streaming features are a Spark Structured Streaming job; it also asks how often the dbt models run and the streaming window in minutes.
Its `debitcard-example` generates a year of synthetic debit card authorisations, 1,000,000 by default, streams more on the same cards, and scores each card's last hour against its spending baseline with an Isolation Forest deployment and a JavaScript fraud console.
The help desk agent answers from documents you upload to `Resources/helpdesk-docs` (PDF, text, Markdown, Word or OpenDocument), which a job cuts into passages and embeds with a sentence-transformers model downloaded into the Model Registry, and from the customer's recent events; it is a LangGraph agent deployment with a JavaScript chat app.
For an agentic system, `hops factory run ml-agent` asks which model of the project's [LLM gateway][llm-gateway] the agent calls: the project's default model, or one of the models that serve the chat API.
The **Factory** page offers these models in one list and starts on the project's default model, the project's own or the cluster's.
When the project has no default it starts on the first model configured for the project, and when none is configured it links to the project's LLM Gateway settings, where a Data owner configures one.
An answers file that leaves a model out picks the same model the page starts on.
The agent deployment is created with that model and calls the gateway with its own credentials, so no API key is asked for or saved.
The other factories that use an LLM pick it the same way: `ontology` its LLMs, `ml-rag` the model that answers, generates the evaluation questions and judges the answers, `analytics-semantic` its chat app's model, and `ml-finetune` its judge.
A job, app or deployment the build creates is given the pick and calls the gateway with its own credentials; one given none follows the project default model.
A Terminal that was running before Hopsworks was upgraded still has the earlier `hops` CLI, which ignores the model picked and asks for an LLM endpoint and API key instead: restart the Terminal before you start one of these factories.
The answers are written to `<slug>/system.yaml` in the current directory, and what they leave out, such as where the code goes, is asked next.

A new data source is created with `hops datasource create`, and its password or key is read without echo and passed to it in an environment variable, so it never appears on the command line or in `system.yaml`.

`hops factory run` then starts Claude Code with `/hops-build <slug>`, which completes the specification and builds the feature, training and inference pipelines.
Each system's directory holds an `AGENTS.md` saying the system is built from `system.yaml`; `hops factory run` and the **Factory** page start Claude Code in that directory, so it reads it, checks what a change to `system.yaml` means for the pipelines and the assets they create, and finds what a changed component affects downstream with `hops fg lineage`, `hops fv lineage`, `hops td lineage`, `hops model lineage` and `hops deployment lineage`.
Inside tmux, as in the Hopsworks terminal, it opens a new tmux window named after the system, so several systems can be built at once.
In the Hopsworks terminal, whose session ends at its expiry with everything that runs in it, a build that starts with less than four hours of the session left extends it to four hours; `hops session extend` adds more time for a longer build.
Pass `--no-launch` to record the system only.
`hops factory run <factory> <slug>`, or `hops factory run <factory>` inside the system's directory, resumes a system: its `system.yaml` records the factory, the factory version and every answer, so it needs no answers file.

`hops factory run` registers each system with the project, by the HopsFS directory of its code, or by its GitHub repository when you build from an external client.
A GitHub repository the build creates, an example's included, is named `hops-<slug>`. When you already have a repository of that name, it is `hops-<slug>-<project>`, and when that is taken too, `hops-<slug>-<project>-2`, `hops-<slug>-<project>-3` and so on.
**Factory** comes right after **Model Registry** in the project menu, or after **Feature Views** when the Data Science profile is off.
It opens on a box: describe the system you want, and Platform Intelligence finds the project's factories that could build it, up to five.
They show as buttons below the box, the most likely highlighted in the middle; a box above them says why the selected factory fits and what it would build, and picking another factory explains that one.
The green **Build** button opens the selected factory's form, at its blueprint when the description is one, filled in with what the description says, for you to check and press **Create**.
This needs [Platform Intelligence][llm-gateway-platform-intelligence], which calls the project's default model through the LLM Gateway; without it the box is not shown, and you pick a factory from **From Template**.
When the project cannot call its default model, the box says what to change.
A factory's form has a chat beside it for settling the requirements, and it starts on its own when the form opens.
It writes a draft `system.yaml` in `factory-drafts/<factory>` of your HopsFS home, with the form's answers, and starts Claude Code there, which says in a few lines what will be built and asks only the few questions that change it: the data, what it produces and for whom, how often and how much history, a dashboard or app, and who hears about failures; technical details are left to the build.
It writes your answers into the draft, which the form shows as it changes, and notes what the form has no field for, which the build receives too; then it summarizes again and asks whether to create the system or change something.
What you type in the form goes to Claude Code with your next message.
Say in the chat that you want to create the system, and Claude Code checks the required answers and the page creates it, as **Create** does; **Back** and **Create** are at the top right of the page.
The form's chat tab in the Terminal closes once the system is created.
**From Template** lists the factories without the description: **AI System** holds **Batch ML system**, **Real-time ML system**, **Batch and streaming ML system**, **Agentic system**, **LLM fine-tuning (LoRA)** and **RAG over your documents**, **Analytics** the analytics layer factories and **Auto Ontology for Text2SQL/Search**, and each has a **Blueprints** submenu of its examples, each opening its factory's form filled in.
**Analytics > Blueprints** also lists **Text to SQL: a small model that writes SQL from questions**, an example of the fine-tuning factory.
The cogwheel opens **Manage factories**.
**Existing Systems**, shown once a factory has built a system, lists the project's systems for every member: each with its factory, type, status, phases done, owner and last update, and an open folder for the ones whose code you can open, a lock for the ones you cannot, and a link for the ones in a Git repository; the box above it filters the list.
**Login to GitHub** runs `github-login` in a Terminal tab; the page shows whether the terminal's GitHub CLI is logged in, which the build needs to create the repository.
With the chat on, the tab stays hidden and the chat shows GitHub's one-time code with **Open GitHub's device page**, which copies the code and opens the page, and **Copy code**; without the chat, the device page opens on the click and the Terminal tab shows the code.
The tab closes once the login succeeds.
Each ML system form asks for the system's name, which is also its directory's and, as `hops-<name>`, its GitHub repository's unless that name is taken (lowercase letters, digits and hyphens), what it should predict, its targets (a batch system's cadence and run time, a real-time or agentic system's latency and throughput), its data (feature groups in the project, synthetic data described in a sentence, and files), and how its predictions are used.
Every form starts with **Create new GitHub repo**, checked; unchecked, it asks for the URL of an existing GitHub, GitLab, Bitbucket or other Git repository, which the build pushes to with git alone.
Checked, **Create** tells the build that you confirm the creation of the system's new private repository under your GitHub account, `hops-<name>` or the next free name above, so Claude Code does not stop to ask for that confirmation.
Sections with defaults show a one-line summary of their answers, with **Edit** to change them.
For an agentic system the answers name the model of the project's LLM gateway the agent calls; no API key is saved.
For a batch or real-time system, **Monitoring** (collapsed) sets whether every prediction logs the features it used (on by default) and, in your own words, what to monitor and alert on, such as drift in a feature against the training data or a failed job.
The build turns them into feature logging on the feature view, feature monitoring checks and alerts, and sends a failure alert for every job the system owns to the project's alert receiver.
For a real-time system, **Prediction latency tracing** (collapsed, off by default) creates the deployment with tracing: the share of requests recorded as traces, from 0.01% to 100% (10% by default), and the days tracing stays on (7 by default).
The deployment then times every request's feature lookup, transformations, model predict and feature logging, shown under X-ray latencies on its page, and can be switched off and on there without a restart; it serves one worker per replica, which the build's latency benchmark runs with.
**Create** runs `hops factory run ml-batch --answers` (or `ml-realtime`, `ml-streaming`, `ml-agent`) in a Terminal tab named after the system, which records it and starts Claude Code on `/hops-build <name>`; the page opens the system once it is registered.
**Location**, above the form of every factory, sets the folder the system's directory goes in, which holds its code and is its git repository: your home folder in the project by default, or another folder of the project you can write to, such as one in `Resources` so every member can open the code; from the CLI, run `hops factory run` in that folder.

A system's page is a chat beside the system.
The chat is the conversation of the Claude Code in the system's Terminal tab, the build while it runs: its replies, its tool calls folded to one line, and its questions and permission requests as cards whose options answer them.
A message you send is typed into that tab; when no Claude Code runs there, the first one starts it with the system's `system.yaml` and asks for an overview of the system.
The Terminal panel closes and the project menu collapses while the chat is shown, on a factory's form and on a system's page; the menu stays collapsed when the Terminal opens, and its toggle opens it again. The Terminal must be running for the chat to reach Claude Code.
When Claude Code in the Terminal is not logged in, the chat says so with **Log in to Claude Code**, which runs `/login`: the chat shows **Open the sign-in page** and a box for the code the page shows once you authorize.
After the login Claude Code waits for Enter, and the chat shows `Logged in to Claude Code. Press Enter to continue.` with **Press Enter**.
While Claude Code works, the line that says so has **Press Enter**, which sends Enter for a prompt Claude Code waits on in the Terminal outside the conversation, and **Show the Terminal**, which shows the Terminal's last lines with **Enter** and **Esc**.
Beside the chat, **App** shows the system's app or dashboards in the page; while the app is stopped, **Start app** starts the deployments it calls and then the app, and while it is starting or redeploying the button says so instead.
**Assets** shows the system with its status, repository, files, phases and actions, then what it has made in three columns, the feature, training and inference pipelines, each asset linked to its page with its state, and its jobs below.
A feature group shows when it last changed and the rows that commit appended, updated and deleted.
A job shows its schedule (cron in UTC) and its next run, with **Edit** for its settings; a job that backfills has **Backfill**, which runs it once over a start and end time you choose, starting where its last backfill ended, and any other job has **Run**.
An app, deployment or feature group that `system.yaml` records but the project does not have shows as missing once the phase that builds it is done, or the system is built; the system's pages then say it is not fully built, with a button that asks Claude Code to rebuild it. While a build runs, an asset its phase has not built yet is not reported.
**System Details** shows the specification, `system.yaml`, at the top, then the phases, what is done and what is left, and the requirements, locked.
`system.yaml` shows what changed since your last message in the chat: added lines are highlighted and removed lines struck through, with the count of each; **Edit the file** opens the editor, and **Mark as seen** clears the highlights.
**Open in Terminal** brings the system's Terminal tab to the front, or opens one with Claude Code started in its directory.
**Architecture** opens the system's architecture: its data sources, feature, training and inference pipelines and app, with the data flowing between them, redrawn as `system.yaml` changes.
A box whose part of the specification changed since you last looked is marked until you click it; clicking a box shows that part of `system.yaml`, which you can edit and save, and boxes can be dragged.
**Status**, a view after **Assets** once every phase is done, shows the last status report.
Pick how far back it looks, **1 day**, **7 days** or **Custom** (a number of days or hours), and press **Generate Report**: it checks the system's jobs, what its feature pipelines wrote, and its deployments and app over that window, shows the report, and sends its findings to the chat, where Claude Code summarizes them and suggests fixes.
The browser remembers the window you picked.
For each feature pipeline the report sets the rows it read against the rows it wrote in the window, and checks each output for columns with nulls and for hours or days with no rows.
A Hopsworks administrator can turn the chat off with `hopsworks.factory_chat_enabled: false` in the Helm values, the `factory_chat_enabled` variable: a system's page then shows its views at the full width, and **Status** is a button among the system's actions that opens the report on a page of its own.
A system whose directory is deleted shows as unavailable, and leaves the list 24 hours later.
Registering a directory needs write access to it, and refreshing a registered system needs its owner or a Data owner, so a member cannot claim another member's system.
A system records the factory version and the digest of the definition it was built from, and keeps them when it is refreshed.
**Delete** asks what to delete: the system's entry in the list only, that and every asset the system created (its app, deployments, jobs, models, feature view and training data, the feature groups it writes, the data sources it created, its Superset dashboards with the charts and datasets only they use, a factory it published that no system is built with, and its cloned environments; feature groups it only reads are kept), or those and its GitHub repository, which is deleted only when the build created it for this system alone.
The assets are deleted in the terminal, downstream first, and the entry last, so a delete that fails part way leaves the system in the list to be deleted again.
Deleting the assets also deletes the code directory; deleting the entry only keeps it.
Deleting the assets or the repository needs a Data owner, since only a Data owner can delete apps, deployments and jobs; other members can delete the entry only.
An asset another system in the project also names is kept, and so is an asset whose name does not contain the system's name unless its description names the system: a system made from an example starts from the example's `system.yaml`, and its delete must not remove the example's app or tables.
The delete lists each asset it kept and why.
**Delete** closes the system's Terminal tab, which stops its Claude Code, and the tab of its form's chat; while the assets are deleted, the system's page and its row in the list show **deleting** with a spinner, also after you leave the page, and a notice says when it is done.

```bash
hops factory list                                   # the factories and how many systems each built
hops factory run <factory> [--answers F] [--preset P]  # a new system, then build it with Claude Code
hops factory run <factory> <slug>                   # resume a system from its system.yaml
hops factory system list [--factory <factory>]      # the project's systems and whether you can open their code
hops factory system register <dir> [--name N]       # register or refresh one by hand
hops factory system status <system>                 # write its health report, status/report.html
hops factory system remove <system>                 # remove it from the list; its code is kept
hops factory system delete <system> --assets [--repo]  # also delete what it created, and its repository
hops factory system write-doc <system> --expected-sha256 H --from F  # replace system.yaml unless it changed since it was read
hops factory system lease show|acquire|renew|release <system>  # the build lease that keeps two builds off one system
```

### Build a silver analytics layer

An analytics layer organizes tables as bronze (raw data as it arrived), silver (cleansed and conformed) and gold (consumption-ready).
Hopsworks installs an archived schematized tag, `analytics_table`, whose `layer` is `bronze`, `silver` or `gold` and whose `lifecycle` is `dev`, `staging` or `prod`; every change of a table's value is kept in the tag history.
When you ingest data with a dltHub data source, **Tag as bronze tables** in the review, off by default, tags every feature group it creates as bronze.

**From Template > Analytics**, in the Factory, lists **Silver layer**, **Data Mart**, **Data pipeline** and **Data ingestion**; the bronze layer is built from its blueprint. **Silver layer** builds a silver layer from the project's bronze feature groups.
A project without feature groups has nothing to build from: ingest raw data as bronze tables first, or build the example bronze layer.

**Blueprints** in the same menu lists example layers. **Synthetic clickstream (bronze)** builds a bronze layer of generated web shop data with `hops factory run analytics-bronze --preset clickstream-example`, which copies the generator into `clickstream-bronze/` and starts Claude Code on `/hops-bronze clickstream-bronze`.
It writes four offline Delta feature groups tagged `layer: bronze`: `clickstream_customers`, `clickstream_products`, `clickstream_orders` and `clickstream_clicks`.
A backfill job writes the 30 days up to the last midnight: 10,000 customers, 1,000 products, 20,000 orders and 1,000,000 clicks.
An hourly job writes each hour's clicks at the history's rate, about 1,400 an hour and more in the evening than at night, and a daily job writes the day's new customers, products and orders and its changes: profile updates, price changes, discontinued products and order status changes.
The jobs also keep three fact tables, tagged `layer: gold`, with one row per key: `clickstream_fct_sessions`, `clickstream_fct_product_activity` and `clickstream_fct_order_lines`.
The build registers a semantic project of metrics on them, named after the layer: traffic (sessions, clicks, session duration), the conversion funnel (the sessions that reached a product view, a cart, a checkout and a purchase, and their rates), interest in products, and sales (revenue, orders, buyers, average order value, cancellation and return rates, trailing 7-day revenue and week-over-week growth), sliced by device, referrer, country, category, brand, product and customer segment.
Their totals are checked against SQL over the bronze tables, and a Superset dashboard charts them: sessions, conversion rate, revenue and average order value, traffic and revenue per day, the funnel by device, conversion by referrer, revenue by category and by customer country, and the top products.
The layer's page links the semantic project and the dashboard, and deleting the layer deletes both.
The data is raw on purpose, for a silver layer to cleanse: about 0.001% of clicks arrive twice under a new `ingest_id`, and an order's lines are a JSON array in its `items` column.
The page asks for the bronze tables to build from (only those tagged bronze are shown while any are), the silver tasks (deduplicate, cast types, standardize values, handle nulls, validate with a rejects table, protect personal data, conform entities, surrogate keys, referential checks), additional tasks in your own words, the engine, the refresh cadence and the lifecycle.
The engine is dbt on Trino unless an additional task needs code SQL does not express well, when PySpark is suggested.
Each bronze table has its own refresh, hourly, daily or weekly; a silver table refreshes as often as its most frequently updated source, and the layer gets one job per refresh, each with its own schedule and freshness target.
It also asks how the tables behave, with defaults: history (`full`, every version by time, or `latest`, one row per key), deletes in bronze (`ignore` or `propagate`), bronze schema changes (`fail`, or `evolve` by adding new columns), a late-data lookback re-read before each window (one refresh, none, a day or a week), the share of rejected rows above which a run fails, with an alert when one fails, and a freshness target.
**Create** runs `hops factory run analytics-silver --answers` in a Terminal tab named after the layer, which records its specification in `<name>/system.yaml` and starts Claude Code on `/hops-silver <name>`.

The build profiles the bronze tables, designs the silver tables, writes and tests the code, backfills the whole bronze history once, schedules the job and tags the silver feature groups `layer: silver`, and verifies one window.
Silver tables are feature groups, materialized, never views, and in third normal form: one table per entity or event, every column depending on its table's key alone, lookups in tables of their own, and no aggregates, which belong in gold.
Each scheduled run processes only the bronze rows that arrived in its window, `[HOPS_START_TIME, HOPS_END_TIME)`, which Hopsworks sets for every scheduled run, so the silver tables are refreshed incrementally; running a window again changes nothing.
`system.yaml` drives the layer's lifecycle, as an ML system's does: when it changes after the build (its bronze tables, tasks, engine, refresh or lifecycle), the layer's page says what changed and **Apply changes** runs `/hops-silver <name> apply`, which retags for a new lifecycle, reschedules for a new refresh, and for a changed task, engine or source writes a new version of each silver table whose content changes, backfilled from the whole bronze history, and switches the job to it; earlier versions are kept.
Every silver table records its bronze tables as its parents, so the lineage shows them; its partitioning (none, or by hour, day or week) is decided from the volume and time span of the bronze table's files; and the job is scheduled with catch-up, so windows missed while the scheduler was down are replayed.
A layer's page shows its requirements as they were filled in.
**Status** on a built layer's page reports the job's runs and each table's rows, last write against the freshness target, rejected share against the limit, and file layout, with a box for asking Claude Code anything about the report, filled in with a request to fix the problems it found; **Backfill** reprocesses every bronze row into the silver tables, running each job.
A layer's page shows its phases, the silver tables and jobs it made, the bronze tables it reads, and its tasks, with links to the layer's GitHub repository and to its dbt code in the file browser.
An analytics pipeline's silver and gold layers share one GitHub repository, `hops-<prefix>`, where the prefix is the layer's name without `-silver` or `-gold`: each layer is a directory in it, a gold layer joins the repository of the silver layer it reads, and the build uses the repository when it exists, creates it when it does not, and pushes every commit to it.
Every job has a delete icon that asks whether to also delete the feature groups only that job writes; **Add tables** adds bronze tables, each with its refresh, and describes the silver tables wanted from them, which Claude Code designs and builds with the rest.
**Delete** removes the layer from the Factory, or deletes it with its jobs, tables and directory; the tables a layer reads are never deleted.

### Build a gold analytics layer of data marts

**From Template > Analytics > Data Mart** builds a gold layer from silver tables: a Kimball dimensional model, a star or snowflake schema, for the queries the layer will serve.
The page asks for those queries, the model, the first data mart's refresh and freshness target, and the silver tables to read.
On a cluster with Platform Intelligence, **Suggest** selects the silver tables the answers so far call for, and drafts answers to the folded questions below that are still blank; change any of them as you like.
The standards every data mart follows (naming, modeling, documentation and quality, proposed and editable) and the first data mart's requirements below are folded away: anything left blank is drafted by the build from the layer's questions and the silver tables, for you to confirm, and recorded in `system.yaml`, where you can edit it later.
The first data mart is named after the layer.

A gold layer is a set of data marts, each added, changed and deleted on its own, with its own fact and dimension tables and its own jobs, `<layer>-<mart>-<refresh>`, at its own refresh.
A data mart's requirements are:

- **Business purpose**: who the analysts are, the decisions and reports it supports, and who approves its business definitions.
- **Existing tables**: the gold tables it can reuse, or new ones built from silver.
- **Row grain**: what one row represents, what identifies it, and whether rows are individual events, periodic snapshots or aggregates.
- **Metrics**: each metric's exact formula, exclusions, filters, currency and unit.
- **Freshness and changes**: the refresh and freshness target, how late arrivals, updates and deletes are processed, and whether corrections restate published results.
- **Verification**: example questions with the answers expected, in plain English; the totals that must reconcile, and with what; and how refreshes and reruns are proven correct. The build runs every check after the backfill and again after a refresh, records the results, and does not mark the mart built until each passes.
- **Quality and access**: the invariants to test, what happens when a check fails (fail the run, quarantine the failing rows, or warn), who may read which rows and columns, and the projects it is shared with.
- **Dashboards**: in plain text, the dashboards to build from the mart: for each, who reads it, the questions it answers, and the charts and filters wanted. Optional.

**Create** runs `hops factory run analytics-gold --answers` and starts Claude Code on `/hops-gold <name>`, which builds each mart: its requirements, the design of its facts and dimensions (a dimension used by several marts is built once and shared), the dbt models with their tests, the backfill with the verification, the schedule and tags (`layer: gold`, the silver tables as parents), a verified refresh, and last the Superset dashboards the mart asks for, each over its gold tables and checked against the mart's verified numbers.
The layer's page shows each mart with its phases, tables, jobs, verification results and links to its dashboards: **Edit** changes its requirements and applies the change, **Add data mart** adds one, and deleting a mart deletes its jobs and, if asked, its tables that no other mart lists.

```bash
hops factory run analytics-bronze --preset clickstream-example  # build the example bronze layer of generated data
hops factory run analytics-silver [--answers answers.json]   # record a silver layer and build it with Claude Code
hops factory run analytics-gold [--answers answers.json]     # record a gold layer and its first data mart
hops factory run analytics-gold <layer> --change add-mart [--answers mart.json]     # add a data mart to a gold layer
hops factory run analytics-gold <layer> --change edit-mart [--answers mart.json]    # change a data mart's requirements
hops factory run analytics-gold <layer> --change delete-mart  # delete a data mart's jobs, and if asked its own tables
hops factory run analytics-gold <layer> --change delete-job   # delete one job, and if asked the tables only it writes
hops factory run analytics-silver <layer> --change add-tables [--answers new.json]  # add bronze tables to a silver layer
hops factory system status <layer>                  # write the layer's health report, status/report.html
hops job run <job> --start-time 1970-01-01 --end-time <now> --wait  # backfill: recompute a job's tables from the whole history
hops factory system delete <layer> --assets         # delete the layer, its jobs and tables; never what it reads
```

A change to a built system, a layer's or any other, is one of its factory's `changes`: **Change** on the system's page lists them, and the layer pages' **Add data mart**, **Edit**, **Add tables** and delete icons open them.
Each opens the change's form; saving records the request in the system's `system.yaml` (`changes`, `status: pending`) with `hops factory run <factory> <system> --change <id>`, and resumes the build in a Terminal tab, which carries out the pending requests first.
A build deletes jobs and feature groups only with `hops factory system delete-assets`, which refuses a table the system reads or one of a lower analytics layer, anything another system names, and anything this system's `system.yaml` does not record or its name does not carry.
A table with several versions needs `NAME:VERSION`.

### Build a data pipeline

**From Template > Analytics > Data pipeline** builds one scheduled pipeline that reads data sources, transforms them and writes the results to feature groups or files.
The form asks for its name, the repository, the engine (PySpark, DuckDB, Polars, or dbt on Trino), and in your own words its data sources, its transformations and its outputs, with how often it runs.
**Create** runs `hops factory run analytics-pipeline --answers` in a Terminal tab named after the pipeline and starts Claude Code on `/hops-factory-analytics-pipeline <name>`; the page opens the pipeline with the chat beside it.

The requirements are settled in the form's chat before the pipeline is created, as for every factory, including how much history to backfill, alerting and a dashboard to inspect the outputs (Superset, a custom dashboard app, or none).
The build's first phase does not ask them again: it profiles the sources and decides the technical details with best practice, the exact sources and joins, output keys, the incremental window, quality rules, the backfill and the alerts (failed and killed runs as critical and long-running ones as a warning, no alert per success, a warning when a run writes nothing or breaks its quality rules), as the chat's notes say or by default, and asks only when something essential is missing.

The pipeline's `system.yaml` holds only a `features` block, the feature pipeline section an ML system has, with no training or inference pipeline:

```yaml
features:
  pipelines:
    - name: orders
      engine: polars
      reads: [{feature_group: raw_orders, version: 1}, {data_source: crm, table: customers}]
      transformations: [drop test orders, join customers on customer_id, revenue per customer and day]
      writes: [{feature_group: orders_daily, version: 1, primary_key: [customer_id], event_time: day}]
      quality: {max_null_pct: 5, not_null: [customer_id, day]}
      backfill: {last: 30d}
      alerts: {receiver: {name: data-oncall, slack: ["#data-alerts"]}, on: [{status: failed, severity: critical}]}
      job: {name: orders-pipeline-orders, schedule: {cron: "0 0 2 * * ?"}}
dashboard: {kind: superset, dashboards: [{name: Orders, url: <url>}]}
```

The build then writes and tests the code, backfills the days or hours you asked for, schedules the job, sets up its alerts, builds the dashboard, which the system's **App** view shows, and verifies one run with `hops factory system status`.
A Polars or DuckDB pipeline is a Python job that never starts a Spark job: the feature groups it writes have statistics off.

### Ingest data with dlt

**From Template > Analytics > Data ingestion** copies data from databases, warehouses, object stores, SaaS apps and REST APIs into feature groups with dlt (DLTHub), on a schedule.
Its chat settles the ingestion with you in rounds until you say it is final.
Say where your data is and what should land in Hopsworks, and the chat fills in the data sources: each with its name, its kind, where it is, the tables to ingest, and whether it is available for real-time ML, which also loads the online feature store.
For a data source the project already has, the chat lists its tables and asks which to ingest; a new one is created.
**Credentials** takes the passwords, keys and tokens the new data sources need, each as a name, such as `CRM_PASSWORD`, and a hidden value: on **Create** each is saved as a private variable of your account, the build stores it in its data source, which keeps it as Hopsworks keeps every data source's secrets, and then deletes the variable; only the names reach `system.yaml` and the chat.

The chat previews each table and suggests, with its reason, the columns not to ingest, the columns to pseudonymize, which keep a keyed hash of each value so joins still work, and the rows to filter out.
For each table the chat finds, from the source, the primary key and the event time, which become the feature group's, and whether the table is append-only: rows only added, never updated or deleted, as in events, logs and transactions, which are written with plain appends, much faster than the upserts a table whose rows change needs.
It estimates each table's volume, in total and per day, and proposes partitioning and ordering only where it pays: none for a small table, a partition on the event time's hour, day or week for a large table written by time, and ordering by key for an entity table, in the format's own terms (a partition column or liquid clustering for Delta Lake, hidden partitioning with a sort order or z-order for Iceberg, partitioning with z-order for Hudi).
**Tables, columns and rows** holds those choices and the transformations applied to every table; every column is cast to a type feature groups hold offline (Hive) and online (MySQL), and the default transformations make each table a valid feature group: column names as lowercase snake_case of at most 63 characters, timestamps in UTC, nested JSON flattened, and one non-null primary key per row.
No load-time column is added: every write is a commit, whose time the table format keeps.
**Schedule and history** sets how often it runs, whether to backfill all history, a window from a start to an end time, or nothing, and how rows arrive where a table does not say: append-only, changing (upserted by primary key), or replaced each run.
**Storage and inspection** sets the table format, Delta Lake by default, Apache Iceberg or Apache Hudi, a Superset dashboard to inspect the ingested data, and whether the tables are tagged as bronze for a silver layer.

The build creates the data sources and one feature group per table with its primary key and event time, then decides how the ingestion runs: the ingestion jobs Hopsworks runs in the shared `dlthub-ingestion-pipeline` environment by default, with a transform script for the transformations a column mapping cannot do, or its own dlt program when the source needs it.
It clones the environment, as `<name>-dlt`, only when the ingestion needs a Python library the shared environment lacks.
It records the result in `system.yaml`:

```yaml
ingestion:
  sources:
    - name: crm
      kind: sql
      reused: false
      credentials: [CRM_PASSWORD]
      tables:
        - source: public.customers
          ingested: {feature_group: crm_customers, version: 1}
          primary_key: [customer_id]
          online: true
          write_mode: merge
          cursor: updated_at
  environment: {name: dlthub-ingestion-pipeline, cloned: false}
  program: transform
  job: {name: crm-ingestion-ingest, type: ingestion, schedule: {cron: "0 0 2 * * ?"}}
```

The chat stays open while it builds: it shows the rows each table loaded, with the dropped and pseudonymized columns as they are, and asks whether they are right before it schedules the job, builds the dashboard and verifies a run against the source's row counts.

### Build an ontology and text-to-SQL app

The `ontology` factory builds an ontology over the project's feature groups and the tables of its SQL data sources, and an app that answers questions about their data through the Hopsworks [semantic layer][semantic-layer-overview].
A data source's tables are mounted as external feature groups and read through the project's [Trino catalog][trino-catalogs] of the data source; cached, stream and external feature groups are picked directly.
Glossaries, guides and other files of the project are indexed for search: read into passages, embedded and stored in feature groups of the system; what the glossaries and guides state goes into the ontology with a citation of the passage that states it ([Documents of an ontology][documents-of-an-ontology]).
The chat answers from them too, citing the documents, alone or beside a query's result.
Its jobs compile the feature groups into business terms: concepts such as Customer or Order Line, with descriptions and synonyms, mapped to tables, columns and joins.
They also generate the system's semantic project: a dataset per feature group, with its key, its relationships and its metrics.
Members review and edit the terms in the app, and its chat answers a question with a query of the semantic project: the metrics, group-bys, filters and time range it asked for, the MetricFlow SQL it sent, the SQL the semantic layer compiled, and the rows.
A question no metric answers gets a drafted metric, which the member who asked confirms to add it to the semantic project.
The ontology is a [relate](https://github.com/relatedb/relate) graph store, which jobs, apps, agents and terminals also read with Cypher.

**From Template > Analytics > Auto Ontology for Text2SQL/Search** opens the factory's form, and **From Template > Analytics > Blueprints > Example: sales database** opens it filled in for the sales example.
The factory needs [Platform Intelligence][llm-gateway-platform-intelligence] in the project: where the project cannot use it, for example because it has no default LLM, the factory and its blueprints are greyed out, its form says why instead of opening, `hops factory run ontology` stops before asking anything with the same reason, and Hopsworks refuses to register a new system of it with error code `150132`.
From a terminal:

```bash
hops factory run ontology                        # answer the form's questions in the terminal
hops factory run ontology --preset wwi-example   # the sales example, named sales-ontology
```

Both start Claude Code on `/hops-factory-ontology <name>` in the system's directory, which builds the system phase by phase.
A project can hold several ontology systems, and each one builds:

| Part | Name |
| --- | --- |
| Python environment | `python-agent-pipeline` when its image ships the ontology app at the commit the build pins; otherwise `ontology-<commit>`, a clone of it with the app installed, where `<commit>` is the first 8 characters of that commit |
| App: the HTTP API, the web UI and the chat's answers | `<name>`, a custom app in that environment |
| Chat agent: an agent deployment that serves the chat, with its chat app | `<name without hyphens>agent`, in that environment, and `<agent>_chat`, whose page is in `Resources/chat-apps/<agent>_chat` ([The chat's conversation][the-chats-conversation]) |
| The ontology: a relate graph store, with the generations of it that the store keeps | `checkpoint-<id>` directories in `relate/graph/`, in the system's directory |
| The ontology's vectors: a relate store derived from the graph, which the chat and the search read | `checkpoint-<id>` directories in `relate/vectors/`, in the system's directory |
| The project's copy of the ontology, which every member reads | a `checkpoint-<generation>-v<version>-<id>` directory in `Resources/ontology/<name>/graph/` |
| The semantic project | `<name_>`, or the name the form gives, with its definitions in `Resources/ontology/<name>/semantic/`; or an existing semantic project of the project, which the system adopts ([The semantic project of an ontology][the-semantic-project-of-an-ontology]) |
| App tables: conversations, settings, drafted metrics, and the history that accepts the ontology's generations | `<table prefix><table>`, in the project's online database |
| Jobs, in that environment | `<name>-ingest`, `<name>-compile`, `<name>-embed`, `<name>-reset`, `<name>-resolve`, `<name>-documents` for a system with documents, and `<name>-translate` for an app in another language than English |
| The app's own text in its language, for an app in another language than English | `ui/messages.<language>.json`, in the system's directory |
| Trino catalogs, one per data source, when the project has none | `<project>__<data source>` |
| External feature groups over the data sources' tables that no feature group reads yet | named after each table |
| Online feature groups of documents, for a system with documents | `<name_>_documents` (one row per file), `<name_>_passages` (the passages and their embeddings), `<name_>_document_pages` (the PDF pages without text), each version 1 |
| Online feature groups of entity resolution, for each term with certified entity columns | `<name_>_<term>_<key>_entity_alias` (the spellings), `<name_>_<term>_<key>_entity_vectors` (their embeddings); `<key>` is 8 hex digits of the term's id |
| Models in the Model Registry, only for models set to local, taken from the registry or imported from Hugging Face | `Nemotron_3_5_Embed_1B_BF16`, `NVIDIA_Nemotron_3_5_Lightning_30B_A3B_FP8` |
| vLLM deployments, only for models set to local | `nemotronembed`, `nemotronllm` |
| The embedding model on CPU, the default, taken from the Model Registry or imported from Hugging Face, which the app and each job load themselves | `multilingual_e5_base`, `multilingual_e5_small`, or a model you saved into the Model Registry |
| A Python deployment of the embedding model on CPU, only when it is set to run on a deployment | `multilingual_e5_base` as `e5baseembed`, `multilingual_e5_small` as `e5smallembed`, or a model you saved into the Model Registry as `mr<name>embed`, in the environment `ontology-embedding`, a clone of `python-agent-pipeline` |

`<name_>` is the name with hyphens replaced by underscores, and `<table prefix>` is the app's table prefix.
The cloned environment, the models and the deployments are shared by the project's ontology systems: a second system reuses those the first one made, and a system takes models into the Model Registry only for the models set to local and the embedding model on CPU, and makes deployments only for the models set to local and an embedding model on a CPU deployment.
The vectors store holds vectors of the dimension chosen in the form, 2048 with a local embedding model, and with an embedding model on CPU the size it returns, 768 for e5-base and 384 for e5-small, compared by cosine similarity.
The system's directory goes in the folder the form's **Location** names, your home folder by default, or, from the CLI, in the folder `hops factory run ontology` runs in.
The member who builds the system is its owner.
The directory holds `ontology.yaml`, the system's configuration and the only file written from the answers, `system.yaml`, the record of what the system built, the launchers of the app (`app.py`) and of the jobs (`jobs/`), which run the ontology app installed in the system's environment, the graph store, `relate/graph/`, and the vectors store, `relate/vectors/`.
The vectors store holds the text each object was embedded as, the columns' sample values included, so it is never copied to the project's copy.

#### Before you build an ontology

- **Sources**: a data source is a data source of the project with SHARED credentials whose type Trino reads, such as MySQL or PostgreSQL ([SQL][how-to-set-up-an-sql-data-source]); its tables are mounted as external feature groups.
  The build refuses a data source with PROVIDED credentials, because its catalog would be private to one member and the semantic layer does not read a private catalog, and one whose type Hopsworks cannot create a Trino catalog for.
  A feature group of the project, cached, stream or external, can be a source on its own.
- **The semantic layer and Trino**: both must be switched on in the cluster; the build checks them first.
- **A Trino catalog per data source**: the build uses the project's catalog created from the data source, or creates one, which needs a Data owner.
  On a cluster with dynamic catalogs a new catalog answers within about a minute; on one with static catalogs it is loaded only at Trino's next restart ([When the catalog goes live][when-the-catalog-goes-live]), and the build stops until then.
- **Models, LLMs on the LLM gateway and the embedding model on CPU by default**: the system uses an LLM, for SQL generation, compilation and the chat agent, a fast LLM, for descriptions, personal data detection, foreign key suggestions, follow-up questions and charts, and an embedding model.
  By default both LLMs are models on the project's [LLM gateway][llm-gateway], one OpenAI-compatible endpoint per project, where a cluster administrator registers external providers, such as OpenAI, with their keys and grants their models to projects, and a Data owner may register providers for the project, and the embedding model runs on CPU in the app and its jobs.
  The form picks each LLM from the project's models: the project's default model (the form's default), a provider's model named `<provider>/<model>` after the provider's name as it was registered, such as `openai/gpt-5.4` for the LLM and `openai/gpt-5.4-mini` for the fast LLM, or a vLLM deployment of the project.
  An embedding model on the gateway is named the same way, such as `openai/text-embedding-3-small` with the **Embedding dimension** 1024.
  The app and the jobs call the gateway with their own Hopsworks credentials, so no API key is set in the project, the app or your account.
  The build checks the gateway first, and the app and the jobs refuse to start without it: when the gateway is not available, is switched off for the project, or does not serve a model, ask a cluster administrator to register the provider under **Cluster settings > LLM Providers** and grant its models to the project, or a Data owner to register a provider for the project, and a Data owner to switch the LLM gateway on, or set the project's default model, in the project's settings, under **LLM gateway**.
  The gateway routes a request by its model name, so an embedding model is registered like a chat model, with the chat capability.
  Hopsworks sets a member's account variables in every job and app that member starts, and a scheduled run starts as its job's creator.
  The embeddings endpoint must return vectors of the dimension chosen in the form.
- **A GPU, for local models**: a site that keeps its data in the cluster sets the models to local, and the LLM, which serves both LLM roles, and the embedding model run as two vLLM deployments that share one GPU, each requesting one `nvidia.com/gpu`.
  This needs the NVIDIA device plugin on the GPU node configured for time-slicing with `replicas: 2` and `renameByDefault: false`; neither the Helm chart nor Hopsworks configures it.
  The LLM takes 80% of the GPU's memory and the embedding model 12%, and the LLM's checkpoint, which the build takes from the Model Registry or downloads from Hugging Face, is about 32 GB.
  A local embedding model returns 2048 dimensions, whatever the form's **Embedding dimension**.
  A Hugging Face token is needed only when Hugging Face asks for a login or a license acceptance.
- **CPU, for the embedding model, the default**: the embedding model is `intfloat/multilingual-e5-base` (768 dimensions, for English and other languages such as Swedish, the default), `intfloat/multilingual-e5-small` (384 dimensions, for English-only sites or little CPU), or a sentence-transformers model already in the project's Model Registry, taken from the Model Registry and run on CPU, with no GPU and no endpoint outside the project.
  By default the app and its jobs load it in their own processes, with the CPU PyTorch and sentence-transformers of the `python-agent-pipeline` image, which their environment is or was cloned from.
  The app loads one copy as it starts, which its chat serves every question from, and each job loads its own copy while it runs.
  On 2 cores, e5-base embeds about 5 texts per second, so the first build of a catalog of 36,000 objects takes 1.9 to 2.6 hours in the ingest job, and e5-small 24 to 44 minutes; later builds embed only what changed, and one question takes about 35 ms.
  For a large catalog, or several systems in one project, set **Embedding model** to a Python deployment instead: one deployment in a clone of `python-agent-pipeline` serves the model to every system of the project, with instances of 2 cores and 3 GB, of which e5-base takes about 1.3 GB, one always up and up to four while a first build keeps them busy.
  Either way its vectors have the model's size whatever the form's **Embedding dimension**.
- **A cluster without internet access, for models the project runs itself**: each such model, the embedding model on CPU among them, must already be in the project's Model Registry, as [Models from the Model Registry][ontology-models-from-the-model-registry] says.
  In an [air-gapped install][private-registry] the LLM gateway, the default for both LLMs, serves models hosted in Hopsworks, an embedding model among them.
- **`hopsable_proxy_enabled`, for a client with an API key**: `hops ontology` and the MCP tools reach the app with a proxy token.
  In a Terminal, Hopsworks mints it for the member's session with no cluster setting.
  For a client that logs in with an API key, it mints the token only when the cluster variable `hopsable_proxy_enabled` is `true` (`hopsworks.variables.hopsable_proxy_enabled` in the Helm values, `false` by default); otherwise it refuses the token with error code `120012`.
  The build, the app and its chat need none of it: on such a cluster the build reads the graph from the project's copy, as `hops ontology checkpoint` then does, and asks its verification questions through the chat agent.
  The app's pages in Hopsworks do not need it.
- **Your home folder**: build the system in your home folder, which no other member can read: keep the form's **Location** on **My home folder**, or run `hops factory run ontology` in it from the CLI.
  The graph store and the vectors store in the system's directory hold the columns' sample values, which a shared folder, such as one in `Resources`, shows to every member who can read it.
- **A Data owner**: only a Data owner of the project builds the system, since its app queries the semantic layer as each member who opens it, see [Query from an app][semantic-apps-create].
  `hops factory run ontology`, and **Create** on the form, which runs it, refuse anyone else before asking anything, with a message that names the factory and the project.
  The sales example also creates tables and a catalog, the ingest job reads a data source's declared keys only in a Data owner's run, and deleting a system's assets needs a Data owner.

#### Models from the Model Registry { #ontology-models-from-the-model-registry }

Every model the project runs itself, the local models and the embedding model on CPU, comes from the project's Model Registry when a version of it is there under its registry name:

| Model | Registry name | Repository and revision |
| --- | --- | --- |
| Multilingual E5 base | `multilingual_e5_base` | `intfloat/multilingual-e5-base` at `d128750597153bb5987e10b1c3493a34e5a4502a` |
| Multilingual E5 small | `multilingual_e5_small` | `intfloat/multilingual-e5-small` at `614241f622f53c4eeff9890bdc4f31cfecc418b3` |
| Nemotron 3.5 Embed 1B | `Nemotron_3_5_Embed_1B_BF16` | `nvidia/Nemotron-3.5-Embed-1B-BF16` at `e24ca1e346bcc53572bd7bdc02b3e8ebf66c197c` |
| Nemotron 3.5 Lightning 30B (FP8) | `NVIDIA_Nemotron_3_5_Lightning_30B_A3B_FP8` | `RedHatAI/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-FP8` at `bff279eb543e15f7c0e3f922661e66a1b78ac2e0` |

The build takes the version whose description names the revision, else the newest version under the name, and then says that the model's revision is not verified.
Only when the registry has no version does it download the model from Hugging Face, after checking that the cluster reaches `huggingface.co`.
A cluster that cannot, such as an [air-gapped install][private-registry], stops at **Models from the Model Registry, and their deployments** and names the model that is missing; nothing after that phase runs until the model is in the Model Registry, or you choose another model, such as an embedding model on the LLM gateway.

To put a model into the Model Registry by hand, download its directory at the revision on a machine with internet access, here e5-base without the copies of its weights in other formats:

```python
from huggingface_hub import snapshot_download


snapshot_download(
    "intfloat/multilingual-e5-base",
    revision="d128750597153bb5987e10b1c3493a34e5a4502a",
    local_dir="multilingual-e5-base",
    ignore_patterns=["onnx/*", "openvino/*", "pytorch_model.bin"],
)
```

Bring the directory into the project, such as into `Resources/multilingual-e5-base`, and save it as a Python model under the registry name, with the repository and the revision in its description, from a Jupyter notebook or a terminal of the project:

```python
import hopsworks


mr = hopsworks.login().get_model_registry()
model = mr.python.create_model(
    "multilingual_e5_base",
    description=(
        "intfloat/multilingual-e5-base at revision "
        "d128750597153bb5987e10b1c3493a34e5a4502a"
    ),
)
model.save("Resources/multilingual-e5-base")  # moves the directory into the registry
```

Then ask the system's chat to continue the build, or run `hops factory run ontology <name>`: it starts again at the models phase.
To choose another model instead, say so in the system's chat, which changes the system's answers in `system.yaml`.

**Another embedding model on CPU**: set **Embedding model on CPU** to **A sentence-transformers model already in this project's Model Registry**, and fill in **Embedding model in the Model Registry**, the name it was saved under, **Its version in the Model Registry**, empty for the newest, and **Its query prefix** and **Its passage prefix**, the text the model expects before a question and before a stored text, empty for none (e5's are `query:` and `passage:`, each followed by a space, which the build adds after a closing colon).
Save it as above, as a sentence-transformers model directory under a name you choose; the build never downloads it.
The app and the jobs load it on CPU, or, with **Embedding model** set to a Python deployment, the build deploys it as `mr<name>embed`, with the name's letters and digits in lowercase, at most 24; the vectors take the size the model returns.
As with the e5 models, entity resolution never joins two spellings on the similarity of their embeddings alone, since no threshold was measured for the model.

#### The ontology form

- **Basics**: **Name**, which is also the system's directory, the app's name, the prefix of its jobs, feature groups and tables, and, as `hops-<name>`, its new GitHub repository; **Create new GitHub repo**; **Who asks questions, and about what?**, such as "sales managers ask about orders, customers and stock levels", from which the build draws its test questions; and **UI language**, English (the default), French, Spanish, German or Italian, the language of the app's own text ([The language of the ontology app][the-language-of-the-ontology-app]). The form preselects the first of your browser's languages that is one of the five, with a line under the field that says so, and English otherwise; a draft or a blueprint's answer replaces it, and `hops factory run` offers English.
- **Sources**: **Data sources**, one entry per data source, with **Data source name**, **Tables**, a comma-separated list of table names or empty for every table the data source lists, **Leave out**, comma-separated names or patterns such as `tmp_*` that every table leaves out, and **Database**, only when the data source lists several databases; **Feature groups**, picked each at a version; **Every feature group of the project**, instead of the picked ones; and **Leave out feature groups**, comma-separated names or patterns that every feature group leaves out.
- **Documents**, collapsed: **Documents**, the files and directories of the project to index for search, each with what it is, a glossary, a guide or processes, both, a policy, or other ([Choose the documents][choose-the-documents]); **Scan PDF pages without text**, off by default; and **Language of the documents**, such as `sv` or `en`.
- **Semantic project**, collapsed: **Semantic project**, a new one, named `<name_>` or as you type it, or one of the project's own semantic projects ([The semantic project of an ontology][the-semantic-project-of-an-ontology]); **Builds served**, **Each valid build** (the default, the semantic layer's `FOLLOW` mode) or **Only a build a Data owner promotes** (`PINNED`), for a new project only; and **Describe new mounts with Platform Intelligence**, on by default, which samples up to 50 rows per new table before personal-data detection, for the project's default LLM, which Platform Intelligence calls, to write the feature descriptions ([Sources of an ontology][sources-of-an-ontology]).
- **Models**, collapsed: **LLM, for SQL generation, compilation and the chat agent**, a model on the project's LLM gateway (the default) or Nemotron 3.5 Lightning 30B (FP8) served in the project with vLLM, and **LLM on the LLM gateway**, picked from the project's models, the project's default model by default; **Fast LLM, for descriptions, personal data detection, follow-up questions and charts**, the same choices with the same vLLM deployment as a local LLM, and **Fast LLM on the LLM gateway**, picked the same way; **Vision model, for scanned pages**, empty for the LLM itself; **Embedding model**, a sentence-transformers model on CPU in the app and its jobs (the default), the same model on a Python deployment of the project, a model on the LLM gateway, or Nemotron 3.5 Embed 1B served in the project with vLLM, and **Embedding model on the LLM gateway**, `openai/text-embedding-3-small` by default; **Embedding model on CPU**, `intfloat/multilingual-e5-base` (the default), `intfloat/multilingual-e5-small`, or a sentence-transformers model already in the project's Model Registry, with **Embedding model in the Model Registry**, **Its version in the Model Registry**, **Its query prefix** and **Its passage prefix**; **Embedding dimension**, 1024 (the default) or 2048, the local model's only size; and the **Hugging Face token**.
- **Schedule**, collapsed: when ingest and compile run, **Every day** (the default, at 02:00 and 03:00 UTC), **Every week** (Mondays at the same times) or **Only when started by hand or from the app**; and **Detect personal data**, off by default, which tags the columns that hold personal data and leaves their sample values out of the catalog and the embeddings.

The build runs these phases, and records what each one checked and made in the system's `system.yaml`:

| Phase | What the build does |
| --- | --- |
| Check the sources and write ontology.yaml | Checks that the semantic layer and Trino are on, that every data source exists, has SHARED credentials, a type Trino reads and a catalog or a builder who may create one, that every picked feature group exists, that `Resources` is editable by members when you are a Data scientist, that every file and directory of **Documents** exists and is one the documents job may read, that an existing semantic project chosen is a dbt project no other system writes, and that the LLM gateway serves the project each model set to it, estimates from the documents' sizes how long their first run takes, then writes `ontology.yaml` |
| Python environment with the ontology app | Uses `python-agent-pipeline` when its image ships the ontology app of its release line; otherwise clones it and installs the app into the clone from GitHub, which needs internet access, or reuses the clone another ontology system made |
| Models from the Model Registry, and their deployments | Takes the embedding model on CPU from the Model Registry, or imports it from Hugging Face at a pinned revision, and checks with a job that the system's environment loads it and how many dimensions it returns, deploying nothing; on a Python deployment, also clones `python-agent-pipeline` and deploys the model with its predictor; takes or imports each local model and deploys it with vLLM; reuses what another ontology system made; stops when a model is neither in the Model Registry nor downloadable; skipped when no model is local and the embedding model is on the LLM gateway |
| Ontology app | Creates the app; for a UI language other than English, creates `<name>-translate` and runs it, which translates the app's own text with the system's LLM; then starts the app, which creates its tables |
| Jobs, catalogs, keys and mounts, and ingest | Creates the five jobs, schedules ingest and compile, and runs ingest, whose first stage finds or creates each data source's catalog, reads the tables' keys and mounts the tables |
| Read the documents into passages | Waits for the compile run that ingest started, creates and schedules `<name>-documents`, and runs it: it reads the documents, extracts what they state, and starts compile when that changed a term or a description; checks that its run report names no failed file and no refused scan; skipped without documents |
| Compile the ontology and its semantic project | Waits for the compile run that ingest or the documents job started, or runs one, and runs embed, then checks that `hops ontology checkpoint` names a newer generation, that every table has a term except one whose columns are all foreign keys, that the semantic project serves a valid build whose metrics the graph mirrors, and that the vectors store was built for that generation |
| Verify | Asks three questions drawn from **Who asks questions, and about what?**, or the sales example's five, and with documents one question they answer, whose answer must cite a passage; records each answer, its semantic query, its SQL and its time in `system.yaml`, and runs `hops factory system status` |

Compiling sends many LLM calls to both LLMs: with OpenAI's `gpt-5.4-mini` as both it takes about a minute for the sales example's six tables, and on one GPU tens of minutes for a few dozen tables.

`--preset wwi-example`, or **Blueprints > Example: sales database**, builds the system `sales-ontology` over generated data.
Its first phase runs a script that creates six tables, `sales_state_provinces`, `sales_cities`, `sales_customers`, `sales_products`, `sales_orders` and `sales_order_lines`, in the project's online database, fills them from a fixed seed, and creates the MySQL data source `sales_mysql` over them with SHARED credentials, the system's only source, with the six tables named.
The tables carry the `sales_` prefix because a member can create tables only in the project's online database, not in a database of their own.
Its last phase asks five questions and compares each answer with the one the data gives:

| Question | Answer |
| --- | --- |
| How many orders were placed in March 2025? | 14 |
| What was the total revenue of delivered orders? | 107467.00 |
| Which state has the most customers, and how many? | Georgia, with 7 |
| Which products have fewer than 20 units in stock? | Build your own robot kit, Office desk toy, Ride on toy sedan car |
| Which salesperson brought in the most revenue from delivered orders, and how much? | Archer Lamble, with 33722.00 |

#### Sources of an ontology

The form's answers become the `sources` of `ontology.yaml`, schema version 2:

```yaml
sources:
  - data_source: sales_mysql
    tables: all                  # or a list: [sales_orders, sales_order_lines]
    exclude: [tmp_*, sales_backup_*]
  - feature_groups:              # or: feature_groups: all, with exclude
      - {name: web_events, version: 2}
semantic_project:
  name: sales_ontology
  mode: FOLLOW                   # or PINNED
```

`exclude` goes only with `tables: all` or `feature_groups: all`, and matches names with the shell's patterns: `*`, `?` and `[...]`.
`feature_groups: all` takes every cached, stream and external feature group of the feature store, but those of agents and of ontology systems.

`tables: all` over the project's own online database leaves out the tables of apps, the tables of agents and deployments, and the platform's own tables.
There it reads a feature group's online table as that feature group, through its offline table, and mounts it no second time; and, unless `ontology.yaml` names feature groups itself, it stands for `feature_groups: all` too.
A table named in a list that is the online table of a feature group is also read as that feature group.

The ingest job's first stage, the sources stage, turns each data source into feature groups before the job takes the ontology's writer, so a wait for a catalog never blocks the app's edits:

1. **The catalog.** It uses the project's Trino catalog created from the data source, or creates one, and waits, up to five minutes, until a statement on it answers, since the catalog's status lags behind it.
   On a cluster with static catalogs it creates the catalog and stops with the time of Trino's next restart, after which the build resumes; an administrator can apply the catalog sooner, and the build never restarts Trino.
   In a Data scientist's run, with no catalog yet, it stops and says that a Data owner has to create one.
2. **The keys**, before mounting, since a feature group's primary key cannot change: the source's declared keys, read through the catalog for MySQL, MariaDB and PostgreSQL in a Data owner's run, else Platform Intelligence's suggestion where it is on, else a column named like a key.
   A key is kept only when a probe through the catalog shows it unique and never null; a table without one is mounted without a key, and nothing joins to it.
   The declared foreign keys are kept for compile's joins.
3. **The mounts.** Each selected table that no feature group reads yet is mounted as an external feature group named after the table, its features named after the columns with the types Trino reports, without statistics, and with an event time only when the suggested one is a date or timestamp column.
   A column whose name is not a valid feature name is mounted under a valid one, and gets no field in the semantic project.
   With **Describe new mounts with Platform Intelligence**, which is on by default, the stage samples up to 50 rows per new table before personal-data detection, for the project's default LLM to write the feature descriptions through the project's LLM Gateway.
   To send no rows, clear it in the form before the build, or set `describe_tables: false` in the system's `ontology.yaml`, which the next ingest reads; a table mounted then takes its feature descriptions from the source's column comments.
4. **What it found.** A table some feature group already reads is read through that feature group, as it is.
   The system extends only the mounts it created: a column the source gained is added to them, and a changed key or type stops the stage, since it needs a new version of the feature group.

The stage records each catalog and each mount in `system.yaml`, under `sources.catalogs` and `sources.mounts`, with `created: true` for what it made and `created: false` for what it found; deleting the system deletes only what it created.
A source `ontology.yaml` no longer names is removed from the ontology at the next ingest.
While a column of a feature group is tagged as personal data, the ingest job keeps the keyword `pii` on the feature group, and it removes only a `pii` keyword it added.
Tagging a column as personal data also deletes the sample values the ontology keeps of it, and removing the tag does not bring them back: compile reads values only from new and changed tables.
Detection classifies a column again only when its name, its table or its description changes, or when the detection rules change with an upgrade; the next ingest then classifies those columns once, and leaves the others alone.
A new decision can tag a column as personal data, and never removes a tag.
A tag a member removes from a column stays removed: detection still classifies the column but no longer tags it, until a member tags it again.
A removal made before the ontology recorded removals is not known, so the first ingest after such an upgrade can tag that column once more; removing the tag again then lasts.
Compile fills an empty description of a feature group, and of a feature, at most 256 characters, with the one it generated, on the mounts the system found as well as on those it created; a description someone wrote in Hopsworks is never overwritten, and is what the next ingest reads.

#### Documents of an ontology

A system indexes documents of its project for search, files and directories, each a `documents` entry of `ontology.yaml`, which the form's **Documents** field writes ([Choose the documents][choose-the-documents]) and the app's **Data** page adds to ([Index documents from the app][index-documents-from-the-app]):

```yaml
language: sv                           # optional: the system's language; taken from the documents when absent
documents:
  - path: Resources/handbooks          # a directory, read with its subdirectories, or one file
    kinds: [glossary, guide]           # required: glossary, guide, both, policy, other alone, or auto alone for the app to classify
    scan: false                        # read PDF pages without text with the vision model
    include: ["*.pdf", "*.docx"]       # optional patterns below the directory; every file when absent
    exclude: ["drafts/*", "old_returns.pdf"]   # optional
    removed: ["old_returns.pdf"]       # written by the app's Remove: the exclude patterns it added
    added_by: curator                  # written by the app for an entry a member other than the owner added
    language: sv                       # optional
  - path: Resources/handbooks/codes.xlsx
    kinds: [glossary]
  - path: Resources/wwi_documents/notices
    kinds: [other]                     # only indexed for search
    recursive: false                   # the directory's own files, none of its subdirectories
llm:
  mode: gateway
  model: openai/gpt-5.4
  vision_model: null                   # the model that reads scanned pages; null for llm's model
```

`include` and `exclude` match a file's path below the entry's directory with the shell's patterns, where `*` also matches `/`.
`removed` lists the `exclude` patterns that removing documents in the app added ([Remove documents][remove-documents]), which adding the files again takes back; an `exclude` pattern it does not list was written by a person and stays.
A directory is read with its subdirectories unless its entry says `recursive: false`, and then only the files directly in it.
A file two entries cover belongs to the entry with the longer path, so a file named on its own wins over its directory.

Every file an entry covers in a format the documents job reads, listed below, is indexed for search: its text is split into passages, which are embedded and stored in the system's passages feature group, where the app's chat searches them and cites them in its answers.
The Data owners and Data scientists of the project can search and read the passages.
Glossaries, guides and policies are also read for terms, processes, roles and rules; a file of kind `other` is only indexed.

The kind says what the ontology takes from a document, and is your word: **Classify** only proposes one, which you keep or change:

| Kind | What it is | What the ontology takes from it |
| --- | --- | --- |
| `glossary` | A glossary, a code list or a data dictionary | Terms with their definitions, synonyms and codes, acronyms, and from a data dictionary the descriptions of the system's tables and columns |
| `guide` | A how-to or handbook | Processes with their steps, the roles that perform them and the systems they use, and business rules |
| `policy` | A policy, a regulation or house rules | What a guide gives, and its business rules bind every answer of the chat agent ([Context files of an ontology][context-files-of-an-ontology]) |
| `other` | Any other text the chat should search, such as notices | Nothing: its passages are searched and cited, and nothing is extracted from them |

A file can be both, `kinds: [glossary, guide]`; `other` stands alone, and `[other, guide]` is refused.
An entry with `kinds: [auto]`, alone, which the build writes for an item left without a kind, is classified by the first documents run from the beginning of its files' text, before they are read; the run keeps the kinds it chose, and the owner changes a document's kinds in the app's **Data > Documents**.

The `<name>-documents` job reads the entries' files through the dataset API, as the member who runs it:

| Format | What is read |
| --- | --- |
| PDF (`.pdf`) | Each page's text layer, under the headings of its outline |
| Word (`.docx`) | Headings, paragraphs, lists and tables; not headers, footers or text boxes |
| Excel (`.xlsx`) | Each sheet as a table under its first non-empty row |
| PowerPoint (`.pptx`) | Each slide's text frames and tables in order, under the slide's number and title, then its speaker notes; not charts, pictures or SmartArt |
| Markdown (`.md`, `.markdown`) | Headings, paragraphs, lists, tables and code blocks |
| Text (`.txt`) | Paragraphs |

Every other file is skipped, and a file over 64 MB (refused before it is downloaded, or as soon as its download passes the limit), an encrypted PDF or a file its parser cannot read is that document's error.
Each file is split along its headings, paragraphs and tables into passages of at most 1,000 characters, each within one PDF page or sheet, a table's rows with its header row repeated.
The passages are embedded with the system's embedding model into `<name_>_passages`.
A later run reads only a new or changed file, by its size and modification time, and a file whose entry's `language` or `role_addresses` changed, whose passages are then redacted and embedded again where their text changed and whose statements are extracted again.
A file gone from every entry, or a file an entry names that was deleted, loses its passages and the statements it made that nobody decided.
So does every indexed file when `ontology.yaml` has no `documents` entry left, such as after the last entry was removed: the run then reads no file and takes them all out.
A statement a member certified, rejected or edited stays, marked `source_lost`, which the review shows as "its document is gone".

A PDF page with fewer than 40 characters of text that draws an image, such as a scanned page, has no text layer: it is recorded in `<name_>_document_pages` as skipped, and nothing of it is read.
With `scan: true` on its entry, the job renders the page and the vision model transcribes it: one model call a page, about 2,600 input tokens and 10 to 14 seconds, at most 200 pages a run, the rest on the next run.
A page is scanned once: while its content is unchanged it is never sent again, not on a rerun and not when another page of the file changes, and turning `scan` off keeps what was scanned.
A page whose scan failed is tried again by the next run, three times in all.
The vision model is `llm.vision_model`, set by the form's **Vision model, for scanned pages**, else the LLM's model, on the LLM's endpoint.
A model that does not read images is refused, and the run fails with `pages without text are not scanned: this model does not read images (...). Set llm.vision_model in ontology.yaml to a model that reads images (now <model>).`; its pages stay skipped until a model that reads images is set.

Files kept in SharePoint, Google Drive, S3, GCS, ADLS or on an SFTP server are read from the project directory that a [SharePoint sync][how-to-set-up-a-sharepoint-data-source] or a [files ingestion][files-ingestion] copies them into: that directory is the `documents` entry.
When the sync keeps its index feature group, the job takes a file's content hash from it to tell whether the file changed.

Before a passage is stored, the job replaces each personal identifier it finds by its kind, such as `[email_address]`: e-mail addresses, phone numbers written with a country code and Swedish mobile numbers, Swedish personal and coordination numbers, US social security numbers, payment card numbers and IBANs.
An e-mail address that names a function rather than a person, such as `registrator@` or `info@`, is kept; an entry's `role_addresses`, such as `[planering, lager]`, which the system's chat adds when you ask it, adds words such an address may be made of.
Names and street addresses are not found.
Data owners and Data scientists of the project can read and search `<name_>_passages`, a Feature store restricted member only once the feature group is granted to them, and an Observer cannot.

Embedding the passages is most of a first run's time, at these rates:

| Embedding model | Passages a second | 1,000 passages | 10,000 passages |
| --- | --- | --- | --- |
| On CPU in the job, the default, on its 2 cores | 1.5 | 11 minutes | 2 hours |
| On a Python deployment of the project, per instance | 1.5 | 11 minutes | 2 hours |
| On the LLM gateway | 100 | 10 seconds | 2 minutes |

The build estimates the passages from the files' sizes, a passage per 720 bytes of text, per 24 KB of PDF and per 150 KB of PowerPoint, and says how long the first run takes; the job reports its own estimate, from the passages it split, beside the time it took.
For a large set of documents choose, before the build, **Embedding model** on a Python deployment, which adds instances, up to four, or a model on the LLM gateway: the first run creates `<name_>_passages` with the embedding model's dimension.

The build schedules the job half an hour after ingest, by the same cadence, also across midnight for a daily or weekly ingest (23:45 gives 00:15 the next day); a cadence the app cannot follow is a setup error it shows, and the job is then created without a schedule:

```bash
hops job run sales-ontology-documents --wait
hops job run sales-ontology-documents --wait --args "--config Users/<user>/sales-ontology/ontology.yaml --scan Resources/handbooks/form.pdf"   # scan one document's pages without text
```

Each run writes its report to `documents/runs/<UTC time>-<execution id>.json` in the system's directory: the files read, unchanged, failed and removed, the passages written and embedded, `embed_estimate`, the pages skipped, scanned and failed, a `refused` scan, each failed file with its error, each file or directory below an entry that the path guard refused (`skipped`), what was extracted (`extraction`), whether it started compile (`compile`), and the seconds per step.
The job exits 1 when a file failed to be read or extracted, an entry could not be listed or the vision model was refused, after it has written the passages of every other file.
A run that finds no file changed reads, embeds and extracts nothing.

A run reads `ontology.yaml` as it starts, and the app, which asks for a run each time it adds entries, removes documents or starts **Index now**, starts no run while one is open to read the entries again: being started by another request, queued, or under way and not yet done.
So when a run is done, the job reads `ontology.yaml` again as HopsFS holds it then, and when a run was asked for during the run, or its `documents` entries changed, such as by an entry edited by hand, it runs again with them in the same execution, at most four runs in all; after the fourth it starts the job again, and exits 1 when it could not, as when the job is no longer in the project, unless another request claimed the start of the next run.
When `ontology.yaml` cannot be read again, three tries five seconds apart, the run stays open and the job exits 1, so that the next request, finding no execution running, starts a run that reads the change.
Each run writes its own report, the second one to `documents/runs/<UTC time>-<execution id>-2.json`, and only the first scans what `--scan` names.
A run asked for after the run's last read starts a new execution at once, even while Hopsworks still shows the last one running, so no change waits for the schedule.
Of two requests at once, only the one that claims the run's start submits an execution: a start that fails is given back to the next request, and a claim whose execution never appears is taken over after two minutes.
The runs asked for, whether a run is open and who holds it, are a row of the app's `configurations` table.

#### Choose the documents

The form's **Documents** field picks files and directories of the project together: **Add files or directories** opens the file browser, where Ctrl-click selects several.
Only the project's own files can be chosen, not those of a dataset shared with it.
Each item has a kind, chosen from **Glossary**, **Guide or processes**, **Both a glossary and a guide**, **Policy** and **Other**, or none: an item left without a kind says that the app classifies it from its text when the system first reads the documents, and the build writes it as an entry with `kinds: [auto]`.

- **Classify** asks the project's default LLM, through Platform Intelligence, what each item is; it runs on what you add and again when you press it, shows its reason in gray under the item, and never changes a kind you chose.
  Pressed, it classifies the items still without a kind, or every item when each has one, 50 at a time until all are done, and says which items the model could not classify.
  It sends each file's path and size, a directory's first file names, and, while **Read the beginning of each file** is on, the default, the first 2,000 characters of a Markdown, text, Word, Excel or PowerPoint file, before personal data is removed; a PDF is classified by its name.
  A file you cannot read is never sent, and the form says so.
  Clear **Read the beginning of each file** to send names only.
- **A directory** is read with its subdirectories unless **Include subdirectories** is cleared.
  Narrow its files in words in **Which files, in your words**, such as "only the PDFs, not drafts": **Turn into patterns** asks the model for include and exclude patterns, shows them with how many of the directory's files match and the first names it takes and leaves out, and **Use these** keeps the patterns, never the words.
  The model sees the names of the directory's files, which can carry people's names, never their content.
  **Edit patterns** takes the patterns one a line instead, where `*` also matches `/`, and changes those the model proposed.
  A pattern is refused when it is empty, longer than 200 characters, holds a control character, is absolute or has a `..` part.
- **Counts**: each item says how many files it holds, how many match and are read, and about how many passages they make, counted with your own permissions and up to 10,000 files an item; under the items, a line says how many files and about how many passages will be indexed for search.
  A file you cannot read and a subdirectory you cannot list are counted apart and left out of everything else, and another member's home is left out.
- **Warnings**, which never stop the form: above 200 files or 5,000 passages, how long the first run embeds them on CPU, and over how many runs their terms and processes reach the ontology; above 2,000 files or 30,000 passages, also that the passages live in the cluster's OpenSearch, whose memory bounds them, so ask an administrator first ([Limits of documents][limits-of-documents]).

The build refuses an item the app and the documents job refuse ([Index documents from the app][index-documents-from-the-app]): the system's own directory, its `relate`, `chats`, `analytics` or `dashboard` directory or a path under them, a directory read with its subdirectories that holds the system's directory, `Users` itself, and a path in another member's home, since the documents job reads as you and every Data owner and Data scientist searches the passages.
Another directory in the system's directory, such as one that holds its documents, can be chosen.
From a terminal, `hops factory run ontology` asks for each item's path and kind, which may be left empty for the app to classify, and for a directory whether to read its subdirectories and its patterns.

#### What documents state

After reading the files, the job extracts what each document states into the ontology, by its kinds, with the LLM:

- from a glossary, terms with their definitions and synonyms, translations among them, the codes that stand for a term, and acronyms; a term of a document is matched to a term of the ontology by its name, its synonyms, the translations the document gives, or its meaning when every word of one of its names is a word of one of that term's names (Order line matches Sales Order Line), adds its definition and synonyms to it, and is a new term otherwise; each term of a document that matches adds its own definition, and the term shows first the one a member certified, then the one that matched by name;
- from a data dictionary, a glossary whose headings or tables name the system's tables and columns, their descriptions, read in code without the LLM, as are the rows of a table that name the system's columns as `table.column`; these replace the descriptions compile generated, never one a member wrote, in the semantic project and on the feature groups;
- from a guide or a policy, processes with their steps in order, the roles that perform the steps, the systems the steps use, and business rules about the terms, tables and columns they name;
- from either, how terms relate: `IS_A` (a corporate customer is a kind of customer), `PART_OF` (an order line is part of a sales order), and `RELATED_TO` with the relationship's name and cardinality as the document states them (a customer places sales orders, one to many).
  A relation makes no term: it is kept only when each of its ends is a term of the ontology or a term a document defines, and is left out otherwise, counted under the reason of its end, such as `relation: a term no document defines`.

A term is a word of the organisation's own vocabulary that a document defines, one a reader from outside would have to look up.
The job makes no term of:

- a name of one or two characters, or a row of a code list or an enumeration that says no more than its label: it is a code value, kept as a code of the term the list's heading or sheet names, and left out when it names none;
- the name of a table or a column, which the data dictionary describes, and so a name that holds one, in backticks, with an underscore or as `table.column`, and a term whose defining sentence begins with one;
- an abbreviation by itself, which is an acronym and a synonym of the term its expansion names;
- a word whose definition only repeats its name, a synonym, a translation or its abbreviation in brackets: it adds its synonyms to a term it names, and is left out otherwise;
- a label of the document's own notation, such as a mark its tables use, a value listed inside a sentence, or a phrase that describes a column or a quantity;
- a word any reader of business text understands, such as project or key.
  When it names a term the ontology already has, by name, synonym, translation or meaning, that term gets the document's definition and stays under **Terms from data**.

The run report counts what was not made a term by its reason, with examples, under `extraction.refused`.
A term's codes are values of a code list: a column's name is no code, and neither is the term's own abbreviation when the term has a definition.
A term's definition is the document's whole sentence that defines it, or an entry's text without its name, in the document's words.

What a document states is kept in the document's language and in its own words: a Swedish glossary gives Swedish terms with Swedish definitions, and a translation the document gives is a synonym with its language.
The descriptions compile generates, where no document or member gave one, are written in the system's language.
That is `language` at the top level of `ontology.yaml`, an ISO 639-1 code such as `sv`, else the language most of the glossary and guide passages are in, which the first documents run records and reports as `extraction.language`.

Each statement cites the passage it comes from with a quote, which must occur in that passage, and is used at once: the chat answers from it, and the compile run the job starts takes its terms and descriptions.
A statement is `extracted` until a Data owner or Data scientist certifies or rejects it.
A certified statement stays when its document changes; a rejected one is kept, so that the job does not take it from that document again; an `extracted` one is replaced when the job extracts the document again, which it does when the document's content, its scanned pages or its kinds change, or when an upgrade of the app changed what it extracts.
A document extracted again states its terms afresh: the terms an older extraction made do not keep themselves.
A statement a member edited stays as well.
The extraction holds the ontology while its LLM calls run, as compile does, so a compile or a reset started meanwhile waits for it, up to 15 minutes.

#### Answers from documents

The chat searches the documents' passages, and the statements they make, for each question:

- A question the documents answer alone, such as "What is a backorder?", is answered from them, each statement of a document numbered, `[1]`, and its semantic query's kind is `document`.
- A question that asks for data and for what the documents say, such as "How many orders were placed in March 2025, and how is a sales order taken?", gets one answer: the query's result, as without documents, and what the documents state, numbered; a definition or a rule of a document can also steer the metrics, the group-bys and the filters the query takes.

**Citations** under an answer lists each numbered passage with its document, its place (the page of a PDF, the headings above it, the sheet and cells of a workbook), the quote, and **Open file**, which opens the file in the Hopsworks file browser, a PDF at its page; **Read from a scan** marks a passage a vision model read.
**Documents the query was planned with** lists the passages the query was steered by without the answer citing them.
An answer may cite only the passages the search offered, and every statement of a document it makes must cite one; an answer that does not is written again, at most three times, after which a question answered from the documents alone is refused, and a query's result is given without the documents.

From a terminal, `hops ontology ask` prints the citations under the answer, each with its number, document, place, quote and link:

```text
A backorder is an order line that waits for stock [1].

Citations:
  [1] wwi_handbook.md, Wide World Importers sales handbook > 1. Glossary
      "An order line that waits for stock."
      https://<hopsworks>/p/<project id>/settings/fb/path/Resources/wwi_documents?file=wwi_handbook.md

Answered from the system's documents; no semantic query ran.
```

With `--json` the answer's `passages` are the passages as the app gives them, with `number`, `name`, `path`, `page`, `heading`, `sheet`, `cell_range`, `quote`, `origin` and `link`.

#### Index documents from the app

The app's **Data** page has three tabs at its top, above the catalog's tree: **Catalog**, the databases, schemas and tables, at `/data`, **Documents**, with the number of indexed files, at `/data?view=documents`, and **Context**, what the chat agent reads ([Context files of an ontology][context-files-of-an-ontology]), at `/data?view=context`.
**Documents** shows what the system indexes, to every member, across the page, in three tabs: **Files**, the indexed files as folders and files with the details of each ([The Documents page][the-documents-page]), **Entries** and **Extracted items**.
The filter above the tabs, **All**, **Glossary**, **Guide**, **Policy** or **Other**, applies to every tab, and a document read as both glossary and guide shows under each.
The URL keeps the tab, the filter and the file whose details are open, such as `/data?view=documents&tab=files&kind=glossary&file=<document id>`, and the browser remembers the last filter, which applies when the URL names none.

**Entries** lists each `documents` entry of `ontology.yaml` with its path, its kinds, how many files it lists, with its subdirectories or in the directory only, and its patterns, and under it:

- the files indexed from it, each with its name and path, its kind, its state, **Indexed**, **Indexed; extraction pending**, **Failed** with the error, or **Leaves at the next run**, its pages and passages, and when it was last extracted;
- **Available for indexing**, the files the entry covers that are new or changed since the documents job read them, which its next run indexes.

**In no entry**, under the entries, lists the documents that no entry covers any more, which the next documents run takes out.
A file's name, under an entry or in **In no entry**, opens its details in **Files**, and the icon beside it opens the file in the Hopsworks file browser in a new tab.
A line says when the documents job runs next, or that the system has none yet, and the listing of an entry stops at 10,000 files and says so.
A Data owner also has **Add files for indexing** and **Index now** at the top of the page, on every tab, and **Remove** on an entry:

- **Add files for indexing**, the same choice as the form's: a tree of the project's files and directories with checkboxes, each item's kind, **Classify**, a directory's **Include subdirectories** and **Which files**, the counts, what will be indexed for search, and the warnings.
  **Add and read now** writes the entries into `ontology.yaml` and starts the documents job.
  Here **Classify** sends each file's name and the first 2,000 characters of its text, a PDF's text layer included, to the system's fast LLM, before personal data is removed; clear **Read the beginning of each file** to send names only.
- **Index now**, which starts the documents job, to read what is available now rather than at its next run.
- **Remove** on an entry, after a confirmation: the next documents run takes out the passages of its files and the statements they made that nobody decided, unless another entry covers them, and keeps, marked `source_lost`, each statement a member certified, rejected or edited.
- **Remove** on files: in **Files**, in **Entries** and in the Exploration page's **Indexed files**, each indexed file has a checkbox, and a bar above the list counts the files chosen and offers **Remove** ([Remove documents][remove-documents]).
- **Delete files**, for the system's owner when a Data owner, in the same bar: it deletes the chosen files from the project, with what was extracted from them when you choose so ([Delete indexed files][delete-indexed-files]).

A system built without documents has no documents job: the first **Add and read now** or **Index now** creates `<name>-documents` with the ingest job's environment, resources and arguments, schedules it half an hour after ingest when ingest is scheduled, across midnight too for a daily or weekly ingest, and records it in `system.yaml`.
The app lists, reads and makes entries of, and the documents job reads, a project path only when it is written as the project's datasets name it: relative to the project, with no empty, `.` or `..` part, no first part `Projects`, and no `:`, `%`, backslash or control character.
Both run as the system's owner, the member who last started the app or the job, and only the owner's home under `Users` is open to them: a path in another member's home is refused, and `Users` itself is never an entry.
The app opens the owner's home to the owner alone, as Hopsworks opens a member's home only to that member.
A Data owner who is not the system's owner is refused every member's home, the owner's included, when choosing, counting, classifying or adding files, and the listing of a directory they chose leaves out what it finds in one; the file picker shows them no `Users`.
They also choose only what their own HopsFS user in the project may read, which the app asks Hopsworks, as HopsFS checks it for that user with their groups and the ACL entries of the path: a file needs read, a directory read and execute, and each directory above it execute.
The file picker leaves out what they may not read, the counts, the proposed patterns and **Classify** leave it out or refuse it, and while Hopsworks cannot say what they may read, the picker, the counts and adding a path refuse it.
An entry they add names them in `added_by`, and the documents job, which reads as the owner, reads of it at each run only what they may read then: a file put in the directory later that they may not read is not indexed, a file they may no longer read leaves the index, also when another entry over a directory above it lists it, and while Hopsworks cannot say, the entry is not read, keeps its documents and fails the run.
An entry the owner adds again at the same path is the owner's.
The system's own directory is refused, as a listing or as an entry, with its subdirectories or not, and so is anything at or under its `relate`, `chats`, `analytics` and `dashboard` directories; any other directory in it, such as one that holds the system's documents, can be listed and indexed.
An entry read with its subdirectories that holds the system's directory is refused.
The file picker shows the owner only their own home under `Users` and leaves refused paths out of its listings, shared datasets among them, whose paths start with `Projects/`.
The documents job applies the same rule to every entry of `ontology.yaml`: a refused entry is a failure of the run, and none of its files is read.
It also applies it to every file and directory an entry's listing finds below it: a refused one is not read, a refused directory is not listed, and each is named in the run report's `skipped` without failing the run.
The app's counts, proposed patterns and **Documents** page leave them out too.
A document read earlier that the rule refuses now, by its path or by the entry it belongs to, such as an entry edited by hand in `ontology.yaml` to hold the system's directory, is left out of every tab of **Data > Documents**, **In no entry** included, and of the Exploration page's **Indexed files**, and asking for its scan or changing its kinds answers HTTP 404.
Its citations are shown nowhere, **Extracted items** included: a statement it makes with another document shows only that document and its citations, and a statement only it makes is not listed.

#### Remove documents

A Data owner removes indexed files from the system with **Remove** in the bar of **Data > Documents** or of the Exploration page's **Indexed files**, after checking each file; the checkbox of a file that already leaves at the next run cannot be checked, and other members see neither the checkboxes nor the bar.
Before it changes anything, **Remove** shows what would leave: how many files, their passages, and the statements that would leave the ontology, by kind, such as terms, acronyms, relationships, processes, steps, roles and business rules.
It also shows how many certified statements stay without their source, how many statements other documents state too stay with a source fewer, and how many a member rejected or edited stay.
These counts come from a dry run of the same removal, which changes nothing.
When the dry run fails, such as while a job holds the ontology, which refuses it as it refuses an edit, only **Count again** is offered, and nothing is removed until a count succeeds.
**Remove** counts and removes at most 200 files at a time: with more checked, it counts the first 200 and says so, confirming removes exactly those, and the others stay checked for the next removal.
A file the count refuses, such as one an entry cannot leave out, stays checked with the reason under the list, and confirming removes only the files the count said leave.

Confirming removes the files from every `documents` entry of `ontology.yaml`: an entry of the file itself goes, and an entry that selects it, such as its directory's, leaves it out with an `exclude` pattern that matches that file alone, which **Entries** shows.
The entry also lists that pattern under its `removed` key.
The file stays in the project.
The documents job starts at once and takes the removed files out:

- their passages leave the passages feature group and the search;
- a statement only the removed files made leaves the ontology;
- a statement another document also states stays, with the removed files no longer among its sources;
- a certified statement stays certified, marked `source_lost`, even when the removed files were its only source, since a member decided it; a description and synonyms a member certified on a term, table or column stay that node's own.

When a run is already queued or under way and still to read the entries, no other starts: a queued run reads the removal as it starts, and a run under way reads it when it is done and runs again with it ([Documents of an ontology][documents-of-an-ontology]), as the message after **Remove** says.
A run that has already read them for the last time has a new run started at once.
When the job cannot be started, the message says why, and the job's next run takes the files out.
A removal that leaves no `documents` entry, such as of the file whose own entry is the last one, takes the file out all the same.
Until then the files show **Leaves at the next run**, and when the run ends they leave the lists, and the counts of **Data > Documents** and of the Exploration page follow.

#### Delete indexed files

**Remove** keeps the file in the project.
The system's owner, the member the system's app and jobs run as, can instead delete indexed files from the project with **Delete files**, beside **Remove** in the same bar, when a Data owner of the project.
Other members do not see it, the other Data owners included, since the documents job deletes the files with the owner's access to them; an owner who is a Data scientist does not see it either.
A deleted file cannot be restored.

**Delete files** asks what goes with the files, and nothing does unless you tick it:

- **Their passages in the search index**: the passages leave the passages feature group and the search, with the files' rows and page counts.
- **What they state in the ontology**: the statements leave the ontology as for a removed file, so a statement another document also states stays, and a certified statement stays certified, marked `source_lost`.

What you leave unticked stays in the system and is still found and cited, without a file to open.
The dialog counts what would go with a dry run at each change, as **Remove** does, and deletes at most 200 files at a time.
A file the app may not read, such as one in another member's home, stays checked with the reason under the list.

Confirming starts the documents job, whose run deletes the files and what you ticked.
An entry of a deleted file itself leaves `ontology.yaml`; an entry of its directory stays as it is, so a file you put at the same path later is read as any other file and replaces what was kept of the deleted one.
Until the run the files show **File deleted at the next run**.
After it, a file with nothing kept leaves the lists, and a file with something kept shows **File deleted**, with what stays of it in its details; it has no link to the file browser, cannot be scanned or read as another kind, and **Remove** does not take it.
To delete what stays of it, check it and use **Delete files** again with more ticked.
When the run cannot delete a file, it reports the file as failed and the next run tries again.

From a terminal, as the system's owner, who has to be a Data owner:

```bash
hops ontology documents delete sales-ontology wwi_returns_notice.pdf --dry-run       # what would go, and nothing deleted
hops ontology documents delete sales-ontology wwi_returns_notice.pdf                 # the file alone; passages and statements stay
hops ontology documents delete sales-ontology wwi_returns_notice.pdf --passages      # with its passages
hops ontology documents delete sales-ontology wwi_codes.xlsx wwi_handbook.md --all --yes   # with everything extracted from them, without the question
```

`--statements` takes what the documents state and keeps their passages, and `--all` is both options.
Without `--yes` the command says what goes and asks before it deletes.
A file that could not be removed stays checked, with the reason under the list.
No later documents run reads a removed file.
Adding it again with **Add files for indexing**, the file or a directory that holds it, takes out the patterns that its entries list under `removed` for it, and the next run reads it again.
Only those patterns go, and only for a file that an added entry selects, by its path, its subdirectories and its patterns: an `exclude` pattern a person wrote stays.

#### The Documents page

**Files**, the first tab of **Data > Documents**, shows the indexed files of the filter's kind as a tree of the project's folders, built from the files' paths:

- A folder opens and closes, and shows how many indexed files it holds.
- A breadcrumb names the folder in view, from **Project** down, and each of its parts goes back up to that folder.
- The search box, **Search file names**, keeps the files whose name holds what you type, whatever the case, and opens the folders they are in.
- A file that **Index now** would add is greyed and marked **Available for indexing**, and an indexed file that changed since it was read is marked **Changed**.

Selecting a file opens its details beside the tree, to every member: its name and path, **Open in the file browser**, which opens it in the Hopsworks file browser in a new tab, what it is **Read as**, its **Entry**, or that it is in none, its state, its pages with text, scanned, skipped and failed, its passages, when it was extracted and with which extraction version, when it was read, whether a scan of it is asked for, its statements by state, and the error of a file that failed.
**What it gave the ontology** groups what the file states by kind, such as **Terms**, **Processes** and **Business rules**, each group with its count and each statement with its review state and a link to where the app shows it, the **Terms** page or a view of the **Exploration** page.
A Data owner or Data scientist changes what a document is read as, glossary, guide, both, policy or other, a policy only a Data owner, with **Save kinds** or back to its entry's with **Use the entry's kinds**, which the next documents run extracts it again as, and asks for a scan of a PDF's skipped pages with **Ask for a scan**, which the next run does.

**Extracted items** lists what the documents state, by kind, state and document, each with its citation, and **Certify** and **Reject** for a Data owner or Data scientist; under a kind filter, only what the documents of that kind state.
A citation's file name, in the chat's **Citations**, in **Extracted items**, on a statement's card on the **Exploration** page and on a term's page, opens the file's details in **Files**.

A term's page in **Terms** shows what documents add to it under **From documents**, and for a term whose document was removed, that the term stays because a member certified or edited it ([Remove documents][remove-documents]).
The **Exploration** page draws what the documents state:

- **Semantic**: the glossary terms beside the terms from data, marked by which they are, the roles, systems, business rules and documents, and the `IS_A`, `PART_OF`, `RELATED_TO`, `ABOUT` and `SAME_AS` links, labelled; the legend filters by kind and source, and **Show citations of documents** draws each statement's link to its document.
- **Taxonomy**: the terms as a hierarchy along `IS_A` and `PART_OF`, with the related terms of the one selected beside it.
- **Processes**: each process as its steps in order, in a lane per role, with the systems each step uses and the business rules of its document.

A view the documents give nothing for is not offered, except the **Taxonomy** and **Processes** views for Data owners and Data scientists ([Change the ontology in words][change-the-ontology-in-words]).
In the **Taxonomy** and **Processes** views each term, link, step, role and system a document states carries its review state: a check when certified, a dashed circle and a dashed border or line while it waits for review, and a cross and a dotted border or line when rejected; the legend above the view says which is which.
Selecting a node or a link opens its card with its statements, their citations, and **Certify** and **Reject**.

From a terminal, as a Data owner or Data scientist:

```bash
hops ontology documents list sales-ontology                          # each document: kinds, status, pages with text, scanned, skipped, failed, passages, statements
hops ontology documents items sales-ontology --kind Term --state extracted --document wwi_handbook.md  # what the documents state, with the quote of each
hops ontology documents certify sales-ontology Term <id>             # or reject, by the kind and id items prints
hops ontology documents scan sales-ontology wwi_returns_notice.pdf   # read its pages without text on the next documents run
hops ontology documents kinds sales-ontology wwi_codes.xlsx glossary guide   # read it as both from the next run on; --reset gives back its entry's
hops ontology documents kinds sales-ontology wwi_returns_notice.pdf other     # only index it for search
```

A document is named by its id, its path in the project, or its file name when no other document has it.
The commands show the app's refusal as it comes, such as a scan of a document with no page left to scan.

#### Change the ontology in words

On the right of the **Taxonomy** and **Processes** views of the **Exploration** page, Data owners and Data scientists have the **Commands** panel, about 380 pixels wide, where you change what the view shows by typing a command.
The **Terms** page, with a term open too, and the **Analysis** page have the same panel, for what they list.
The arrow in its header collapses it to a narrow **Commands** handle on the right edge, which opens it again, and the browser remembers whether it was open, for the four at once.
Other members see neither the panel nor the handle.
Data owners and Data scientists see both views even before the first `IS_A`, `PART_OF` or process exists: in the **Taxonomy** view a command can add the first link, and in the **Processes** view the first process.

A command can:

- **Taxonomy**: add a term, with its definition when you give one, rename it, change its definition or remove it, such as "add the term Tote: a box the picker fills"; add or remove an `IS_A` or `PART_OF` link between two terms, such as "Backorder is a kind of Order line" or "Pick wave is part of Order"; certify or reject a term or a link; and "certify all" or "reject all", which act on the undecided ones the view shows, the first 200 when there are more.
  A term added in the panel is certified, and the view shows it once a link ties it to another term; the **Terms** page lists it at once.
  A term that stands for a table cannot be removed, since compile makes it again.
- **Processes**: add a process, rename it or remove it; rename or remove a role or a system; say which role performs a step and which system it uses, or that it no longer does, such as "step 2 of Picking uses the Scanner"; change a step's text; certify or reject a process, a step, a role or a business rule, or all of them in a process or in the view; add a step at a position, with the role that performs it and the system it uses, remove a step or move it; link or unlink two steps; and add, change or remove a business rule of a process, such as "rename the role Picker to Order picker", "the Packer performs step 2 of Picking", "add step 2 to Picking: Check the stock", "remove the process Picking" or "certify all in Picking".
  A role or a system that none has the name of yet is added with the step, and the preview says so.
  One the ontology holds already is tied to the step as it stands, which does not certify it, and a rejected one has to be certified before a step can name it.
  A command can hold several changes, so one command can correct a process: rewrite a step, remove another and add a third.
  A term, process, step, role, system or rule that a document states is rejected when you remove it, so that reading the document again does not bring it back, and a rejected process takes its steps out of every view; what a person added is deleted, a process with its steps.
  A process added in the panel belongs to no document: the view shows it as **Added in Commands**, and it takes steps and roles but no business rule, since a rule belongs to a document.
- **Terms**: certify or reject a term, such as "certify Backorder"; "certify all", which certifies every term the page lists that is not certified yet, and "reject all", which rejects every term a document made that nobody decided, each for the glossary or for the terms from data alone when the command says so, such as "certify all in the glossary"; and add a term, rename it, change its definition or remove it, as in the **Taxonomy** view.
  A term that stands for a table can be certified, and can be neither rejected nor removed.
  A term the command adds, renames, defines or removes is found under its new text by the search and the chat once the edit is served.
- **Analysis**: certify or reject a suggested question by its name, or by a part of it that fits one question only, such as "reject Pick waves by week"; and "certify all" or "reject all", which decide the questions nobody decided.
  A decision made in the panel does what the page's **Certify** and **Reject** do: it starts the compile job's publication to the semantic project, a certified question becomes an example the chat retrieves, and a rejected one is never suggested again.
  Commands on this page are for the members who may decide a suggested question.

A command can also ask what the ontology holds, and then changes nothing: how many items of a type there are, which ones, or which lack a definition, a source or a role, such as "how many processes are missing a role?" or "which steps have no role?".
The LLM names the question, and the answer is read from the whole ontology by the queries the chat answers such questions with ([Questions about the ontology's structure][questions-about-the-ontologys-structure]): the count, then up to 50 names.
A step lacks a role when no role performs it, and a process when one of its steps does.
On the **Terms** and **Analysis** pages a command can also ask to have one item explained, such as "explain Backorder to me" or "what is Late orders by month?".
The answer says, for a term, which list it is in and its review, its definition, its other names and what it is related to one step away, the first 15 relationships; for a suggested question, its state, its description, what it asks and what its query reads: the metrics, what they are grouped by, the conditions, the order and the row limit.
The LLM only names the item, and the app writes the explanation from the ontology.
On the **Analysis** page a command can ask how many suggested questions there are, or which, in all or in one state, such as "which questions are certified?" or "how many are waiting?".
The panel answers no other kind of question; ask those in the chat.

The system's LLM turns a command into a preview of its changes, from the command, the view, and the names, ids and states of what the view shows, and writes nothing.
It also reads your last 10 commands in the view, each with its answer, the changes its preview showed and whether they were applied, so a command can build on an earlier one, such as "the same for step 2" or "certify the first one".
They are the thread the panel shows, which the app keeps for you per view; no separate agent holds a memory, and clearing the thread makes the next command start afresh.
The names in its answer are matched to the ontology's objects in code; a name that matches nothing, or several objects, is answered in the panel with the candidates.
A command the view does not take is answered with what it does take.
**Apply** writes the preview in one edit of the ontology, once; the panel then says what was done and what was skipped, and why.
**Cancel** drops the preview without changing anything, and it cannot be applied after.
While the LLM reads a command, **Send** turns into **Stop**, which stops it: no preview is kept, and the thread keeps the command as **Cancelled**, stopped while it was read.
A **Stop** that comes after the preview is answered changes nothing.
The app keeps each preview for 15 minutes for the member who asked for it and the view it was asked in, and **Apply** takes the one it keeps: a preview older than that, or from before the app restarted, has to be asked for again.
While its apply is being written, another **Apply** or a **Cancel** of the preview is refused, since the outcome shows in the thread once the write is accepted or has failed.
An **Apply** refused while a job holds the ontology, or whose write failed, leaves the preview open, to apply again later.
A link that would make a cycle of `IS_A` or `PART_OF` is skipped with the reason.
A link from a step to one that does not follow it is drawn as a dashed arc.
What a command adds or rewrites is kept as your decision when the documents job reads its document again; removing what a document stated rejects it, so that it is kept and never stated again, and removing what a member added deletes it.

The panel shows your commands in the view as a thread, newest at the bottom, with **Earlier commands** above them when there are more.
While the thread is empty, it offers example commands, and selecting one puts it in the input.
The app keeps the thread for each member, system and view, so it is the same after a reload or in another browser, and no other member sees it.
It keeps your newest 200 commands of a view and drops the older ones.
The two pages each have a thread of their own, as the two views do.
Each entry records the command, the panel's answer, the summary and count of each change its preview showed, with the whole of a new name or text where the summary cuts it short, and what became of it:

- **Proposed**: the preview waits for **Apply** or **Cancel**, and so does a preview whose **Apply** failed.
- **Applying**: **Apply** is writing the preview; the entry turns **Applied**, or **Proposed** again when the write fails.
- **Applied**: with the generation of the ontology the apply wrote, and what was done and skipped; an apply that changed nothing names no generation.
- **Unknown**: the app stopped, or could not record the outcome, after it started writing the preview and before it knew whether the write was accepted, and the ontology's history does not hold that write.
  Look at the view or the page for the change before you ask again, since asking again for a change already written would make it twice.
- **Cancelled**: **Cancel** dropped the preview, or **Stop** stopped the command while it was read.
- **Refused**: the command planned no change, such as one the view cannot make or a name that matched nothing or several objects, or **Apply** refused it, with the reason.
- **Stale**: something the preview read changed before **Apply**, which wrote nothing; a definition another member edited since counts.
- **Expired**: the app no longer held the preview, 15 minutes after it was made or after a restart, and nothing was changed; ask again to see what the command would do now.

**Clear**, after a confirmation, deletes your thread of the view and drops its previews not yet applied.
What the commands changed stays, and so do your thread of the other view and the threads of other members.

#### Limits of documents

- **Many files.** The form and the app warn above 200 files or 5,000 passages, and more strongly above 2,000 files or 30,000 passages, and never refuse.
  A run extracts at most 200 sections of up to 6,000 characters, which a 20-page handbook fills 7 to 10 of, so 200 handbooks take about a week of daily runs to reach the ontology, while their passages are searchable after the first run; 5,000 passages take about an hour to embed on CPU.
  Their counts stop at 10,000 files an item.
- **OpenSearch's memory.** The passages are rows of an embedding index in the cluster's OpenSearch, which every project's indexes share: 100,000 passages of 768 dimensions take about 1 GB of disk and 290 MB of its k-NN memory.
  On OpenSearch's default memory, 4000Mi, a load of 100,000 such passages was stopped at about 34,000 as OpenSearch neared its limit, and OpenSearch keeps that memory until it restarts.
  The job cannot see how much is left: before a first run of more than about 30,000 passages, a cluster administrator gives OpenSearch more memory.
- **Personal data.** Names and street addresses are not found, and stay in the passages as the documents write them.
  The replacement of the other identifiers runs whatever **Detect personal data** says, and cannot be turned off.
- **Who reads quotes.** Data owners and Data scientists see each statement's quote and place; Observers and Feature store restricted members see the statement with its document and a link to the file, and the project's copy of the ontology holds no quote.
  The chat cites passages to whoever asks, since it searches as the member who runs the app.
- **What a citation says.** A citation says where a statement came from, not that it is right: the check is that the quote is in the passage and that the answer cites what it was offered, not that the passage supports the statement or that a document agrees with the data.
- **The kind is your word.** A guide read as a glossary gives no processes until its kind is changed, and **Classify** only proposes a kind, which you check.
- **What is a term is a judgment.** The rules for codes, identifiers, abbreviations and definitions are decided in code; whether a word is everyday vocabulary is the LLM's judgment, and some borderline words are kept or left out differently from run to run.
  The extraction asks the LLM for repeatable answers, with temperature 0 and a fixed seed where the model accepts them, which narrows these differences without removing them.
  An everyday word that is only near a term in meaning is left out, and a code list's codes reach a term only when its heading or sheet names one.
  A member certifies a term to keep it, or rejects it so that the job does not take it again.
- **The system's language covers generated descriptions only.** The names of terms compile makes for tables, and the semantic project's metric descriptions, are written as before.
  The language of a document is recognised among nine European languages; for another one, set `language` on the document's entry, and at the top level for the system's.
- **Joins a data dictionary states** are kept as business rules about their tables; compile does not take them as joins.

#### The semantic project of an ontology

Compile generates one semantic project per system, with its root `Resources/ontology/<name>/semantic`, which every member can read, and records it in `system.yaml` as `semantic_project`, with its id, name and root.
Its definitions are MetricFlow v2 YAML and saved-query `.sql` files, see [Write definitions][semantic-define-metrics].

| File under the root | Written by |
| --- | --- |
| `models/generated.yml` | Compile, replaced whole at each run in one save, so that no build serves half of it |
| `models/saved/<name>.sql` | Compile: the suggested questions members certified, as [saved queries][semantic-saved-queries] |
| `models/drafted/<dataset>.<metric>.yml` | The app, when a member confirms a drafted metric; compile deletes one whose dataset no file declares any more, as when its feature group was deleted, or that the semantic layer refuses, and its log says so |
| Any other file under `models/` | Members, in Hopsworks; compile never touches it |

`models/generated.yml` holds a dataset per feature group version, bound to it by name and version, with its primary key, a relationship for each join compile found, and the metrics the LLM proposes from its columns, aggregates and ratios or other expressions over them, each kept only when the project still validates and Trino accepts a query of the metric.
A dataset keeps its name from one compile to the next, and so do its metrics; a new dataset is named after its feature group, the newest version taking the plain name and an older one `<name>_v<version>`, and a new version that replaces the one a dataset read takes over that dataset.
A dataset whose rows have a date also gets a calculation `metric_time`, the date its metrics are reported by: the feature group's event time, one of its dates, or the date of a related table.
The **Analysis** page lists the questions compile suggests, and a certified one becomes a saved query.
A column tagged as personal data is a column of its dataset like any other.
The job log lists what was left out, and why.
One generated file holds about 155 feature groups of 25 columns, or 480 narrow ones; compile stops with that message for a larger system.

To change what the semantic project serves, add a file under `models/` in the [editor][semantic-editor], such as one that adds a calculation of your own to a generated dataset.
The semantic layer compiles it, and a build that holds it is served as the form's **Builds served** says: in `FOLLOW` each valid build; in `PINNED` only a build a Data owner promotes, after compile promoted the first valid build once.
The app mirrors the served build into the graph within about a minute, as `Metric` nodes with the origin `generated`, `drafted` or `authored`, so the chat and the **Terms** page find your definitions too.
Do not edit `models/generated.yml`: the next compile replaces it.
When a generated element clashes with one of your files, the next compile leaves it out of `models/generated.yml` and says so in its log.

Instead of a new project, the form's **Semantic project** can choose one of the project's own semantic projects, which the system adopts.
It lists **New: `<name_>`** first, then the project's semantic projects with their roots and modes; one that lives in a member's home, which the other members cannot read, is listed but cannot be chosen, with the reason.
With the semantic layer off it offers only a new one and says that the build stops at its first check.
Compile writes `models/generated.yml` into an adopted project, beside what members wrote there, and the app writes confirmed drafted metrics into its `models/drafted/`; neither creates the project, and it keeps its root and its own **Builds served**.
The build checks that it is the semantic project of that id, whose root every member can read and the system's members can edit, and refuses one whose `models/generated.yml` another system generated, which compile checks again at each run.
`ontology.yaml` names it with its root:

```yaml
semantic_project:
  name: wwi_orders
  root: Resources/semantic/wwi_orders
  adopted: true
```

`system.yaml` records it with `created: false`, and deleting the system keeps it.

#### Roles in the ontology app

The Hopsworks app proxy signs the caller's name into every request, and the app reads the caller's role from the project's members, cached for 60 seconds.

| Project role | In the app | `hops ontology` and the MCP tools | The ontology graph, with Cypher |
| --- | --- | --- | --- |
| Data owner | Everything: chat, the dashboard and drafted metrics, edits to the catalog, the ontology and its context files, policies included, saved analyses, what documents state with its quotes, certifying and rejecting it, adding files for indexing, **History** and **Settings** | Yes | The project's copy, also in **Settings > Cypher** |
| Data scientist | Chat, the dashboard and drafted metrics, edits to the catalog, the ontology and its context files other than policies, saved analyses, and what documents state with its quotes, certifying and rejecting it | Yes | The project's copy, not in the app |
| Observer, Feature store restricted | The catalog, the terms, tags and saved analyses, read-only and without sample values, and what documents state without its quotes; no chat and no dashboard | No | The project's copy, not in the app |
| Not a member | Refused | No | No |

The system's owner also reads the graph store itself, in the system's directory, which holds what the project's copy leaves out, and in the app's **Settings > Cypher** too, whatever the owner's project role ([Read the ontology graph][read-the-ontology-graph]).
Only Data owners and the system's owner use **Settings > Cypher**, because relate cannot cap the memory one statement takes.
The chat agent also reads the graph with Cypher, the graph store itself, for any member who may chat, one statement at a time, for at most 10 seconds each.
What the chat agent changes in the ontology is what the member who asks may change in the app.
What every member's later answers follow, it only proposes: the member confirms it first ([Context files of an ontology][context-files-of-an-ontology]).
It reads tables and metrics from the semantic layer as the member who asks, so it returns the rows that member may read, and it runs no commands.
Edits to the ontology include certifying and removing many terms at once and the **Commands** of the **Taxonomy** and **Processes** views.
Only a Data owner adds files for indexing, starts **Index now** or removes a documents entry, since each makes the owner's documents job read files and spends the system's model and embedding budget.
Observers and Feature store restricted members get no chat, no dashboard and no sample values, because they cannot preview data sources in Hopsworks.
Only Data owners and Data scientists can mint the proxy token, so only they can use `hops ontology` and the MCP tools; an API key needs the `JOB` scope.
The app, and the jobs it starts, run as the member who last started or redeployed the app.
The SQL of a chat question or a dashboard tile runs as the member who asks; the passages of documents and the spellings of entities are looked up as the member who runs the app, in feature groups the system builds for itself.

#### The language of the ontology app

The app's own text, its menus, labels, buttons, help and the messages it writes itself, is in the **UI language** the form chose: English, French, Spanish, German or Italian.
The app ships it in English; for another language, the build creates the job `<name>-translate` and runs it before the app first starts, so the first page a member sees is in that language.
The job sends the English text to the system's LLM, the **LLM, for SQL generation, compilation and the chat agent**, in batches, and checks each answer: it keeps every placeholder, such as a count or a name, the product names Hopsworks, RonDB, Cypher, SQL and LLM, and the plural forms the language needs.
A text whose answer fails a check is asked once more, and then stays in English.
The job's last log line says how many texts it translated, how many stayed in English, and how many requests it sent the LLM, one per batch with the second asks.
It writes the translation to `ui/messages.<language>.json` in the system's directory, which the app reads as it starts, and shows the English of any text the file lacks or whose translation fails a check of the job as it is now.
A later run checks every saved translation again, and translates again one that fails a check, such as one written before that check existed.
Dates and numbers are written as the language writes them.

Text from the app's server stays in English, such as an error a request returns, and so do the chat's answers and the data: term names, descriptions, documents and values.

**Settings > Language** shows the app's language and whether its text is translated.
To change it later:

1. In `ontology.yaml`, set `ui: {language: <code>}`, with `fr`, `es`, `de` or `it`, and `translate: <name>-translate` under `jobs`; or remove both for English.
2. Run `<name>-translate`, which only translates the text that is new or changed since its last run, or whose saved translation fails a check: `hops job run <name>-translate --wait`.
   A system built in English has no such job: ask Claude Code in the system's directory to change the app's language, which creates it as the `hops-ontology` skill's README says.
3. Restart the app, which reads the translation as it starts: `hops app stop <name>` and `hops app start <name>`.

A system moved to a new commit of the app runs `<name>-translate` again before the app starts, so the text that commit added or changed is translated.

#### Use an ontology

The app is the system's **App** view on its Factory page, served at `/hopsworks-api/pythonapp/<project>/<name>/`; `hops app url <name>` prints its address, and **Start app** starts the system's deployments and then the app.
Its pages:

- **Chat**: ask a question in plain language; the answer shows its **Semantic query**, the SQL the semantic layer compiled, the rows and, when the result has one, a chart, its **Citations** of documents ([Answers from documents][answers-from-documents]), and **Sources** under it says where the answer came from.
  Conversations are saved per member, and a question is answered in its conversation ([The chat's conversation][the-chats-conversation]).
  The page reopens the conversation you were last in, and **New chat** starts another.
- **Dashboard**: answers of the chat kept as tiles, each a chart or a table that a member refreshes ([The dashboard of an ontology][the-dashboard-of-an-ontology]).
- **Discovery**: search the catalog and the ontology.
  Members without chat open the app here.
  The search box at the top also offers **Ask the chat**, which sends what you typed to the chat, in the conversation you were last in.
- **Terms**: the business terms with their descriptions, synonyms and columns, to review and edit, in two views: **Glossary**, the page's first view, the terms a document makes and the terms a member wrote, edited or certified, or whose addition from a document a member certified, and **Terms from data**, the other terms compile made for the tables, with what documents add to them shown on their page; each term's **Metrics and Dimensions**, what the semantic project serves over its tables; and its **Entities** ([entity resolution][entity-resolution-in-an-ontology]).
- **Analysis**: the custom analyses, among them the questions compile suggests, which a member certifies or rejects, one at a time or many at once.
- **Exploration**: the graph of the terms and the joins between them, and with documents what they state, with the **Taxonomy** and **Processes** views ([The Documents page][the-documents-page]), and their **Commands** ([Change the ontology in words][change-the-ontology-in-words]).
  Under the graph of the tables in its **Data** view, **Indexed files** lists the files the system indexes, grouped by the `documents` entry each belongs to, with the files no entry covers last, under **In no entry**, and its header counts them.
  Its header also has the kind filter of **Data > Documents**, whose last choice the browser remembers for both, though the Exploration page's URL does not keep it.
  Each file shows its name, which opens the file's details beside the list, as in **Files** ([The Documents page][the-documents-page]), an icon that opens the file in the Hopsworks file browser in a new tab, its path, its kind, its state, its pages and passages, and when it was last extracted.
  **Manage documents** opens **Data > Documents** ([Index documents from the app][index-documents-from-the-app]), and a system with no documents configured gets one line that says so.
  A Data owner checks files there to remove them ([Remove documents][remove-documents]).
  The section is open at first, and the browser remembers whether you collapsed it.
- **Data**: three tabs, **Catalog**, the catalog of the feature store, its sources, the feature groups and their features, **Documents**, what the system indexes for search ([Index documents from the app][index-documents-from-the-app]), and **Context**, what the chat agent reads ([Context files of an ontology][context-files-of-an-ontology]).
- **History**, for Data owners: the questions asked in the last 30 days, and who asked them.
- **Settings**, for Data owners: **Sources**, **Tags**, **Rules**, **PII Settings**, **Semantic Input**, **Semantic Compilation**, **Agent Settings**, **Context** and **Cypher**; Data scientists have **Settings** with **Context** ([Context files of an ontology][context-files-of-an-ontology]), the system's owner also has it with **Cypher**, whatever their project role, and other members do not see it.

The **Terms** and **Analysis** pages open on a compact list, one row an item, with a checkbox on each row for a Data owner or Data scientist, a checkbox in the header for every row loaded, and a bar that acts on the selection, at most 200 at a time.
The **Detailed** switch, off when a page opens, shows each item as a card instead; search, scrolling for more and a link to one item work in both.

On the **Terms** page a row shows the term's name, its synonyms, whether it comes from a document or from data, or **Its document is gone** for a term that outlived its removed document, and its certification; **Not certified** lists only the terms not certified yet.
**Certify** or **Remove** changes the selected terms in one edit:

- **Certify** certifies each term's name and description; a term a document made is certified in its review too, so it stays when its document changes.
- **Remove**, after a confirmation that counts both, rejects each term a document made, which is then no longer listed and not proposed again by its document, and keeps each term from data, since it stands for a table and compile makes it again.

A message counts what changed and gives the reason for each term left as it was.
From a terminal, with the ids `hops ontology documents items sales-ontology --kind Term` prints:

```bash
hops ontology terms certify sales-ontology <term id> <term id>   # or remove; at most 200 ids
```

On the **Analysis** page a row shows the question's name, which opens its semantic query in the row, a short summary, its database and its state.
**Certify** or **Reject**, which asks first, decides the selected questions in one write of the ontology and starts the compile job's publication to the semantic project once for them: a rejected question leaves the list and its saved query leaves the semantic project, and a certified one stays with its new state.
A message counts the questions certified or rejected and says whether the publication started; a question that could not be decided stays selected, with the reason under it.

**Sources** lists the sources the ontology read: each data source, or `feature_groups` for the picked feature groups, with the feature store it is filed under, its number of tables and the `ontology.yaml` entry that selected it.
Each row says whether the source is ingested or waits for an ingest, and **Run ingest** starts the ingest job without waiting for its schedule.
A Data owner changes the sources there:

- **Add source** adds the tables of a data source, every table or the ones you choose, of one database when the data source lists several, with names or patterns to leave out when you take every table; or feature groups of the project, all of them or the ones you pick.
  The data source's name is typed, and its databases, tables and the feature groups are listed for you to choose from.
- On a row, the action that changes its tables replaces the source's tables and what it leaves out.
  A table the source selects no longer leaves the catalog with its columns, their descriptions, tags and entity columns; the terms compiled for it stay in the ontology, and its feature group stays in Hopsworks.
- **Remove source** on a row, after a confirmation that says what goes, removes the source: its tables and columns, the terms only its tables stand for, and the feature groups a data source over the project's online database stood for.
  Nothing is deleted in Hopsworks.
  The system's only source cannot be removed: add another one first.

Each change is checked against Hopsworks with the rules of the ingest job's sources stage, such as a table the data source does not list or a feature group the feature store does not have, then written to the system's `ontology.yaml`, and the ingest job is started; the answer says when no run was started because one was under way.
Editing `sources` in `ontology.yaml` by hand does the same at the next ingest.

**Semantic Compilation** has **Enable Semantic Compilation**: the compile job compiles only while it is on, and switching it on starts a compile run.
A new system starts with it on, from `semantic_compilation: true` in its `ontology.yaml`; the `pii_detection` and `distinct_value_probing` answers set **PII Settings** and **Semantic Input** the same way, and a later change in **Settings** stays.
**Reset**, under **Reset Semantic Layer** there, deletes the terms of every database and compiles them again.
An edit in the app re-embeds the edited object, so it shows in the catalog and in the vector search at once.
If the embedding of an edited object fails, the search leaves its old vector out until the app, or the next compile or embed run, embeds it again.

Each saved edit is published as a new generation of the ontology, which the pages and the chat read from then on.
A job holds the ontology for its whole run: an edit made meanwhile waits up to 10 seconds, then the app refuses it with "The ontology is being updated by a job; try again in `<n>` s.", and the edit has to be saved again after that.
Over HTTP the refusal is `423 Locked`, with a `Retry-After` header and the job that holds the ontology in `holder`.
The pages and the chat keep reading the last accepted generation while a job runs.

The chat answers a question with a query of one table of the system's semantic project: the LLM plans it from the served build's catalog, the app writes the plan as MetricFlow SQL, and the semantic layer compiles that and runs it on Trino.
The query runs in Trino as the member who asks, with the token Hopsworks adds to each member's request, so every member gets the rows they may read themselves, see [Query from an app][semantic-apps].
The plan is one of:

- a **metric query**: metrics of a table, grouped by its fields and the fields of its relationships, such as `customer.country`, with filters, a time range, an order and a limit;
- a **listing**: fields without a metric, each combination once or every row, for a question such as "Which order statuses are there?";
- a **drafted metric**, when no metric answers the question ([Drafted metrics in an ontology][drafted-metrics-in-an-ontology]);
- or a statement that the semantic project has no field or relationship for the question, which says what compile or a member would have to add.

A query whose names the build does not hold, a filter value that is not of its field's type, such as text for a number or a date, and a query Trino's analysis refuses as written, such as one that compares a date with text, are repaired at most three times: the LLM is told why and plans again.

While a question is answered, **Send** turns into **Stop**.
**Stop** ends the question: the app stops its work on it, so it makes no further LLM call or query for it, and keeps nothing of it as an answer.
The question stays in its conversation marked as stopped, a later question is not planned with it, and you can ask again at once.
A **Stop** that comes after the answer was kept changes nothing, and the answer shows.
Only the member who asked a question can stop it.

#### Kinds of answers

An answer's **Semantic query** names its kind, which `hops ontology ask --json` prints as `semantic_query.kind`:

| Kind | What it answers | Query run |
| ---- | --------------- | --------- |
| `metric_query` | A question that a metric answers, grouped, filtered and ordered | A query of the semantic project |
| `listing` | A question for rows or values rather than an aggregate | A query of the semantic project |
| `draft` | A question no metric answers, with a drafted metric to confirm | None until the draft is confirmed |
| `no_metric_fits`, `no_dimension` | A question the semantic project cannot answer, and what it lacks | None |
| `information` | What a term means, or which metrics or tables a question can use, from what the search found | None |
| `document` | A question the system's documents answer, with citations | None |
| `graph` | A question about the ontology's structure ([Questions about the ontology's structure][questions-about-the-ontologys-structure]) | One of the app's fixed graph queries |
| `redraw`, `about_result`, `no_earlier_turn` | A question about what an earlier turn showed ([The chat's conversation][the-chats-conversation]) | None |
| `refused` | A question no reply could be written for after three repairs, and why | None |

#### Questions about the ontology's structure

A question that needs a count, a complete list, the steps of a process, what an item is related to, a path between two items, or the items missing something, is answered from the ontology's graph rather than the data.
The model picks one of the app's fixed read-only graph queries and its parameters; it writes no Cypher, and every name it gives is a value, never part of a statement.
A question for the steps of a process the graph holds is answered from the graph even when the documents describe the process, since the passages hold only some of its steps; the passages that describe it stay the answer's sources.

| Query | Answers | Example |
| ----- | ------- | ------- |
| `count` | How many items of a type there are, or of each of several types, one row per type, in a review state (`extracted` or `certified`) or from one document | "How many terms, roles and systems are there?" |
| `list` | The items of a type by name, with the same filters and the words their names hold, a page at a time | "List the acronyms" |
| `neighbours` | What an item is related to, 1 or 2 steps away, through every relationship or one | "What is a frog run related to?" |
| `process` | A process's steps in order, with the roles that perform each and the systems it uses, and the business rules stated in the same documents | "What are the steps of the returns process?" |
| `path` | How two items are related: through a table two terms share, else the shortest path of at most 4 steps | "How is a customer related to a city?" |
| `gaps` | The items of a type with no definition, no source, or whose source was lost; the steps no role performs, and the processes with such a step | "Which terms have no definition?", "How many processes are missing a role?" |

The types are Term, Acronym, Process, Step, Role, System, BusinessRule, Table, Column, Metric, Document, Database, Schema and Tag.
A term reaches a table as the **Terms** page relates them: the table represents the term, or one of its columns has an attribute of the term or refers to it.
Unless the question names one relationship, `neighbours` lists those tables among what a term is related to, and the terms it shares one with; `path` joins a term and such a table in one step, and two terms through a table they share, before it looks for any other path.
A path, and the second step of `neighbours`, never go through a document or a tag, which join many items without relating them.
The extraction ties a business rule only to what it is about, never to a process or a step, so the rules of a `process` answer are those its documents state, and two processes of one document show the same rules.
A count or a list of the data's own rows, such as orders or customers, is a query of the semantic project, not a graph query.

A name in the question, such as "the returns process", is taken for an item by its exact name or a synonym first, then by the words of its name, then by meaning through the ontology's vectors.
When several items fit about as well, the answer says which one it took and names the others.
When nothing fits, the answer says so and no query runs.

The statements of one question run on the generation of the ontology the chat reads, within 10 seconds in all, as in **Settings > Cypher**; past that the question ends with an error.
An answer shows at most 200 rows, a page of a list 50 unless the question asks for another size, and says when a list was cut; the next page is asked for in the same conversation.
Every member who may chat may ask them, and they show what the **Terms**, **Processes** and **Data > Documents** views show: never a statement a member rejected, nor the steps of a rejected process, nor what only documents the path guard refuses state.

The sentence above the rows is the app's, such as `There are 3 processes.`, `There are 17 Terms, 6 roles and 5 systems.` or `The process "Handling a return" has 4 steps; 3 business rules are stated in the same documents:`, and no model writes it.
It is in English in an app of any UI language, as the chat's other answers are ([The language of the ontology app][the-language-of-the-ontology-app]).
The rows are a table in which each item links to its page: a term to **Terms**, a process or step to the **Processes** view, a role, system or business rule to the **Exploration** page, a table or column to the catalog, a document to its details in **Data > Documents**.
The **Semantic query** shows the graph query, its parameters, what each name was taken for and the number of rows.
A later question can draw those rows again or ask about them, as for a query's rows, and "the next page" or "only the certified ones" changes the graph query.
Only a count has a number to draw: asked for as a chart, in the question or later, a count is drawn with a bar per type, and the rows of the other queries are shown as a table again, with a sentence that says there is nothing to chart.

#### The chat's conversation

The **Chat** page is the chat of the system's agent, an [agent deployment][share-an-agent-through-a-chat-app] the build creates beside the app.
The agent keeps each member's conversations, listed beside the chat, so a conversation left and opened again continues where it stopped.
It works on a question with the system's LLM, the **LLM, for SQL generation, compilation and the chat agent** of the form, which should be a model that calls tools well, and shows its steps as they are taken.
While that model cannot be reached, the app plans and answers each question alone.
The agent answers a question only with the member's session the app keeps for the **Chat** page, so that the question runs as that member: a question from the Hopsworks agent panel, another agent or an evaluation carries none, and gets a reply that says to ask on the app's **Chat** page, with the page's address once the app has started.

The agent picks what a question needs:

- the app's planner, for a number, a trend, a list, a chart or what the documents say: the rest of this section describes its answers;
- the ontology graph, with Cypher or by name, for what a term means, how items relate, a process's steps or a business rule;
- the semantic layer, for the tables, metrics and fields that exist, a look at a table's rows, and a statement of its own when the planner has none, always as you, so it reads what you may read;
- the [context files][context-files-of-an-ontology] and Markdown views of the ontology, which it reads as files, beside a directory of the conversation's own, deleted a day after the conversation's last question;
- the model's own knowledge, for a question that is not about the organisation.

The agent knows the tables of the ontology, not the project's other feature groups, and it runs no commands or programs: use the [Terminal](../compute/terminal.md) for those, where they run as you.

Every answer ends with where it came from, worked out from the tools the agent called: from your data, the ontology, your documents, the context files, or the model's general knowledge.
A figure in the answer that no tool gave is listed as worked out by the model.

Asked to, the agent changes the ontology for you, within your role in the app: terms with their definitions, synonyms and relations, acronyms, processes with their steps, roles, systems and rules, and the context files.
"Add customer number as a synonym of Customer ID" or "certify the process Closing a month" is written at once, as a new generation that a Data owner can undo ([Restore an earlier generation][restore-an-earlier-generation]), and the answer says what changed.
When the app did not say whether it made a change, because it stopped or took too long, the answer names that change, so you can look before you ask for it again.
An answer that ends with "Nothing was changed in the ontology." changed nothing and proposed nothing: ask again.
It does not change tags or the rules that set them, since those decide who sees what.

Under a reply, **Good response** records the thumbs up at once and **Bad response** opens a form for what was wrong and the answer it should have given; both are recorded with the turn's trace, which a Data owner or Data scientist reads on the agent's page under **Deployments**.
**Settings > Context** lists what the answers marked wrong had used.
A question a new conversation offers, one of the questions the ontology suggested, goes to the app as it is written, which answers it with its saved query without a plan, and is a turn of the conversation like any other, so the next question can change it or ask about its result.
While the agent's chat app is not serving, the **Chat** page is the app's own chat, which answers with the planner alone and records no trace or feedback; `hops ontology ask` asks the planner too.

The app plans a question with its conversation's last turns: each earlier question, its answer, its semantic query and the rows it showed, up to five turns, eight rows a turn and 8,000 characters, the oldest left out first.
So a follow-up such as "by month", "only 2025", "top 5 instead" or "and for Georgia?" changes the earlier query rather than starting a new one, and a new question that names no earlier turn does not inherit its filters.

A question about what was already shown runs no query:

- **Redraw**: "graph this", "as a line chart", "as a table" or "draw a diagram" draws an earlier answer's rows again, as asked; when those rows cannot give what is asked, such as months the earlier answer did not group by, a query built from that answer runs instead.
- **About the result**: "why is March lower?" or "which status is largest?" is answered from the rows shown and the served definitions of the metrics and dimensions they name; the answer says it answers from the result shown, and a figure that is in neither is refused.
- **Nothing to refer to**: a first question that refers to an earlier answer, such as "graph this", says that the conversation has none yet.

A column tagged as personal data is identified and tagged, and is otherwise answered like any other column: a turn that reads it is drawn and explained again as any other is.
Its **Semantic query** names the kind, `redraw`, `about_result` or `no_earlier_turn`, and the turn it refers to.
A redrawn answer can be added to the dashboard: its tile runs the query of the answer it redrew, drawn as redrawn.
The answer keeps up to 1,000 rows, and its **Semantic query** names the semantic project and the build that answered.
The app answers at most four questions at a time; past that it answers HTTP 429 with `Retry-After`.

From a terminal:

```bash
hops ontology status sales-ontology                                      # can it answer, and what stops it; exits 1 when it cannot
hops ontology ask sales-ontology "Which state has the most customers, and how many?"   # the answer, its semantic query, its SQL, up to 100 rows and its sources
hops ontology ask sales-ontology "How many orders did they place?" --conversation-id <uuid>  # a follow-up in a saved conversation
hops ontology checkpoint sales-ontology                                  # the accepted generation of the ontology graph, and where to read it
```

`hops ontology ask` prints each step as it is taken, then the answer, its citations of documents, then a `Semantic query (<kind>) on <project>, build <id>:` block with what it asked for, such as the metrics, the group-bys, the filters and the time range, then the compiled SQL, up to 100 rows, a drafted metric with its words, its YAML and the command that confirms it, and the answer's sources.
It says how many rows the query returned when it returned more.
With `--json` it prints `answer`, `sql`, `rows`, `row_count`, `truncated`, `reasoning`, `chart`, `sources`, `semantic_query`, `draft` and `passages` instead.
Without `--conversation-id` a question is answered on its own: no history, no conversation and no chart.
The app still records it for **History**, which Data owners read: who asked it and when, the question, and the answer with its SQL, without its rows.
It waits 900 seconds for the answer, which `--timeout` changes.

The sources of an answer say where it came from and when: the generation of the ontology it used, the semantic query with its project and build, the entity resolutions applied to the question, the models used, and when the answer started and finished.
**Sources** under an answer in the chat shows the same.

`hops ontology status` prints the app's state, whether it is serving, its URL, whether the ontology is compiled (`ontology_compiled`), whether a source is ingested (`sources_ingested`) and which (`sources`), and whether a feature store is in the catalog (`catalog_present`, `databases`), then a `blocker:` line for each thing that stops the system from answering.
A system whose only source is its feature groups is ready like one with data sources.

- **The app is `<state>`; start it with `hops app start <name>`**: read `hops app logs <name>` when it does not start.
- **No source is ingested yet**: run `hops job run <name>-ingest --wait`; its log names the source that failed.
- **The ontology is not compiled yet**: switch on **Enable Semantic Compilation** in the app's **Settings**, which starts a compile run, or run the compile job with `--force`.

When an answer comes back empty, `hops ontology status` separates a system that is not ready from a question the ontology does not cover.

The Hopsworks MCP server, `hopsworks-mcp`, which ships with the `hopsworks` library, has the same reads as tools; each takes the system's name as `system`:

| Tool | Returns |
| --- | --- |
| `check_readiness` | Whether the system can answer, and what stops it |
| `search_terms` | The terms whose name contains a string |
| `get_term` | One term, with its description, synonyms and related terms |
| `get_term_columns` | The columns a term maps to |
| `get_term_metrics` | The metrics the semantic project serves over a term's tables, and the fields over their columns |
| `list_system_metrics` | The system's semantic project, the build it serves, and every metric of that build, read from the semantic layer |
| `describe_table` | One table, with the terms that reference it |
| `check_answerable` | How well the ontology covers the entities of a question, without asking it |
| `ask_question` | The answer, its semantic query, its SQL, up to 100 rows, a drafted metric when no metric answers, and the passages of documents it cites; it takes tens of seconds and reports each step as progress |
| `list_documents` | The documents the system reads, with their kinds, pages, passages and statements by state |
| `list_document_items` | What the documents state, by kind, state and document, each with its citation |

#### Context files of an ontology

Context files are Markdown the chat agent reads beside the ontology.
A Data owner or Data scientist writes them in **Settings > Context**, or asks the chat agent to; only a Data owner writes a policy, makes a document a policy or a policy something else, and adds, edits, removes, certifies or rejects the rules of a policy document.
A file somebody else changed since you opened it is neither replaced nor deleted: the page says so, and you make your change in the file as it is now.
The agent's changes are held to the same: it reads the file as it is before it replaces or deletes it.
Every member sees what the agent reads in **Data > Context**: the context files under `/context/` and the ontology as Markdown under `/views/`, as the latest generation of the ontology holds them, each file rendered and its links followed.
The files under `/views/` are generated from the ontology and read-only: change the ontology, and they follow in about a minute.
In them, `[not reviewed]` follows what nobody has certified yet.

| Path | What it is | When the agent reads it |
| --- | --- | --- |
| `AGENTS.md` | How to answer from this ontology; the system starts with a default one, which says which tool answers which kind of question | On every turn |
| `policies/<name>.md` | Rules that bind every answer they apply to | On every turn |
| `skills/<name>/SKILL.md` | A procedure for a kind of question, with files beside it in `skills/<name>/references/` | Its description on every turn, the file when the description fits the question |
| `guides/<name>.md` | How the organisation works | When it looks for it |

Paths are in lower case, apart from `AGENTS.md` and `SKILL.md`, and a file holds up to 100,000 characters.
A `SKILL.md` starts with front matter that names the skill and says when it is used:

```markdown
---
name: month-end
description: How to answer questions about closing a month
---

Compare the month with the same month a year earlier, and leave out orders that are still open.
```

The business rules of documents read as `policy` join the policies, in `policies/_documents.md`.
The agent's prompt holds up to 32,000 characters of policies; past that it names the rest, for the agent to read before it answers.
While the agent cannot read the context files, it says so and answers nothing, rather than answer without the policies.
A policy says how the agent answers, and grants no access: a member's role and the semantic layer decide what an answer may show.

When the chat agent changes `AGENTS.md`, a skill, a policy or a rule of a policy document, nothing is written yet.
A dialog opens with its answer and shows the lines the change removes and adds:

- **Confirm** makes the change, as the member who asked and with the role they have then. The agent follows it in about a minute.
- **Discard** drops it.
- **Later** closes the dialog and leaves the change waiting, for a day at most. **Review** under the answer opens it again.

Only the member who asked sees the change, and answering "yes" in the chat does not confirm it.
A change to a file or a rule that somebody else changed since the agent read it is refused: ask the agent again.
A guide, and what else the agent changes in the ontology, is written at once.

The files are kept in the ontology graph, so each change is a generation, with who made it, and restoring an earlier generation brings back the files it had.
The agent reads them from the project's copy of the ontology, about a minute after a change, where every member of the project can read them too: `context/` in the newest directory of `Resources/ontology/<name>/graph/`, beside `views/`, the ontology as Markdown.

**What wrong answers used**, on the same page, ranks the metrics and context files that the newest answers marked wrong had drawn on, with their questions, and lists those answered from the model's general knowledge, where the ontology may lack what was asked.

#### The dashboard of an ontology

The **Dashboard** page keeps answers of the chat as tiles.
A system has one dashboard, shared by its Data owners and Data scientists; Observers and Feature store restricted members do not see it, since its tiles show data.

- **Add to dashboard**, under the chart or the table of a chat answer that ran a metric query or a listing, adds the answer as a tile.
  The tile takes the question as its title, the answer's semantic query and its chart, and runs the query once for its first result.
  An answer from the documents alone, a refusal and a drafted metric that is not confirmed cannot be added.
- **Refresh**, in a tile's menu, and **Refresh all** run the tile's semantic query again on the build the semantic layer serves, as the member who refreshes, and draw the chart from the new rows; no LLM is called.
  The tiles are shared and their results are not: each member sees the rows of their own last refresh, with its time, its build and its number of rows, and a tile they never ran shows none until they refresh it.
- **Chart** and **Table** switch a tile between its chart and its rows.
- **Open query** shows the semantic query and the SQL the semantic layer compiled.
  Conversations are private, so the link to the answer the tile came from is offered to the member who added it; other members see who added it.
- **Rename** and **Remove** act for every member.

A tile whose query the served build no longer accepts, because a metric or a field it names is gone, is marked **Not current** with the reason and keeps its last result, as does a tile whose refresh failed.
A tile whose query reads a column tagged as personal data is shown and refreshed like any other.

A dashboard holds up to 24 tiles and a tile keeps up to 1,000 rows.
Two refreshes run at a time; a third waits up to 20 seconds, after which the app answers HTTP 429 with `Retry-After`.

#### Drafted metrics in an ontology

When no metric of the semantic project answers a question, the chat drafts one: an aggregate calculation of a dataset, or a ratio or another expression over the metrics the dataset has.
The semantic layer validates the draft without saving it, and nothing changes in the semantic project until the member who asked confirms it.
The answer shows the draft in words and as the YAML of `models/drafted/<dataset>.<metric>.yml`, with **Confirm and add to the semantic layer** in the chat.
Only the member who asked sees the draft and confirms it.

From a terminal, the draft's id and hash are in the answer:

```bash
hops ontology draft show sales-ontology <draft id>                         # the draft and where its confirmation stands
hops ontology draft confirm sales-ontology <draft id> --hash <hash>         # add it to the semantic project, and answer the question with it
```

| State | Meaning |
| --- | --- |
| `pending_confirmation` | Drafted, waiting for its asker; also a confirmed draft whose query no served build ran in time, with the message why |
| `confirming` | Being saved and compiled |
| `completed` | Served: the question is answered with it, and the answer is added to the conversation |
| `pending_promotion` | Valid, in a `PINNED` project: a Data owner promotes the build in Hopsworks before it answers |
| `failed` | The semantic layer refused the build; the message says why, and the file is deleted again |

A confirmation saves the definition, compiles the project and, in `FOLLOW`, waits until the semantic layer serves the asker a build that holds it, the one it compiled or a later one, for the gateway's session time plus 30 seconds, 90 seconds by default.
When no served build runs the draft's question by then, the draft goes back to `pending_confirmation` with the reason, and confirming it again checks the served build once more.
Repeating it, after a lost connection for example, answers with where the first one left the draft and runs nothing again.
One draft is added at a time per system: while another is being added, the confirmation answers HTTP 409 with `Retry-After`.
`hops ontology draft confirm --json` prints `draft` and `answer`, and the command exits 1 when the draft ends `failed`.

The chat refuses a draft, and says why, when it computes what a metric the project serves already computes, when it is a ratio of a metric over itself, or when the semantic layer accepts it only with a warning that its queries would fail.
Who asked for a drafted metric, and the question, stay in the app's tables; the semantic project and the graph hold only the definition.

#### Entity resolution in an ontology

The data can spell one name several ways, such as `IBM`, `I.B.M.` and `International Business Machines`, and a count or a join over the raw values treats each spelling as a customer of its own.
Entity resolution groups the spellings of one entity of a term, such as Customer, and the chat then uses every spelling of an entity a question names.

Compile proposes which columns name the entities of a term, such as a customer's or a supplier's name.
A term's **Entities**, on the app's **Terms** page, lists them under **Proposed columns**, where a Data owner or Data scientist decides each one with **Certify** or **Reject**, and the certified ones under **Certified columns**.
Entity resolution runs at the end of every compile run, and on its own as the `<name>-resolve` job; certifying a column starts neither, so the column's entities appear after the next one.
It reads the distinct values of every certified column through Trino, at most 50,000 per column and run, and groups the spellings of one entity: by their normalised form (case, punctuation, whitespace and legal forms such as Inc. or GmbH), by the similarity of their embeddings, and, for a pair it cannot decide, by asking the LLM, which sees each value with up to three other columns of a row that holds it.
Spellings from different sources resolve into the same entities.
Columns tagged as personal data are left out: the build writes `entity_resolution_pii: false` into `ontology.yaml`.

For each term, the spellings go into the online feature group `<name_>_<term>_<key>_entity_alias`, each with the entity it names and how it was matched (`normalised`, `rule`, `embedding`, `model` or `person`), and their embeddings into `<name_>_<term>_<key>_entity_vectors`.
**Entities** also lists the term's entities with their spellings: select entities and **Merge** joins them into one, and **Split off** moves a spelling out of its entity.
A later run never undoes a person's merge or split.

When a question names an entity, the chat finds the name among the spellings, by its normalised form or else by its embedding, and the step that writes the semantic query gets every spelling of that entity, up to 20, in each column that holds them, to filter that column by.
The answer's sources list each resolution: the name in the question, the term and the entity it resolved to, how it was matched, and the spellings per column.

```bash
hops job run sales-ontology-resolve --wait
hops job run sales-ontology-resolve --wait --args "--config Users/<user>/sales-ontology/ontology.yaml --entity-type Customer"
```

#### Read the ontology graph

The app publishes each saved edit, and every job each of its steps, as a checkpoint: a closed relate store in a new `checkpoint-<id>` directory of `relate/graph/`, in the system's directory, which is never written again.
A history in the app's tables accepts one checkpoint at a time as the next generation of the ontology.
`relate/graph/` also holds older generations and uploads that were never accepted, so its newest directory is not necessarily the ontology: `hops ontology checkpoint` names the accepted one.

| Reader | Reads | Which holds |
| --- | --- | --- |
| The system's owner | the accepted checkpoint in the store, `owner reads` of `hops ontology checkpoint` | Everything, the columns' sample values, the tagging rules and where each fact came from included |
| Every other member, Observers included | the project's copy, the newest `checkpoint-<generation>-v<version>-<id>` in `/hopsfs/Resources/ontology/<name>/graph/` | What an Observer can read in the app |

A job builds the project's copy from the accepted generation when it ends, and the app builds it about 30 seconds after it serves an edit, so the copy can be a generation behind for that long.
The copy holds the custom analyses the app lists to an Observer: those not rejected, with a structured query.
Only complete copies carry a `checkpoint-` name, and the names sort by generation, so the last one listed is the newest; the copy before it is removed once the new one is in place.
The copy leaves out the columns' sample values and profiles, the tables' keys and the feature groups they are bound to, the tagging rules, user groups, zones and term families, which columns name entities, where each fact came from, and the properties of relationships.

```bash
hops ontology checkpoint sales-ontology
```

```text
FIELD            VALUE
---------------  -------------------------------------------------------------------------
checkpoint       <id>
generation       <generation>
head generation  <generation>
published at     <UTC time>
graph model      3
owner reads      /hopsfs/Users/<user>/sales-ontology/relate/graph/checkpoint-<id>
members read     /hopsfs/Resources/ontology/sales-ontology/graph/checkpoint-* (the newest)
```

`generation` is the generation the app serves, and `head generation` the newest one the history accepted: they differ for the seconds the app takes to install what a job published, and the command then says to run it again.
With `--json` it prints `checkpoint_id`, `generation`, `head_generation`, `published_at`, `graph_model`, `owner_path` and `project_copy`.
The command reaches the app through its proxy, so Observers and Feature store restricted members, who cannot mint the proxy token, list the project's copy instead.

```bash
# The owner
G=$(hops ontology checkpoint sales-ontology --json | python -c "import json, sys; print(json.load(sys.stdin)['owner_path'])")
# Every other member
G=$(ls -d /hopsfs/Resources/ontology/sales-ontology/graph/checkpoint-* | tail -1)
relate --read-only -d $G --json "MATCH (t:Table)-[:REPRESENTS]->(term:Term) RETURN t.name AS table, term.name AS term, term.synonyms AS synonyms"
```

```python
import pathlib

import relate


copies = pathlib.Path("/hopsfs/Resources/ontology/sales-ontology/graph")
graph = relate.connect(str(max(copies.glob("checkpoint-*"))), read_only=True)
metrics = graph.execute(
    "MATCH (m:Metric)-[:READS]->(:Table)-[:REPRESENTS]->(:Term {name: $term}) "
    "RETURN DISTINCT m.name AS metric, m.type AS type, m.origin AS origin",
    {"term": "Order"},
)
for row in metrics:
    print(row)
graph.close()
```

Open a checkpoint read-only, with `--read-only` or `read_only=True`: a writable open writes a log into it, after which it no longer matches its `publication.json`, and the app and the jobs refuse a checkpoint of the store in that state.
A read-only open loads the generation into memory once and keeps it; for a newer generation, find the checkpoint again and open it.
Each checkpoint holds `publication.json` beside the store: the system, the generation, the publication time, the graph model, the relate version that wrote it, and the counts per label and relationship type.
The `relate` CLI and the `relate-db` Python package are in the `python-feature-pipeline`, `python-app-pipeline` and `python-agent-pipeline` environments and in the terminal, whose coding agents also have relate's skill.

In graph model 3 a system's sources are feature groups: `Database` is the feature store, `Schema` the data source a table is mounted from or `feature_groups` for those picked directly, `Table` a feature group and `Column` a feature.

- **Nodes**: `Database`, `Schema` (with `source`, the `ontology.yaml` entry that selected it), `Table`, `Column` (with `dimension`, the served build's field over it, such as `sales_orders.status`), `Term`, `ColumnAttribute`, `Metric` (a metric of the served build, named `<table>.<field>`, with its `type`, `aggregate`, or `derived` for one that reads other metrics, and its origin, `generated`, `drafted` or `authored`), `CustomAnalysis`, `Tag` and `Acronym`; the owner's store also has `Rule`, `Group`, `Account`, `TermFamily`, `Zone` and one `Ontology` node, which names the build the graph mirrors.
- **Relationships**: `CONTAINS` from the feature store down to its features, `FOREIGN_KEY` between columns, `REPRESENTS` from a table to its term, `HAS_ATTRIBUTE` and `SEMANTIC_FK` from a column to an attribute, `PROPERTY_OF` from an attribute to its term, `READS` from a metric to each table and column it reads, and `TAGGED` to a tag; the owner's store also has `APPLIES`, `HAS_MEMBER`, `MEMBER_OF`, `NAMES` (from a column to the term whose entities it names) and `ZONE_OF`.

In the owner's store, every node and relationship but the `Ontology` node says where its fact came from: `src`, one of `source_catalog`, `feature_group`, `source_comment`, `platform_intelligence`, `model`, `person`, `rule`, `entity_resolution` and `semantic_layer`; `src_ref`, where in that source, such as a feature group and its version or a rule; `at`, when; `by`, the job run, the request or the user that wrote it; and `gen`, the operation that first wrote it.
A changed fact keeps its `gen` and takes the new `src`, `src_ref`, `at` and `by`; its earlier states are in the generations the store keeps.

```bash
relate --read-only -d $G --json "MATCH (t:Term) RETURN t.name AS term, t.src AS source, t.src_ref AS ref, t.at AS at, t.by AS by"
```

The `hops-ontology` skill lists every property, with more queries.

In the app, **Settings > Cypher** runs a Cypher statement that reads, for a Data owner and for the system's owner, whatever the owner's project role, on the stores the table above gives each: the system's owner on the generation the app serves, or on the project's copy, and a Data owner who is not the owner on the project's copy, who is refused the generation the app serves with HTTP 403.
Every other member is refused with HTTP 403, `Missing permission: cypher:query`, and does not see the page, because relate cannot cap the memory one statement takes.
The page names the store and its generation, offers example statements, such as the terms with their descriptions or each process's steps, and runs the statement with **Run** or Ctrl+Enter.
The rows show in a table, a node as its labels and properties and a relationship as its type and properties, with their number and how long the statement took; relate's error shows as relate gives it.
Nothing is written: both stores are opened read-only, so relate refuses a statement that creates, merges, sets or deletes.
Before a statement runs, the page reads relate's plan of it, and refuses with HTTP 400 a plan that holds a `UNION` of the statement's own branches, `LOAD CSV`, or a call of any procedure but those that read: `db.labels`, `db.propertyKeys`, `db.relationshipTypes`, the `db.schema` procedures, the fulltext and vector index queries, `db.info`, `db.ping`, `dbms.components` and `dbms.info`.
`LOAD CSV` and a call of any other procedure are also refused wherever the statement's text holds them, subqueries included.
A statement that only mentions them in a string or a comment runs.
A union is refused because a `LIMIT` caps only its last branch; run each branch on its own, or the union inside a `CALL` subquery.
A statement runs only when its plan shows a `LIMIT` capping all of its rows: the `LIMIT` the page appends, which stops relate at the rows asked for, or the statement's own final `LIMIT`, when that is at most the rows asked for.
One with a `LIMIT` of its own above them, or that does not end with `RETURN`, such as a procedure call without `YIELD`, is refused with HTTP 400 and says how to write it.
A statement runs for at most 10 seconds, reading its rows included, after which it is stopped with HTTP 408, and returns at most 1,000 rows, 200 by default, with each value cut at 4,096 characters and the answer at 2 MiB of JSON, column names included; the page says when it cut them.
The app runs at most two statements at a time, at most one of them on the owner's store, and answers HTTP 429 beyond that.
Earlier generations and the vectors store are not offered.

#### Ontology jobs

The jobs run in the system's environment with 2 cores, 4096 MB and no GPU.
Their default arguments name the system's configuration, `--config <dir>/ontology.yaml`, where `<dir>` is the system's directory relative to the project, such as `Users/<user>/sales-ontology`.
A job holds the ontology for its whole run and publishes its work as it goes: ingest after each source, compile after each of its steps, reset when it ends.
What a source that fails had written is dropped, and the generation published before it stays.
A job that starts while another job holds the ontology waits up to 15 minutes for it to end, then fails, and its log names the job that holds it.
When a job ends it deletes the checkpoints the store no longer keeps and builds the project's copy of the newest generation.

- `<name>-ingest [--source <data source>]` runs the sources stage, reads the feature groups and their features into the catalog, detects personal data, and embeds the tables and columns into the vectors store, then starts the compile job when compilation is switched on.
  `--source` ingests one data source, or `feature_groups` for the picked feature groups.
  It runs on its schedule, and exits 1 when a source fails.
- `<name>-compile [--force]` compiles the catalog into terms and joins, generates and publishes the semantic project, mirrors its served build into the graph, embeds what changed into the vectors store, and then resolves the entities of the certified entity columns.
  It compiles only while **Enable Semantic Compilation** is on, and `--force` compiles regardless; `--publish-only` publishes the suggested questions again without compiling.
  It runs on its schedule, after ingest, and when compilation is switched on, and exits 1 when the compilation fails.
- `<name>-embed [--database <database>]` brings the vectors store up to date with the accepted generation of the ontology, of one database with `--database`: it embeds every object whose text changed since it was last embedded and deletes the vectors of objects that are gone.
  It fails when an embedding fails, and the objects whose embedding failed keep their old vectors, which the search leaves out.
- `<name>-reset --semantic [--database <database>]` deletes the terms and their vectors, of one database with `--database`, and compiles them again; **Reset** in **Semantic Compilation** starts it.
  It publishes the new ontology only when that compile succeeds; otherwise the previous one stays and the job fails.
- `<name>-documents [--scan <path>] [--scan-pages <n>] [--extract-calls <n>]`, for a system with documents, reads the documents' changed files into passages, extracts what they state into the ontology, and starts compile when that changed a term or a description ([Documents of an ontology][documents-of-an-ontology]); `--scan` scans one document's pages without text whatever its entry says, `--scan-pages` sets the most pages a run scans, 200 by default, and `--extract-calls` the most LLM calls its extraction makes, 200 by default, leaving the rest for the next run.
  It runs half an hour after ingest, and exits 1 when a file fails or the vision model is refused.
- `<name>-resolve [--entity-type <term>] [--max-values <n>]` resolves the entities of the certified entity columns, of one term with `--entity-type`, reading at most `--max-values` distinct values per column, 50,000 by default.
  It writes the entity resolution feature groups and publishes nothing, and exits 1 when a term fails.
- `<name>-translate`, for an app in another language than English, translates the app's own text into `ui.language` and writes it to `ui/messages.<language>.json` in the system's directory ([The language of the ontology app][the-language-of-the-ontology-app]).
  It needs no database and does not hold the ontology, has no schedule, and exits 1 when it could translate none of the text it had to.

An execution runs with the arguments it is given instead of the job's default arguments, so arguments given by hand repeat `--config`:

```bash
hops job run sales-ontology-ingest --wait   # the default arguments
hops job run sales-ontology-ingest --wait --args "--config Users/<user>/sales-ontology/ontology.yaml --source sales_mysql"
```

A scheduled run starts as its job's creator, which `system.yaml` records for each job.

The app starts or schedules a job by the name `ontology.yaml` records under `jobs` only when it is this system's job: it runs `jobs/<step>.py` in the system's directory, such as `jobs/compile.py`, with one `--config` that names the system's `ontology.yaml`, as the build makes each job.
The name of a deleted job can be taken by any job of the project, and a job made by hand under a recorded name is refused with the reason, which says what it runs; the app neither starts it nor makes the documents job of it or schedules that job after it.
Switching compilation on then answers HTTP 409 with the reason and stays on, and **Reset** answers HTTP 502 with it.
For such a documents job, **Add and read now**, **Index now** and **Remove** answer HTTP 409 and change nothing; for such an ingest job, their message says why the documents job was not made or scheduled.
Name the system's job under `jobs` in `ontology.yaml`, or rename or delete the other job.

#### What an ontology keeps, and for how long

- **The graph store** keeps, of the accepted generations, the last five, every one accepted in the last hour, and the last one accepted on each of the seven UTC days before today.
  When a job ends it deletes the checkpoints of the other generations and the uploads that were never accepted.
- **The vectors store** keeps the last two accepted generations, since it can be built again from the graph; when a job ends it deletes the others and the uploads that were never accepted.
- **The project's copy** keeps the newest generation only.
- **The semantic project** keeps its definitions in `Resources/ontology/<name>/semantic`, and the semantic layer keeps its builds.
- **The dashboard** keeps its tiles as rows of an app table and each member's last result of a tile as a file in the system's directory, in its owner's home; removing a tile deletes its results.

The generations the stores keep sit in the system's directory with the rest of the stores, so they are no backup: losing the directory loses them too.
The two stores and the semantic project's definitions are files on HopsFS and the history is rows in RonDB, so what protects an ontology is the cluster's backup of HopsFS and RonDB, as described in [Disaster Recovery][disaster-recovery]; whether a cluster is backed up, and how often, is up to its administrator.

#### Restore an earlier generation

A Data owner lists the generations the graph store still keeps and publishes one of them again as the newest, after a bad reset for example:

```bash
hops ontology history <name>                    # newest first: checkpoint id, generation, state, when it was accepted, what it was restored from
hops ontology restore <name> <checkpoint id>    # publish that generation again as the newest; the app serves it when the command returns
```

A restore adds a generation and deletes nothing, so the generation it replaces can be restored in turn.
It is refused while one of the system's jobs runs: run it again once the job has ended.
The vectors are rebuilt for the restored generation in the background, and until then a search can miss objects the restore brought back.
A copy of a checkpoint directory put back into the system's `relate/graph/` under its own name is restored by its id in the same way, as long as the history still lists that checkpoint.
A restore changes the graph, not the semantic project: the app mirrors the build the semantic layer serves into the restored generation within about a minute.

#### Upgrade an ontology system

A system built with `ontology.yaml` schema version 1, whose sources the ontology read through its own connections, is not upgraded: its app refuses to start with a message that says to rebuild it, and so does every job.
Delete it with `hops factory system delete <name> --assets`, which also deletes the semantic projects it published, and build it again.
Its SQL attributes, the import and export of models, the query history and the predictive analyses are gone in this version: the semantic project's metrics answer the questions instead.

An `ontology.yaml` at schema version 2 that leaves out `describe_tables` is read as `true` by this version's app, where earlier apps read it as `false`.
So where Platform Intelligence is on, a system moved to this app starts sampling up to 50 rows per newly mounted table before personal-data detection, for the project's default LLM.
To keep the previous behaviour, set `describe_tables: false` in the system's `ontology.yaml` before its first ingest on the new app; an explicit `true` or `false` keeps its meaning.

Each Hopsworks release installs one relate version: the `relate` CLI and the `relate-db` package in the `python-feature-pipeline`, `python-app-pipeline` and `python-agent-pipeline` environments and in the terminal are the version the ontology app pins.
A store written by a newer relate does not open in an older one.
Each checkpoint's `publication.json` records the relate version that wrote it, and the app and the jobs refuse a checkpoint written by a newer relate than their own.
relate 1.5.0 opens a store that relate 1.4.0 wrote read-only only after one writable open, and a checkpoint is never written again once published.
So the first writer of a system on relate 1.5.0 publishes its head again: the app before it serves, or a job right after it checks the store out, whichever starts first, opens a copy of the head writable once and publishes it as the next generation, with the same content.
The vectors are published again the same way, and a restore of a generation that relate 1.4.0 wrote publishes such a copy too.
The project's copy is built from the new generation as the app starts, or when the job ends.
Until then, relate 1.5.0 in a terminal or a job refuses to open the older checkpoints and copies: run `hops ontology checkpoint` again once the app serves, and never open a checkpoint writable to get past the refusal, since it would no longer match its `publication.json`.
Move a system to an environment with relate 1.5.0 while none of its jobs runs: a job still running on relate 1.4.0 holds the lease and goes on publishing what relate 1.5.0 cannot read, and the app stops waiting for it after 30 s and does not start.
Once the system has moved, relate 1.4.0, in a terminal started before the upgrade or an environment cloned before it, cannot open the generations it publishes.
relate 1.7.0 opens the stores relate 1.5.0 wrote as they are, so a system on relate 1.5.0 moves to it without such a step.
relate 1.5.0 cannot open what relate 1.7.0 writes, so a system is not moved back once its app has served on relate 1.7.0.
An upgrade of Hopsworks does not upgrade a cloned environment ([Concerning upgrades][concerning-upgrades]): a system built in an `ontology-<commit>` clone keeps running in it, and a system built after the upgrade runs in `python-agent-pipeline` when the upgraded image ships the app the release pins, or gets a new clone.
An environment cloned before the upgrade keeps the relate it was cloned with, so it cannot open the graph of a system that a newer relate writes; clone the environment again from the upgraded base environment to read it.

The ontology app moved from the `python-feature-pipeline` image to `python-agent-pipeline`.
A system whose `system.yaml` records `env.name: python-feature-pipeline`, as one built before the move does, runs its app and jobs in that environment, and they fail at their next start on the upgraded image, which no longer ships the app.
A Data owner moves such a system to the environment of its pin:

1. Before the upgrade, pause the schedules of the system's jobs, `<name>-ingest`, `<name>-compile` and any other with a schedule, with each job's `pause_schedule()` in the Python API, and wait until none of the system's jobs runs: the app waits 30 s for a running job and then does not start.
2. After the upgrade, ask Claude Code in the system's directory to move the system, as the `hops-ontology` skill's README says under "Moving a built system": it stops the app, moves the app and its jobs to `python-agent-pipeline`, or to an `ontology-<commit>` clone of it when the image does not ship the app at the system's pin, translates the app's new text when its language is not English, and starts the app.
3. Resume the schedules with each job's `resume_schedule()`.

Hopsworks 5.3.2 moves the semantic layer to MetricFlow v2, which reads none of the definitions an earlier ontology app wrote.
Once the system runs the upgraded app:

1. As a Data owner, give its app semantic access, `semantic_access=True` of [`AppApi.create_app`][hopsworks_common.core.app_api.AppApi.create_app]: the chat and the dashboard refuse a question that comes without a member's token.
2. Delete the old files under the semantic project's root, `dbt_project.yml`, `models/time_spine.yml` and the drafted metrics in `models/drafted/`, and rewrite in v2 the definitions members added.
3. Run the compile job, which writes `models/generated.yml` again and publishes it.

Members confirm their drafted metrics again.
The dashboard's earlier tiles no longer run: remove them, and add each answer again from a new question.

#### Delete an ontology

**Delete** on the system's page, or `hops factory system delete <name> --assets`, deletes what the system created, as its `system.yaml` records it; it needs a Data owner, and it lists every step before it asks for confirmation:

- the app, with its tables, the jobs, and the chat agent, with its chat app and that app's folder, `Resources/chat-apps/<agent>_chat`;
- the documents feature groups, `<name_>_documents`, `<name_>_passages` and `<name_>_document_pages`, which `system.yaml` records under `documents.writes`;
- the semantic project, found by the id `system.yaml` records and deleted only while the project of that name still has that id and root; the definitions members wrote under its root are listed before the confirmation and deleted with it; an adopted semantic project, recorded with `created: false`, is kept;
- the Trino catalogs and the mounted feature groups the system created, those with `created: true`, and never those it found; with a catalog, its connection secret when it is yours, and otherwise the command names the member whose secret it is, who deletes it in their account's secrets;
- the cloned environment `ontology-<commit>`, only when no other system names it and no job, app or deployment runs in it, and never a built-in environment such as `python-agent-pipeline`;
- the entity resolution feature groups whose description says `ontology system <name>; term <term id>` with this system's name and that no other system names, so deleting `sales` keeps the groups of `sales-eu`;
- the system's directory, with the graph store and the vectors store, and `Resources/ontology/<name>`, with the project's copy of the graph and the semantic project's files.

What another system names is kept, and so are the models and the deployments the project's ontology systems share while another system names them.
A directory that holds the system's code directory or another registered system's code stays whole, and so does one that overlaps a directory the system reads.
While the `system.yaml` of another registered system cannot be read, the delete keeps what that system could use, such as feature groups, data sources, catalogs and the semantic project, and keeps the repository, the code directory and the registry entry; it exits with an error, and you run it again once that `system.yaml` can be read.
A deployment's description names the system that created it, so it is deleted with that system when no other system names it, and otherwise stays until you delete it with `hops deployment delete <deployment>`.
A model's description names the Hugging Face commit it came from and no system, so the models are kept; `hops model delete <model> --version <version>` deletes one.
The data sources the system reads, the sales example's tables, and the vLLM configurations in `Resources/ontology-vllm` are kept.

```bash
hops factory system delete sales-ontology --assets   # the app and its tables, the jobs, the semantic project, what the system created, its directory and Resources/ontology/sales-ontology
```

### Create your own factory

A factory is a YAML definition: the questions of its creation form, the phases of its build, and the instructions Claude Code follows to build what the answers describe.
The project's own factories are listed under **From Template** with the built-in ones of their kind, each opening the form it generates.
The ten built-in factories, `ml-batch`, `ml-realtime`, `ml-streaming`, `ml-agent`, `ontology`, `analytics-bronze`, `analytics-silver`, `analytics-gold`, `analytics-pipeline` and `analytics-ingestion`, are read-only; clone one to change it.
A form has no conditions: every question of a section is shown, and a section with defaults can be collapsed to a summary of its answers with **Edit**.

**Factory > Manage factories** lists every factory with its version and how many systems it built.
A data owner can create a factory, clone any factory, import a YAML file, export one, enable or disable a project factory, and delete one that has no systems left.
The editor changes the questions, phases and build instructions as a form or as YAML, previews the form beside it, and saves each change as a new version; a system keeps the version it was built with.
Importing shows the factory's build instructions in full first: Claude Code follows them in your Terminal, with your credentials.

A clone of a built-in keeps the built-in's questions and build; answers the built-in build does not read are recorded in `requirements.extra` and the clone's instructions in `factory.instructions` of each system's `system.yaml`, which the built-in build follows too.
A definition's questions can be text, numbers, dates and times in UTC, checkboxes, one or some of a list of options, one or several feature groups, a list of entries each with its own questions, account variables, which are saved in your account and never in `system.yaml`, and credentials, named secrets saved the same way whose names alone reach `system.yaml`; presets are named sets of starting answers, listed as the factory's **Blueprints**.

```yaml
apiVersion: hopsworks.ai/factory/v1
kind: Factory
name: churn-review
title: Churn review
form:
  sections:
    - id: basics
      title: Basics
      fields:
        - {id: name, type: slug, label: Name, required: true}
        - {id: question, type: textarea, label: "What should it answer?", required: true}
phases:
  - {key: build, label: Build, minutes: 20}
build:
  skills: [hops-superset]
  instructions: Build a dashboard that answers requirements.question.
```

Every command but `validate`, which checks a local file without a cluster, needs a logged-in session on a cluster whose `factory_enabled` variable is `true`.

```bash
hops factory validate churn-review.yaml      # check a definition
hops factory import churn-review.yaml        # review it, then add it to the project
hops factory clone ml-batch fraud-ml         # start from a built-in
hops factory export churn-review             # write churn-review.factory.yaml
hops factory run churn-review                # answer its questions, then build with Claude Code
hops factory delete churn-review             # refused while it has systems
```

The `hops-factory` skill lists every field type and rule.

## Hopsworks Java Library

If you want to interact with the Hopsworks Feature Store from Java environments such as Spark, you can use the Hopsworks Feature Store (Hopsworks) Java library.

!!! note "Feature Store Only"

    The Java library only allows interaction with the Feature Store component of the Hopsworks platform.
    Additionally each environment might restrict the supported API operation.
    You can see which API operation is supported by which environment [here](../fs/compute_engines.md)

The Hopsworks library is available on the Hopsworks' Maven repository.
If you are using Maven as build tool, you can add the following in your `pom.xml` file:

```xml
<repositories>
    <repository>
        <id>Hops</id>
        <name>Hops Repository</name>
        <url>https://archiva.hops.works/repository/Hops/</url>
        <releases>
            <enabled>true</enabled>
        </releases>
        <snapshots>
            <enabled>true</enabled>
        </snapshots>
    </repository>
</repositories>
```

The library has different builds targeting different environments:

### Hopsworks Java

The `artifactId` for the Hopsworks Java build is `hsfs`, if you are using Maven as build tool, you can add the following dependency:

```xml
<dependency>
    <groupId>com.logicalclocks</groupId>
    <artifactId>hsfs</artifactId>
    <version>${hsfs.version}</version>
</dependency>
```

### Spark

The `artifactId` for the Spark build is `hsfs-spark-spark{spark.version}`, if you are using Maven as build tool, you can add the following dependency:

```xml
<dependency>
    <groupId>com.logicalclocks</groupId>
    <artifactId>hsfs-spark-spark4.1</artifactId>
    <version>${hsfs.version}</version>
</dependency>
```

Hopsworks provides a build for Spark 4.1 and Scala 2.13.
The build is also available as a JAR file from the [Hopsworks repository](https://repo.hops.works/master/hsfs).

## Next Steps

If you are using a local python environment and want to connect to Hopsworks, you can follow the [Python Guide](../integrations/python.md#generate-an-api-key) section to create an API Key and to get started.
If you use a coding agent, see [Skills and instructions for coding agents][skills-and-instructions-for-coding-agents] to give it the Hopsworks skills.

## Other environments

The Hopsworks Feature Store client libraries can also be installed in external environments, such as Databricks, AWS Sagemaker, or Azure Machine Learning.
For more information, see [Client Integrations](../integrations/index.md).
