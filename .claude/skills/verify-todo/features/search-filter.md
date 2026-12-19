# Search and filter

A user finds todos by text in the title and narrows the list to active, completed or overdue ones.

## Sub-features

- `search-title` shows only todos whose title contains the text, in any letter case.
- `filter-status` shows only active, completed or overdue todos.
- `search-filter-both` applies a search and a status together.
- `view-kept` returns to the same search and status after a tick, edit, cancel or delete.
- `view-empty` says that nothing matches and links to the full list.

## How to get to it (user POV)

- The "Search titles" box and `Search` button under the add form.
- The `All`, `Active`, `Completed` and `Overdue` links under the search box.

## Driving it with curl

Preconditions: a fresh instance.

- **Seed.** Add four todos in this order, then tick the third:
  - `curl -si "$URL/add" -d 'title=Pay rent&due_date=2000-01-01'`
  - `curl -si "$URL/add" -d "title=Pay tax&due_date=$(date +%F)"`
  - `curl -si "$URL/add" -d 'title=Old bill&due_date=2000-01-01'`
  - `curl -si "$URL/add" --data-urlencode 'title=100% CAFÉ'`
  - `curl -si -X POST "$URL/toggle/3"`
- **Search.** `curl -s "$URL/?q=PAY"` lists `Pay rent` and `Pay tax`. The box keeps `value="PAY"`.
- **Literal and non-ASCII.** `curl -s "$URL/?q=%25"` and `curl -s "$URL/?q=caf%C3%A9"` each list only `100% CAFÉ`. `curl -s "$URL/?q=_"` lists nothing.
- **Status.** `?status=active` lists todos 1, 2 and 4, `?status=completed` only 3, and `?status=overdue` only 1. The matching link has `aria-current="page"`.
- **Both.** `curl -s "$URL/?q=pay&status=overdue"` lists only `Pay rent`. The status links keep `q=pay` and the search form has a hidden `status`.
- **Empty.** `curl -s "$URL/?q=zzz"` contains `No todos match` and a `Show all` link to `/`, not `No todos yet`.
- **View kept.** On `/?q=pay&status=active`, the tick, `Edit` and `Delete` URLs carry `q=pay&status=active`, and so do the form action and `Cancel` link after `Edit`. Post to those URLs: each answers `302` to `/?q=pay&status=active`.
- **Proof.** `sqlite3 -readonly "$DB" 'SELECT * FROM todo'` is the same before and after the searches and filters.

## Gotchas

- Read action URLs from the page and turn `&amp;` into `&` before using them.
- A todo that no longer fits the view disappears from it: ticking one under `Active` is the usual case.
- Adding always returns to the full list, so the new todo is visible.
- An unknown status or a blank search counts as none.
- A todo due today is not overdue.
- The bold current link is CSS. Use a screenshot to prove it.
