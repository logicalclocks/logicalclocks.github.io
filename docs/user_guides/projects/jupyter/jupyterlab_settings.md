# Your JupyterLab Settings { #jupyterlab-settings }

## Introduction

JupyterLab keeps your settings, the plugins you turned off and your layout in your home directory in the project, `Users/<username>/.jupyter`, which Jupyter mounts at `/hopsfs/Users/<username>/.jupyter`.
They survive a restart of the Jupyter server and apply to every server you start in that project.
Each project has its own copy.

This needs the HopsFS mount, which most installations use, and an environment built on a 5.3 or later base image.
With the [HDFS contents manager][configuring-remote-filesystem-driver], or on an environment built on an earlier base image, settings last for one server session.

## What is kept { #jupyterlab-settings-what }

| Path in `.jupyter` | What it holds | Changed from |
| --- | --- | --- |
| `lab/user-settings/` | Theme, fonts, keyboard shortcuts, editor and notebook settings | Settings, Settings Editor |
| `labconfig/page_config.json` | Plugins you turned off or on | Settings Editor, Plugin Manager |
| `lab/workspaces/` | Open tabs and panel layout | Saved as you work |

Anything not in these files uses the defaults of the Jupyter image.
Your files are applied on top of those defaults, so a new default in a later image reaches you unless you changed that setting.

Jupyter server configuration, kernels and JupyterLab extensions are not read from `.jupyter`.
To add an extension, [install it in the project's environment][how-to-install-python-libraries].

## Terminals { #jupyterlab-settings-terminals }

A JupyterLab terminal starts in your home directory in the project, `/hopsfs/Users/<username>`, or in the project root, `/hopsfs`, if that directory is missing.
An administrator can change this with `hopsworks.variables.jupyter_shell_command` in the Helm values.
It reads `.bashrc` and keeps its history in `.bash_history` in your home directory, the same files the [Hopsworks terminal][terminal] uses.
The shell prompt is set before your `.bashrc` runs, so you can change it there.

## Reset to the defaults { #jupyterlab-settings-reset }

To reset everything, stop Jupyter and select **Reset Jupyter settings** on the Jupyter page.
This deletes `lab/user-settings`, `lab/workspaces` and `labconfig/page_config.json` in `.jupyter`, and keeps your notebooks and other files.

To reset part of it, delete the file or folder in the file browser, with **Show hidden files** on, or from a terminal.
The Settings Editor also has **Restore to Defaults** for each plugin.

A reset takes effect when the next Jupyter server starts.
If you delete the `labconfig` folder while Jupyter runs, the Plugin Manager cannot save until Jupyter restarts.

## Files named `.invalid` { #jupyterlab-settings-invalid }

Each time Jupyter starts, it checks these files.
A file that would stop JupyterLab from loading, or one larger than 1 MiB, is renamed to `<name>.invalid`, and the default is used instead.
Fix the file and rename it back, or delete it.

`page_config.json` may contain only `disabledExtensions` and `lockedExtensions`, each mapping plugin names to `true` or `false`:

```json
{
  "disabledExtensions": {
    "@jupyterlab/help-extension:about": true
  }
}
```
