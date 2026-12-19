# Edit a todo

A user changes the title or priority of an existing todo in place.

## Sub-features

- `edit-open` turns one todo into a text box and a priority menu.
- `edit-save` stores the new title and priority.
- `edit-cancel` leaves the todo alone.
- `edit-blank` ignores the whole edit when the title is empty or only whitespace.

## How to get to it (user POV)

- The `Edit` link on a todo, then `Save` or `Cancel`.

## Driving it with curl

Preconditions: todos 1 (`Buy milk`) and 2 added through the form.

- **Open.** `curl -s "$URL/edit/1"` shows a text box with `value="Buy milk"`, a priority menu with the current level selected, a `Save` button and a `Cancel` link. Todo 2 stays plain text.
- **Save.** `curl -si "$URL/edit/1" --data-urlencode 'title=Buy oat milk'` answers `302`. The list shows `Buy oat milk`. [Priorities](./priorities.md) covers changing the level.
- **Cancel.** Open the form again, then follow `Cancel`: `curl -s "$URL/"`. The todo is unchanged.
- **Blank.** `curl -si "$URL/edit/1" --data-urlencode 'title=  ' -d 'priority=1'` answers `302` and the title and priority are unchanged.
- **Proof.** `sqlite3 -readonly "$DB" 'SELECT * FROM todo'` shows only todo 1's title changed. Its due date, priority and done state did not.

## Gotchas

- The title and priority can be edited here, not the due date.
- `/edit/<id>` for an id that does not exist shows the normal list with no edit form.
