# Environment History

Hopsworks comes with several prepackaged Python environments that contain libraries for data engineering, machine learning, and more general data science use-cases.
Hopsworks also offers the ability to install additional packages from various sources, such as using the pip package manager and public or private git repository.

The Python virtual environment is shared by different members of the project.
When a member of the project introduces a change to the environment i.e., installs/uninstalls a library, a new environment is created and it becomes a defacto environment for everyone in the project.
It is therefore important to track how the environment has been changing over time i.e., what libraries were installed, uninstalled, upgraded, or downgraded when the environment was created and who introduced the changes.

In this guide, you will learn how you can track the changes of your Python environment.

## Viewing python environment history in the UI

The Python environment evolves over time as libraries are installed, uninstalled, upgraded, and downgraded.
To assist in tracking the changes in the environment, you can see the environment history in the UI.
You can view what changes were introduced at each point a new environment was created.
Hopsworks keeps a YAML file for each version of the environment, as a record of what that version contained.
Importing such a file back into an environment is no longer supported, so to return to an earlier version, clone an environment and install the same packages again.
Open the environment and its `Environment History` tab.
To compare a version with the one it was created from, click the compare icon (`Difference with previous env`) at the end of its row.
<p align="center">
  <figure>
    <img src="../../../../assets/images/guides/python/environment_history.png" alt="Python environment history">
    <figcaption>Figure 1: The difference between a version and the one it was created from</figcaption>
  </figure>
</p>

If the environment was built with custom commands, click the terminal icon (`Custom commands`) on the row to see the commands that ran during the build.
<p align="center">
  <figure>
    <img src="../../../../assets/images/guides/python/environment_history_with_custom_commands.png" alt="Python environment history with custom commands">
    <figcaption>Figure 2: The custom commands of a build</figcaption>
  </figure>
</p>
