---
description: How to edit the definitions of a semantic project in the Hopsworks UI, knowledge YAML, saved-query SQL and pages, with validation as you type, saves that never overwrite another edit, and when the editor is read only.
---

# Edit Definitions in the UI { #semantic-editor }

The definitions editor opens the definition files of a semantic project in the browser, validates them as you type, and saves them to the project's file system.
Open the semantic project from **Semantic Layer** in the project sidebar and click **Edit definitions**, or click the file of an issue in a build's issues on the **Builds** card, which opens the editor at its line.

## Edit and validate { #semantic-editor-edit }

The editor lists the `.yml`, `.yaml`, `.sql` and `.md` files under the semantic project's root path, read anew each time the editor opens; a compile reads those [Project layout][semantic-define-layout] names.

- Pick a file in the tree to open it; a changed file is marked in the tree until it is saved, and so is a file with errors.
- **New file** asks for a path under the root path, such as `models/orders.yml` or `models/revenue_by_country.sql`; the file is created when you save it.
- Half a second after you stop typing, Hopsworks validates the files as they are in the editor, saved and unsaved, as a compile would, and stores nothing.
  The status next to the name reads **Validating**, **Valid**, **Valid, 2 warnings**, or the count of errors and warnings, such as **1 error**, **Validation busy, retrying** when the Hopsworks instance runs two validations already, or **Validation unavailable** when the validation fails; the next edit validates again.
  Each issue is underlined at its line in the editor and listed under **Validation**, with its rule and message as in [Validation rules][semantic-validation-rules]; clicking an issue's file opens it at its line.
- **Save** writes the open file.
  A save does not compile: click **Compile**, or let a later query's staleness check compile it, see [When a compile runs][semantic-builds-triggers].
- **Overview** goes back to the semantic project's page.
- With unsaved changes, leaving the editor for another page, also with the browser's Back and Forward, asks first: **Stay** keeps the edits, **Discard and leave** drops them.
  Closing or reloading the browser tab asks the browser's own question.
- Changing the root path or repository in **Edit** opens the definitions from the new source.
  With unsaved changes, **Save** in **Edit** asks first: **Discard and save** drops the edits, **Cancel** keeps them.

A file holds at most 1 MiB, and a save is refused when the root path's `.yml` and `.yaml` files, with the file saved, would pass 1,000 files or 32 MiB; a compile counts its saved queries and pages too, see [Project layout][semantic-define-layout].
A path must end in `.yml`, `.yaml`, `.sql` or `.md` and stay under the root path; symbolic links are refused.
Files are read and written as you, so HopsFS permissions apply as in the file browser, and a saved file keeps its permissions.

## Save conflicts { #semantic-editor-conflicts }

A save names the version of the file it was opened at.
When the file changed in a way your save did not expect, in the editor or anywhere else, the save is refused and the editor says why:

| Conflict | When | Choices |
| --- | --- | --- |
| **The file changed since you opened it** | Someone saved the file after you opened it. | **Reload** opens their version and discards your edits to that file; **Keep mine** saves your text over theirs. |
| **A file of this name was created meanwhile** | Someone created a file of the name before you saved your new one. | **Reload** and **Keep mine**, as above. |
| **The file was deleted elsewhere** | The file is gone. Your edits are still in the editor. | **Save as new file** saves them under the same name; **Discard changes** drops them. |
| **Another save of this file is in progress** | Another save of the file was running. Nothing was lost and the file did not change. | **Save again**. |

Two saves of one file from the editor at the same moment are serialised, and the second is refused, even from two semantic projects whose root paths share the file.
A write outside the editor, from the file browser, Jupyter, a terminal or git, does not wait for an editor save in progress.

## Read only { #semantic-editor-read-only }

The editor shows the files without **Save** and **New file**, with the reason under **Read only**, when:

| Case | Reason shown |
| --- | --- |
| The semantic project is in a Hopsworks git repository | The definitions are in a git repository. Change them there and pull, which compiles them. |
| You cannot write to the root path in HopsFS | You cannot write to the folder that holds the definitions. |
| Your role in the project cannot change semantic projects | Your role in this project cannot change semantic projects. |

In the first two cases the editor still lists the issues of the files.
In the last it lists none, and says that definitions are validated as they are edited, which your role cannot do; the issues of each build are under **Builds** on the overview.

## Over REST { #semantic-editor-rest }

The editor's endpoints are under `/hopsworks-api/api/project/<project id>/semantic/projects/<semantic project id>/`.
The GET endpoints, which list and read the files, and `validate` admit Data Owners, Data Scientists and Observers; the others admit Data Owners and Data Scientists.
An API key needs the `FEATURESTORE` scope.

| Method | Path | Does |
| --- | --- | --- |
| GET | `files` | `{"files": [{"path", "size", "etag"}], "readOnly", "readOnlyReason"}`, the reason `GIT` or `ROLE`. |
| GET | `files/<path>` | The file's text, with its `ETag`, the sha256 of its bytes. |
| PUT | `files/<path>` | Saves the body: with `If-Match: <etag>` it replaces that version, with `If-None-Match: *` it creates the file. Answers 200 with the new `ETag`. |
| DELETE | `files/<path>` | Deletes the file, with `If-Match: <etag>`. Answers 204. |
| POST | `validate` | Validates the stored files with `files` laid over them, a path to its text, or to `null` for a deleted file. |

```bash
curl -X POST -H "Authorization: ApiKey $HOPSWORKS_API_KEY" -H "Content-Type: application/json" \
  -d '{"revision": 17, "files": {"models/orders.yml": "knowledge:\n  datasets:\n    - name: orders\n      source: ref('"'"'orderz'"'"')\n"}}' \
  "https://hopsworks.example.com/hopsworks-api/api/project/119/semantic/projects/7/validate"
```

```json
{
  "revision": 17,
  "status": "INVALID",
  "errorCount": 1,
  "warningCount": 0,
  "issues": [
    {"level": "ERROR", "rule": "RELATION", "message": "no feature group in shop_featurestore matches orderz", "file": "models/orders.yml", "line": 4, "element": "dataset:orders"}
  ]
}
```

`revision` comes back as sent, so a client can drop the answer to an older buffer.

The Python API makes the same calls, for code that drafts or changes definitions:

```python
import hopsworks


project = hopsworks.login()
shop = project.get_semantic_layer_api().get_project("shop")

file = shop.read_file("models/shop.yml")
draft = file.content.replace("label: Revenue", "label: Net revenue")
checked = shop.validate({file.path: draft})
if checked.status == "VALID":
    shop.save_file(file.path, draft, etag=file.etag)
    shop.compile()
else:
    for issue in checked.issues:
        print(issue.rule, issue.file, issue.line, issue.message)
```

`save_file` without an `etag` creates the file and is refused when it exists; with the `etag` of the version read it replaces that version and is refused when the file has changed.
Either refusal raises `SemanticLayerException` with `status_code` 412, and nothing is written.
`list_files` lists the files with their ETags, and `delete_file` takes the `etag` of the version to delete.
A path is checked before any request: it is relative to the root path, names a `.yml`, `.yaml`, `.sql` or `.md` file, has no empty, `.` or `..` component, and contains none of `:`, `\`, `%` and `;`; any other path raises `ValueError`.
Validate a draft before saving it: every file under the root path is compiled by the next [background compile][semantic-builds-triggers].

!!! api "API reference"

    - <code class="doc-symbol doc-symbol-class"></code> [`SemanticProject`][hopsworks_common.semantic_layer.SemanticProject]
        - <code class="doc-symbol doc-symbol-method"></code> [`validate`][hopsworks_common.semantic_layer.SemanticProject.validate]
        - <code class="doc-symbol doc-symbol-method"></code> [`list_files`][hopsworks_common.semantic_layer.SemanticProject.list_files]
        - <code class="doc-symbol doc-symbol-method"></code> [`read_file`][hopsworks_common.semantic_layer.SemanticProject.read_file]
        - <code class="doc-symbol doc-symbol-method"></code> [`save_file`][hopsworks_common.semantic_layer.SemanticProject.save_file]
        - <code class="doc-symbol doc-symbol-method"></code> [`delete_file`][hopsworks_common.semantic_layer.SemanticProject.delete_file]
    - <code class="doc-symbol doc-symbol-class"></code> [`SemanticFile`][hopsworks_common.semantic_layer.SemanticFile]

    <a class="hops-api-cta" href="../../../../python-api/hopsworks/">Browse the full Python API :material-arrow-right:</a>

| Error | Code | Status | Meaning |
| --- | --- | --- | --- |
| `SEMANTIC_LAYER_FILE_NOT_FOUND` | 600060 | 404 | The file does not exist. |
| `SEMANTIC_LAYER_FILE_CHANGED` | 600061 | 412 | The file is not the version `If-Match` names, or exists for an `If-None-Match: *`. |
| `SEMANTIC_LAYER_PRECONDITION_REQUIRED` | 600062 | 428 | A save without `If-Match` or `If-None-Match: *`. |
| `SEMANTIC_LAYER_READ_ONLY` | 600063 | 409 | The semantic project is in a git repository. |
| `SEMANTIC_LAYER_VALIDATION_BUSY` | 600064 | 429 | The Hopsworks instance runs two validations already; try again shortly. |
