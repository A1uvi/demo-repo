# Todo verification map

The maintained list of what a user can do in the app and how to prove it works. Read this, then the file for the feature.

## Baseline preconditions

- A fresh instance from `todo_instance.py start`, with `URL`, `DB` and `EVIDENCE` set. The list starts empty.
- `todo_instance.py doctor "$RUN"` passes.

## Driving conventions

- Seed todos through `POST /add`, never through the database.
- In a fresh instance the first todo has id 1, the second id 2. Otherwise read the id from the page.
- Update the matching file when a route, label or rule changes.

## Proof and skip reporting

- Keep the request, the page afterwards and the stored rows for every mutation.
- If a step fails or cannot be reached, report the command and the result. Do not swap in an easier path.

## Features

- [Add a todo](./add.md): title, optional due date, priority, blank titles.
- [Complete a todo](./complete.md): tick and untick.
- [Edit a todo](./edit.md): title and priority; open, save, cancel.
- [Delete a todo](./delete.md): remove one, leave the rest.
- [Due dates](./due-dates.md): sort order and the overdue mark.
- [Priorities](./priorities.md): set, change, show, and order within a date.
