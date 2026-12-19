# Delete a todo

A user removes one todo for good.

## Sub-features

- `delete-one` removes the chosen todo and no other.
- `delete-last` brings back the empty-list message, when no search or filter is on.

## How to get to it (user POV)

- The red `Delete` button on each todo.

## Driving it with curl

Preconditions: todos 1 and 2 added through the form.

- **Delete one.** `curl -si -X POST "$URL/delete/1"` answers `302`. Todo 1 is gone and todo 2 is unchanged.
- **Delete the last.** `curl -si -X POST "$URL/delete/2"` answers `302`. The page shows `No todos yet`.
- **Proof.** `sqlite3 -readonly "$DB" 'SELECT * FROM todo'` shows only todo 2, then nothing.

## Gotchas

- There is no confirmation and no undo.
- While a todo is open for editing, it has no `Delete` button.
- Ids are not reused, so a todo added later does not get id 1 or 2.
