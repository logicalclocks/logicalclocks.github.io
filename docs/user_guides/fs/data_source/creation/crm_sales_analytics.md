# How-To set up a CRM, Sales & Analytics Data Source

## Introduction

The `CRM, Sales & Analytics` data source lets you connect Hopsworks to supported business applications and marketing platforms.
The following sources are available:

- Facebook Ads
- Freshdesk
- Google Ads
- Google Analytics
- HubSpot
- Pipedrive
- Salesforce
- Shopify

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

#### Pipedrive

Required fields:

- **API Key**

<figure markdown>
  ![Pipedrive Data Source](../../../../assets/images/guides/fs/data_source/crm_sales_analytics_pipedrive.png)
  <figcaption>Pipedrive data source form</figcaption>
</figure>

#### Salesforce

Required fields:

- **Security Token**
- **Username**
- **Password**

<figure markdown>
  ![Salesforce Data Source](../../../../assets/images/guides/fs/data_source/crm_sales_analytics_salesforce.png)
  <figcaption>Salesforce data source form</figcaption>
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

### Step 4: Save the credentials

After entering the required fields for the selected source:

1. Click **Save Credentials**.
2. Click **Next: Select resource** to continue configuring the data source for downstream use.

## Next Steps

Move on to the [usage guide for data sources](../usage.md) to see how you can use your newly created data source.
