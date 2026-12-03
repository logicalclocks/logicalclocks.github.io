# Customize Jupyter { #jupyterlab-settings }

## Introduction

You can customize Jupyter in a project in four ways:

| What | Where it is kept | Who it applies to |
| --- | --- | --- |
| [Plugins][jupyterlab-settings-install-plugin] | The project's Python environment | Every member who starts Jupyter on that environment |
| [Settings][jupyterlab-settings-change-setting], such as the theme, fonts, keyboard shortcuts, editor and notebook settings | `lab/user-settings/` in your `.jupyter` | You, in this project |
| [Plugins turned off or on][jupyterlab-settings-turn-off-plugin] | `labconfig/page_config.json` in your `.jupyter` | You, in this project |
| [The terminal shell][jupyterlab-settings-terminals] | `.bashrc` in your home directory | You, in this project |

Your `.jupyter` is in your home directory in the project, `Users/<username>/.jupyter`, which Jupyter mounts at `/hopsfs/Users/<username>/.jupyter`.
It also keeps your open tabs and panel layout, in `lab/workspaces/`, as you work.
Everything in it survives a restart of the Jupyter server and applies to every server you start in the project.
Each project has its own copy.

Anything you have not changed uses the defaults of the Jupyter image.
Your files are applied on top of those defaults, so a new default in a later image reaches you unless you changed that setting.
Jupyter server configuration and kernels are not read from `.jupyter`.

Keeping `.jupyter` needs the HopsFS mount, which most installations use, and an environment built on a 5.3 or later base image.
With the [HDFS contents manager][configuring-remote-filesystem-driver], or on an environment built on an earlier base image, settings last for one server session.

## Example: install a plugin { #jupyterlab-settings-install-plugin }

Plugins, which JupyterLab also calls extensions, are Python packages, so you install them in the project's Python environment.
This example adds [jupyterlab-execute-time](https://pypi.org/project/jupyterlab-execute-time/), which shows when each cell last ran and how long it took.

1. Clone a base environment, such as `python-feature-pipeline`, as described in [How to clone a Python environment][how-to-clone-python-environment].
   The base environments cannot be changed.
2. Install `jupyterlab-execute-time` from PyPI in the cloned environment, as described in [How to install Python libraries][how-to-install-python-libraries].
3. On the Jupyter page, select the cloned environment, as described in [How to run a Python notebook][how-to-run-a-python-notebook], and start Jupyter.
   If Jupyter is running, stop it and start it again, since a server loads the plugins installed when it starts.
4. Open **Settings** → **Plugin Manager**: it lists the `jupyterlab-execute-time` plugins.

Install plugins in the environment, not with JupyterLab's Extension Manager.
Each start creates the Jupyter container again from the environment, so a plugin installed from inside JupyterLab is gone after a restart.

## Example: change a setting { #jupyterlab-settings-change-setting }

The plugin above shows its timings only for notebooks that record them, so this example turns that on and hides the date of the last run.
In JupyterLab, open **Settings** → **Settings Editor**:

- Under **Notebook**, turn on **Recording timing**.
- Under **Execute Time**, turn off **Show Last Execution Date**.

JupyterLab saves the settings of each plugin you change in a file in `lab/user-settings` in your `.jupyter`, named after the plugin's ID, `<package>:<plugin>`, as `lab/user-settings/<package>/<plugin>.jupyterlab-settings`.
The two settings above are these files:

`lab/user-settings/@jupyterlab/notebook-extension/tracker.jupyterlab-settings`

```json
{
  "recordTiming": true
}
```

`lab/user-settings/jupyterlab-execute-time/settings.jupyterlab-settings`

```json
{
  "showDate": false
}
```

A file holds only the settings you changed, and the others keep their defaults.
You can also write these files yourself, from a terminal or in the file browser with **Show hidden files** on, for example to copy your settings from another project.
The **JSON Settings Editor** in the Settings Editor shows each plugin's ID and the settings it accepts.
JupyterLab reads the files when the page loads, so reload the page after writing one.

## Example: turn a plugin off { #jupyterlab-settings-turn-off-plugin }

A plugin that is installed in the environment can still be turned off for you alone.
Open **Settings** → **Plugin Manager**, find the plugin, for example `@jupyterlab/help-extension:about`, which adds **Help** → **About JupyterLab**, and turn it off.
JupyterLab saves your choice in `labconfig/page_config.json`, and the plugin stays off when Jupyter restarts:

```json
{
  "disabledExtensions": {
    "@jupyterlab/help-extension:about": true
  }
}
```

The file may contain only `disabledExtensions` and `lockedExtensions`, each mapping plugin names to `true` or `false`.
Plugins that the image turns off are locked, so they stay off.

## Terminals { #jupyterlab-settings-terminals }

With the HopsFS mount, a JupyterLab terminal starts in your home directory in the project, `/hopsfs/Users/<username>`, or in the project root, `/hopsfs`, if that directory is missing.
An administrator can change this with `hopsworks.variables.jupyter_shell_command` in the Helm values.

On an environment built on a 5.3 or later base image, the terminal reads `.bashrc` and keeps its history in `.bash_history` in your home directory, the same files the [Hopsworks terminal][terminal] uses.
The shell prompt is set before your `.bashrc` runs, so you can change it there.
For example, these lines in `/hopsfs/Users/<username>/.bashrc` add an alias and a prompt that shows the current directory in color:

```bash
alias ll='ls -la'
export PS1='\[\e[36m\]\w\[\e[0m\] $ '
```

## Reset to the defaults { #jupyterlab-settings-reset }

To reset everything, stop Jupyter and select **Reset Jupyter settings** on the Jupyter page.
This deletes `lab/user-settings` and `lab/workspaces` in `.jupyter`, with everything in them, including files set aside as `.invalid` there, and `labconfig/page_config.json`.
Your notebooks and other files are kept, and so is the rest of `.jupyter`.
Plugins installed in the environment stay installed, and the reset does not change `.bashrc`.

To reset part of it, delete the file or folder in the file browser, with **Show hidden files** on, or from a terminal.
The Settings Editor also has **Restore to Defaults** for each plugin.

A reset takes effect when the next Jupyter server starts.
If you delete the `labconfig` folder while Jupyter runs, the Plugin Manager cannot save until Jupyter restarts.

## Files named `.invalid` { #jupyterlab-settings-invalid }

Each time Jupyter starts, it checks the files in `.jupyter`.
A file that would stop JupyterLab from loading, or one larger than 1 MiB, is renamed to `<name>.invalid`, and the default is used instead.
Fix the file and rename it back, or delete it.
