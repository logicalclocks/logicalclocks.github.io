# Terminal

## Introduction

Hopsworks provides a browser terminal that runs inside your project.
The terminal is a dedicated pod running under your project user, with your [user home directory][user-home-directories] mounted at `/hopsfs/Users/<username>`.
Files you create there are stored in the project file system and survive the terminal session.

## Prerequisites

The terminal is disabled by default.
An administrator must set the `enable_terminal` [configuration variable][cluster-configuration] to `true`.
The related `terminal_*` variables (image, session length, shared memory size) are listed in the [configuration reference][cluster-configuration-variables-reference].

## Start a terminal

Click on `>_ Terminal` in the top navigation bar of your project.
A panel opens on the right side of the page.
`Start` (1) starts the terminal with the settings you used last.
`Settings` (2), the gear icon, sets the CPU cores, memory, GPUs and an optional Spark cluster.
`LLM Provider` (3) sets the provider of the coding agents.
It defaults to the project's own model when the project has one the terminal can use, and to `Subscription` otherwise.
See [Start the Terminal][start-the-terminal] for these settings.

<figure>
  <img src="../../../assets/images/guides/terminal/terminal_start.png" alt="Terminal start form"/>
  <figcaption>Configure and start a terminal session</figcaption>
</figure>

The session starts a pod in your project namespace, so it is subject to the same resource quotas and scheduling as jobs and notebooks.
A session expires after a set lifetime, eight hours by default (`terminal_session_hours`).
The panel header shows the time left, and the button next to it, `+8h` by default, extends the session by another lifetime.

## Use the terminal

Once connected, the panel shows a shell in your user home directory, with live CPU and memory usage of the terminal pod in the header.

<figure>
  <img src="../../../assets/images/guides/terminal/terminal_connected.png" alt="Connected terminal session"/>
  <figcaption>A connected terminal session</figcaption>
</figure>

The session comes with tooling preinstalled:

- `hops` initializes the Hopsworks CLI, already pointed at your project.
- `git` works against your configured [Git providers][how-to-configure-a-git-provider]; upload an SSH key to `~/.ssh` or add a GitHub access token in Account Settings.
- `claude`, `codex`, `opencode` and `copilot` start a Claude Code, OpenAI Codex CLI, OpenCode or GitHub Copilot CLI session, and in the Python terminal `pi` and `hermes` start a pi or Hermes Agent session.
  Each one has the Hopsworks skills, reads the instructions Hopsworks writes into `AGENTS.md` in your home directory when started there, and keeps its login and sessions in HopsFS across sessions.
- `pdftotext` and `pdfinfo` (poppler-utils) read a PDF's text and metadata from the shell; `pdftotext -l 2 <file>.pdf - | head -c 4000` prints the beginning of its first two pages.
- Right-click opens a menu to split the terminal horizontally or vertically (tmux).
- Selecting text with the left mouse button copies it to your clipboard.

### Paste an image { #terminal-paste-image }

A coding agent in the terminal runs in the terminal pod, so it cannot read an image from your computer's clipboard.
Paste the image into the terminal instead, with the paste shortcut of your browser, or drop image files on it.
The image is uploaded to `.terminal-pastes` in your user home directory, and its path is inserted at the cursor of the pane you pasted in, where `claude` and the other coding agents attach it to the prompt.
**Paste from clipboard** in the terminal menu takes an image too.

- PNG, JPEG, GIF and WebP images of up to 10 MB are accepted.
- A paste that carries text, such as cells copied from a spreadsheet, is pasted as text.
- What you type while a large image uploads is sent to the terminal after the image's path.
- If the image cannot be pasted, what you typed stays at the prompt and is not submitted.
- Pasted images are private to you, and are removed after 7 days.
- A terminal started before this feature was installed asks you to restart it.

## GitHub CLI { #terminal-github-cli }

`gh` in the Terminal uses the GitHub login of your Hopsworks account, the token or **Log in with GitHub** login saved under **Account settings > Git Providers** (see [Configure a Git Provider](../projects/git/configure_git_provider.md#log-in-with-github-instead-of-a-token)), for github.com and for a GitHub Enterprise Cloud tenant (`<tenant>.ghe.com`).

- **Login to GitHub** in the Factory, an analytics layer or a new semantic project saves that same login, so `gh` uses it as well.
- Nothing has to be run in the Terminal: `gh auth status` reports the login as `GH_TOKEN`.
- A login saved, replaced or removed while the Terminal runs reaches `gh` within a minute or two, without a restart.
- A login of `gh`'s own for the host, made with `github-login` or `gh auth login`, is used in place of the account's.
- A `GH_TOKEN` or `GITHUB_TOKEN` you set yourself is used as it is, and `HOPSWORKS_GH_ACCOUNT_LOGIN=0` makes `gh` use its own login alone.
- `gh auth token` prints `gh`'s own login only; `hops factory github-token` prints the account's.
- The account's login cannot delete repositories when it was made with **Log in with GitHub**: run `github-login` for that.

## GitHub Copilot { #terminal-github-copilot }

Run `github-login` once in a project's Terminal to log the GitHub CLI in to your cluster's GitHub host, github.com or your organization's GitHub Enterprise Cloud tenant (`<tenant>.ghe.com`).
The Terminal shows the one-time code and opens the host's device page; the login is kept in your HopsFS home, and `copilot` signs in with it when it has no login of its own.
Inside `copilot`, `/login` signs in to Copilot alone.
Your administrator sets the cluster's GitHub host, see [GitHub Copilot Enterprise][github-copilot].

## Session controls

The panel header offers fullscreen, reconnect and collapse controls.
Closing the panel does not stop the session; it keeps running until it expires or you stop it.
Reopening the panel reconnects to the running session.
