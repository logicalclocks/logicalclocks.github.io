---
description: Turn on file events, which publish the changes of files in HopsFS to Kafka and run jobs on them, and run one or two instances of ePipe
---

# File Events { #file-events-admin }

With file events, project members have the changes of files in their datasets published to Kafka, and run jobs on them.
[React to file changes][file-events] describes it for members.

HopsFS records the changes in RonDB, and a service called ePipe publishes them to a topic of the project, named after the project with `_file_events` at the end.
HopsFS records changes only in datasets that a member created a watch for, so datasets without one cost nothing extra.

## Turn it on { #file-events-enable }

ePipe is off by default.
Turn it on in the values file of the installation:

```yaml
global:
  _hopsworks:
    epipe:
      enabled: true
      events:
        enabled: true
      search:
        enabled: true

epipe:
  deployment:
    replicas: 2

rondb:
  rondb:
    rondbConfig:
      EmptyApiSlots: 10
```

- `events` publishes file events, and needs the Kafka cluster that Hopsworks installs.
- `search` keeps the [search index][search-index-administration] up to date with files and projects.
  Each can be on without the other.
- `EmptyApiSlots` is the number of connections RonDB keeps free for services such as ePipe.
  Raise yours by the number of instances for each of `events` and `search` that is on, so by 4 in this example.
  The installation stops with the number it needs when there are too few.

The Kafka brokers restart one at a time when `events` is switched on or off, because the services that may write to all topics change.

A topic whose name ends in `_file_events` can be read by the members of its project, and only Hopsworks writes to it.
Before you turn file events on, move applications that write to a topic of your own with such a name to another one.

## Limit the watches of a project { #file-events-limit }

Each change of a file is compared with all watches of its dataset, so a project can have only so many watches: 100 by default, and up to 1000.
The limit is the same for all projects of the cluster:

```yaml
hopsworks:
  variables:
    file_events_max_rules_per_project: "20"
```

You can also change the variable `file_events_max_rules_per_project` in the [cluster configuration](variables.md), until the next `helm upgrade` sets it to the value in the file.
A lower limit leaves the watches that a project already has, and refuses new ones.

## Limit the emails to a receiver { #file-events-email }

Users can have Hopsworks [send an alert][file-event-alerts] when files change.
An alert receiver with an email address gets one message an hour at most, whatever the number of callbacks that use it.
The message tells of everything since the one before.
Set another time in minutes, from 1 to 1440, for all projects of the cluster:

```yaml
hopsworks:
  variables:
    file_events_email_interval_minutes: "30"
```

You can also change the variable `file_events_email_interval_minutes` in the [cluster configuration](variables.md), until the next `helm upgrade` sets it to the value in the file.
A receiver that has had a message waits as long as the setting said at that time.

Receivers without an email address, such as a Slack channel, get one message a minute at most.
The alerts of jobs, feature groups and the rest of Hopsworks have no such limit.

## One or two instances { #file-events-instances }

With two instances, one publishes file events and the other updates the search index.
When an instance stops, the other takes over its work: within a second or two when it is shut down, as in an upgrade, and after about 12 seconds when it fails.
No event is lost, and some can be published twice.

With `replicas: 1`, one instance does both, and work waits until Kubernetes has started it again.

## Monitoring { #file-events-monitoring }

These alerts are part of the Prometheus that Hopsworks installs:

| Alert | What to do |
| ----- | ---------- |
| `EpipeEventsDown` | No instance publishes events. Look at the pods of `epipe-deployment` and their logs. |
| `EpipeEventsFallBehind` | Events wait longer than usual, or there are `overflow` events to send all the time. Check that the Kafka brokers are up and keep up, and that the topics exist. |
| `EpipeEventsOverflow` | Events were left out: more changes waited than HopsFS keeps, Kafka refused some, or all data nodes of RonDB were away. The readers of the datasets got an `overflow` event, and list the files. |
| `EpipeEventsRefused` | Kafka refused events, for example because a topic was deleted. The log of ePipe names the dataset by its inode id, and Kafka's reason. |

HopsFS keeps up to 500000 changes that wait to be published, so that an outage of Kafka cannot fill RonDB.
To change the limit, set `dfs.namenode.file-events.max-waiting` in the configuration of the NameNodes.

## Turn it off { #file-events-disable }

Have the members delete their watches first, with [`delete_event_watch`][hopsworks.core.dataset_api.DatasetApi.delete_event_watch], since HopsFS goes on recording the changes that a watch covers.
Then set `events.enabled` to `false` and run `helm upgrade`.

## External Kafka { #file-events-external-kafka }

File events are published to the Kafka cluster that Hopsworks installs.
A project with a `kafka_connector` data source to an [external Kafka cluster][external-kafka-cluster] cannot create watches, because its clients read from the other cluster.
Delete the watches of a project before you add such a data source to it.
