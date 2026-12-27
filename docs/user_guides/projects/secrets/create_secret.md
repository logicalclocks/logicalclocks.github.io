# How To Create A Secret

## Introduction

A Secret is a key-value pair used to store encrypted information accessible only to the owner of the secret.
Also if you wish to, you can share the same secret API key with all the members of a Project.

## UI

### Step 1: Navigate to Secrets

In the `Account Settings` page you can find the `Secrets` section showing a list of all secrets.

<p align="center">
  <figure>
    <img src="../../../../assets/images/guides/secrets/secrets.png" alt="API Keys">
    <figcaption>List of secrets</figcaption>
  </figure>
</p>

### Step 2: Create a Secret

Click `New Secret` to bring up the dialog for secret creation.
Enter a name for the secret to be used for lookup, then provide the secret value in one of two ways:

- `Text`: paste or type the value directly.
  This is the default mode for short tokens, passwords, and API keys.
- `File`: upload a file from your machine.
  The contents are base64-encoded in the browser and stored as the secret value.
  Useful for small key files such as SSH keys, service account JSON, or short PEM-encoded certificates.
  A secret value cannot exceed 9000 characters (about 6.6 KB of raw file content).

If the secret should be private to this user, select `Private`.
To share the secret with all members of a project, select `Project` and enter the project name.

<p align="center">
  <figure>
    <img src="../../../../assets/images/guides/secrets/create_new_secret.png" alt="Create Secret">
    <figcaption>Create new secret dialog</figcaption>
  </figure>
</p>

### Step 3: Secret created

After saving, the new secret appears in the list with its name, visibility, and creation date.
Use the `Read` action to reveal the stored value at any time.

<p align="center">
  <figure>
    <img src="../../../../assets/images/guides/secrets/secret_created.png" alt="Secret Created">
    <figcaption>Secret is now created</figcaption>
  </figure>
</p>

### Update a Secret

To change a secret, use the `Edit` action on its row in the list.
The name cannot be changed, so everything that refers to the secret keeps working.
Provide the new value as `Text` or as a `File`, or leave the value empty to keep the current one.
You can also change the visibility and the project the secret is shared with.
Click `Save secret` to apply the change.

## Code

### Step 1: Get secrets API

```python
import hopsworks


hopsworks.login()

secrets_api = hopsworks.get_secrets_api()
```

### Step 2: Create secret

Create a secret from a string value:

```python
secret = secrets_api.create_secret("my_secret", "Fk3MoPlQXCQvPo")
```

Create a secret from the contents of a local file:

```python
import base64

secrets_api.create_secret_from_file("my_ssh_key", "~/.ssh/id_ed25519")

raw_bytes = base64.b64decode(secrets_api.get("my_ssh_key"))
```

Reads return the base64 string, so the caller is responsible for decoding it back to bytes.

### Step 3: Update secret

Replace the value of an existing secret:

```python
secret = secrets_api.update_secret("my_secret", "aNewValue")
```

The secret keeps its name and its visibility.
To share it with a project, pass the project name as `project`.
Updating a secret that does not exist raises an error instead of creating it.

!!! api "API reference"

    - <code class="doc-symbol doc-symbol-function"></code> [`hopsworks.get_secrets_api`][hopsworks.get_secrets_api]
    - <code class="doc-symbol doc-symbol-class"></code> [`SecretsApi`][hopsworks_common.core.secret_api.SecretsApi]
        - <code class="doc-symbol doc-symbol-method"></code> [`create_secret`][hopsworks_common.core.secret_api.SecretsApi.create_secret]
        - <code class="doc-symbol doc-symbol-method"></code> [`create_secret_from_file`][hopsworks_common.core.secret_api.SecretsApi.create_secret_from_file]
        - <code class="doc-symbol doc-symbol-method"></code> [`update_secret`][hopsworks_common.core.secret_api.SecretsApi.update_secret]
        - <code class="doc-symbol doc-symbol-method"></code> [`get`][hopsworks_common.core.secret_api.SecretsApi.get]

    <a class="hops-api-cta" href="../../../../python-api/hopsworks/">Browse the full Python API :material-arrow-right:</a>
