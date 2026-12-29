---
description: How to scaffold a semantic project of knowledge YAML from feature groups with hops semantic init, in a HopsFS folder or a new private GitHub repository, and query it.
---

# Get Started with hops semantic init { #semantic-init }

`hops semantic init` writes a dataset per feature group in `knowledge:` YAML, registers the folder as a semantic project, and compiles it.
Run it where the `hops` CLI is connected to the project, such as the [project terminal][terminal].

## Scaffold from feature groups { #semantic-init-from-fg }

```bash
hops semantic init shop --from-fg orders --from-fg customers
```

```text
Created semantic project shop on /Projects/shop/Resources/semantic/shop.
Build 1: VALID (0 errors, 0 warnings)
Uncomment the calculations to serve in models/shop.yml, then run `hops semantic compile shop --wait`.
```

`--from-fg` takes a feature group at its latest version, or `<name>:<version>`, and repeats.
An external feature group over a table compiles once the project has a Trino catalog of its data source, see [Mounted tables][semantic-define-mounted]; a spine group, and an external feature group over a SQL query or a path, are refused.
The files go to `Resources/semantic/<name>`, or to `--path`, which must not exist yet.
For the `orders` and `customers` feature groups of [Write definitions][semantic-define-metrics], the scaffold is one file, `models/shop.yml`:

```yaml
# One dataset per feature group. Uncomment the calculations to serve, give them labels and
# descriptions, then run `hops semantic compile shop --wait`.
# A calculation carries schematised tags in meta.hopsworks.tags, tag schema name to value.
knowledge:
  datasets:
    - name: orders
      source: ref('orders')
      meta:
        hopsworks:
          version: 1
      primary_key: [order_id]
      calculations:
        - name: row_count
          expr: COUNT(*)
          description: "Rows of feature group orders."
        # - name: total_customer_id
        #   expr: SUM(customer_id)
        # - name: total_amount
        #   expr: SUM(amount)
    - name: customers
      source: ref('customers')
      meta:
        hopsworks:
          version: 2
      primary_key: [customer_id]
      calculations:
        - name: row_count
          expr: COUNT(*)
          description: "Rows of feature group customers."
```

Each feature group becomes a dataset:

- its version is pinned in `meta.hopsworks`, so a new feature group version changes nothing until the YAML does;
- its primary key is the dataset's;
- it has one metric, `row_count`;
- a `SUM` per numeric feature outside the primary key and the event time is written commented out: uncomment the ones that add up to something, and delete the rest, such as a sum of ids.

The scaffold declares no relationships.
Add the one from orders to customers under the `orders` dataset, uncomment `total_amount`, and compile:

```yaml
      relationships:
        - name: customer
          target: customers
          key: [{name: customer_id, expr: customer_id}]
```

```bash
hops semantic compile shop --wait
hops semantic query shop "SELECT customer.country AS country, AGG(total_amount) AS total FROM orders GROUP BY 1"
```

Add labels, descriptions, ratios and other calculations, constellations and saved queries, and compile, see [Write definitions][semantic-define-metrics].
Edit the files in the [project terminal][terminal] under `/hopsfs/Resources/semantic/shop`, in Jupyter, in the file browser, or in the [editor][semantic-editor].

Without `--from-fg`, `init` writes a `models/<name>.yml` with an empty `datasets:` list to fill in, and does not wait for a compile.
With `--repo <url>`, `init` registers the repository's definitions as they are and waits for their compile.

| Option | Meaning |
| --- | --- |
| `--from-fg <fg>[:<version>]` | A feature group to scaffold a dataset for; repeatable. |
| `--path` | The HopsFS folder to write the scaffold to, `Resources/semantic/<name>` by default. |
| `--repo new` or `--repo <url>` | Keep the definitions in a git repository, see below. |
| `--mode` | `FOLLOW` (default) or `PINNED`. |
| `--tag NAME=VALUE` | A tag to attach to the semantic project, the value JSON or a plain string; repeatable. |
| `--yes` | With `--repo new`, skip the two confirmations. |
| `--save-login`, `--no-save-login` | With `--repo new`, register the GitHub CLI's token as your GitHub login in Hopsworks without asking, or never, and create nothing when you have none. |
| `--account` | With `--repo new`, the GitHub account the repository must be created under. |

When `init` waits for the first build, with `--from-fg` or `--repo <url>`, it exits 1 if that build is not `VALID`.

## Scaffold into a new GitHub repository { #semantic-init-repo-new }

```bash
hops semantic init shop --from-fg orders --from-fg customers --repo new
```

With `--repo new`, `init`:

1. checks that the GitHub CLI is logged in, or that your Hopsworks account has a GitHub token;
2. creates the private repository `hops-semantic-<name>` under your GitHub account, or `hops-semantic-<name>-2` and so on when the name is taken;
3. commits the scaffold and pushes it;
4. registers your GitHub CLI token, `gh auth token`, as your GitHub git provider in Hopsworks, when you have none, since Hopsworks clones a private repository with that token; a token that can delete repositories is not registered, and `hops git provider login` saves a login first;
5. clones the repository through Hopsworks git into `Resources/semantic/<repository>`;
6. registers the semantic project on the clone, and compiles it.

`init` asks before it creates the repository and before it registers the token, unless given `--yes`.
In a Hopsworks terminal, `github-login` logs the GitHub CLI in.

The clone is a Hopsworks git repository, so a pull through Hopsworks git compiles the semantic project, and each build records its commit.
Push changes to GitHub, then pull them through Hopsworks git, in the UI or with the API.
[How To Clone a Git Repository][how-to-clone-a-git-repository] and [How To Configure a Git Provider][how-to-configure-a-git-provider] cover Hopsworks git.

In the UI, **New semantic project** offers **A new GitHub repository** when the terminal is enabled and its GitHub CLI is logged in.
It runs `hops semantic init <name> --repo new --yes` in a terminal tab, and the semantic project appears in the list once `init` registers it.

## Register an existing repository { #semantic-init-repo-url }

```bash
hops semantic init shop --repo https://github.com/acme/metrics.git
```

`init` clones the repository through Hopsworks git into `Resources/semantic/`, registers the clone as the semantic project, and compiles it.
The repository is registered as it is, so `--from-fg` and `--path` are refused.
A private repository needs a git provider for its host in your Hopsworks account.
