---
description: Point the Terminal's GitHub CLI and GitHub Copilot CLI at a GitHub Enterprise Cloud tenant with data residency, use a GitHub Enterprise Server for code, offer GitHub Copilot as the agent that builds factory systems, and the network and GitHub settings Copilot needs.
---

# GitHub Copilot Enterprise { #github-copilot }

The Terminal ships GitHub Copilot CLI (`copilot`) and the GitHub CLI (`gh`).
By default both work with github.com.
A cluster whose Copilot licences are on a GitHub Enterprise Cloud tenant with data residency (`<tenant>.ghe.com`) sets that host once for every user.
Code on a GitHub Enterprise Server is reached with `gh` alongside, while Copilot keeps signing in where its licences are.
Either way the cluster can offer GitHub Copilot as the agent that builds factory systems, next to Claude Code.

## GitHub Enterprise Cloud with data residency { #github-copilot-data-residency }

Set the tenant's host in the chart's values:

```yaml
hopsworks:
  variables:
    github_host: "acme.ghe.com"
```

`github_host` is a bare hostname of at least two labels, without `https://`, `github.com` by default.
Any other value is set as `GH_HOST` in every Terminal and agent job pod started after the upgrade, so that:

- `github-login` in the Terminal logs `gh` in to that host, and the Hopsworks UI opens that host's device-code page for it.
- Copilot CLI signs in to that host, with its own `/login` or with the `gh` login.
- The factories create repositories, open pull requests and request reviews on that host.
- An agent job that runs Copilot falls back to a user's GitHub token from **Account settings > Git providers** only in a run that [gets that user's Git credentials][agent-task-environment-variables], when the token was saved for that host, the job's environment sets no token and does not point Copilot at another host, and the user has no Copilot login of their own from the Terminal.
  A fine-grained personal access token used this way needs the **Copilot Requests** account permission, which a token made for Git operations alone does not have, and Copilot refuses a classic token ([GitHub's authentication requirements](https://docs.github.com/en/copilot/how-tos/copilot-cli/set-up-copilot-cli/authenticate-copilot-cli)).

A user's own `COPILOT_GH_HOST` environment variable still points Copilot at another host in that user's Terminal.
A token stored as a GitHub AI provider has no host and is sent to the cluster's host.

Account settings' **Log in with GitHub** saves a github.com token, so it is hidden when `github_host` is another host; users run `github-login` in the Terminal instead.

Users log in to the tenant once, with **Login to GitHub** on a factory system's page or with `github-login` in the Terminal, which opens `https://<tenant>.ghe.com/login/device` for a one-time code.
The login is kept in the user's Hopsworks home, so it survives a Terminal restart, and Copilot uses it.
A Terminal started before `github_host` changed keeps the old host until it is restarted.

## GitHub Enterprise Server { #github-copilot-enterprise-server }

Copilot CLI uses a GitHub Enterprise Server (self-hosted, such as `github.acme.com`) only offline, with a model the server's administrator provides.
Copilot therefore keeps signing in to github.com or the tenant its licences are on, and `github_host` stays set to that host, while the code lives on the server.

In the Terminal, log `gh` in to the server with a personal access token created on it, with at least the `repo`, `read:org` and `gist` scopes:

```bash
gh auth login --hostname github.acme.com --with-token
```

The command reads the token from standard input: paste it and press Ctrl+D.
Then have git use that login for the server's HTTPS URLs:

```bash
gh auth setup-git --hostname github.acme.com
```

Both are kept in the user's Hopsworks home, so they survive a Terminal restart.
`gh` reaches the server when a command names it with `--hostname github.acme.com`, on any cluster.
On a cluster whose `github_host` is `github.com`, a user can make the server `gh`'s default instead: `GH_HOST` set to `github.acme.com` in **Account settings > Environment variables**, and `COPILOT_GH_HOST` set to `github.com` so that Copilot keeps signing in there, both in Terminals started after they are set.
On a cluster whose `github_host` is a tenant, the Terminal sets `GH_HOST` to the tenant and an account variable of that name does not replace it, so `gh` commands for the server name it with `--hostname`.

## GitHub Copilot in the factories { #github-copilot-factories }

```yaml
hopsworks:
  variables:
    factory_copilot_enabled: true
    factory_coding_agent: "claude"
```

With `factory_copilot_enabled`, the form that creates a factory system offers **Build with: Claude Code | GitHub Copilot**.
`factory_coding_agent`, `claude` or `copilot`, is the choice the form starts with.
A system keeps the agent it was created with for every later build and change; systems created before this setting are built by Claude Code.
Turning the setting off takes the choice away from new systems only.

A Copilot build runs with every tool, path and URL allowed, as no one is there to answer a permission prompt.
The user logs in to GitHub on the cluster's host before the build starts, which signs Copilot in as well.
A Terminal started before the upgrade asks for a restart before it builds with Copilot.

## GitHub settings { #github-copilot-github }

An enterprise owner enables the **Copilot CLI** policy in the enterprise's AI controls (**Configure features & clients > Clients**), for every organization or for the organizations whose members use Hopsworks.
Without it, Copilot CLI starts and then refuses requests with a message about the Copilot CLI policy.
Copilot CLI uses only the models the enterprise enables.

## Network { #github-copilot-network }

The Terminal and agent job pods reach these hosts for a tenant:

```text
<tenant>.ghe.com
*.<tenant>.ghe.com
```

GitHub's [Copilot allowlist reference](https://docs.github.com/en/copilot/reference/copilot-allowlist-reference#copilot-on-ghecom) lists every host Copilot uses on a tenant, including those of optional policies such as public code matching.

Behind an HTTP proxy, users set `HTTPS_PROXY` and `NO_PROXY` as account environment variables (**Account settings > Environment variables**), which Copilot CLI and `gh` read.
`NO_PROXY` keeps the cluster's own services direct, for example `.svc,.cluster.local,.consul` and the Hopsworks host.

A proxy or gateway that re-signs TLS needs its CA in the cluster's [private CA trust][private-ca-trust]: Terminal pods get it as `NODE_EXTRA_CA_CERTS` and `SSL_CERT_FILE`, which Copilot CLI and `gh` read.

## Versions { #github-copilot-versions }

The Terminal and agent job images pin Copilot CLI 1.0.121, and the Terminal turns Copilot's own updates off, because the factories' chat reads Copilot's session log and answers its question forms.
