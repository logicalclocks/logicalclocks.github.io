---
description: Serve each Python app on a host of its own under a domain you choose, with the DNS record, certificate and Helm values it needs
---

# Python Apps Domain { #python-apps-domain }

## Introduction

From Hopsworks 5.4, you can give Python apps, such as Streamlit apps, a domain of their own.
Each app then runs on its own host and origin instead of under a path of the Hopsworks host.
The host is `a-<job id>.<domain>` until a data owner [gives the app a name][apps-host-name], then `<name>.<domain>`.

The apps domain is off by default.
With it, an app that opens at `https://hopsworks.example.com/hopsworks-api/pythonapp/<project>/<app>/` is served from, for example, `https://a-37.apps.hopsworks.example.com/hopsworks-api/pythonapp/<project>/<app>/`.

## Prerequisites { #python-apps-domain-prerequisites }

- Hopsworks 5.4 or later, served over HTTPS.
- A domain for the apps, see [Choose the domain][python-apps-domain-choose].
- A wildcard DNS record, `*.<domain>`, that resolves to the same address as the Hopsworks host.
- A certificate for `*.<domain>`, see [Certificate][python-apps-domain-certificate].
- An ingress controller that accepts a wildcard host.
  The chart's Ingress is tested with ingress-nginx.
- Browsers that send Fetch Metadata headers: Chrome and Edge 80, Firefox 90, Safari 16.4, or later.

## Choose the domain { #python-apps-domain-choose }

For a UI at `hopsworks.example.com`, use a domain under it, such as `apps.hopsworks.example.com`.

- It must share the registrable domain of the Hopsworks host, `example.com` here, because browsers otherwise block an app's cookies when the UI shows the app in a frame.
- It cannot be the Hopsworks host or a parent of it, because every host under the domain is taken for an app; `helm upgrade` refuses such a value.
- Its first label starts with a letter and has at least two characters, and the whole name has at most 62 characters.

## Certificate { #python-apps-domain-certificate }

By default the chart requests a certificate for `*.<domain>` that the Hopsworks CA signs, so your users' browsers must trust that CA.

To use your own certificate, create a TLS Secret in the namespace of the Helm release and name it in `tlsSecret`:

```bash
kubectl create secret tls python-apps-tls -n hopsworks \
  --cert=apps-wildcard.crt --key=apps-wildcard.key
```

If a load balancer in front of the ingress ends TLS, its certificate must cover `*.<domain>` too.

## Turn it on { #python-apps-domain-enable }

Create the DNS record first, then set the domain in your values:

```yaml
hopsworks:
  ingress:
    pythonApps:
      domain: apps.hopsworks.example.com
      # Only with your own certificate
      tlsSecret: python-apps-tls
```

The values are listed in [Hopsworks values][helm-values-hopsworks].
Run `helm upgrade`, which restarts Hopsworks to read the domain.
The chart adds an Ingress for `*.<domain>`, with the annotations of `hopsworks.ingress.annotations` except those that rewrite or redirect requests.

With `hopsworks.ingress.enabled: false`, route these three paths of `*.<domain>` to the Hopsworks HTTP Service yourself, and keep the `Host` header:

- `/hopsworks-api/pythonapp`, and every path under it
- `/hopsworks-api/__app-launch`
- `/`, exactly, which leads to the app

If users reach the UI on another host than `hopsworks.ingress.host`, add its origin to [`guardOrigins`][security-headers-guard-origins], or apps do not open from there.

## Check it { #python-apps-domain-verify }

1. Check that an app host resolves and presents the certificate; any name under the domain does:

    ```bash
    openssl s_client -connect a-1.apps.hopsworks.example.com:443 \
      -servername a-1.apps.hopsworks.example.com </dev/null 2>/dev/null \
      | openssl x509 -noout -issuer -ext subjectAltName
    ```

2. Open a running app from its page under **Apps**.
    The browser's address bar shows a host under the domain.

## What changes for users { #python-apps-domain-users }

- Existing links to an app, public links included, keep working: they open the app on its own host.
- Signing out of Hopsworks also ends the app sessions of that browser.
- An app session lasts as long as `hopsworks.variables.jwt_lifetime_ms`, 24 hours by default, and is extended while the app is in use.
  After that, reloading the page opens the app again if the user is still signed in.
- The page of an app should call only the app's own paths.
  Call Hopsworks from the app's server, with the Python client.

## Host names { #python-apps-domain-names }

Data owners choose the names, first come, first served across the cluster.
Host names are not secret: they show up in DNS lookups and network logs.

### Reserve names { #python-apps-domain-reserved }

`hopsworks.variables.python_apps_reserved_host_names` lists, separated by commas, the names that no app can take, such as `login` and `admin`.
Setting it replaces the default list, so include the default names you want to keep.
An app that already has a name keeps it when you add that name to the list.

### Release a name { #python-apps-domain-release }

A name stays reserved for its project, also after the project is deleted.
To let other projects use it again:

1. Open **Cluster settings** > **App Host Names**, which lists the names left by deleted projects.
2. Click **Release** next to the name and confirm.

!!! warning
    Browsers that opened the old app may still hold its cookies and stored data, and the next app with this name can read them.

With the REST API, `GET /hopsworks-api/api/admin/apps/hostnames` lists the names and `DELETE /hopsworks-api/api/admin/apps/hostnames/<name>` releases one.
Hopsworks refuses to release a name while its project exists.

## Troubleshooting { #python-apps-domain-troubleshooting }

| Symptom | What to check |
| --- | --- |
| The browser cannot find the app's host | The DNS record for `*.<domain>`. |
| A certificate warning, or a blank frame where the UI shows an app | The certificate covers `*.<domain>`, and the browser trusts the CA that signed it. |
| `This browser blocks the cookies of this app` | The domain shares the registrable domain of the Hopsworks host, and the browser allows cookies for it. |
| `it does not send Fetch Metadata headers` | The browser's version, see [Prerequisites][python-apps-domain-prerequisites]. |
| HTTP 403 when an app opens | The UI is open at `hopsworks.ingress.host`, or its origin is in [`guardOrigins`][security-headers-guard-origins]. |

## Turn it off { #python-apps-domain-disable }

Set `hopsworks.ingress.pythonApps.domain: ""` and run `helm upgrade`.
Apps are served on the Hopsworks host again, and links to their own hosts stop working.
