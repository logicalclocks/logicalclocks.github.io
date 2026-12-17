---
description: "Connect a Hopsworks project to a satellite: its database in the satellite's RonDB, its online topic, the data sources that point its online feature store at the satellite, and what the project can use there"
---

# Connecting a project to a satellite { #satellite-projects }

## Introduction

A project keeps its online feature store in a satellite through three data sources in its feature store, which Hopsworks finds by their names:

- `onlinefs_connector`, a JDBC data source for the satellite's RonDB, which holds the project's online feature store;
- `kafka_connector`, a Kafka data source for the satellite's Kafka, to which the project's clients write online features;
- `opensearch_connector`, an OpenSearch data source for the satellite's OpenSearch, only when the satellite runs one for embeddings.

Because of a security fix, an administrator creates, updates and deletes `onlinefs_connector` and `opensearch_connector`; requests from other accounts get HTTP 403.

The steps below connect the project `fraud` to the satellite `sat1` in the namespace `onlinefs-sat1`, with the topic `fraud_onlinefs` and the Kafka user `fraud` that the satellite's values declare, as in [Satellite clusters][satellite-clusters-values].
Add the topic and the user to the satellite's values and upgrade the satellite before you start.
Run the steps from a machine with `kubectl` access to the satellite's namespace, with the API key of an administrator that has the `PROJECT`, `FEATURESTORE` and `DATASET_CREATE` scopes, created as in [How To Create An API Key][how-to-create-an-api-key]:

```bash
HOPSWORKS=https://hopsworks.example.com/hopsworks-api/api
AUTH="Authorization: ApiKey <api key>"
SAT_NS=onlinefs-sat1
KAFKA_CLUSTER=sat1
PROJECT=fraud
TOPIC=fraud_onlinefs
KAFKA_USER=fraud
```

`KAFKA_CLUSTER` is `kafka.cluster.name` in the satellite's values, and `TOPIC` and `KAFKA_USER` are the project's topic and Kafka user there.
The responses of the requests that create a data source repeat its credentials, so the commands below discard them.
With `-sSf`, `curl` still prints the error of a request that fails and exits with a non-zero status.

## Database and account { #satellite-projects-database }

The project's online feature store is a database named after the project in the satellite's RonDB.
Hopsworks works on it with an account of the project's own, which also creates the database accounts of the project's members.
Create both with the satellite's `hopsworksroot` account:

```bash
MYSQL_PASSWORD=$(kubectl get secret mysql-users-secrets -n $SAT_NS -o jsonpath='{.data.hopsworksroot}' | base64 -d)
ACCOUNT="$PROJECT-admin"
ACCOUNT_PASSWORD=$(openssl rand -hex 16)
kubectl exec -i -n $SAT_NS mysqlds-0 -c mysqld -- mysql -u hopsworksroot -p"$MYSQL_PASSWORD" <<EOF
CREATE DATABASE IF NOT EXISTS \`$PROJECT\`;
CREATE USER '$ACCOUNT'@'%' IDENTIFIED BY '$ACCOUNT_PASSWORD';
GRANT NDB_STORED_USER ON *.* TO '$ACCOUNT'@'%' WITH GRANT OPTION;
GRANT CREATE USER ON *.* TO '$ACCOUNT'@'%';
GRANT ALL PRIVILEGES ON \`$PROJECT\`.* TO '$ACCOUNT'@'%' WITH GRANT OPTION;
GRANT SELECT ON mysql.* TO '$ACCOUNT'@'%';
GRANT SELECT ON onlinefs.kafka_offsets TO '$ACCOUNT'@'%';
GRANT SELECT ON ndbinfo.* TO '$ACCOUNT'@'%';
EOF
```

- The name has a hyphen so that it never collides with the accounts Hopsworks creates, which it names `<project>_<user>`; MySQL allows 32 characters.
- `NDB_STORED_USER`, `CREATE USER` and `SELECT` on `mysql` let Hopsworks create the members' accounts on every MySQL server of the satellite.
- `SELECT` on `onlinefs.kafka_offsets` lets the [Kafka offsets][onlinefs-offsets-admin] card show the project's topic.
- `SELECT` on `ndbinfo` lets Hopsworks read how much of the satellite's RonDB the project's database and tables use, for the project's quotas and metrics.
- The password is letters and digits only, because Hopsworks passes it to the MySQL driver in a connection URL.

Check that the account sees the project's database:

```bash
kubectl exec -n $SAT_NS mysqlds-0 -c mysqld -- \
  mysql -u "$ACCOUNT" -p"$ACCOUNT_PASSWORD" -e "SHOW DATABASES"
```

It lists the project's database, `mysql`, `onlinefs` and the server's own schemas; if it lists another project's database, contact Hopsworks support.

## Project { #satellite-projects-project }

Create the project with the topic from the satellite's values as its online topic.
The request names no services, so the project gets the same ones as a project created in the UI:

```bash
curl -sSf -X POST "$HOPSWORKS/project" -H "$AUTH" -H "Content-Type: application/json" \
  -d "{\"projectName\": \"$PROJECT\", \"featureStoreTopic\": \"$TOPIC\"}"
PROJECT_ID=$(curl -sSf "$HOPSWORKS/project/getProjectInfo/$PROJECT" -H "$AUTH" | jq .projectId)
FS_ID=$(curl -sSf "$HOPSWORKS/project/$PROJECT_ID/featurestores" -H "$AUTH" \
  | jq --arg name "${PROJECT}_featurestore" '.[] | select(.featurestoreName == $name) | .featurestoreId')
```

The feature store can take a few seconds to appear after the project is created; repeat the last command until `FS_ID` is set.
Go on only once `PROJECT_ID` and `FS_ID` are both set, because the requests below put them in their paths.

Create the data sources below before you add members to the project or create feature groups in it.
Hopsworks creates a member's database account and data source when the member is added, in the RonDB that the project uses at that moment.
A member added before `onlinefs_connector` exists keeps a data source for central's RonDB, where the project has no database, and gets `Unknown database` errors.

## `onlinefs_connector` { #satellite-projects-onlinefs }

The data source holds two connections to the project's database: the satellite's MySQL servers, and its DDL SQL node, which runs the schema changes:

```bash
SAT_DB="$SAT_NS.svc.cluster.local:3306/$PROJECT?useSSL=false&allowPublicKeyRetrieval=true"
curl -sSf -o /dev/null -X POST "$HOPSWORKS/project/$PROJECT_ID/featurestores/$FS_ID/storageconnectors" \
  -H "$AUTH" -H "Content-Type: application/json" -d @- <<EOF
{
  "name": "onlinefs_connector",
  "description": "Online feature store in the sat1 satellite",
  "type": "featurestoreJdbcConnectorDTO",
  "storageConnectorType": "JDBC",
  "connectionString": "jdbc:mysql://mysqld.$SAT_DB",
  "arguments": [
    {"name": "user", "value": "$ACCOUNT"},
    {"name": "password", "value": "$ACCOUNT_PASSWORD"},
    {"name": "__ddl_mysql_jdbc_connection", "value": "jdbc:mysql://ddl-mysqld.$SAT_DB"}
  ]
}
EOF
```

The connection strings name the satellite's Services inside the Kubernetes cluster, which central reaches because both run in it.

## `kafka_connector` { #satellite-projects-kafka }

Strimzi writes the certificate of the Kafka user to a Secret of the user's name in the satellite's namespace.
Build a truststore and a keystore from it with `keytool`, of Java 21 like the Hopsworks pods, with the user's password as the store password:

```bash
kubectl get secret $KAFKA_USER -n $SAT_NS -o jsonpath='{.data.ca\.crt}' | base64 -d > ca.crt
kubectl get secret $KAFKA_USER -n $SAT_NS -o jsonpath='{.data.user\.p12}' | base64 -d > user.p12
STORE_PASSWORD=$(kubectl get secret $KAFKA_USER -n $SAT_NS -o jsonpath='{.data.user\.password}' | base64 -d)
awk '/BEGIN CERTIFICATE/{c++; out="cert"c".crt"} {print > out}' ca.crt
for cert in cert*.crt; do
  keytool -import -trustcacerts -alias "${cert%.crt}" -file "$cert" -keystore truststore.jks \
    -deststoretype JKS -storepass "$STORE_PASSWORD" -noprompt
done
keytool -importkeystore -srckeystore user.p12 -srcstoretype PKCS12 -srcstorepass "$STORE_PASSWORD" \
  -destkeystore keystore.jks -deststoretype JKS -deststorepass "$STORE_PASSWORD" -noprompt
```

`ca.crt` holds more than one certificate while Strimzi renews its certificate authority, so the loop adds each of them to the truststore.
Upload `truststore.jks` and `keystore.jks` to the project's `Resources` dataset, in the UI or with [`DatasetApi.upload`][hopsworks_common.core.dataset_api.DatasetApi.upload], then create the data source:

```bash
curl -sSf -o /dev/null -X POST "$HOPSWORKS/project/$PROJECT_ID/featurestores/$FS_ID/storageconnectors" \
  -H "$AUTH" -H "Content-Type: application/json" -d @- <<EOF
{
  "name": "kafka_connector",
  "description": "Kafka of the sat1 satellite",
  "type": "featureStoreKafkaConnectorDTO",
  "storageConnectorType": "KAFKA",
  "bootstrapServers": "$KAFKA_CLUSTER-kafka-bootstrap.$SAT_NS.svc.cluster.local:9092",
  "securityProtocol": "SSL",
  "sslTruststoreLocation": "/Projects/$PROJECT/Resources/truststore.jks",
  "sslTruststorePassword": "$STORE_PASSWORD",
  "sslKeystoreLocation": "/Projects/$PROJECT/Resources/keystore.jks",
  "sslKeystorePassword": "$STORE_PASSWORD",
  "sslKeyPassword": "$STORE_PASSWORD",
  "sslEndpointIdentificationAlgorithm": ""
}
EOF
```

Strimzi renews the user's certificate and password before the certificate expires.
After a renewal, build the stores again in an empty directory, because `keytool` adds to existing stores instead of replacing them, then upload them and update the data source with the new password.
Replacing the uploaded stores needs the `DATASET_VIEW` and `DATASET_DELETE` scopes as well; with only the scopes above, the upload fails with error `110012`, so delete the old stores in `Resources` first.

The data source's page in the project shows the state of the certificate in the keystore and its expiry date:

- Current: the satellite's Kafka user holds the certificate.
- Replaced: Strimzi renewed the user's certificate.
  The stores keep working until the old certificate expires, so build and upload them again before then.
- Unknown: the satellite has no Kafka user of the certificate's name, or the satellite's clients certificate authority did not sign it.
- Unreadable: Hopsworks cannot read the keystore, because it is missing, outside the project, larger than 1 MiB, or the keystore password does not open it.
- Not available: Hopsworks could not read the satellite's Kafka users.

The [cluster overview][hopsworks-cluster-overview] lists a certificate that has expired, expires within 30 days or was replaced under the items that need attention.

<figure>
  <img src="../../../assets/images/admin/satellites/kafka_certificate.png" alt="Client certificate card of a satellite's kafka_connector, with a current certificate and its expiry date" />
  <figcaption>Client certificate of kafka_connector</figcaption>
</figure>

The Kafka Topics list in Project settings > Kafka shows the project's online topic read-only, since the satellite's values declare it.
The project's topic quota does not count it.

## `opensearch_connector` { #satellite-projects-opensearch }

Create it only when the satellite runs OpenSearch, which `global._hopsworks.opensearch.enabled` turns on in its values.
It uses the satellite's OpenSearch `admin` account:

```bash
OS_PASSWORD=$(kubectl get secret opensearch-users-secrets -n $SAT_NS -o jsonpath='{.data.admin}' | base64 -d)
curl -sSf -o /dev/null -X POST "$HOPSWORKS/project/$PROJECT_ID/featurestores/$FS_ID/storageconnectors" \
  -H "$AUTH" -H "Content-Type: application/json" -d @- <<EOF
{
  "name": "opensearch_connector",
  "description": "OpenSearch of the sat1 satellite",
  "type": "featurestoreOpensearchConnectorDTO",
  "storageConnectorType": "OPENSEARCH",
  "host": "opensearch-headless.$SAT_NS.svc.cluster.local",
  "port": 9200,
  "scheme": "https",
  "username": "admin",
  "password": "$OS_PASSWORD",
  "verify": false
}
EOF
```

Hopsworks also enforces the project's [vector index quotas][satellite-projects-quotas] through this account, with OpenSearch's Index State Management: it creates, updates and deletes the policy `hopsworks_vector_quota_<project id>`, attaches the project's vector indices (`<project id>__embedding*`) to it, and reads their size.
The `admin` account has these permissions; an account of your own needs the role `index_management_full_access` and, on `<project id>__embedding*`, the action group `manage`.

If you supply the Secret yourself, with `olk.opensearch.security.create_secret: false`, keep its `admin` password to letters and digits, as the chart's is, because the requests on this page put it into JSON as it is.

## Check the connection { #satellite-projects-check }

Write a few rows to an online feature group of the project from a Jupyter notebook or a Python job in the project, because the Kafka address of `kafka_connector` is reachable only inside the Kubernetes cluster:

```python
import hopsworks
import pandas as pd


project = hopsworks.login(project="fraud")
fs = project.get_feature_store()
fg = fs.get_or_create_feature_group(
    name="satellite_check", version=1, primary_key=["id"], online_enabled=True
)
fg.insert(
    pd.DataFrame({"id": [1, 2], "value": [0.5, 1.5]}),
    write_options={"wait_for_job": True, "wait_for_online_ingestion": True},
)
```

The rows are in the satellite's RonDB, in the table of the feature group's name and version:

```bash
kubectl exec -n $SAT_NS mysqlds-0 -c mysqld -- \
  mysql -u "$ACCOUNT" -p"$ACCOUNT_PASSWORD" -e "SELECT COUNT(*) FROM \`$PROJECT\`.satellite_check_1"
```

## Using the project { #satellite-projects-usage }

Run the project's clients inside the Kubernetes cluster, in its Jupyter notebooks, jobs and deployments, because the data sources name the satellite's Services, which clients outside the cluster cannot resolve.
Inside the cluster, online feature groups and feature vectors through the SQL client, the default of [`init_serving`][hsfs.feature_view.FeatureView.init_serving], work as in any project.
The sections below cover what differs.

### Feature vectors through the REST client { #satellite-projects-rest }

Without a host, the REST client reads from central's RonDB REST server, which holds none of the satellite's tables and answers with no row, so `get_feature_vector` returns `None`.
Give it the satellite's REST server under `rdrs-cluster-ip.<namespace>`, the name in that server's certificate:

```python
feature_view.init_serving(
    init_rest_client=True,
    config_rest_client={
        "host": "rdrs-cluster-ip.onlinefs-sat1",
        "api_key": "your_api_key",
    },
)
```

- The certificate holds no other name of that Service and no IP address, so another host, such as `rdrs.<namespace>.svc.cluster.local` or a load balancer's IP address, fails certificate verification.
- Keep certificate verification on, because the client sends the API key over that connection.
- The client keeps the configuration of the first `init_serving` in the process, so pass the host there, or pass `reset_rest_client=True` with it.

The client warns when it would read a feature view of the project from central's REST server.
A feature group shared with the project from a project on central is read with the default host, as its tables are in central's RonDB; the SQL client cannot read it.

### Embeddings { #satellite-projects-embeddings }

An embedding feature group needs `opensearch_connector`, because the satellite's OnlineFS writes the embeddings to the satellite's OpenSearch, which Hopsworks reaches only through that data source.
Without it, creating an embedding feature group fails with error `270390`.

### Feature and inference logging { #satellite-projects-logging }

A deployment's logging sidecar sends what it logs to central's Kafka, which has no topic for a satellite project, so those rows are dropped without an error.

- Rows that a deployment logs on the `realtime` [transport][choosing-the-transport] of feature logging are lost.
  Create the feature view with `logging_transport="job"`, which uploads the rows to HopsFS and commits them with a job; a deployment of the feature view with its default predictor delivers them.
  A feature view that already logs on the `realtime` transport moves with `feature_view.delete_log(transport="job")`, which drops its log.
  The client warns when a feature view of the project logs on the `realtime` transport.
- Inference logging is not available: Hopsworks saves the project's deployments without a Kafka topic, so they log nothing, and the UI creates them without inference logging.
  The client warns when a deployment it saves asked for inference logging that was not set up.

### Quotas { #satellite-projects-quotas }

A RonDB quota that an administrator sets on the project in Cluster settings > Projects applies in the satellite's RonDB, and the project's settings show the project's usage there.
The default quotas of Cluster settings > Quotas and Rate Limits apply only to central's RonDB, so a project on a satellite has no RonDB quota until one is set.
Hopsworks sets the quota through the satellite's RonDB management server, which a Kubernetes cluster that enforces network policies admits only with the entry in [Satellite clusters][satellite-clusters-network-policy].

RonDB enforces the rate limit, _Operations per second_ in the project's quotas, only when its data nodes run with `ActivateRateLimits` set to 1.
It is 0 by default, in central's RonDB and in every satellite's, and RonDB then stores and shows the limit without applying it.
To apply it, set `rondb.rondb.rondbConfig.ActivateRateLimits: 1` in the values of the release whose RonDB holds the project.
The memory, disk, transaction size and parallel transactions limits apply either way, and RonDB does not apply the parallel complex queries limit yet, as the [RonDB documentation](https://docs.rondb.com/rondb_rate_limits_quotas/) describes.

A project with `opensearch_connector` keeps its vector indices in the satellite's OpenSearch, so its vector index quotas, the size of each vector index and the number of vector indices, apply there, and the project's settings count and list the satellite's vector indices.
Its other OpenSearch indices, and their quota, stay on central.
A project on a satellite without `opensearch_connector` has no vector database, and its settings say so.

### Features on central's services { #satellite-projects-central-only }

These features reach the online feature store through central's own services, which hold none of the project's online data, so they do not work for a satellite project:

- Python apps and agent deployments that read the online feature store, which connect to central's MySQL servers.
- App tables, which an app creates through central's MySQL servers.
- Superset dashboards on the online feature store, which query central's MySQL servers.
- The Kafka configuration of [`KafkaApi.get_default_config`][hopsworks_common.core.kafka_api.KafkaApi.get_default_config], which pairs the satellite's brokers with a certificate that the satellite's Kafka does not authorize; online feature groups write through `kafka_connector` instead.

## Satellites in Cluster settings { #satellite-projects-admin }

Cluster settings > Satellites lists each satellite that a project of this installation uses, with the readiness of its RonDB, REST server, Kafka, OnlineFS, OpenSearch and any other workload, under Other, and its projects.
A service is **Ready** when all its workloads are, **Partly ready** when some are, **Not ready** when none is, and **Stopped** when all are scaled to 0; the tooltip lists the workloads, and for OnlineFS the state of its Deployment.
For each project it shows the RonDB memory and disk in use against the project's limits on the satellite, its limit of operations per second, and the state of its Kafka certificate.
A project whose feature store has no `kafka_connector` is marked **No kafka_connector**, since its inserts go to central's Kafka and never reach the satellite.
The Workloads button opens the satellite's namespace in the [cluster overview][cluster-overview-kubernetes], with its workloads, pods, events, storage, and pod logs.
The cluster overview shows the same state for each satellite in use, and lists a satellite that is not ready under the items that need attention.
The RonDB button opens the satellite on the RonDB page, the Projects button opens the Projects list filtered to that satellite, and the Backups button opens the satellite on the Backup page.

- A project whose `onlinefs_connector` names no satellite on the Kubernetes cluster is listed under External online store; Hopsworks reads nothing from it.
- A satellite that no project uses is listed under Not attached, with its name only: it is new, or it belongs to another Hopsworks installation on the same Kubernetes cluster.
  Satellites of several installations on one Kubernetes cluster are not supported, because a satellite does not record which installation it serves.

<figure>
  <img src="../../../assets/images/admin/satellites/satellites_page.png" alt="Satellites page with a satellite running OpenSearch and one without, each with its service states and its project" />
  <figcaption>Satellites in Cluster settings</figcaption>
</figure>

The RonDB, TTL Purge and Backup pages of Cluster settings show one cluster at a time: choose **Central** or a satellite in use in their Cluster list.
A satellite's backups are its RonDB backups, and its OpenSearch snapshots when it runs OpenSearch, as described in [Backup][dr-backup].
**Collect logs** in the Overview header collects a satellite's namespace with its RonDB logs when you choose the satellite, as described in [Cluster diagnostics][hopsworks-collect-logs].
The OnlineFS page shows the satellites in use next to central.
**Restart Central** on the OnlineFS page restarts central's OnlineFS only.
The OnlineFS settings saved there reach every satellite too, a Kafka connection included: a satellite's OnlineFS reads its settings from central and loads them at its next restart.

## Rotate the account's password { #satellite-projects-rotate }

Set a new password on the account, then update `onlinefs_connector` with it as an administrator, with the request that created it sent as `PUT` to `$HOPSWORKS/project/$PROJECT_ID/featurestores/$FS_ID/storageconnectors/onlinefs_connector`:

```bash
ACCOUNT_PASSWORD=$(openssl rand -hex 16)
kubectl exec -i -n $SAT_NS mysqlds-0 -c mysqld -- mysql -u hopsworksroot -p"$MYSQL_PASSWORD" <<EOF
ALTER USER '$ACCOUNT'@'%' IDENTIFIED BY '$ACCOUNT_PASSWORD';
EOF
```

Between the two steps, feature group requests of the project fail with error `270066`, so run them one after the other.
A project whose `onlinefs_connector` holds the `hopsworksroot` account moves to an account of its own the same way: create the account as in [Database and account][satellite-projects-database], then update the data source.

To remove a project, delete it in Hopsworks first, which drops its database and its members' accounts, then drop its account with `DROP USER`.

## Rotate the OpenSearch password { #satellite-projects-rotate-opensearch }

`opensearch_connector` uses the satellite's OpenSearch `admin` account, whose password the satellite's chart keeps in the Secret `opensearch-users-secrets`.
OpenSearch applies the passwords of that Secret when its pods start.
If you supply the Secret yourself, change the password where it comes from instead of patching the Secret, and restart only once the Secret holds it, because its source would overwrite a patch.
Change the Secret and restart OpenSearch:

```bash
OS_PASSWORD=$(openssl rand -hex 16)
kubectl patch secret opensearch-users-secrets -n $SAT_NS --type merge \
  -p "{\"stringData\": {\"admin\": \"$OS_PASSWORD\"}}"
kubectl rollout restart statefulset/opensearch -n $SAT_NS
kubectl rollout status statefulset/opensearch -n $SAT_NS --timeout=15m
```

OpenSearch accepts only the new password once a restarted pod logs `Security configuration applied`.
A pod started while another OpenSearch node is down skips this, so check the logs:

```bash
for p in $(kubectl get pods -n $SAT_NS -l app=opensearch -o name); do
  kubectl logs -n $SAT_NS "$p" -c opensearch \
    | grep -E 'Security configuration applied|Not applying the security configuration'
done
```

If no pod logged `Security configuration applied`, apply the configuration by hand as in [Security configuration][opensearch-security-configuration], in the satellite's namespace.
A satellite with one OpenSearch node serves no embeddings while that pod restarts.
Later upgrades of the satellite keep it, and nothing else on the satellite needs a restart: its other users of the `admin` account read the Secret each time they run.

Then update the `opensearch_connector` of every project on the satellite with the new password as an administrator, with the request that created it sent as `PUT` to `$HOPSWORKS/project/$PROJECT_ID/featurestores/$FS_ID/storageconnectors/opensearch_connector`.
Until it is updated, creating an embedding feature group in the project fails with error `270238`; reading existing embeddings keeps working.
