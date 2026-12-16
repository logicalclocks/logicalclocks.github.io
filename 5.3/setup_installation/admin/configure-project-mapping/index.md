# Configure group to project mapping { #group-to-project-mapping }

## Introduction

A group-to-project mapping lets you automatically add all members of a group to a project, eliminating the need to add each user individually.
The group can be a Hopsworks group, an OAuth2 group from your identity provider, or an LDAP group.
To create a mapping, you select the group, choose the project it should be linked to, and assign the role that its members will have within that project.

Once a mapping is created, project membership follows group membership: a user added to the group joins the project, and a user removed from the group leaves it.

!!! note "Project owner"
    The project owner is never removed or given another role by a mapping.
    To release an owner who should no longer have access, transfer the project first, see [Ownership and group mapping][ownership-and-group-mapping].

## Prerequisites

Each kind of group has its own sync variable, and mappings of that kind are applied only when its variable is `"true"`.
Set the variable under `hopsworks.variables` in the Helm values, as the sections below show.
The chart writes the variable when Hopsworks is upgraded, so a value changed only on the Configuration page goes back after an upgrade.
See [Cluster Configuration][cluster-configuration] on how to change variable values in Hopsworks.

<figure>
 <a  href="../../../assets/images/admin/project-mapping/configuration-variables.png">
   <img src="../../../assets/images/admin/project-mapping/configuration-variables.png" alt="Enable group mapping" />
 </a>
 <figcaption>Enable group mapping</figcaption>
</figure>

If you can not find the variable, create it by clicking on **New variable**.

### Hopsworks groups { #configure-group-to-project-mapping }

Set `hopsworks.variables.hw_group_mapping_sync_enabled` to `"true"` in the Helm values.

<figure>
 <a  href="../../../assets/images/admin/project-mapping/configuration-hw-mapping.png">
   <img src="../../../assets/images/admin/project-mapping/configuration-hw-mapping.png" alt="Create Hopsworks mapping enabled variable" />
 </a>
 <figcaption>Create Hopsworks group mapping enabled variable</figcaption>
</figure>

### OAuth2 groups { #configure-oauth2-group-to-project-mapping }

1. An identity provider registered in Hopsworks, see [Register Identity Provider in Hopsworks][register-identity-provider-in-hopsworks].
2. `hopsworks.variables.oauth_group_mapping_sync_enabled` set to `"true"` in the Helm values.

<figure>
 <a  href="../../../assets/images/admin/project-mapping/configuration-oauth-mapping.png">
   <img src="../../../assets/images/admin/project-mapping/configuration-oauth-mapping.png" alt="Create OAuth2 mapping enabled variable" />
 </a>
 <figcaption>Create OAuth2 mapping enabled variable</figcaption>
</figure>

The group names from your OAuth2 provider must match the group you enter in the mapping.
If your identity provider uses a claim name other than `groups` or `roles` to represent group information, specify that claim name in the **Group Claim** field when setting up your identity provider.

### LDAP and Kerberos groups { #configure-ldapkerberos-group-to-project-mapping }

1. A server configured with LDAP or Kerberos, see [Server Configuration for LDAP][step-1-server-configuration-for-ldap] and [Server Configuration for Kerberos][step-2-server-configuration-for-kerberos].
2. `hopsworks.variables.ldap_group_mapping_sync_enabled` set to `"true"` in the Helm values.

<figure>
 <a  href="../../../assets/images/admin/project-mapping/configuration-ldap-mapping.png">
   <img src="../../../assets/images/admin/project-mapping/configuration-ldap-mapping.png" alt="Create ldap mapping enabled variable" />
 </a>
 <figcaption>Create ldap mapping enabled variable</figcaption>
</figure>

If there are no groups in the *Remote group* drop down list, check that `ldap_groups_search_filter` is correct by using its value in `ldapsearch` with `%c` replaced by `*`, as in the example below.

```bash
ldapsearch -LLL -H ldap:/// -b '<base dn>' -D '<user dn>' -W '(&(objectClass=groupOfNames)(cn=*))'
```

This should return all the groups in your LDAP.
See [Cluster Configuration][cluster-configuration] on how to find and update the value of this variable.

Users are added to or removed from the mapped projects when they log in to Hopsworks.
To synchronize mappings without requiring users to log out, set `ldap_group_mapping_sync_interval` to an interval of 2 minutes or more.
The group mapping sync then runs periodically at that interval and adds or removes users from projects.

## Step 1: Create a mapping

To create a mapping go to **Cluster Settings** by clicking on your name in the top right corner of the navigation bar and choosing *Cluster Settings* from the dropdown menu.
Choose *Project Mapping* under *Security & Access* in the left sidebar, then create a new mapping by clicking on *Create new mapping*.

<figure>
 <a  href="../../../assets/images/admin/project-mapping/project-mapping-empty.png">
   <img src="../../../assets/images/admin/project-mapping/project-mapping-empty.png" alt="Project mapping tab" />
 </a>
 <figcaption>Project mapping</figcaption>
</figure>

This will take you to the create mapping page shown below.

=== "Hopsworks groups"

    <figure>
     <a  href="../../../assets/images/admin/project-mapping/create-hw-mapping.png">
       <img src="../../../assets/images/admin/project-mapping/create-hw-mapping.png" alt="Create a Hopsworks group mapping" />
     </a>
     <figcaption>Create a Hopsworks group mapping</figcaption>
    </figure>

=== "OAuth2 groups"

    <figure>
     <a  href="../../../assets/images/admin/project-mapping/create-oauth-mapping.png">
       <img src="../../../assets/images/admin/project-mapping/create-oauth-mapping.png" alt="Create an OAuth2 group mapping" />
     </a>
     <figcaption>Create an OAuth2 group mapping</figcaption>
    </figure>

=== "LDAP groups"

    <figure>
     <a  href="../../../assets/images/admin/project-mapping/create-ldap-mapping.png">
       <img src="../../../assets/images/admin/project-mapping/create-ldap-mapping.png" alt="Create an LDAP group mapping" />
     </a>
     <figcaption>Create an LDAP group mapping</figcaption>
    </figure>

Here you enter your Hopsworks or OAuth2 group, or choose one of your LDAP groups, and map it to a project from the *Project* drop down list.
You can also choose the *Project role* users will be assigned when they are added to the project.
It can be a built-in role or a [custom project role][custom-project-roles].
When several mappings put a user in the same project, the rule in [Give a custom role to members][give-a-custom-project-role] picks their role.

Finally, click on *Create mapping* and go back to mappings.
You should see the newly created mapping(s) as shown below.

<figure>
 <a  href="../../../assets/images/admin/project-mapping/group-to-project-mappings.png">
   <img src="../../../assets/images/admin/project-mapping/group-to-project-mappings.png" alt="Project mappings" />
 </a>
 <figcaption>Project mappings</figcaption>
</figure>

## Step 2: Edit a mapping

From the list of mappings click on the edit button (:material-pencil:).
This will open a popup that will allow you to change the group (*remote group* for an OAuth2 or LDAP group), *project name*, and *project role* of a mapping.

=== "Hopsworks groups"

    <figure>
     <a  href="../../../assets/images/admin/project-mapping/edit-hw-mapping.png">
       <img src="../../../assets/images/admin/project-mapping/edit-hw-mapping.png" alt="Edit a Hopsworks group mapping" />
     </a>
     <figcaption>Edit a Hopsworks group mapping</figcaption>
    </figure>

=== "OAuth2 groups"

    <figure>
     <a  href="../../../assets/images/admin/project-mapping/edit-mapping.png">
       <img src="../../../assets/images/admin/project-mapping/edit-mapping.png" alt="Edit an OAuth2 group mapping" />
     </a>
     <figcaption>Edit an OAuth2 group mapping</figcaption>
    </figure>

=== "LDAP groups"

    <figure>
     <a  href="../../../assets/images/admin/project-mapping/edit-mapping.png">
       <img src="../../../assets/images/admin/project-mapping/edit-mapping.png" alt="Edit an LDAP group mapping" />
     </a>
     <figcaption>Edit an LDAP group mapping</figcaption>
    </figure>

!!! warning
    Updating a mapping's group or *project name* will remove all members of the previous group from the project.

## Step 3: Delete a mapping

To delete a mapping click on the delete button.

!!! warning
    Deleting a mapping will remove all members of that group from the project.
