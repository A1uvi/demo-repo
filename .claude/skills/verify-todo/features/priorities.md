# Priorities

Each todo is High, Medium or Low. The level shows in the list and orders todos that share a due date.

## Sub-features

- `priority-add` saves the chosen level, or Medium when none is sent.
- `priority-edit` changes the level of an existing todo.
- `priority-keep` leaves the level alone when an edit does not send a valid one.
- `priority-order` lists High, then Medium, then Low among todos with the same due date or with none.

## How to get to it (user POV)

- The priority menu next to the date picker when adding. It starts on Medium.
- The same menu after the `Edit` link on a todo. It starts on the current level.
- The level is written as text after each title in the list.

## Driving it with curl

Preconditions: a fresh instance.

- **Seed.** Add five todos in this order:
  - `curl -si "$URL/add" -d 'title=low&priority=3'`
  - `curl -si "$URL/add" -d 'title=none'`
  - `curl -si "$URL/add" -d 'title=junk&priority=9'`
  - `curl -si "$URL/add" -d 'title=high&priority=1'`
  - `curl -si "$URL/add" -d 'title=dated&priority=3&due_date=2099-01-31'`
- **Shown.** `curl -s "$URL/" | grep -E 'class="(title|priority)'` shows `Low` after `low` and `dated`, `High` after `high`, and `Medium` after `none` and `junk`.
- **Order.** The same output lists dated, high, none, junk, low.
- **Open.** `curl -s "$URL/edit/1" | grep selected` shows `Medium` for the add form, then `Low` for todo 1.
- **Change.** `curl -si "$URL/edit/1" -d 'title=low&priority=1'` answers `302`. Todo 1 shows `High` and moves above `high`, because it was added first.
- **Keep.** `curl -si "$URL/edit/1" -d 'title=renamed'` and the same with `priority=abc` both answer `302`. The title is `renamed` and the level is still `High`.
- **Proof.** `sqlite3 -readonly "$DB" 'SELECT id, title, priority FROM todo'` stores 1 for High, 2 for Medium and 3 for Low. Add a screenshot of the list and of `/edit/1`.

## Gotchas

- Due dates come first: a Low todo with a date is above a High todo without one.
- `GET /edit/<id>` holds two priority menus. The first belongs to the add form.
- A missing or unknown level is not an error. It answers `302` like any other request.
- Todos from a database older than priorities show as Medium.
