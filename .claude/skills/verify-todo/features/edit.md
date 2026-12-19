# Edit a title

A user changes the title of an existing todo in place.

## Sub-features

- `edit-open` turns one todo into a text box.
- `edit-save` stores the new title.
- `edit-cancel` leaves the title alone.
- `edit-blank` ignores an empty or whitespace-only title.

## How to get to it (user POV)

- The `Edit` link on a todo, then `Save` or `Cancel`.

## Driving it with curl

Preconditions: todos 1 (`Buy milk`) and 2 added through the form.

- **Open.** `curl -s "$URL/edit/1"` shows a text box with `value="Buy milk"`, a `Save` button and a `Cancel` link. Todo 2 stays plain text.
- **Save.** `curl -si "$URL/edit/1" --data-urlencode 'title=Buy oat milk'` answers `302`. The list shows `Buy oat milk`.
- **Cancel.** Open the form again, then follow `Cancel`: `curl -s "$URL/"`. The title is unchanged.
- **Blank.** `curl -si "$URL/edit/1" --data-urlencode 'title=  '` answers `302` and the title is unchanged.
- **Proof.** `sqlite3 -readonly "$DB" 'SELECT * FROM todo'` shows only todo 1's title changed. Its due date and done state did not.

## Gotchas

- Only the title can be edited here, not the due date.
- `/edit/<id>` for an id that does not exist shows the normal list with no text box.
