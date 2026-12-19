# Add a todo

A user types a title, optionally picks a due date and a priority, and the todo appears in the list.

## Sub-features

- `add-plain` saves a title with no due date.
- `add-dated` saves a title with a due date.
- `add-blank` ignores an empty or whitespace-only title.

## How to get to it (user POV)

- The form at the top of `/`: a "What needs doing?" box, a date picker, a priority menu and an `Add` button.

## Driving it with curl

Preconditions: a fresh instance.

- **Empty list.** `curl -s "$URL/"` contains `No todos yet`.
- **Plain.** `curl -si "$URL/add" --data-urlencode 'title=Buy milk' -d 'due_date='` answers `302`. The page shows `<span class="title">Buy milk</span>` with no `due-date` span.
- **Dated.** `curl -si "$URL/add" --data-urlencode 'title=Pay rent' -d 'due_date=2099-01-31'` answers `302`. The page shows `Pay rent` and `2099-01-31`.
- **Blank.** `curl -si "$URL/add" --data-urlencode 'title=   '` answers `302` and adds no row.
- **Proof.** `sqlite3 -readonly "$DB" 'SELECT * FROM todo'` lists exactly the two todos, with an empty due date for `Buy milk`. Both have priority 2, the default. [Priorities](./priorities.md) covers the other levels.

## Gotchas

- The browser blocks an empty title because the box is `required`. A title of spaces passes that check and reaches the server.
- Titles are trimmed before saving.
- Titles are HTML-escaped in the page, so search for `&amp;`, not `&`.
