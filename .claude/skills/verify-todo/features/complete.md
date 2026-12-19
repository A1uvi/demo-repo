# Complete a todo

A user ticks a todo to mark it done and ticks it again to undo that.

## Sub-features

- `complete-on` marks a todo done.
- `complete-off` marks it not done again.

## How to get to it (user POV)

- The `☐` / `☑` button at the left of each todo.

## Driving it with curl

Preconditions: todos 1 and 2 added through the form.

- **Tick.** `curl -si -X POST "$URL/toggle/1"` answers `302`. Todo 1 shows `☑` and its `<li>` has class `done`. Todo 2 still shows `☐`.
- **Untick.** Run the same command again. Todo 1 shows `☐` and the `done` class is gone.
- **Proof.** After each step `sqlite3 -readonly "$DB" 'SELECT id, is_complete FROM todo'` shows 1, then 0, for todo 1 and always 0 for todo 2.

## Gotchas

- The request flips the stored state. It does not set it, so a repeated request undoes the first.
- An id that does not exist also answers `302`.
- The strike-through is CSS. Use a screenshot to prove it.
