# How To Manage Members To A Project

## Introduction

In this guide, you will learn how to add new members to your project and understand the different roles available within a project.

## Step 1: View the members list

Navigate to the `Project settings` page and locate the `General` section, which displays the current members of the project.

<p align="center">
  <figure>
    <img src="../../../../assets/images/guides/project/members/members_list.png" alt="List of project members">
    <figcaption>List of project members</figcaption>
  </figure>
</p>

## Step 2: Add a new member

Click `Add members` to open a dialog where you can invite users. Select one or more users to invite.

<p align="center">
  <figure>
    <img src="../../../../assets/images/guides/project/members/add_new_member.png" alt="Add new member dialog">
    <figcaption>Add new member dialog</figcaption>
  </figure>
</p>

Each member is assigned one role, depending on the level of access they need.

### Data owner

Data owners hold the highest authority in the project, with full control over its contents.

They can:

- Share the project with other projects
- Manage project settings and members
- Create, read, update, and delete all feature store resources (feature groups, feature views, training datasets, etc.)

!!! note "Project author"
    The project creator is a special type of Data owner. Only the creator can delete the project, and their role cannot be changed.

### Data scientist

Data scientists are consumers and creators of feature views and training datasets.

They can:

- Create feature views and training datasets using existing feature groups
- Manage the feature views and training datasets they have created
- Read feature groups created by Data owners

### Observer { #observer-role }

Observers can look at the project, but cannot change it or run anything in it.
The role is off by default: a cluster administrator turns it on with the `enable_project_observer_role` [configuration variable](../../../setup_installation/admin/variables.md).

From their own machine, Observers can:

- Download their project certificates
- Read feature groups and feature views, offline and online, with the Python client or the REST API
- Read online data, with SELECT-only access to the project's online database

Observers cannot:

- Create, change or delete feature store resources
- Start jobs, Jupyter servers or deployments
- Query project data with Trino or Superset: both run queries, which is compute, so Observers cannot use them even though they can read feature groups

Reading a training dataset that is computed on the fly does not save its statistics, and logs a warning when there were statistics to save.

Before you change a member to Observer, stop their running jobs and their Jupyter server.

!!! note "Upgrading to 5.0.17 or later"
    From 5.0.17, Observers can download their project certificates and read the project's feature data from their own machine, offline and online.
    Members who are Observers already get the same access with the upgrade, so before it, remove the Observers who should not read the project's feature data.
    After the upgrade, existing Observers get access to the online database project by project, in a background task that runs every 15 minutes.

### Feature store restricted

Feature store restricted users function similarly to Data scientists but with tighter restrictions on what data they can access.
They are designed for users who should only work with features that have been explicitly shared with them.

Key differences from Data scientist:

- **No cross-project feature store access:** A Feature store restricted user cannot use feature groups from a shared project.
  They can only work within the feature groups of their own project.
- **Explicit sharing required:** A Feature store restricted user can only see and use feature groups that have been explicitly shared with them individually, not all feature groups in their project.
- **Feature view access is gated by feature access:** A Feature store restricted user can only interact with a feature view if they have access to every feature group the feature view depends on.
  If even one underlying feature group has not been shared with them, they cannot use that feature view.

They can:

- Access and use feature groups that have been explicitly shared with them
- Create feature views and training datasets using only the features they have been granted access to

## Step 3: Confirm member invitation

The invited user will now appear in the members list and will have immediate access to the project based on their assigned role.

<p align="center">
  <figure>
    <img src="../../../../assets/images/guides/project/members/member_invited.png" alt="Member added to project">
    <figcaption>List of project members</figcaption>
  </figure>
</p>

## Step 4: Manage members

To change a member's role or remove them from the project, click the `Manage members` button. From there, you can modify roles or delete members as needed.

<p align="center">
  <figure>
    <img src="../../../../assets/images/guides/project/members/manage_members.png" alt="Manage project members dialog">
    <figcaption>Managing members of project</figcaption>
  </figure>
</p>

### What happens to a removed member's files

Each member has a [private home directory][user-home-directories] in the project, `/Projects/<project>/Users/<username>`, holding their notebooks, their SSH key and their agent configuration.
When you remove a member, their home directory stays in the project unless you ask for it to be deleted, with `delete_home_dir=True` in the Python SDK below.
The removed member loses access to it, as they do to the rest of the project.

## Python SDK

```python
import hopsworks


project = hopsworks.login()

# Add a member
project.add_member("alice@example.com", "Data scientist")

# List members
for member in project.get_members():
    print(member.email, member.role)

# Change a member's role
project.get_members_api().update_role("alice@example.com", "Observer")

# Remove a member
project.remove_member("alice@example.com")

# Remove a member and delete their home directory
project.remove_member("alice@example.com", delete_home_dir=True)
```

Roles are the same as in the UI: `Data owner`, `Data scientist`, `Observer`, and `Feature store restricted`.
A data scientist removing a member can only remove themselves; the project owner's role cannot be changed or removed.
