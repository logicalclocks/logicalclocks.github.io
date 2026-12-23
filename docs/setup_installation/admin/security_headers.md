---
description: The security response headers and cookie attributes Hopsworks sets on every response, and the Helm values that tune its Content-Security-Policy and HSTS
---

# Security Response Headers { #security-headers }

## Introduction

Hopsworks sets security response headers itself, in its application server, on the UI, its REST endpoints, its error pages and the services it proxies, so they apply whatever sits in front of the cluster: an ingress controller, a load balancer or an OpenShift route.
Each kind of response gets its own set:

| Response | Headers |
| --- | --- |
| The Hopsworks UI | `Content-Security-Policy`, `X-Content-Type-Options: nosniff`, `Strict-Transport-Security`, `Referrer-Policy: same-origin`, `Permissions-Policy`, `Cross-Origin-Opener-Policy: same-origin`, `Cross-Origin-Resource-Policy: same-origin`, `Cache-Control` |
| Hopsworks REST endpoints | `Content-Security-Policy: default-src 'none'; frame-ancestors 'none'`, `X-Content-Type-Options: nosniff`, `Strict-Transport-Security`, `Referrer-Policy: same-origin`, `Cross-Origin-Resource-Policy: same-origin`, `Cache-Control: no-store` unless an endpoint sets its own |
| Hopsworks error pages, such as the page that renews an expired session | The UI's headers, with `Cache-Control: no-store` |
| Services Hopsworks proxies, such as Jupyter, Grafana or Airflow | `X-Content-Type-Options: nosniff`, `Strict-Transport-Security`, `Referrer-Policy: same-origin`; the service's own `Content-Security-Policy` and `Cache-Control`, or the UI's `frame-ancestors` and `private, no-cache` when it sends none; a `304 Not Modified` gets neither fallback, so the browser keeps the headers it cached with the response |

The UI's Content-Security-Policy allows scripts and connections from the Hopsworks origin only, frames from the Hopsworks origin, `blob:` URLs, `https://www.youtube-nocookie.com` and, when one is set, the [Python apps domain][python-apps-domain], and lets no other site frame the UI.
Other sites cannot embed the UI's files or the REST responses, and a page of another site that the UI opens in a new tab gets no handle to the UI's window.
Browsers check the UI's entry page with Hopsworks on every load, and keep its versioned assets for a year.
No response names the application server or its version.

Cookies set by Hopsworks or by a service it proxies carry `SameSite=Lax`, and `Secure` when the browser reached Hopsworks over HTTPS, also when TLS ends at the ingress.
Hopsworks' own cookies are also `HttpOnly`.
Cookies that the UI or a proxied service reads in the browser, such as Jupyter's `_xsrf`, keep the `HttpOnly` setting the service chose.

## Helm values { #security-headers-values }

The policy is set under `hopsworks.payara.securityHeaders`, listed in [Hopsworks values][helm-values-hopsworks]:

```yaml
hopsworks:
  payara:
    securityHeaders:
      cspMode: enforce
      extraSources:
        connect-src: []
        frame-ancestors: []
      guardOrigins: []
      hsts:
        maxAge: 31536000
        includeSubDomains: true
```

- `cspMode`: `enforce` blocks what the Content-Security-Policy forbids.
  `report-only` sends the same policy as `Content-Security-Policy-Report-Only`: the browser reports each violation in its console and blocks nothing.
  The page that shows a system health report keeps an enforced policy in both modes, because it isolates the report's scripts from the UI.
- `extraSources`: sources added to a directive of the UI's policy, one list per directive.
  The directives are `connect-src`, `frame-src`, `img-src`, `font-src`, `script-src`, `style-src`, `form-action` and `frame-ancestors`.
  A source is one CSP source expression, such as `https://serving.example.com:32443`, without spaces, `;` or `,`.
- `guardOrigins`: from 5.4, more origins that users reach Hopsworks on, see [Behind a proxy that changes the host][security-headers-guard-origins].
- `hsts.maxAge` and `hsts.includeSubDomains`: the `Strict-Transport-Security` header.
  The defaults match what ingress-nginx sends by default.

The values are rendered into the `<release>-security-headers` ConfigMap.
A `helm upgrade` that only changes these values needs no restart: once Kubernetes updates the mounted file in a pod, usually within one to two minutes, Hopsworks applies it within 30 seconds.

## Model deployments on another host or port { #security-headers-inference }

The UI calls model and agent deployments through Hopsworks, on its own origin, so `connect-src` needs no entry for the inference gateway.
`extraSources.connect-src` is for any other origin the UI must call from the browser:

```yaml
hopsworks:
  payara:
    securityHeaders:
      extraSources:
        connect-src:
          - https://serving.example.com:32443
```

`platformOrigins` (default `true`) lets the backend add the platform's own endpoints that are not on the UI's origin to `connect-src` by itself; no component adds one today.
Set it to `false` to keep `connect-src` to the UI's own origin and the sources listed in `extraSources.connect-src`.

## Embedding Hopsworks in another site { #security-headers-embedding }

The UI can only be framed by Hopsworks itself.
To let another site frame it, add that site to `frame-ancestors`:

```yaml
hopsworks:
  payara:
    securityHeaders:
      extraSources:
        frame-ancestors:
          - https://portal.example.com
```

Browsers check every ancestor of a frame, so the frames the UI opens allow the same sites: the page that shows a system health report, and the services Hopsworks proxies that send no `Content-Security-Policy` of their own.
A proxied service that sends its own policy keeps it.

## Behind a proxy that changes the host { #security-headers-guard-origins }

From 5.4, Hopsworks answers HTTP 403 to browser requests for sign-in, terminals, notebooks, apps and the services it proxies when it does not recognize the origin they come from.
It takes its own origin from the `Host`, `X-Forwarded-Host`, `X-Original-Forwarded-Host` and `X-Original-Host` headers.

Most proxies keep `Host` or send the original value in one of the other headers, and need no change.
A proxy that changes `Host`, or drops its port, and sends the original value in none of them, such as an nginx with a plain `proxy_pass`, stops WebSockets from connecting: terminals, notebooks and Streamlit apps.
Configure it to keep `Host` or to send `X-Forwarded-Host`.
If it cannot, list the origin users see in their browser:

```yaml
hopsworks:
  payara:
    securityHeaders:
      guardOrigins:
        - https://hopsworks.example.com
```

An origin is a scheme, a host and, unless it is the default, a port, without a path or a wildcard.
List only origins that serve the Hopsworks UI, because Hopsworks trusts them as its own.

## When the browser blocks part of a page { #security-headers-troubleshooting }

A standard installation does not need this.
It can happen when another site embeds Hopsworks, a proxy adds scripts to its pages, or a customized UI uses another host, because the browser blocks what the Content-Security-Policy does not allow.
The browser's developer console then shows a `Content-Security-Policy` error.
An administrator can find out what the page needs and allow it in the Helm values:

1. Report instead of block, and run `helm upgrade`:

    ```yaml
    hopsworks:
      payara:
        securityHeaders:
          cspMode: report-only
    ```

2. Reload the page until its response carries `Content-Security-Policy-Report-Only` instead of `Content-Security-Policy`, which can take up to two and a half minutes.
    Then read the console: each violation names the directive, such as `connect-src`, and the blocked source.

3. Add each source under its directive, block again, and run `helm upgrade`:

    ```yaml
    hopsworks:
      payara:
        securityHeaders:
          cspMode: enforce
          extraSources:
            connect-src:
              - https://serving.example.com:32443
    ```

Add only sources you trust.

## Strict-Transport-Security { #security-headers-hsts }

With `Strict-Transport-Security`, a browser that has visited Hopsworks only uses HTTPS for its host, and with `includeSubDomains` for every subdomain of it, until `maxAge` runs out.
Every service on that host and those subdomains must then be served over HTTPS, the inference endpoint included, whatever its port.

To undo it, set `maxAge: 0` and run `helm upgrade`: a browser that receives the header over HTTPS forgets the host.
ingress-nginx adds a `Strict-Transport-Security` header of its own by default, so behind it the controller's `hsts` settings need the same change.
