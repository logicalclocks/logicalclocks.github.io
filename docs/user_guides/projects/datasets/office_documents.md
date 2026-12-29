---
description: Edit a project's Word, Excel and PowerPoint files in the browser, together with other project members
---

# Edit Office Documents { #office-editor }

Hopsworks opens the Word, Excel and PowerPoint files of a project in an editor in the browser.
Members of the project can edit one document at the same time, and their changes are saved to the file in the project.

## Prerequisites { #office-editor-prerequisites }

The editor is on by default, unless an administrator turned it off for the cluster, see [Office Editor][office-editor-admin].
Opening a file in the editor needs the Data owner or Data scientist [role][how-to-manage-members-to-a-project] in the project.

## Open a file { #office-editor-open }

In the project's file browser, double-click a `.docx`, `.xlsx` or `.pptx` file, or choose **Open** in its right-click menu.
A single click selects the file.

The file opens in the editor, in the same browser tab; the browser's back button returns to the folder.
The document stays open while you move around Hopsworks, with a button for it in the Hopsworks header that brings it back.
To close it, click **Close** (the X) at the top right of the editor, which returns to the file's folder, or right-click that button and choose **Close**.
**Maximize** above the editor hides the chat and the file name, so the editor fills the page apart from the Hopsworks header and the menu on the left.
The first file opened in a project takes longer, because Hopsworks starts the project's editor first.
The page shows the progress of that start.
When the editor has to wait, for example for the project's resource quota, or cannot start, the page shows the reason.

The editor opens a file when the editor is on, one file is selected, and the file is one the editor accepts, see [Limits][office-editor-limits].
It is not offered for a file in another member's home folder or in a dataset synced from SharePoint.
A file that you may read but not change opens for viewing only, and so does a file in a folder that the editor cannot write to.

## Create a document { #office-editor-new }

On the project's home page, above the project quota and the usage statistics, choose **Document**, **Spreadsheet** or **Presentation**.
The editor opens on an empty document.
The project gets a file once the document has a change and is saved, see [Save][office-editor-save]; one that you close without a change leaves no file.

The file goes to the `Resources` dataset, where the members of the project can open it, and is named after its type and the time you opened it, for example `Document 2026-01-31 14.05.09.docx`.
To give it another name or keep it elsewhere, rename or move it in the file browser.

The buttons are there when the editor is on and you are a Data owner or Data scientist in the project.

## Change a file with Claude Code { #office-editor-chat }

When the [terminal][terminal] is on, the editor page has a chat on its left; **Chat** above it hides and shows it.
A request in the chat starts Claude Code in a terminal tab of its own, in the file's folder, and tells it that the requests are about that file.
When Claude Code rewrites the file, the editor reloads it and shows the new version, see [When the file changes elsewhere][office-editor-conflicts].
The tab's name under the chat opens it in the terminal.

## Save { #office-editor-save }

The editor keeps your changes as you type.
It writes them to the file in the project when you press Ctrl+S, about every five minutes while the document has new changes, and a few seconds after everyone with the document open has closed it.

When a save did not go into the file, a notice at the bottom of the editor says what happened:

| Notice | Meaning |
| --- | --- |
| **The file changed in the project** | Another program rewrote the file while you had unsaved changes, see [When the file changes elsewhere][office-editor-conflicts]. |
| **The file cannot be replaced. Saved as** and a file name | The folder takes new files but the file could not be replaced, so the save went to `<name> (copy <time>).<ext>` beside it. |
| **Not saved to the project:** and a reason | The save could not be written, for the reason shown. |
| **Saved, but an earlier version could not be kept:** and a reason | The save went into the file, but its [version history][office-editor-versions] could not take the version, for the reason shown. |
| **The file was deleted from the project** or **The file was moved to** and a path | The file is no longer where you opened it, see [When the file changes elsewhere][office-editor-conflicts]. |
| **The editor has stopped** | The editor server stopped, and changes since the last save are not in the project. |

A save that went into the file shows no notice.
The notice stays until you close it or the next save changes what it says.

An editing session that saved to a `(copy <time>)` file keeps saving to that copy.
When the editor reports that it could not build the file, what it did produce is kept beside the file in a [recovered copy][office-editor-recovered], which the notice names.
A save that could not be written for another reason, such as the project's storage quota, stays in the editor, and the next Ctrl+S tries again.

Saves of one document are written one after the other, and a save older than the last one written is left out.
The save that follows leaving the editor has no page to report in.
Press Ctrl+S before you leave the editor to see that your changes reached the project.

## Edit together { #office-editor-together }

A member who opens a file that is already open in the editor joins the same document.
Everyone in it edits at the same time, and the editor shows each member's name beside their cursor.

## When the file changes elsewhere { #office-editor-conflicts }

A file that is open in the editor can also be changed outside it, for example by a coding agent in the terminal that rewrites a slide deck, or by an upload in the file browser.
The last update wins:

- When you have no unsaved changes, the editor reloads the file within a few seconds and shows the new version.
- When you have unsaved changes, the editor keeps them and shows **The file changed in the project**.
  Ctrl+S replaces the file with your version; reloading the page shows the new one and drops your changes.
- The saves the editor makes on its own, every five minutes and when everyone has left the document, replace the file only if you made changes after it changed elsewhere.
  Otherwise the file stays as it is, and your changes go into its [version history][office-editor-versions].
  When the history cannot take them, for example because it is turned off, the notice says that they are not saved, and the save made after everyone has left goes to a [recovered copy][office-editor-recovered].

Nothing is merged.
When a save replaces a version written elsewhere, that version stays in the version history.

A file that is open in the editor can also be moved or deleted:

- When you rename or move the file, or a folder it is in, in the file browser, the document stays open and its saves go to the file under its new name.
  Moving it to a dataset that the project of the open editor does not have counts as deleting it there.
  In a dataset that takes no edits, such as one synced from SharePoint, the document is no longer saved to the file, and the notice says so.
- While the editor is writing a save of the file, moving or deleting it waits for that save.
  When the save does not end, or the editor does not answer, the file browser reports that the editor is still saving, and the file stays where it is.
  Try again a moment later.
- When you delete the file in the file browser, its editors are told, and changes they had not saved are dropped.
- When the file is moved or deleted outside the file browser, for example in the terminal, the editor does not make it again: Ctrl+S reports that the file is gone, and what was not saved goes to a recovered copy when everyone has left the document.

## Go back to an earlier version { #office-editor-versions }

Each save keeps the version it writes and the version it replaces, so you can return to any of them.
Choose **File**, then **Version History**, in the editor.
The list shows each version, newest first, with the time it was saved and who saved it.
A version written outside the editor, for example by a coding agent, shows as **Changed outside the editor**, and the file as it was before its first save in the editor as **Before editing**.
Edits that the editor saved on its own and that were older than a change made elsewhere did not replace that change: they show in the list with **not in the file** after their author.

Select a version to see it in the editor, read-only.
**Restore** below a version makes it the file's newest version: the editor first saves the open changes, which stay in the history, then writes the version into the file.
Everyone with the document open sees it reload with the restored version.
A restore keeps the version it replaces, so you can return to that version in the same way.
When the version a restore would replace cannot be kept, nothing is restored, and the editor says why.

The versions of `<folder>/<name>` are files in the hidden folder `<folder>/.<name>.versions`, one per version, named by the time it was saved.
The editor keeps versions only in a folder it made: when a folder of that name that it did not make is in the way, saves still reach the file, and the editor says that it could not keep the version.
The file browser shows the folder with **show hidden files** on, and you can download a version from there or copy it with a notebook or in the terminal.
Renaming or moving a file in the file browser takes its versions with it, deleting the file deletes them, and a copy starts without versions.
Moving a file to another dataset gives its versions the permissions of that dataset, like the file.
Renaming, moving or deleting it in the terminal or a notebook leaves the versions folder under the old name, where the next file of that name continues it.
When you rename, move or copy a file to a name for which such a folder was left, the file browser keeps that folder as `.<name>-<time>.versions`, apart from the versions of your file.

A file keeps up to 200 versions, unless your administrator set another number or turned version history off, and the oldest go first, also when a save or a restore adds a version.
The versions count against the project's storage quota.
Text deleted from a document stays in its earlier versions until they are removed, so delete the versions folder when that text must go.

Versions of changes made only outside the editor are not kept: a file rewritten twice by a program while nobody has it open in the editor keeps only the second rewrite.

### Recovered copies { #office-editor-recovered }

A file named `<name> (recovered <time>).<ext>` holds what the editor produced for a save it could not complete, for a document that was open when the editor restarted, or for changes that had no file or version history to go to.
The editor writes it beside the file the document was opened from.
Compare the two files and keep the one you need.

## Who a save is written as { #office-editor-identity }

A project has one editor.
The member who opens the first file starts it, and the members who open files while it runs use the same one.
Each member can view and change the files that their own role and the dataset's permissions let them view and change, whoever started the editor.
Losing that permission while a document is open ends your editing of it within about a minute.
The editor writes every save to the project as the member who started it, so the file's owner in the project, and the audit log of the file system, name that member.
The [version history][office-editor-versions] names the members who made the change.
A file that the member who started the editor cannot change opens for viewing only for everyone.
When a Data scientist started it and nobody is using it, a Data owner who opens a file starts it again as themselves.
When that member leaves the project, Hopsworks stops the editor, and the next file opened starts it again as the member who opens it.

## When the editor stops { #office-editor-stop }

Hopsworks stops a project's editor when nobody has used it for a while, 30 minutes unless your administrator set another time.
It also stops when the cluster takes away the machine it runs on, for example for an upgrade.
Before it stops, the editor saves every open document, and waits up to a minute for those saves.
A save that fails is kept in a [recovered copy][office-editor-recovered] when the editor produced one, and a save that does not finish within the minute is lost.
When the machine fails, or the editor runs out of memory, the changes since the last save are lost.
Press Ctrl+S to be sure your changes are in the project.
The next file opened in the project starts the editor again.

## Limits { #office-editor-limits }

- **File types.** `.docx`, `.xlsx` and `.pptx`.
  Older formats, such as `.doc`, `.xls` and `.ppt`, and OpenDocument files do not open in the editor.
- **Size.** Files of up to 100 MB, unless your administrator set another limit.
  The limit also applies to what the editor writes: a save that would exceed it is not written.
- **Home folders.** A file in your [home folder][user-home-directories], `Users/<username>` in the project, opens only for you, and only while the project's editor runs as you, which it does when you opened the first file since it started.
  The editor is shared by the project's members and a home folder is private to its member, so when another member started it, copy the file to a dataset to edit it.
  Move or copy the file to a dataset, such as `Resources`, to edit it.
- **Datasets synced from SharePoint.** A file in a [dataset synced from SharePoint][the-synced-dataset] cannot be changed in the editor, because the next sync would replace the edit.
  The file browser does not offer the editor for it, and a document that was open when the sync was set up can no longer be saved.
  Change such a file in SharePoint instead.
- **Tags.** [Tags][tags-guide] attached to a file are not kept when the file is saved from the editor, because a save replaces the file with a new one.
  Attach them again after editing.
- **File names.** The editor reads and writes files through the HopsFS mount, which handles names in Latin-1 characters only.
  A file whose name has other characters does not open in the editor.
- **No macros.** Macros are not supported, and macro-enabled files (`.docm`, `.xlsm`, `.pptm`) do not open in the editor.
