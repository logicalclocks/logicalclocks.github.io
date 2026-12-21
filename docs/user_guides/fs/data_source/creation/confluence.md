# How-To set up a Confluence Data Source { #data-source-confluence }

## Introduction

A Confluence data source is one Confluence Cloud site or one Confluence Data Center server, version 7.9 or later, read through Confluence's REST API with the credentials of one account.
A sync job mirrors the current pages and blog posts of up to 50 spaces into a Delta feature group, one row per page, with the body as Markdown and in Confluence's storage format, and writes their attachments as files in the project.
It runs on demand, hourly or daily.
You then read the pages like any feature group, or search them with DuckDB from a Hopsworks terminal.

## Prerequisites

### Confluence Cloud

You need the site URL, `https://<site>.atlassian.net`, and either an API token with the email address of the account it belongs to, or a [service account OAuth credential](#service-account-oauth-credential).
Create the token at [API tokens](https://id.atlassian.com/manage-profile/security/api-tokens) in your Atlassian account, signed in as that account:

- `Create API token` makes a token with every permission of the account.
- `Create API token with scopes` makes a token limited to the scopes you pick.
    Pick the app `Confluence` and these scopes, which Atlassian's API reference names for the calls a sync job makes:
    `read:space:confluence`, `read:page:confluence`, `read:blogpost:confluence`, `read:label:confluence`, `read:attachment:confluence`, `read:folder:confluence`, `read:user:confluence` and `readonly:content.attachment:confluence`.
    Without `read:user:confluence` or `read:folder:confluence`, the author names or the titles of folders above a page stay empty.

An organization admin can create a service account under `Directory` > `Service accounts` in [Atlassian Administration](https://admin.atlassian.com/), give it access to Confluence and the spaces to copy, and create a scoped API token for it; use its email address shown there.

Every member of the project who reads the feature group reads every page the account could read, so use an account that can read only the spaces you copy.

Atlassian API tokens expire after at most one year.
When a token expires or is revoked, a sync job fails at its start with an error saying the token is wrong, expired or revoked; edit the data source and enter a new token.

#### Service account OAuth credential

Instead of an API token, a Cloud data source can use a service account's OAuth 2.0 credential, a client ID and a client secret.
Hopsworks keeps the client secret and exchanges it with Atlassian for an access token, valid for one hour, for every sync run, space listing and connection test.
The data source keeps working for as long as the credential is valid.
The organization must use the centralized user management of [Atlassian Administration](https://admin.atlassian.com/).

1. Under `Directory` > `Service accounts`, create a service account and give it access to Confluence and to the spaces to copy.
2. Open the service account, click `Create credentials` and pick `OAuth 2.0`.
3. Pick the app `Confluence` and the same scopes as for a scoped token above.
4. Copy the client ID and the client secret; Atlassian shows the secret only once.

Changing the data source to another service account can leave pages unreadable; the next sync run removes those pages from the feature group.
The new account needs access to every space the sync job copies: a run that cannot read a whole space fails and removes nothing, see [What a run copies and removes](#what-a-run-copies-and-removes).

### Confluence Data Center

You need the server's base URL with its context path, such as `https://confluence.example.com/confluence`, and a personal access token.
Create the token in Confluence, signed in as the account that reads the spaces, under your avatar > `Settings` > `Personal Access Tokens` > `Create token`.
Personal access tokens need Confluence Data Center 7.9 or later.

The server's TLS certificate must be trusted by Hopsworks and by the sync job's environment.
A server whose name resolves to a private, loopback or link-local address is refused unless an administrator lists its host name in the cluster configuration variable `confluence_private_hosts`, a comma-separated list that is empty by default.

### Network

Hopsworks and the sync job's pods connect over HTTPS to:

- Confluence Cloud: `<site>.atlassian.net`, `api.atlassian.com`, which serves scoped and service account tokens, `auth.atlassian.com`, which issues the tokens of a service account OAuth credential, and `api.media.atlassian.com`, which serves attachment downloads.
- Confluence Data Center: the server.

## Creation in the UI

Head to the `Data Sources` view, click `New data source`, and pick `Confluence` under `Select data source`, in the `API & SaaS` group.

1. Give the data source a **name** and an optional **description**.
2. Pick the **Deployment**, `Cloud` or `Data Center`.
3. Enter the **URL**: the site URL for Cloud, or the base URL with its context path for Data Center.
4. For Cloud, pick the **Authentication**, `API token` or `Service account (OAuth)`.
5. With an API token on Cloud, enter the **Account email** of the token's account.
6. Enter the **API token** for Cloud or the **Personal access token** for Data Center, or for a service account the **Client ID** and **Client secret**.
7. Click `Test connection`.
    Hopsworks reads the site's spaces with the token.
    When Confluence refuses the token, the error carries the HTTP status and, for Confluence Cloud, Atlassian's message.
8. Save the data source.

## Creation with the Python SDK

```python
import hopsworks
from hsfs.storage_connector import ConfluenceConnector


project = hopsworks.login()
fs = project.get_feature_store()

confluence = ConfluenceConnector(
    id=None,
    name="eng_confluence",
    featurestore_id=fs.id,
    deployment="CLOUD",
    base_url="https://example.atlassian.net",
    username="hopsworks-reader@example.com",
    token="...",
)
confluence.save()
```

With a service account's OAuth credential, pass `auth_method`, `client_id` and `client_secret` instead of `username` and `token`:

```python
confluence = ConfluenceConnector(
    id=None,
    name="eng_confluence",
    featurestore_id=fs.id,
    deployment="CLOUD",
    base_url="https://example.atlassian.net",
    auth_method="SERVICE_ACCOUNT_OAUTH",
    client_id="...",
    client_secret="...",
)
confluence.save()
```

For Data Center, pass `deployment="DATA_CENTER"`, the base URL with its context path, and the personal access token as `token`, without `username`.

## Creation with the CLI

```bash
hops datasource create confluence eng_confluence \
    --deployment cloud --url https://example.atlassian.net \
    --username hopsworks-reader@example.com \
    --token - < token.txt
```

`--token -` reads one line from standard input, and the option also reads the environment variable `HOPSWORKS_DS_CONFLUENCE_TOKEN`.
For Data Center, use `--deployment data_center` and leave out `--username`.

## Credentials

Reading the data source back never returns the token: it returns `credentials_set`, the deployment, the URL and the account email.
The token is stored as a private secret of the user who saved the data source.
Members who may edit the project's data sources can still obtain it, as the Authorization header a sync job uses (below), so choose an account that can read only the spaces you copy.
When you edit the data source, leave the token empty to keep the stored one.
The stored token belongs to the deployment, URL and account email it was saved with: when you change any of these, enter the token again, for the edit and for `Test connection`.
While the data source has sync jobs, its deployment and URL cannot change, and an edit that changes them fails with error `270384`; create a new data source for another site.

A sync job gets the token from Hopsworks when it starts.
Only members who may edit the project's data sources get it, and a project the feature store is shared with never does.
A sync job runs as the user who started it, and its schedule as the job's creator, so a run that a data scientist starts fails.

## Sync jobs

A sync job copies the pages and blog posts that are current in the spaces you choose, at most 50 spaces per job.
It is a Python job, `run_confluence_sync.py` in `Resources/jobs/<job name>`, that runs in the `python-feature-pipeline` environment unless you choose another.
Start and schedule it like any job.

### The feature group

The default name of the feature group is `<data source name>_pages`.
It is a Delta feature group, version 1, offline only, with primary key `page_id`, event time `created_at` and no partitions.
A page that is edited or moved keeps its row.

| Column | Content |
| --- | --- |
| `page_id` | The Confluence id of the page or blog post, the primary key |
| `content_type` | `page` or `blogpost` |
| `space_key`, `space_name` | The space the page is in now |
| `title` | The title |
| `parent_id` | The id of the direct parent, a page or, on Cloud, a folder; empty for a top-level page and a blog post |
| `ancestor_ids`, `ancestor_titles` | The pages and folders above it, from the top of the space down |
| `labels` | Its labels |
| `author_id`, `author` | The account that created it, and its display name |
| `last_modified_by_id`, `last_modified_by` | The account that made the current version, and its display name |
| `version` | The number of the current version |
| `created_at` | When it was created, in UTC; the event time |
| `updated_at` | When the current version was made, in UTC |
| `web_url` | Its address in Confluence |
| `body` | The body as Markdown |
| `body_storage` | The body in Confluence's storage format, unconverted |
| `attachments` | The paths of its attachment files in the project |
| `attachments_skipped` | The number of attachments larger than 512 MiB, which are not copied |

Markdown keeps headings, lists, tables, links, images and code blocks; Confluence macros without a Markdown equivalent keep their text.
`body_storage` holds everything Confluence stores.

### Attachments

A sync job writes each attachment to `<path>/<page_id>/<attachment_id>/<version>/<file name>` in the project.
The default path is `Resources/confluence/<feature group>`.
File names are adapted to HopsFS as for [Gmail][data-source-gmail] attachments: characters outside Latin-1 become `_` and names longer than 200 bytes are shortened.
A new version of an attachment is written next to the old one before the row changes, then the old version is deleted.

The feature group and the attachments directory of a sync job are fixed when the job is created.
Two sync jobs cannot write the same feature group or overlapping attachment directories, whether they copy Confluence, Gmail or Outlook.

### What a run copies and removes

Each run lists every current page and blog post of the chosen spaces and compares the listing with the feature group:

- A new page, or a page whose version changed, is copied.
- A page whose space, space name or ancestor titles changed is copied again, so a renamed parent page shows in its children's `ancestor_titles`.
- A page that is no longer listed is looked up by its id, and its row and attachment files are removed when it was deleted, archived, moved to a space the job does not copy, or can no longer be read by the account.
    A page moved between two chosen spaces keeps its row.

A run that cannot read a whole space, because Confluence answers an error or refuses access to the space, fails and removes nothing.
The space's rows stay until the space is readable again, or until you remove the space from the sync job, after which the next run removes them.

On Confluence Cloud, adding or removing a label or an attachment does not change a page's version, so incremental runs miss it until the next full copy.
An incremental run therefore copies every page again when the last full copy is older than the sync job's full refresh period, 7 days by default, or after you change an option that changes what is copied.
A sync job whose mode is `FULL_LOAD` copies every page on every run.

A run makes at most 4 concurrent requests to Confluence and, when Confluence answers `429 Too Many Requests`, waits for the time its `Retry-After` header gives.
Runs of one sync job do not overlap: a run that finds the previous one still running does nothing.

### Configure a sync job in the UI

Open the data source from the `Data Sources` view and click `Configure sync job` in its `Sync jobs` card.
Pick the **Spaces** from the site's spaces, which list team spaces before personal ones, then choose whether to copy blog posts and attachments, the mode, the full refresh period and the schedule.
The dialog shows the feature group name and the attachments directory, which you can change only when you create the job.

### Configure a sync job with the Python SDK

```python
import hopsworks


project = hopsworks.login()
fs = project.get_feature_store()

confluence = fs.get_data_source("eng_confluence").storage_connector
for space in confluence.get_spaces():
    print(space["key"], space["name"])
job = confluence.sync(spaces=["ENG", "OPS"], schedule="daily", job_name="eng_sync")
```

`sync` creates the job, or updates the job of the same name, and starts it unless you pass `start=False`.
It also takes `feature_group_name`, `attachments_path`, `include_blog_posts`, `include_attachments`, `sync_mode`, `full_refresh_days`, `job_name` and `environment`.
`list_sync_jobs`, `get_sync_job` and `delete_sync_job` list, read and delete the data source's sync jobs.

### Configure a sync job with the CLI

```bash
hops datasource spaces eng_confluence
hops datasource sync eng_confluence --space ENG --space OPS --schedule daily --job-name eng_sync
hops datasource sync-jobs eng_confluence
```

`hops datasource spaces` lists the keys and names of the site's spaces, and `--key` looks up one space.
`hops datasource sync` also takes `--no-blog-posts`, `--no-attachments`, `--full-load` and `--full-refresh-days`.
`--query`, `--label` and `--start-date` are refused for a Confluence data source.

!!! api "API reference"

    - <code class="doc-symbol doc-symbol-class"></code> <autoref identifier="hsfs.storage_connector.ConfluenceConnector" optional><code>ConfluenceConnector</code></autoref>
        - <code class="doc-symbol doc-symbol-method"></code> <autoref identifier="hsfs.storage_connector.ConfluenceConnector.get_spaces" optional><code>get_spaces</code></autoref>
        - <code class="doc-symbol doc-symbol-method"></code> <autoref identifier="hsfs.storage_connector.ConfluenceConnector.sync" optional><code>sync</code></autoref>
        - <code class="doc-symbol doc-symbol-method"></code> <autoref identifier="hsfs.storage_connector.ConfluenceConnector.get_sync_job" optional><code>get_sync_job</code></autoref>
        - <code class="doc-symbol doc-symbol-method"></code> <autoref identifier="hsfs.storage_connector.ConfluenceConnector.delete_sync_job" optional><code>delete_sync_job</code></autoref>
    - <code class="doc-symbol doc-symbol-class"></code> <autoref identifier="hsfs.storage_connector.ConfluenceSyncJobConfig" optional><code>ConfluenceSyncJobConfig</code></autoref>

    <a class="hops-api-cta" href="../../../../../python-api/hopsworks/">Browse the full Python API :material-arrow-right:</a>

## Read the pages

Read the feature group like any other:

```python
import hopsworks


project = hopsworks.login()
fs = project.get_feature_store()

pages = fs.get_feature_group("eng_confluence_pages", version=1).read()
```

### Search with DuckDB in a terminal

DuckDB in a Hopsworks terminal reads the feature group's Delta table in place, as described for [Gmail][data-source-gmail]:

```bash
T=/hopsfs/featurestore/myproject_featurestore.db/eng_confluence_pages_1
duckdb -init /opt/duckdb/init.sql -c "
SELECT page_id, space_key, title, updated_at, web_url
FROM delta_scan('$T')
WHERE space_key = 'ENG' AND body ILIKE '%runbook%'
ORDER BY updated_at DESC LIMIT 20;"
```

Select the columns you need, and read `body` and `body_storage`, the largest columns, only for rows already narrowed down.
Claude and the other coding agents in a terminal load the `hops-confluence-search` skill for questions about the copied pages; it finds the table and shapes the queries this way.

## Who can read the copied pages

The feature group and the attachment files are a copy that Hopsworks keeps until you remove it:

- Every member who can read the feature group reads every copied page, and every member who can read the attachments directory reads the attachments, whatever page restrictions applied in Confluence.
- Sharing the project's feature store with another project shares the feature group, and so the pages, with that project's members.
- A removed page's rows stay in the Delta table's earlier versions until the table is vacuumed with `delta_vacuum` once the retention period, 7 days by default, has passed.

To remove the copy completely, delete the sync job, then the feature group, which removes its Delta table with all its versions, then the attachments directory:

```python
import hopsworks


project = hopsworks.login()
fs = project.get_feature_store()

confluence = fs.get_data_source("eng_confluence").storage_connector
job = confluence.get_sync_job("eng_sync")
confluence.delete_sync_job(job.job_name)
fs.get_feature_group(job.feature_group_name, version=1).delete()
project.get_dataset_api().remove(job.path)
```

## Delete the data source

Deleting a Confluence data source deletes its sync jobs and their schedules.
In the delete dialog, clear **Also delete its sync jobs** to keep them, or pass `deleteSyncJobs=false` to the REST API's delete call; a kept sync job fails at its next run, since it reads through the data source.
The feature groups and the attachment files stay; see [Who can read the copied pages](#who-can-read-the-copied-pages).
