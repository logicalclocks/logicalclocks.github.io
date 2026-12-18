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

Each member is given one of the roles below, depending on the level of access they need.

### Data owner

Data owners hold the highest authority in the project, with full control over its contents.

They can:

- Share the project with other projects
- Manage project settings and members
- Create, read, update, and delete all feature store resources (feature groups, feature views, training datasets, etc.)

!!! note "Project owner"
    The project owner is a special type of Data owner, the user who created the project unless it has been transferred since.
    Only the owner can delete the project from its settings.
    A platform administrator deletes it from the Project management page instead, see [Force deleting a project][force-deleting-a-project].
    The owner's role cannot be changed and the owner cannot be removed, but they can hand the project to another Data owner, see [Transfer ownership][transfer-ownership].

### Data scientist

Data scientists are consumers and creators of feature views and training datasets.

They can:

- Create feature views and training datasets using existing feature groups
- Manage the feature views and training datasets they have created
- Read feature groups created by Data owners

### Observer { #observer-role }

Observers can look at the project, but cannot change it or run anything in it.
The role is off by default: a cluster administrator turns it on with the `enable_project_observer_role` variable in the Helm values, the same way as [custom project roles][enable-custom-project-roles].

From their own machine, Observers can:

- Download their project certificates
- Read feature groups and feature views, offline and online, with the Python client, the `hops` CLI or the REST API
- Read online data, with SELECT-only access to the project's online database

In the browser, they can open the project's apps, dashboards marked public from their public link, see [Making Dashboards Public][making-dashboards-public], and in Superset the dashboards members made public to the project.

They can leave the project by removing themselves with the Python client, unless a [group mapping][group-to-project-mapping] manages the project's members:

```python
project.get_members_api().remove_member("observer@example.com")
```

Observers cannot:

- Create, change or delete anything in the project, except in their own home directory and in files they created before their role changed to Observer, which stay theirs
- Run anything: start, re-run or redeploy jobs, apps, Jupyter servers, deployments or the terminal; a schedule an Observer created starts no runs
- Query project data with Trino or Superset: both run queries, which is compute, so Observers cannot use them even though they can read feature groups.
  An Observer's Trino login reads no project data, only Trino's sample catalogs and the private catalogs they own, and their Superset account has only the project's public role and no connections.
  They still see the project's Trino catalogs, catalog shares, received shares, egress addresses, connector properties and query history
- Query through the semantic layer gateway, see [Roles and Permissions][semantic-roles]
- See stored data source credentials, so they cannot read external feature groups with the Spark engine, or read through Arrow Flight a feature group whose data source needs stored credentials.
  Files uploaded with a data source, such as a key file or an Oracle wallet, are an exception: they are stored in the `storage_connector_resources` directory of the project's feature store dataset, which Observers read like the project's other files
- Get an OpenSearch token, so they cannot read a feature group with embeddings online, or run a similarity search on it

In the UI, Observers open the `SQL` page but cannot run queries there, and open `Superset` to the dashboards members made public to the project.
Reading a training dataset that is computed on the fly does not save its statistics, and logs a warning when there were statistics to save.
An inference spine cannot be used with the Python engine, since the client uploads the spine to the project first.

Adding a member as Observer creates their Trino login in no Trino group, and their Superset account with only the project's public role.
Changing a member to Observer takes their Trino login out of every Trino group, gives their Superset account only the project's public role and, as removing a member does, stops their running jobs and their Jupyter server and deletes their Superset connections, see [What happens to a member's Superset content][member-superset-content].
For OpenSearch, a role change applies once the member's current token expires, within 10 minutes.
For Kafka, it applies once the brokers reload their access lists, within 10 seconds.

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

### Custom roles

A cluster administrator can define custom roles, each a Data owner or a Data scientist with some permissions removed, as described in [Custom Project Roles][custom-project-roles].
They are listed under _Custom roles_ in the role picker, and the members list shows a member's custom role by name, with its base role in the tooltip.
A member holding a custom role is refused what the role removed, with a message naming the permission.
In the UI, the buttons for what the role removed are disabled, and their tooltip names the permission.

You can give only roles that fit inside your own role, and change only members whose role fits inside your own.

## Step 3: Confirm member invitation

The invited user will now appear in the members list and will have immediate access to the project based on their assigned role.

<p align="center">
  <figure>
    <img src="../../../../assets/images/guides/project/members/member_invited.png" alt="Member added to project">
    <figcaption>List of project members</figcaption>
  </figure>
</p>

## Step 4: Manage members

To change a member's role, click the edit button (:material-pencil:) in their row and pick the new role.
To remove them from the project, click the delete button (:material-delete:) in their row.

<p align="center">
  <figure>
    <img src="../../../../assets/images/guides/project/members/manage_members.png" alt="A member's role picker open in the members list, with the built-in and custom roles">
    <figcaption>Changing a member's role</figcaption>
  </figure>
</p>

### What happens to a removed member's files

Each member has a [private home directory][user-home-directories] in the project, `/Projects/<project>/Users/<username>`, holding their notebooks, their SSH key and their agent configuration.

When a member is removed, that directory and everything under it is transferred to another data owner. The files keep their contents and their paths; only the owner changes. The removed member loses access, as they do to the rest of the project.

The directory keeps the name of the member who had it, since the paths do not change. The new owner finds it in the project's `Users` dataset under that name, next to their own home directory. Nobody else sees it: home directories stay private to whoever owns them.

Adding that member back to the project gives them a new, empty home directory. The files they left keep the data owner who took them over, and move to `Users/<data owner>/former-members/<member>` to free the path.

A hand-over runs in the background and is retried until it completes. If it is lost, which deleting the removed member's account before it runs does, the platform's periodic permissions check finds the directory and hands it to the longest-serving data owner instead of the one the removal chose.

The remove dialog asks which data owner takes them, and starts on the data owner who has been in the project the longest. Only data owners are offered: a data scientist cannot manage members, so files handed to one would be out of reach of the people who can. Service accounts are never chosen.

The transfer runs in the background. A member with a large home directory takes a moment to hand over, because every file and directory under it changes owner one at a time, and the removal does not wait for that to finish.

Two cases where nothing is transferred, and one where the removal is refused:

| Case | Result |
| --- | --- |
| The removal asks for the home directory to be deleted | The directory is deleted, so there is nothing to transfer |
| The member being removed has no home directory | Nothing to transfer |
| Removing the member would leave the project with no data owner | The removal is refused. Give another member the data owner role first |

### What happens to the semantic projects a removed member owns

The export jobs of a [semantic project][semantic-builds-owner] run as its owner, so removing the owner hands the semantic project over in the same request, to the data owner chosen to take the member's files when that data owner's role allows _Semantic layer: Run exports_, and otherwise to the data owner doing the removal.
The remove dialog says who receives them.
When neither can take them, the removal is refused with `MEMBER_OWNS_SEMANTIC_PROJECTS` and a message that names the semantic projects; transfer them first, see [When the owner leaves the project][semantic-builds-owner-removal].
A member who owns semantic projects and leaves the project themselves names a data owner to take their files, or transfers the semantic projects first.

### What happens to a member's Superset content { #member-superset-content }

Each member except an Observer reaches the project's Feature Store in [Superset][superset-database-connections] through an online feature store connection and a Trino connection of their own, and the datasets they create sit on those connections.
A Feature store restricted member has the online feature store connection only while they hold a grant on an online feature group.
When the member loses the access a connection relies on, Hopsworks deletes it.
Superset deletes the saved queries and SQL Lab tabs on the connection with it, so copy the SQL you want to keep before the change.
Superset refuses to delete a connection that datasets or alerts use, or a chart that a report uses, so Hopsworks first deletes the datasets on the connection, the charts built on them, and the alerts and reports on those charts or on the connection.
Dashboards keep their other charts.

| Change | Deleted |
| --- | --- |
| The member is removed | Their Superset account and their connections |
| The member's role changes to Observer | Their connections |
| The member's role changes to Feature store restricted while they hold no grant on an online feature group | The online feature store connection, since this role holds no privilege in the project's online database without a grant |
| A Feature store restricted member's last grant on an online feature group is revoked, see [Unsharing][unsharing], or that feature group is deleted or stops serving online | The online feature store connection |

Clearing a feature group, and each full load of a DLT ingestion job, deletes the feature group and creates it again.
The grants on it go with the old feature group, but the member's Superset connection is kept, with what is built on it, so granting them the new feature group gives them back their content.

When the member has a connection to lose, the remove dialog warns that its saved queries go with it, how many SQL Lab tabs, datasets, charts, alerts and reports are deleted, and how many dashboards lose charts.
A role change that deletes a connection asks you to type a confirmation first, with the same warning.
When Hopsworks cannot check the connection, the dialog says Superset content may be deleted.
The Python SDK and the REST API make the same changes without a warning.

Removing a member also revokes their Feature store restricted grants, so a member added back starts with none.

## Transfer ownership

The project owner can hand the project to another Data owner of the project.
A member holding a custom role based on Data owner is not eligible until they are given the built-in Data owner role.
In the project settings, click `Transfer ownership` in the `Project ownership` section, choose the new owner, type `confirm` and click `Transfer ownership`.
The new owner takes over what is special about the owner: they can delete the project, and they cannot be removed or have their role changed.
The previous owner stays a Data owner, so the new owner can afterwards change their role or remove them like any other member.

If the transfer reports that not every follow-up step completed, the project already belongs to the new owner.
The new owner finishes the transfer by handing the project to themselves with the Python SDK below, or a platform administrator finishes it.

To hand the project to a member who is not a Data owner, give them the Data owner role first.
If the owner has left and cannot hand the project over, a platform administrator can transfer it, see [Transferring a project to a new owner][transferring-a-project-to-a-new-owner].

### Ownership and group mapping

When members are added to the project by an LDAP, OAuth or Hopsworks group mapping, the owner is the exception: losing the mapped group neither changes their role nor removes them.
The hand-over is available in such a project even though member management is not, since it changes no membership.

After a transfer the new owner is the exception instead, and the previous owner is an ordinary member again.
Group synchronization may then change their role or remove them, depending on their groups.
If their groups still map them to the project, removing them by hand is undone the next time the groups are synchronized.

## Python SDK

```python
import hopsworks


project = hopsworks.login()

# Add a member
project.add_member("alice@example.com", "Data scientist")

# Give a custom role
project.add_member("bob@example.com", "ML engineer")

# List members; custom_role is None for a built-in role
for member in project.get_members():
    print(member.email, member.role, member.custom_role)

# Change a member's role
project.get_members_api().update_role("alice@example.com", "Observer")

# Remove a member. Their files go to the longest-serving data owner,
# and the semantic projects they own to you
project.remove_member("alice@example.com")

# Name the data owner that takes over their files and semantic projects
project.remove_member("alice@example.com", new_file_owner="carol@example.com")

# Delete their files instead of handing them over
project.remove_member("alice@example.com", delete_home_dir=True)

# Hand the project to another data owner. Only the owner can do this
project.transfer_ownership("carol@example.com")
```

Roles are the same as in the UI: `Data owner`, `Data scientist`, `Observer`, `Feature store restricted`, and the custom roles of the cluster.
For a member holding a custom role, `role` is the base role and `custom_role` the custom role's name.
A data scientist removing a member can only remove themselves.
The project owner's role cannot be changed and the owner cannot be removed until they have transferred the project.
