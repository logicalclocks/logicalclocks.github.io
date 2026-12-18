# How-To set up a CRM, Sales & Analytics Data Source

## Introduction

The `CRM, Sales & Analytics` data source lets you connect Hopsworks to supported business applications and marketing platforms.
The following sources are available:

- Facebook Ads
- Freshdesk
- GitHub
- Google Ads
- Google Analytics
- HubSpot
- Jira
- Notion
- Pipedrive
- Salesforce
- ServiceNow
- Shopify
- Slack
- Stripe
- Zendesk

In this guide, you will configure a Data Source in Hopsworks by saving the credentials required by the selected source.

!!! note
    This guide creates the data source in the Hopsworks UI.
    You can also create it with `fs.create_data_source(...)` in the Python library, or with `hops datasource create` in the `hops` CLI.

## Prerequisites

Before you begin, make sure you have:

- A unique name for the data source in Hopsworks.
- Read credentials for the external system you want to connect.
- Any source-specific identifiers required by that system, such as account, customer, property, or domain identifiers.
- For Google Ads and Google Analytics, a service account JSON keyfile that can be uploaded to the Hopsworks project.

These sources are ingested into feature groups; they cannot be mounted as external feature groups.
Each ingestion run reads the selected resource in full; a GitHub or Jira run reads the data source's period.

## Creation in the UI

### Step 1: Set up new Data Source

Head to the `Data Sources` view on Hopsworks (1) and click `New data source` (2).
The `Set up data source` form opens, and `Select data source` groups the sources under `Object storage`, `Data warehouse`, `Database`, `Streaming`, `API & SaaS` and `Files & documents`.
Each platform has its own entry under `API & SaaS`, such as `HubSpot` or `Shopify`: pick yours there.

<figure markdown>
  ![Data Source Creation](../../../../assets/images/guides/fs/data_source/data_source_overview.png)
  <figcaption>The Data Source View in the User Interface</figcaption>
</figure>

### Step 2: Name the data source

The form opens with `Source` set to the platform you picked, and `Change source` takes you back to the catalog.
Enter a unique **Name**, which defaults to the platform in lower case, such as `hubspot`, and an optional **Description**.

### Step 3: Enter source-specific credentials

The required fields depend on the selected source.

#### Facebook Ads

Required fields:

- **Access Token**
- **Account Id**

<figure markdown>
  ![Facebook Ads Data Source](../../../../assets/images/guides/fs/data_source/crm_sales_analytics_facebook_ads.png)
  <figcaption>Facebook Ads data source form</figcaption>
</figure>

#### Freshdesk

Required fields:

- **API Key**
- **Domain**

<figure markdown>
  ![Freshdesk Data Source](../../../../assets/images/guides/fs/data_source/crm_sales_analytics_freshdesk.png)
  <figcaption>Freshdesk data source form</figcaption>
</figure>

#### GitHub

Required fields:

- **Owner**: the user or organization that owns the repository, as in `github.com/<owner>/<repository>`.
- **Repository**: the repository's name.

Optional fields:

- **Period**: which rows a run loads, by when they were created: the last 30, 90 or 180 days, the last year (the default), the previous calendar year, this and the previous calendar year, or the last 2, 5 or 10 years.

A GitHub data source stores no token.
Each run reads GitHub as the GitHub login of the member who runs it.
Log in on the data source form, in **Account settings > Git providers**, or with `hops git provider login --host github.com`.
A login with the `Minimal` permissions reads public repositories; a private repository needs a login with `All repositories` (see [Permissions of the login](../../../projects/git/configure_git_provider.md#permissions-of-the-login)).
An organization that restricts OAuth apps keeps its private repositories from the login until an owner of the organization approves the app.

The resources are `issues`, `pull_requests`, `stargazers` and `repo_events`.
Nested values, such as authors, comments, reactions and event payloads, arrive as JSON text.
Issues and pull requests carry at most 100 comments and 100 reactions each; `comments_total_count` and `reactions_total_count` give the full counts.
GitHub lists a repository's stargazers only to its admins and collaborators, and keeps at most 300 events of a repository, from the past 30 days.

Days count back from 00:00 UTC of the day a run starts, and calendar years are UTC years.
Each run loads the period again, so rows that leave the period leave the feature group.
A run replaces the rows of an offline feature group in the Delta format where they are, in the default environment or in a custom environment built from Hopsworks 5.3 or later.
Any other feature group, such as one with online storage enabled or in the Hudi format, is deleted and created again before each run.
A run that finds no rows in the period leaves the feature group empty.
A preview of an empty period says so.

An ingestion job reads GitHub with the login of the member who saved it last, and only in the runs that member starts.
A scheduled run starts as the job's creator, so it reads GitHub only while the creator is the member who saved the job last.
After another member saves the job, or when its environment, its transform script or the data source's repository changes, save the job again to run it with your login.
An API key that starts such a run needs the `GIT` scope as well as `JOB`.

#### Google Ads

Required fields:

- **Authentication JSON Keyfile**
- **Developer Token**
- **Customer Id**
- **Impersonated Email**

The JSON keyfile can be selected either from an existing project file or uploaded as a new file.

<figure markdown>
  ![Google Ads Data Source](../../../../assets/images/guides/fs/data_source/crm_sales_analytics_google_ads.png)
  <figcaption>Google Ads data source form</figcaption>
</figure>

#### Google Analytics

Required fields:

- **Authentication JSON Keyfile**
- **Property Id**

The JSON keyfile can be selected either from an existing project file or uploaded as a new file.

<figure markdown>
  ![Google Analytics Data Source](../../../../assets/images/guides/fs/data_source/crm_sales_analytics_google_analytics.png)
  <figcaption>Google Analytics data source form</figcaption>
</figure>

#### HubSpot

Required fields:

- **API Key**

<figure markdown>
  ![HubSpot Data Source](../../../../assets/images/guides/fs/data_source/crm_sales_analytics_hubspot.png)
  <figcaption>HubSpot data source form</figcaption>
</figure>

#### Jira

Required fields:

- **Subdomain**: the `<subdomain>` of `<subdomain>.atlassian.net`.
- **Email**: the email of the Atlassian account to read as.
- **API token**: an API token of that account, created in the account's Atlassian settings under **Security** with **Create API token**.
  A token with scopes is not supported, because it is used with another API address.

Optional fields:

- **Period**: which issues and worklogs a run loads, by when they were last updated: the last 30, 90 or 180 days, the last year (the default), the previous calendar year, this and the previous calendar year, or the last 2, 5 or 10 years.
- **JQL**: a query that selects the issues, such as `project = KAN`.
  Left empty, every issue the account can see is selected.
  It cannot contain `ORDER BY`, in a quoted text either, because a run orders the issues itself.
  It is at most 2,000 characters long.

The data source reads a Jira Cloud site, not Jira Data Center.
Every run reads Jira as the account of the API token and loads what that account can see, so use an account that can read only the projects you ingest.
Three resources need more than read access to projects: `users` needs the **Browse users and groups** global permission, and `workflows` and `workflow_statuses` need Jira administration permission.
Without them, a job loading one of those resources fails, and the other resources still load.

The resources are `issues`, `issue_comments`, `issue_changelogs`, `worklogs`, `issue_fields`, `users`, `workflows`, `workflow_statuses` and `projects`.
A run loads the issues the JQL selects that were last updated in the period, and every comment and changelog entry of those issues.
Worklogs last updated in the period are loaded for the whole site, whatever the JQL selects.
The other five resources are loaded whole.

An issue has a column for each of Jira's system fields with a single value, such as `summary`, `created`, `updated` and `duedate`.
Its objects and lists, such as `status`, `assignee`, `labels` and `fix_versions`, arrive as JSON text.
All custom fields arrive in one JSON column, `custom_fields`, keyed by field id, such as `customfield_10016`; the `issue_fields` resource names each id.
Any other system field arrives in the JSON column `other_fields`.
A field added in Jira therefore does not change the schema of the feature group.
Nested values of the other resources arrive as JSON text too.

The period is counted as for [GitHub](#github), and a run replaces the rows of the feature group in the same way.
An issue or worklog updated after the period has ended leaves a feature group that loads the previous calendar year.
A run that finds no rows in the period leaves the feature group empty.

A run writes the JQL it searches with to the job's log.
A transform script of an ingestion job runs in the pod that holds the API token, so review a script as you would review access to the token.

#### Notion

Required fields:

- **Integration secret**: the secret of an internal integration, created on Notion's integrations page.

Share each database you want to ingest with the integration: in the database's **...** menu, add the integration under **Connections**.
The resources are the databases shared with the integration, each named by its database id, the 32 hex digits in the database's URL.
When you select resources, **Discover databases** lists them by title.
Each row is a page of the database, and its properties arrive as one JSON column, `properties`.

#### Pipedrive

Required fields:

- **API Key**

Custom fields load under their names in snake case, such as `contract_value` for a field named Contract Value.

<figure markdown>
  ![Pipedrive Data Source](../../../../assets/images/guides/fs/data_source/crm_sales_analytics_pipedrive.png)
  <figcaption>Pipedrive data source form</figcaption>
</figure>

#### Salesforce

Required fields:

- **Authentication**, and the fields of the chosen method.

The authentication methods take these fields:

- **Password**: the **Username** and **Password** of the user to log in as, and the user's **Security Token**.
- **OAuth client credentials**: the org's **My Domain**, such as `acme.my.salesforce.com`, and the **Client ID** and **Client secret** (the consumer key and secret) of a connected app with the client credentials flow enabled and a run-as user.
  Each run mints an access token at the My Domain, valid for the connected app's session timeout.

<figure markdown>
  ![Salesforce Data Source](../../../../assets/images/guides/fs/data_source/crm_sales_analytics_salesforce.png)
  <figcaption>Salesforce data source form</figcaption>
</figure>

#### ServiceNow

Required fields:

- **Instance**: the instance name, such as `dev12345`, its host, or `https://` and the host, without a path.
- **Authentication**, and the fields of the chosen method.

The authentication methods take these fields:

- **Basic**: **Username** and **Password**.
  If the instance restricts basic authentication, the user needs the `snc_basic_auth_api_access` role.
- **OAuth client credentials**: **Client ID** and **Client Secret** of an OAuth application registry entry.
  The instance must allow the client credentials grant (Washington DC release or later, with `glide.oauth.inbound.client.credential.grant_type.enabled` set to `true`).
- **OAuth password grant**: **Client ID**, **Client Secret**, **Username** and **Password**.
- **API key**: a REST **API key** (Washington DC release or later).

The resources list the most common tables, such as `incident`, `change_request` and `sys_user`.
From the Python library or the `hops` CLI, any other table can be ingested by its name, such as a custom `u_` table.

<figure markdown>
  ![ServiceNow Data Source](../../../../assets/images/guides/fs/data_source/crm_sales_analytics_servicenow.png)
  <figcaption>ServiceNow data source form</figcaption>
</figure>

#### Shopify

Required fields:

- **Shop URL**
- Either a **Private App Password**, or the **Client ID** and **Client Secret** of an app.
  With a client ID and secret, each run requests a new access token.
  With a client ID and secret, the shop URL must be `https://<shop>.myshopify.com`.

<figure markdown>
  ![Shopify Data Source](../../../../assets/images/guides/fs/data_source/crm_sales_analytics_shopify.png)
  <figcaption>Shopify data source form</figcaption>
</figure>

#### Slack

Required fields:

- **Token**: a bot token (`xoxb-`) or a user token (`xoxp-`) with the `channels:read`, `channels:history` and `users:read` scopes.

Optional fields:

- **Channels**: comma-separated channel names or IDs whose messages are loaded.
  Left empty, every public channel the token can read is loaded.
  A bot token reads only the channels it was added to, so with a bot token list those channels.

The resources are `channels`, `users` and `messages`; messages of all selected channels go to one feature group.

<figure markdown>
  ![Slack Data Source](../../../../assets/images/guides/fs/data_source/crm_sales_analytics_slack.png)
  <figcaption>Slack data source form</figcaption>
</figure>

#### Stripe

Required fields:

- **Secret key**: a secret key, or a restricted key with read access to the resources you ingest.

<figure markdown>
  ![Stripe Data Source](../../../../assets/images/guides/fs/data_source/crm_sales_analytics_stripe.png)
  <figcaption>Stripe data source form</figcaption>
</figure>

#### Zendesk

Required fields:

- **Subdomain**: the `<subdomain>` of `<subdomain>.zendesk.com`.
- **Authentication**, and the fields of the chosen method.

The authentication methods take these fields:

- **API token**: the **Email** of the agent to authenticate as, and the **API token**.
- **OAuth token**: an OAuth access token.
- **OAuth client credentials**: the **Client ID** and **Client secret** of an OAuth client in Zendesk Admin Center, and optionally **Scopes**.
  Each run mints an access token valid 24 hours with the client credentials grant.
  The scopes are read scopes separated by spaces, such as `tickets:read users:read`, and must be allowed for the client; left empty, the token asks for `read`.

The `tickets` resource keeps ticket custom fields in its `custom_fields` column, so adding a field in Zendesk does not change the schema of the feature group.

<figure markdown>
  ![Zendesk Data Source](../../../../assets/images/guides/fs/data_source/crm_sales_analytics_zendesk.png)
  <figcaption>Zendesk data source form</figcaption>
</figure>

### Step 4: Save the credentials

After entering the required fields for the selected source:

1. Click **Save Credentials**.
2. Click **Next: Select resource** to continue configuring the data source for downstream use.

## Next Steps

Move on to the [usage guide for data sources](../usage.md) to see how you can use your newly created data source.
