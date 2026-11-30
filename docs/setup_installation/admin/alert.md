# Configure Alerts

## Introduction

Alerts are sent from Hopsworks using Prometheus'
[Alert manager](https://prometheus.io/docs/alerting/latest/alertmanager/).
In order to send alerts we first need to configure the _Alert manager_.

## Prerequisites

Administrator account on a Hopsworks cluster.

### Step 1: Go to alerts configuration

To configure the _Alert manager_ click on your name in the top right corner of the navigation bar and choose
Cluster Settings from the dropdown menu, then choose **Alerts** under _Observability_ in the left sidebar
(`/settings/alerts`).
On the **Alert global channels** page you can configure the alert manager to send alerts via email, slack,
pagerduty or webhook.

<figure>
  <img src="../../../assets/images/alerts/configure-alerts.png" alt="Configure alerts"/>
  <figcaption>Configure alerts</figcaption>
</figure>

### Step 2: Configure Email Alerts

To send alerts via email you need to configure an SMTP server.
Click the pencil icon at the end of the **email** row and fill out the form that pops up.

<figure>
  <img src="../../../assets/images/alerts/smtp-config.png" alt="Configure Email Alerts"/>
  <figcaption>Configure Email Alerts</figcaption>
</figure>

- _Default from_: the address used as sender in the alert email.
- _SMTP smarthost_: the Simple Mail Transfer Protocol (SMTP) host through which emails are sent.
- _Default hostname (optional)_: hostname to identify to the SMTP server.
- _Authentication method_: how to authenticate to the SMTP server.
  CRAM-MD5, LOGIN or PLAIN.

Optionally cluster wide Email alert receivers can be added in _Default receiver emails_.
These receivers will be available to all users when they create event triggered [alerts](../../user_guides/fs/feature_group/data_validation_best_practices.md#setup-alerts).

### Step 3: Configure Slack Alerts

Alerts can also be sent via Slack messages.
To be able to send Slack messages you first need to configure
a Slack webhook.
Click the pencil icon at the end of the **slack** row and paste in your
[Slack webhook](https://api.slack.com/messaging/webhooks) in _Webhook_.

<figure>
  <img src="../../../assets/images/alerts/slack-config.png" alt="Configure slack Alerts"/>
  <figcaption>Configure slack Alerts</figcaption>
</figure>

Optionally cluster wide Slack alert receivers can be added in _Slack channel/user_.
These receivers will be available to all users when they create event triggered [alerts](../../user_guides/fs/feature_group/data_validation_best_practices.md#setup-alerts).

### Step 4: Configure Pagerduty Alerts

Pagerduty is another way you can send alerts from Hopsworks.
Click the pencil icon at the end of the **pager duty** row and fill out the form that pops up.

<figure>
  <img src="../../../assets/images/alerts/pagerduty-config.png" alt="Configure Pagerduty Alerts"/>
  <figcaption>Configure Pagerduty Alerts</figcaption>
</figure>

Fill in Pagerduty URL: the URL to send API requests to.

Optionally cluster wide Pagerduty alert receivers can be added in _Service key/Routing key_.
By first choosing the PagerDuty integration type:

- _global event routing (routing_key)_: when using PagerDuty integration type `Events API v2`.
- _service (service_key)_: when using PagerDuty integration type `Prometheus`.

Then adding the Service key/Routing key of the receiver(s).
PagerDuty provides
[documentation](https://www.pagerduty.com/docs/guides/prometheus-integration-guide/) on how to integrate with
Prometheus' Alert manager.

### Step 5: Configure Webhook Alerts

You can also use webhooks to send alerts.
A Webhook Alert is sent as an HTTP POST command with a JSON-encoded parameter payload.
Click the pencil icon at the end of the **webhook** row and fill out the form that pops up.

<figure>
  <img src="../../../assets/images/alerts/webhook-config.png" alt="Configure Webhook Alerts"/>
  <figcaption>Configure Webhook Alerts</figcaption>
</figure>

Fill in the unique URL of your Webhook: the endpoint to send HTTP POST requests to.

A global receiver is created when a webhook is configured and can be used by any project in the cluster.

To remove the webhook channel, open its form again, click _Delete_ and type `confirm`.
The alert routes at the top level of the alert manager configuration that send to the webhook are removed with it, so those alerts are no longer delivered there.
_Delete_ is disabled while the webhook is the default receiver of the configuration, or while a nested route sends to it, because the delete would leave that reference pointing at nothing.
Choose another default receiver, or remove the nested route, in the _Advanced configuration_ of Step 6 first.

### Step 6: Advanced configuration

If you are familiar with Prometheus' [Alert manager](https://prometheus.io/docs/alerting/latest/alertmanager/)
you can also configure alerts by editing the _yaml/json_ file directly.
Click on _Advanced configuration_ at the top right of the Alerts page, then on the _Edit_ button.

The advanced page shows the configuration currently loaded on the alert manager.
After editing the configuration it takes some time to propagate changes to the alertmanager.
To get back to the channel list, choose **Alerts** again in the left sidebar.

The _Reload_ button at the bottom of the page can be used to validate the changes made to the configuration.
It will try to load the new configuration to the alertmanager and show any errors that might prevent the configuration from being loaded.

<figure>
  <img src="../../../assets/images/alerts/advanced-config.png" alt="Advanced configuration"/>
  <figcaption>Advanced configuration</figcaption>
</figure>

A status indicator next to the _Advanced configuration_ heading shows whether the configuration Hopsworks has saved matches what the alert manager currently has loaded.

- `loaded`: the alert manager has loaded the saved configuration.
- `pending reload`: a change has been saved but the alert manager has not loaded it yet.
  This is expected right after an edit, because changes take some time to propagate.
- `not loaded`: the change has stayed unloaded past the timeout, which usually means the alert manager rejected the configuration.
  The reason reported by the alert manager is shown, so you can find and fix the offending section.

<figure>
  <img src="../../../assets/images/alerts/advanced-config-status.png" alt="Advanced configuration load status"/>
  <figcaption>Configuration load status next to the Advanced configuration heading</figcaption>
</figure>

!!!warning

    If you make any changes to the configuration ensure that the changes are valid by reloading the configuration until the changes are loaded and visible in the advanced page.

_Example:_ Adding the yaml snippet shown below in the global section of the alert manager configuration will
have the same effect as creating the SMTP configuration as shown in [section 1](#step-2-configure-email-alerts) above.

```yaml
global:
    smtp_smarthost: smtp.gmail.com:587
    smtp_from: hopsworks@gmail.com
    smtp_auth_username: hopsworks@gmail.com
    smtp_auth_password: XXXXXXXXX
    smtp_auth_identity: hopsworks@gmail.com
 ...
```

To manage a project's receivers and create alerts on Jobs and Feature group validations see [Alerts](../../user_guides/projects/alerts/index.md).

The yaml syntax in the UI is slightly different in that it does not allow double quotes (it will ignore the values but give no error).
Below is an example configuration, that can be used in the UI, with both email and slack receivers configured for system alerts.

```yaml
global:
    smtp_smarthost: smtp.gmail.com:587
    smtp_from: hopsworks@gmail.com
    smtp_auth_username: hopsworks@gmail.com
    smtp_auth_password: XXXXXXXXX
    smtp_auth_identity: hopsworks@gmail.com
    resolveTimeout: 5m
templates:
  - /srv/hops/alertmanager/alertmanager-0.17.0.linux-amd64/template/*.tmpl
route:
  receiver: default
  routes:
    - receiver: email
      continue: true
      match:
        type: system-alert
    - receiver: slack
      continue: true
      match:
        type: system-alert
  groupBy:
    - alertname
  groupWait: 10s
  groupInterval: 10s
receivers:
  - name: default
  - name: email
    emailConfigs:
      - to: someone@logicalclocks.com
        from: hopsworks@logicalclocks.com
        smarthost: mail.hello.com
        text: >-
          summary: {{ .CommonAnnotations.summary }} description: {{
          .CommonAnnotations.description }}
  - name: slack
    slackConfigs:
      - apiUrl: >-
          https://hooks.slack.com/services/T00000000/B00000000/XXXXXXXXXXXXXXXXXXXXXXXX
        channel: '#general'
        text: >-
          <!channel> summary: {{ .Annotations.summary }} description: {{
          .Annotations.description }}
```
