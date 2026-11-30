# How To Create A Project

## Introduction

In this guide, you will learn how to create a new project.

!!! notice "Project name validation rules"
    A project name starts with a letter, ends with a letter or a digit, and has at most 25 characters.
    In between it can have letters, digits and single underscores, but not `__` (double underscore) or `_featurestore`.
    There is also a number of [reserved project names](#reserved-project-names) that can not be used.

## Web UI

### Step 1: Create a project

If you log in to the platform and do not have any projects, you are presented with the following view.

Click `Create a project to get started` to continue.

<p align="center">
  <figure>
    <img src="../../../../assets/images/guides/project/no_project_list.png" alt="Landing page without projects">
    <figcaption>Landing page</figcaption>
  </figure>
</p>

### Step 2: Project creation form

In the creation form, enter the project name and an optional description.
Members are added once the project exists, with **Manage members** on its overview page.
On a cluster with more than one department, also pick the project's **Department**; the default department is preselected.
On a cluster where an administrator creates the projects' Kubernetes namespaces in advance, also enter the project's **Namespace**, at most 25 characters, the same limit as the project name.

<p align="center">
  <figure>
    <img src="../../../../assets/images/guides/project/create_project_form.png" alt="Project creation form">
    <figcaption>Project creation form</figcaption>
  </figure>
</p>

### Step 3: Project creation

Click `Create New Project` and wait for the project to be created.

<p align="center">
  <figure>
    <img src="../../../../assets/images/guides/project/project_creation.gif" alt="Project being created">
    <figcaption>Project creation</figcaption>
  </figure>
</p>

### Step 4: Project overview

Once the project is created the overview page for it will appear.

<p align="center">
  <figure>
    <img src="../../../../assets/images/guides/project/project_overview.png" alt="Overview page of a project">
    <figcaption>Project overview</figcaption>
  </figure>
</p>

## Code

### Step 1: Connect to Hopsworks

```python
import hopsworks


hopsworks.login()
```

### Step 2: Create project

```python
project = hopsworks.create_project("my_project")
```

!!! api "API reference"

    - <code class="doc-symbol doc-symbol-function"></code> [`hopsworks.create_project`][hopsworks.create_project]
    - <code class="doc-symbol doc-symbol-class"></code> [`Project`][hopsworks_common.project.Project]

    <a class="hops-api-cta" href="../../../../python-api/hopsworks/">Browse the full Python API :material-arrow-right:</a>

## Reserved project names

```bash
PROJECTS, HOPS-SYSTEM, HOPSWORKS, INFORMATION_SCHEMA, AIRFLOW, GLASSFISH_TIMERS, GRAFANA, HOPS, METASTORE,
MYSQL, NDBINFO, RONDB_REPLICATION, PERFORMANCE_SCHEMA, SQOOP, SYS, GLASSFISH_TIMERS, GRAFANA, HOPS, METASTORE, MYSQL, NDBINFO,
PERFORMANCE_SCHEMA, SQOOP, SYS, BIGINT, BINARY, BOOLEAN, BOTH, BY, CASE, CAST, CHAR, COLUMN, CONF, CREATE, CROSS, CUBE, CURRENT, CURRENT_DATE,
CURRENT_TIMESTAMP, CURSOR, DATABASE, DATE, DECIMAL, DELETE, DESCRIBE, DISTINCT, DOUBLE, DROP, ELSE, END,
EXCHANGE, EXISTS, EXTENDED, EXTERNAL, FALSE, FETCH, FLOAT, FOLLOWING, FOR, FROM, FULL, FUNCTION, GRANT, GROUP,
GROUPING, HAVING, IF, IMPORT, IN, INNER, INSERT, INT, INTERSECT, INTERVAL, INTO, IS, JOIN, LATERAL, LEFT, LESS,
LIKE, LOCAL, MACRO, MAP, MORE, NONE, NOT, NULL, OF, ON, OR, ORDER, OUT, OUTER, OVER, PARTIALSCAN, PARTITION,
PERCENT, PRECEDING, PRESERVE, PROCEDURE, RANGE, READS, REDUCE, REVOKE, RIGHT, ROLLUP, ROW, ROWS, SELECT, SET,
SMALLINT, TABLE, TABLESAMPLE, THEN, TIMESTAMP, TO, TRANSFORM, TRIGGER, TRUE, TRUNCATE, UNBOUNDED, UNION,
UNIQUEJOIN, UPDATE, USER, USING, UTC_TMESTAMP, VALUES, VARCHAR, WHEN, WHERE, WINDOW, WITH, COMMIT, ONLY,
REGEXP, RLIKE, ROLLBACK, START, CACHE, CONSTRAINT, FOREIGN, PRIMARY, REFERENCES, DAYOFWEEK, EXTRACT, FLOOR,
INTEGER, PRECISION, VIEWS, TIME, NUMERIC, SYNC, BASE, PYTHON37, FILEBEAT.

And any word containing _FEATURESTORE.
```
